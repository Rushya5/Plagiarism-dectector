"""
embedding_generator.py
-----------------------
Generates and persists sentence embeddings for the PAN corpus.

Responsibilities
----------------
- Sentence-tokenise each PAN document
- Encode sentences in batches using all-mpnet-base-v2
- Save embeddings to models/pan_embeddings.pkl
- Build and save a FAISS index to models/faiss_index.index
- Support incremental updates (skip already-processed doc_ids)

Output pkl schema (list of dicts)
----------------------------------
    {
        "doc_id":      str,          # PAN document ID (filename without ext)
        "source_type": str,          # "source" | "suspicious"
        "sentence":    str,          # cleaned sentence text
        "embedding":   np.ndarray,   # float32, shape (D,)
    }

Usage
-----
    from backend.embedding_generator import EmbeddingGenerator
    gen = EmbeddingGenerator()
    gen.build(pan_docs)              # pan_docs from PANLoader.load_all()
    gen.save()
"""

import os
import sys
import pickle
import numpy as np
from typing import List, Dict, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sentence_transformers import SentenceTransformer
from utils.preprocessing import get_sentences

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    print("[EmbeddingGenerator] FAISS not available — index will not be saved.")

# ── Defaults ───────────────────────────────────────────────────────────────────
MODEL_PRIORITY = [
    "all-mpnet-base-v2",
    "all-MiniLM-L6-v2",
]
DEFAULT_PKL_PATH   = os.path.join(ROOT, "models", "pan_embeddings.pkl")
DEFAULT_FAISS_PATH = os.path.join(ROOT, "models", "faiss_index.index")
BATCH_SIZE         = 32


