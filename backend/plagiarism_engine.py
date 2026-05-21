"""
plagiarism_engine.py
--------------------
Multi-model plagiarism detection engine.

Corpus sources (auto-detected, priority order)
-----------------------------------------------
1. PAN corpus  : models/pan_embeddings.pkl  + models/faiss_index.index
2. Legacy corpus: models/corpus_embeddings.pkl

Model priority
--------------
1. all-mpnet-base-v2  (768-dim, best quality)
2. all-MiniLM-L6-v2   (384-dim, fast fallback)

Search backend
--------------
- FAISS IndexFlatIP  (loaded from disk if available)
- sklearn cosine_similarity (fallback)

Threshold zones (calibrated for all-mpnet-base-v2)
---------------------------------------------------
  plagiarized : score >= threshold          (~1.00 = exact copy)
  suspicious  : score >= threshold * 0.72   (~0.60–0.80 = paraphrase)
  clean       : score <  threshold * 0.72
"""

import os
import sys

# Fix OMP threading conflict on macOS (FAISS + PyTorch)
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import pickle
import numpy as np
from typing import List, Dict, Optional

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sentence_transformers import SentenceTransformer

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

from sklearn.metrics.pairwise import cosine_similarity as sklearn_cosine

# ── Paths ──────────────────────────────────────────────────────────────────────
PAN_PKL_PATH      = os.path.join(ROOT, "models", "pan_embeddings.pkl")
PAN_FAISS_PATH    = os.path.join(ROOT, "models", "faiss_index.index")
LEGACY_PKL_PATH   = os.path.join(ROOT, "models", "corpus_embeddings.pkl")

MODEL_PRIORITY = [
    "all-mpnet-base-v2",
    "all-MiniLM-L6-v2",
]
BATCH_SIZE    = 32
TOP_N_MATCHES = 3


