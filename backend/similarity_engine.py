"""
similarity_engine.py
--------------------
Standalone similarity search engine that wraps FAISS + sklearn fallback.

This module is separate from plagiarism_engine.py so it can be used
independently for testing, benchmarking, or integration into other pipelines.

Key design decisions
--------------------
- Loads FAISS index from disk at runtime (fast, memory-mapped)
- Falls back to sklearn cosine_similarity if FAISS is unavailable
- Supports both PAN-style corpus (doc_id / source_type) and
  legacy corpus (source field only)
- Returns rich match objects with all metadata needed by the frontend

Usage
-----
    from backend.similarity_engine import SimilarityEngine
    engine = SimilarityEngine(
        pkl_path   = "models/pan_embeddings.pkl",
        faiss_path = "models/faiss_index.index",
    )
    matches = engine.search(query_embedding, top_k=5)
"""

import os
import sys
import pickle
import numpy as np
from typing import List, Dict, Optional, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

from sklearn.metrics.pairwise import cosine_similarity as sklearn_cosine


class SimilarityEngine:
    """
    Fast similarity search over a pre-built corpus.

    Supports two corpus formats:
      PAN format  : items have doc_id, source_type, sentence, embedding
      Legacy format: items have source, sentence, embedding

    Parameters
    ----------
    pkl_path   : path to corpus embeddings pkl
    faiss_path : path to FAISS index (optional; falls back to sklearn)
    """

    def __init__(
        self,
        pkl_path:   str,
        faiss_path: Optional[str] = None,
    ):
        self.pkl_path   = pkl_path
        self.faiss_path = faiss_path
        self.corpus_data: List[Dict]         = []
        self.corpus_matrix: Optional[np.ndarray] = None
        self.faiss_index                     = None

        self._load()

    # ── Loading ────────────────────────────────────────────────────────────────

    def _load(self):
        """Load corpus pkl and optionally FAISS index."""
        if not os.path.exists(self.pkl_path):
            print(f"[SimEngine] pkl not found: {self.pkl_path}")
            return

        print(f"[SimEngine] Loading corpus: {self.pkl_path}")
        with open(self.pkl_path, "rb") as f:
            self.corpus_data = pickle.load(f)

        if not self.corpus_data:
            print("[SimEngine] Corpus is empty.")
            return

        # Build normalised matrix for sklearn fallback
        matrix = np.array(
            [item["embedding"] for item in self.corpus_data], dtype=np.float32
        )
        norms  = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms  = np.where(norms == 0, 1e-10, norms)
        self.corpus_matrix = matrix / norms

        # Try loading FAISS index
        if FAISS_AVAILABLE and self.faiss_path and os.path.exists(self.faiss_path):
            try:
                self.faiss_index = faiss.read_index(self.faiss_path)
                print(
                    f"[SimEngine] FAISS index loaded: "
                    f"{self.faiss_index.ntotal} vectors, "
                    f"dim={self.faiss_index.d}"
                )
            except Exception as e:
                print(f"[SimEngine] FAISS load failed: {e}. Using sklearn.")
        elif FAISS_AVAILABLE and self.faiss_path:
            print(f"[SimEngine] FAISS index not found at {self.faiss_path}. Using sklearn.")

        print(
            f"[SimEngine] Ready: {len(self.corpus_data)} sentences | "
            f"FAISS: {'yes' if self.faiss_index else 'no'}"
        )

    def reload(self):
        """Hot-reload corpus and index."""
        self.corpus_data  = []
        self.corpus_matrix = None
        self.faiss_index  = None
        self._load()

    # ── Search ─────────────────────────────────────────────────────────────────

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
    ) -> List[Dict]:
        """
        Find top-k most similar corpus sentences for a single query embedding.

        Parameters
        ----------
        query_embedding : 1-D float32 array, L2-normalised
        top_k           : number of results to return

        Returns
        -------
        List of match dicts sorted by similarity descending:
            {
                "corpus_idx":  int,
                "score":       float,   # cosine similarity 0–1
                "sentence":    str,
                "source":      str,     # "source_type/doc_id" or legacy source
                "doc_id":      str,
                "source_type": str,     # "source" | "suspicious"
            }
        """
        if not self.corpus_data:
            return []

        k   = min(top_k, len(self.corpus_data))
        q   = query_embedding.reshape(1, -1).astype(np.float32)

        if self.faiss_index is not None:
            scores, indices = self.faiss_index.search(q, k)
            results = []
            for rank in range(k):
                idx = int(indices[0][rank])
                if idx < 0:
                    continue
                results.append(self._make_match(idx, float(scores[0][rank])))
            return results
        else:
            sims    = sklearn_cosine(q, self.corpus_matrix)[0]
            top_idx = np.argsort(sims)[::-1][:k]
            return [self._make_match(int(i), float(sims[i])) for i in top_idx]

    def batch_search(
        self,
        query_embeddings: np.ndarray,
        top_k: int = 5,
    ) -> List[List[Dict]]:
        """
        Find top-k matches for a batch of query embeddings.

        Parameters
        ----------
        query_embeddings : shape (N, D), L2-normalised float32
        top_k            : results per query

        Returns
        -------
        List of N lists, each containing top_k match dicts.
        """
        if not self.corpus_data:
            return [[] for _ in range(len(query_embeddings))]

        k = min(top_k, len(self.corpus_data))
        q = query_embeddings.astype(np.float32)

        if self.faiss_index is not None:
            scores, indices = self.faiss_index.search(q, k)
            results = []
            for i in range(len(q)):
                row = []
                for rank in range(k):
                    idx = int(indices[i][rank])
                    if idx >= 0:
                        row.append(self._make_match(idx, float(scores[i][rank])))
                results.append(row)
            return results
        else:
            sim_matrix = sklearn_cosine(q, self.corpus_matrix)
            results    = []
            for i in range(len(q)):
                top_idx = np.argsort(sim_matrix[i])[::-1][:k]
                results.append([
                    self._make_match(int(j), float(sim_matrix[i][j]))
                    for j in top_idx
                ])
            return results

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _make_match(self, idx: int, score: float) -> Dict:
        """Build a standardised match dict from a corpus index and score."""
        item = self.corpus_data[idx]

        # Support both PAN format and legacy format
        doc_id      = item.get("doc_id",      item.get("source", "unknown"))
        source_type = item.get("source_type", "source")
        source_str  = item.get("source",      f"{source_type}/{doc_id}")

        return {
            "corpus_idx":  idx,
            "score":       round(score, 6),
            "sentence":    item.get("sentence", ""),
            "source":      source_str,
            "doc_id":      doc_id,
            "source_type": source_type,
        }

    # ── Stats ──────────────────────────────────────────────────────────────────

    def stats(self) -> Dict:
        """Return engine statistics."""
        return {
            "corpus_size":  len(self.corpus_data),
            "faiss_loaded": self.faiss_index is not None,
            "faiss_vectors": self.faiss_index.ntotal if self.faiss_index else 0,
            "pkl_path":     self.pkl_path,
            "faiss_path":   self.faiss_path,
        }