class EmbeddingGenerator:
    """
    Generates sentence embeddings for PAN corpus documents.

    Parameters
    ----------
    pkl_path   : path to save/load the embeddings pickle
    faiss_path : path to save/load the FAISS index
    model_name : override model (None = auto-select from MODEL_PRIORITY)
    """

    def __init__(
        self,
        pkl_path:   str = DEFAULT_PKL_PATH,
        faiss_path: str = DEFAULT_FAISS_PATH,
        model_name: Optional[str] = None,
    ):
        self.pkl_path   = pkl_path
        self.faiss_path = faiss_path
        self.model_name = model_name
        self.model: Optional[SentenceTransformer] = None
        self.corpus_data: List[Dict] = []

        self._load_model()

    # ── Model ──────────────────────────────────────────────────────────────────

    def _load_model(self):
        candidates = ([self.model_name] if self.model_name else []) + MODEL_PRIORITY
        for name in candidates:
            try:
                print(f"[EmbGen] Loading model: {name} …")
                self.model = SentenceTransformer(name)
                self.model_name = name
                dim = self.model.get_sentence_embedding_dimension()
                print(f"[EmbGen] Model ready: {name}  (dim={dim})")
                return
            except Exception as e:
                print(f"[EmbGen] Could not load {name}: {e}")
        raise RuntimeError("No SBERT model could be loaded.")

    # ── Build ──────────────────────────────────────────────────────────────────

    def build(
        self,
        pan_docs: List[Dict],
        resume: bool = True,
    ) -> "EmbeddingGenerator":
        """
        Generate embeddings for all sentences in pan_docs.

        Parameters
        ----------
        pan_docs : list of dicts from PANLoader.load_all()
        resume   : if True and pkl exists, skip already-processed doc_ids

        Returns self for chaining.
        """
        # Load existing data if resuming
        existing_ids: set = set()
        if resume and os.path.exists(self.pkl_path):
            print(f"[EmbGen] Resuming from existing pkl: {self.pkl_path}")
            with open(self.pkl_path, "rb") as f:
                self.corpus_data = pickle.load(f)
            existing_ids = {item["doc_id"] for item in self.corpus_data}
            print(f"[EmbGen] Already processed: {len(existing_ids)} doc_ids")

        # Filter to new documents only
        new_docs = [d for d in pan_docs if d["doc_id"] not in existing_ids]
        print(f"[EmbGen] Documents to process: {len(new_docs)}")

        if not new_docs:
            print("[EmbGen] Nothing new to process.")
            return self

        total_sentences = 0
        for doc_idx, doc in enumerate(new_docs):
            doc_id      = doc["doc_id"]
            source_type = doc["source_type"]
            text        = doc["text"]

            # Sentence tokenise
            sentences = get_sentences(text, min_length=20)
            if not sentences:
                continue

            # Encode in batches
            all_embs = []
            for start in range(0, len(sentences), BATCH_SIZE):
                batch = sentences[start: start + BATCH_SIZE]
                embs  = self.model.encode(
                    batch,
                    show_progress_bar=False,
                    convert_to_numpy=True,
                    normalize_embeddings=True,
                )
                all_embs.append(embs)

            embeddings = np.vstack(all_embs).astype(np.float32)

            for i, sent in enumerate(sentences):
                self.corpus_data.append({
                    "doc_id":      doc_id,
                    "source_type": source_type,
                    "sentence":    sent,
                    "embedding":   embeddings[i],
                    # Keep "source" key for backward compatibility with engine
                    "source":      f"{source_type}/{doc_id}",
                })

            total_sentences += len(sentences)

            # Progress log every 50 docs
            if (doc_idx + 1) % 50 == 0 or (doc_idx + 1) == len(new_docs):
                print(
                    f"[EmbGen] {doc_idx+1}/{len(new_docs)} docs | "
                    f"{total_sentences} new sentences | "
                    f"total corpus: {len(self.corpus_data)}"
                )

        print(f"[EmbGen] Build complete. Total corpus: {len(self.corpus_data)} sentences.")
        return self

    # ── Save ───────────────────────────────────────────────────────────────────

    def save(self) -> "EmbeddingGenerator":
        """Save embeddings pkl and FAISS index."""
        if not self.corpus_data:
            print("[EmbGen] Nothing to save.")
            return self

        os.makedirs(os.path.dirname(self.pkl_path), exist_ok=True)

        # Save pkl
        print(f"[EmbGen] Saving pkl → {self.pkl_path}")
        with open(self.pkl_path, "wb") as f:
            pickle.dump(self.corpus_data, f, protocol=pickle.HIGHEST_PROTOCOL)
        pkl_mb = os.path.getsize(self.pkl_path) / (1024 * 1024)
        print(f"[EmbGen] pkl saved: {pkl_mb:.1f} MB")

        # Save FAISS index
        if FAISS_AVAILABLE:
            self._save_faiss_index()

        return self

    def _save_faiss_index(self):
        """Build and persist a FAISS IndexFlatIP (cosine via L2-norm)."""
        matrix = np.array(
            [item["embedding"] for item in self.corpus_data], dtype=np.float32
        )
        # L2-normalise (embeddings already normalised from encode, but be safe)
        norms  = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms  = np.where(norms == 0, 1e-10, norms)
        matrix = matrix / norms

        dim   = matrix.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(matrix)

        os.makedirs(os.path.dirname(self.faiss_path), exist_ok=True)
        faiss.write_index(index, self.faiss_path)
        idx_mb = os.path.getsize(self.faiss_path) / (1024 * 1024)
        print(
            f"[EmbGen] FAISS index saved → {self.faiss_path}  "
            f"({index.ntotal} vectors, dim={dim}, {idx_mb:.1f} MB)"
        )

    # ── Load ───────────────────────────────────────────────────────────────────

    @classmethod
    def load_pkl(cls, pkl_path: str = DEFAULT_PKL_PATH) -> List[Dict]:
        """Load and return corpus data from pkl (no model needed)."""
        if not os.path.exists(pkl_path):
            raise FileNotFoundError(f"pkl not found: {pkl_path}")
        with open(pkl_path, "rb") as f:
            return pickle.load(f)

    @classmethod
    def load_faiss_index(cls, faiss_path: str = DEFAULT_FAISS_PATH):
        """Load and return a FAISS index (requires faiss-cpu)."""
        if not FAISS_AVAILABLE:
            raise ImportError("faiss-cpu is not installed.")
        if not os.path.exists(faiss_path):
            raise FileNotFoundError(f"FAISS index not found: {faiss_path}")
        return faiss.read_index(faiss_path)

    # ── Stats ──────────────────────────────────────────────────────────────────

    def stats(self) -> Dict:
        """Return summary statistics about the current corpus data."""
        if not self.corpus_data:
            return {"total": 0}

        from collections import Counter
        type_counts = Counter(item["source_type"] for item in self.corpus_data)
        doc_counts  = Counter(item["doc_id"]      for item in self.corpus_data)

        return {
            "total_sentences":    len(self.corpus_data),
            "unique_documents":   len(doc_counts),
            "source_sentences":   type_counts.get("source",     0),
            "suspicious_sentences": type_counts.get("suspicious", 0),
            "model":              self.model_name,
            "embedding_dim":      self.model.get_sentence_embedding_dimension(),
            "pkl_path":           self.pkl_path,
            "faiss_path":         self.faiss_path,
            "faiss_available":    FAISS_AVAILABLE,
        }