class PlagiarismEngine:
    """
    Unified plagiarism detection engine.
    Supports PAN corpus (with FAISS) and legacy text-file corpus.
    """

    def __init__(
        self,
        embeddings_path: Optional[str] = None,
        model_name: Optional[str] = None,
    ):
        # Auto-detect corpus: prefer PAN, fall back to legacy
        if embeddings_path:
            self.embeddings_path = embeddings_path
        elif os.path.exists(PAN_PKL_PATH):
            self.embeddings_path = PAN_PKL_PATH
            print("[Engine] Using PAN corpus.")
        else:
            self.embeddings_path = LEGACY_PKL_PATH
            print("[Engine] Using legacy corpus.")

        self.faiss_path = (
            PAN_FAISS_PATH
            if self.embeddings_path == PAN_PKL_PATH
            else None
        )

        self.model: Optional[SentenceTransformer] = None
        self.model_name: str = ""
        self.corpus_data: List[Dict] = []
        self.corpus_matrix: Optional[np.ndarray] = None
        self.corpus_matrix_norm: Optional[np.ndarray] = None
        self.faiss_index = None
        self.corpus_type: str = "unknown"   # "pan" | "legacy"

        self._load_model(model_name)
        self._load_corpus()

    # ── Model ──────────────────────────────────────────────────────────────────

    def _load_model(self, preferred: Optional[str] = None):
        candidates = ([preferred] if preferred else []) + MODEL_PRIORITY
        for name in candidates:
            try:
                print(f"[Engine] Loading model: {name} …")
                self.model = SentenceTransformer(name)
                self.model_name = name
                dim = self.model.get_sentence_embedding_dimension()
                print(f"[Engine] Model ready: {name}  (dim={dim})")
                return
            except Exception as e:
                print(f"[Engine] Could not load {name}: {e}")
        raise RuntimeError("No SBERT model could be loaded.")

    # ── Corpus ─────────────────────────────────────────────────────────────────

    def _load_corpus(self):
        if not os.path.exists(self.embeddings_path):
            print(f"[Engine] WARNING: {self.embeddings_path} not found.")
            print("[Engine] Run build_pan_corpus.py or corpus_preprocessing_script.py")
            return

        print(f"[Engine] Loading corpus: {self.embeddings_path}")
        with open(self.embeddings_path, "rb") as f:
            self.corpus_data = pickle.load(f)

        if not self.corpus_data:
            print("[Engine] WARNING: Corpus is empty.")
            return

        # Detect corpus type from first item
        self.corpus_type = (
            "pan" if "doc_id" in self.corpus_data[0] else "legacy"
        )

        # Build normalised matrix
        self.corpus_matrix = np.array(
            [item["embedding"] for item in self.corpus_data], dtype=np.float32
        )
        norms = np.linalg.norm(self.corpus_matrix, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1e-10, norms)
        self.corpus_matrix_norm = self.corpus_matrix / norms

        # Load FAISS index from disk (preferred) or build in-memory
        self._load_or_build_faiss()

        print(
            f"[Engine] Corpus ready: {len(self.corpus_data)} sentences | "
            f"type={self.corpus_type} | "
            f"FAISS={'disk' if (self.faiss_index and self.faiss_path) else ('memory' if self.faiss_index else 'no')}"
        )

    def _load_or_build_faiss(self):
        """Load FAISS index from disk; build in-memory if not available."""
        if not FAISS_AVAILABLE:
            return

        # Try loading from disk first (fast, no rebuild needed)
        if self.faiss_path and os.path.exists(self.faiss_path):
            try:
                self.faiss_index = faiss.read_index(self.faiss_path)
                print(
                    f"[Engine] FAISS index loaded from disk: "
                    f"{self.faiss_index.ntotal} vectors"
                )
                return
            except Exception as e:
                print(f"[Engine] FAISS disk load failed: {e}. Building in-memory.")

        # Build in-memory
        dim = self.corpus_matrix_norm.shape[1]
        self.faiss_index = faiss.IndexFlatIP(dim)
        self.faiss_index.add(self.corpus_matrix_norm)
        print(f"[Engine] FAISS index built in-memory: {self.faiss_index.ntotal} vectors")

    def reload_corpus(self):
        """Hot-reload corpus without restarting the server."""
        self.corpus_data        = []
        self.corpus_matrix      = None
        self.corpus_matrix_norm = None
        self.faiss_index        = None
        # Re-detect corpus path
        if os.path.exists(PAN_PKL_PATH):
            self.embeddings_path = PAN_PKL_PATH
            self.faiss_path      = PAN_FAISS_PATH
        else:
            self.embeddings_path = LEGACY_PKL_PATH
            self.faiss_path      = None
        self._load_corpus()

    # ── Encoding ───────────────────────────────────────────────────────────────

    def encode_sentences(self, sentences: List[str]) -> np.ndarray:
        """Encode sentences in batches. Returns L2-normalised (N, D) float32."""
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
        return np.vstack(all_embs).astype(np.float32)

    # ── Search ─────────────────────────────────────────────────────────────────

    def find_top_matches(
        self, doc_embeddings: np.ndarray, top_n: int = TOP_N_MATCHES
    ) -> List[List[Dict]]:
        if not self.corpus_data:
            return [[] for _ in range(len(doc_embeddings))]

        k = min(top_n, len(self.corpus_data))

        if FAISS_AVAILABLE and self.faiss_index is not None:
            return self._faiss_search(doc_embeddings, k)
        return self._sklearn_search(doc_embeddings, k)

    def _faiss_search(self, doc_embeddings: np.ndarray, k: int) -> List[List[Dict]]:
        scores, indices = self.faiss_index.search(doc_embeddings, k)
        results = []
        for i in range(len(doc_embeddings)):
            row = []
            for rank in range(k):
                idx = int(indices[i][rank])
                if idx >= 0:
                    row.append(self._make_match(idx, float(scores[i][rank])))
            results.append(row)
        return results

    def _sklearn_search(self, doc_embeddings: np.ndarray, k: int) -> List[List[Dict]]:
        sim_matrix = sklearn_cosine(doc_embeddings, self.corpus_matrix_norm)
        results    = []
        for i in range(len(doc_embeddings)):
            top_idx = np.argsort(sim_matrix[i])[::-1][:k]
            results.append([
                self._make_match(int(j), float(sim_matrix[i][j]))
                for j in top_idx
            ])
        return results

    def _make_match(self, idx: int, score: float) -> Dict:
        """Build a standardised match dict supporting both PAN and legacy formats."""
        item = self.corpus_data[idx]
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

    # ── Analysis pipeline ──────────────────────────────────────────────────────

    def analyze(
        self,
        sentences: List[str],
        threshold: float = 0.75,
        top_n: int = TOP_N_MATCHES,
    ) -> Dict:
        """
        Full plagiarism analysis pipeline.

        Threshold zones (all-mpnet-base-v2 calibrated):
          plagiarized : score >= threshold
          suspicious  : score >= threshold * 0.72
          clean       : score <  threshold * 0.72
        """
        if not sentences:
            raise ValueError("No sentences provided.")
        if not self.corpus_data:
            raise ValueError(
                "Corpus is empty. "
                "Run build_pan_corpus.py (PAN) or corpus_preprocessing_script.py (legacy)."
            )

        doc_embeddings = self.encode_sentences(sentences)
        all_matches    = self.find_top_matches(doc_embeddings, top_n=top_n)

        suspicious_threshold = threshold * 0.72

        sentence_results  = []
        plagiarized_count = 0
        suspicious_count  = 0
        highest_sim       = 0.0
        highest_sim_sent  = ""

        for i, sent in enumerate(sentences):
            matches    = all_matches[i]
            best_score = matches[0]["score"] if matches else 0.0

            if best_score >= threshold:
                status = "plagiarized"
                plagiarized_count += 1
            elif best_score >= suspicious_threshold:
                status = "suspicious"
                suspicious_count += 1
            else:
                status = "clean"

            if best_score > highest_sim:
                highest_sim      = best_score
                highest_sim_sent = sent

            # Build top-N output — include PAN-specific fields
            top_matches_out = []
            for m in matches:
                top_matches_out.append({
                    "sentence":    m["sentence"],
                    "source":      m["source"],
                    "doc_id":      m["doc_id"],
                    "source_type": m["source_type"],
                    "similarity":  round(m["score"] * 100, 2),
                })

            sentence_results.append({
                "text":           sent,
                "status":         status,
                "similarity":     round(best_score * 100, 2),
                "source":         matches[0]["source"]      if matches else None,
                "doc_id":         matches[0]["doc_id"]      if matches else None,
                "source_type":    matches[0]["source_type"] if matches else None,
                "matchedExcerpt": matches[0]["sentence"]    if matches else None,
                "topMatches":     top_matches_out,
            })

        total          = len(sentences)
        plagiarism_pct = (plagiarized_count / total) * 100
        suspicious_pct = (suspicious_count  / total) * 100
        all_scores     = [r["similarity"] for r in sentence_results]
        avg_similarity = round(sum(all_scores) / len(all_scores), 2) if all_scores else 0.0

        if plagiarized_count > 0:
            verdict = "Plagiarized"
        elif suspicious_count > 0:
            verdict = "Suspicious"
        else:
            verdict = "Clean"

        sources = self._aggregate_sources(sentence_results, threshold)
        metrics = self._compute_metrics(sentence_results, threshold)

        return {
            "overallSimilarity":         round(plagiarism_pct, 2),
            "avgSimilarity":             avg_similarity,
            "verdict":                   verdict,
            "totalSentences":            total,
            "plagiarizedCount":          plagiarized_count,
            "suspiciousCount":           suspicious_count,
            "plagiarismPercentage":      round(plagiarism_pct, 2),
            "suspiciousPercentage":      round(suspicious_pct, 2),
            "highestSimilaritySentence": highest_sim_sent,
            "highestSimilarityScore":    round(highest_sim * 100, 2),
            "sentences":                 sentence_results,
            "sources":                   sources,
            "metrics":                   metrics,
            "threshold":                 round(threshold * 100, 1),
            "modelUsed":                 self.model_name,
            "corpusSize":                len(self.corpus_data),
            "corpusType":                self.corpus_type,
        }

    # ── Aggregation ────────────────────────────────────────────────────────────

    def _aggregate_sources(
        self, sentence_results: List[Dict], threshold: float
    ) -> List[Dict]:
        sources: Dict[str, Dict] = {}
        for s in sentence_results:
            if s["status"] == "clean" or not s["source"]:
                continue
            src = s["source"]
            if src not in sources:
                sources[src] = {
                    "title":             src,
                    "doc_id":            s.get("doc_id", src),
                    "source_type":       s.get("source_type", "source"),
                    "matchedSentences":  0,
                    "highestSimilarity": 0.0,
                    "excerpt":           "",
                    "corpus":            "PAN" if self.corpus_type == "pan" else "internal",
                }
            sources[src]["matchedSentences"] += 1
            if s["similarity"] > sources[src]["highestSimilarity"]:
                sources[src]["highestSimilarity"] = s["similarity"]
                sources[src]["excerpt"]           = s["matchedExcerpt"] or ""

        result = [
            {
                "title":            data["title"],
                "doc_id":           data["doc_id"],
                "source_type":      data["source_type"],
                "url":              None,
                "similarity":       data["highestSimilarity"],
                "corpus":           data["corpus"],
                "matchedSentences": data["matchedSentences"],
                "excerpt":          data["excerpt"],
            }
            for data in sources.values()
        ]
        return sorted(result, key=lambda x: x["similarity"], reverse=True)

    # ── Metrics ────────────────────────────────────────────────────────────────

    def _compute_metrics(
        self, sentence_results: List[Dict], threshold: float
    ) -> Dict:
        tp    = sum(1 for s in sentence_results if s["status"] == "plagiarized")
        total = len(sentence_results)
        prec  = tp / total if total > 0 else 0.0

        return {
            "precision":      round(prec, 4),
            "recall":         round(prec, 4),
            "f1Score":        round(prec, 4),
            "truePositives":  tp,
            "totalSentences": total,
            "note": (
                "Metrics use threshold-based pseudo labels. "
                "Supply ground-truth labels for true evaluation."
            ),
        }

    # ── Threshold tuning ───────────────────────────────────────────────────────

    def evaluate_thresholds(
        self, sentences: List[str], thresholds: List[float]
    ) -> List[Dict]:
        if not sentences:
            return []
        doc_embeddings = self.encode_sentences(sentences)
        all_matches    = self.find_top_matches(doc_embeddings, top_n=1)
        best_scores    = [m[0]["score"] if m else 0.0 for m in all_matches]

        results = []
        for t in thresholds:
            plagiarized = sum(1 for s in best_scores if s >= t)
            suspicious  = sum(1 for s in best_scores if t * 0.72 <= s < t)
            pct         = (plagiarized / len(sentences)) * 100 if sentences else 0
            results.append({
                "threshold":         round(t * 100, 1),
                "plagiarizedCount":  plagiarized,
                "suspiciousCount":   suspicious,
                "plagiarismPercent": round(pct, 2),
            })
        return results
