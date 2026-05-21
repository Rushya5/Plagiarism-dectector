"""
app.py
------
Flask REST API for the Plagiarism Detection System.

Endpoints
---------
POST /api/analyze          – Analyse an uploaded document
POST /api/evaluate         – Threshold-tuning evaluation
GET  /api/corpus/status    – Corpus health check
POST /api/corpus/rebuild   – Trigger corpus rebuild
GET  /api/health           – Server health check
"""

import os
import sys

# Fix OMP threading conflict on macOS (FAISS + PyTorch)
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

# ── Make project root importable ──────────────────────────────────────────────
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from flask import Flask, request, jsonify
from flask_cors import CORS

from backend.plagiarism_engine import PlagiarismEngine
from utils.text_extraction import extract_text
from utils.preprocessing import get_sentences
from utils.file_handler import save_upload, cleanup, allowed_file

# ── App setup ─────────────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

UPLOAD_FOLDER    = os.path.join(ROOT, "uploads")
EMBEDDINGS_FILE  = os.path.join(ROOT, "models", "corpus_embeddings.pkl")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024   # 20 MB hard limit

# ── Initialise engine (once at startup) ───────────────────────────────────────
print("[App] Initialising Plagiarism Engine …")
engine = PlagiarismEngine(embeddings_path=EMBEDDINGS_FILE)
print("[App] Engine ready. Starting Flask server …")


# ── Helper ────────────────────────────────────────────────────────────────────

def _parse_threshold(raw) -> float:
    """Parse threshold from request (accepts 0–100 or 0.0–1.0)."""
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return 0.75
    # If user sends 75 (percent), convert to 0.75
    return val / 100.0 if val > 1.0 else val


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/api/health", methods=["GET"])
def health():
    """Simple liveness probe."""
    return jsonify({
        "status":        "ok",
        "corpusLoaded":  len(engine.corpus_data) > 0,
        "corpusSize":    len(engine.corpus_data),
        "corpusType":    engine.corpus_type,
        "faissEnabled":  engine.faiss_index is not None,
        "modelUsed":     engine.model_name,
    })


@app.route("/api/corpus/status", methods=["GET"])
def corpus_status():
    """Return corpus metadata."""
    if not engine.corpus_data:
        return jsonify({
            "loaded":   False,
            "size":     0,
            "sources":  [],
            "message":  (
                "Corpus not loaded. "
                "Run build_pan_corpus.py (PAN) or corpus_preprocessing_script.py (legacy)."
            ),
        })

    sources = list({item["source"] for item in engine.corpus_data})

    # PAN-specific stats
    pan_stats = {}
    if engine.corpus_type == "pan":
        from collections import Counter
        type_counts = Counter(
            item.get("source_type", "unknown") for item in engine.corpus_data
        )
        doc_ids = {item.get("doc_id", "") for item in engine.corpus_data}
        pan_stats = {
            "source_sentences":     type_counts.get("source",     0),
            "suspicious_sentences": type_counts.get("suspicious", 0),
            "unique_documents":     len(doc_ids),
        }

    return jsonify({
        "loaded":      True,
        "size":        len(engine.corpus_data),
        "corpusType":  engine.corpus_type,
        "sources":     sources[:50],   # cap list for large PAN corpora
        "faiss":       engine.faiss_index is not None,
        "model":       engine.model_name,
        **pan_stats,
    })


@app.route("/api/corpus/rebuild", methods=["POST"])
def corpus_rebuild():
    """
    Trigger a hot-reload of corpus embeddings.
    Call this after running corpus_preprocessing_script.py without restarting.
    """
    try:
        engine.reload_corpus()
        return jsonify({
            "success": True,
            "size":    len(engine.corpus_data),
            "message": f"Corpus reloaded: {len(engine.corpus_data)} sentences.",
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/analyze", methods=["POST"])
def analyze_document():
    """
    Analyse an uploaded document for plagiarism.

    Form fields
    -----------
    file      : PDF / DOCX / TXT file (required)
    threshold : similarity threshold 0–100 (default 75)
    topN      : number of top corpus matches per sentence (default 3)
    """
    # ── Validate file presence ────────────────────────────────────────────────
    if "file" not in request.files:
        return jsonify({"error": "No file part in the request."}), 400

    file = request.files["file"]
    if not file or file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    if not allowed_file(file.filename):
        return jsonify({
            "error": "Unsupported file type. Please upload PDF, DOCX, or TXT."
        }), 400

    # ── Parse parameters ──────────────────────────────────────────────────────
    threshold = _parse_threshold(request.form.get("threshold", 75))
    top_n     = int(request.form.get("topN", 3))
    top_n     = max(1, min(top_n, 10))   # Clamp to [1, 10]

    filepath = None
    try:
        # ── Save upload ───────────────────────────────────────────────────────
        filepath = save_upload(file, app.config["UPLOAD_FOLDER"])

        # ── Extract text ──────────────────────────────────────────────────────
        raw_text = extract_text(filepath)
        if not raw_text or not raw_text.strip():
            return jsonify({"error": "Could not extract any text from the document."}), 400

        # ── Sentence tokenisation ─────────────────────────────────────────────
        sentences = get_sentences(raw_text)
        if not sentences:
            return jsonify({
                "error": "No valid sentences found. The document may be too short or empty."
            }), 400

        # ── Corpus check ──────────────────────────────────────────────────────
        if not engine.corpus_data:
            return jsonify({
                "error": (
                    "Internal corpus is empty. "
                    "Please run corpus_preprocessing_script.py to build it."
                )
            }), 503

        # ── Run analysis ──────────────────────────────────────────────────────
        result = engine.analyze(sentences, threshold=threshold, top_n=top_n)
        return jsonify(result)

    except ValueError as ve:
        return jsonify({"error": str(ve)}), 400
    except Exception as e:
        return jsonify({"error": f"Analysis failed: {str(e)}"}), 500
    finally:
        cleanup(filepath)


@app.route("/api/evaluate", methods=["POST"])
def evaluate_thresholds():
    """
    Evaluate a document across multiple thresholds.
    Useful for threshold-tuning experiments.

    Form fields
    -----------
    file       : PDF / DOCX / TXT file (required)
    thresholds : comma-separated list of threshold values 0–100
                 (default: "50,60,70,75,80,85,90")
    """
    if "file" not in request.files:
        return jsonify({"error": "No file provided."}), 400

    file = request.files["file"]
    if not file or file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    raw_thresholds = request.form.get("thresholds", "50,60,70,75,80,85,90")
    try:
        thresholds = [float(t.strip()) / 100.0 for t in raw_thresholds.split(",")]
    except ValueError:
        return jsonify({"error": "Invalid thresholds format."}), 400

    filepath = None
    try:
        filepath  = save_upload(file, app.config["UPLOAD_FOLDER"])
        raw_text  = extract_text(filepath)
        sentences = get_sentences(raw_text)

        if not sentences:
            return jsonify({"error": "No valid sentences found."}), 400

        results = engine.evaluate_thresholds(sentences, thresholds)
        return jsonify({
            "totalSentences": len(sentences),
            "evaluation":     results,
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cleanup(filepath)


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, port=5000, host="0.0.0.0")
