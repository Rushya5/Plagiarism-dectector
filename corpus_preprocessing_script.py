"""
corpus_preprocessing_script.py
--------------------------------
Build (or rebuild) the corpus embeddings file used by the plagiarism engine.

Usage
-----
    python corpus_preprocessing_script.py [--corpus CORPUS_DIR] [--out OUTPUT_PKL]

Steps
-----
1. Scan CORPUS_DIR for .txt / .pdf / .docx files
2. Extract text from each file
3. Tokenise into sentences and clean
4. Encode with Sentence-BERT (batched)
5. Save list of dicts to OUTPUT_PKL

Each dict in the pkl file has:
    { "source": filename, "sentence": str, "embedding": np.ndarray (float32) }
"""

import os
import sys
import pickle
import argparse
import numpy as np
from sentence_transformers import SentenceTransformer

# ── Make project root importable ──────────────────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from utils.text_extraction import extract_text
from utils.preprocessing import get_sentences

# ── Defaults ──────────────────────────────────────────────────────────────────
DEFAULT_CORPUS_DIR     = os.path.join(ROOT, "corpus")
DEFAULT_EMBEDDINGS_OUT = os.path.join(ROOT, "models", "corpus_embeddings.pkl")
# Model priority: use best available model for highest quality embeddings
MODEL_PRIORITY = [
    "all-mpnet-base-v2",    # Best quality (768-dim) — use if available
    "all-MiniLM-L6-v2",     # Fast fallback (384-dim)
]
BATCH_SIZE = 32   # Smaller batch for larger mpnet model


def build_corpus(corpus_dir: str, output_path: str):
    """
    Main build function.
    """
    print("=" * 60)
    print("  Corpus Preprocessing Script")
    print("=" * 60)

    # ── Validate corpus directory ─────────────────────────────────────────────
    if not os.path.exists(corpus_dir):
        os.makedirs(corpus_dir, exist_ok=True)
        print(f"[!] Created '{corpus_dir}'. Add .txt / .pdf / .docx files and re-run.")
        return

    files = [
        f for f in os.listdir(corpus_dir)
        if f.lower().endswith((".txt", ".pdf", ".docx"))
    ]
    if not files:
        print(f"[!] No supported files found in '{corpus_dir}'.")
        print("    Add .txt, .pdf, or .docx files and re-run.")
        return

    print(f"[+] Found {len(files)} file(s) in '{corpus_dir}'")

    # ── Load SBERT model ──────────────────────────────────────────────────────
    model = None
    model_name_used = ""
    for model_name in MODEL_PRIORITY:
        try:
            print(f"[+] Loading model: {model_name} …")
            model = SentenceTransformer(model_name)
            model_name_used = model_name
            dim = model.get_sentence_embedding_dimension()
            print(f"[+] Model loaded: {model_name}  (dim={dim})")
            break
        except Exception as e:
            print(f"[!] Could not load {model_name}: {e}")

    if model is None:
        print("[!] No model could be loaded. Aborting.")
        return

    # ── Process each file ─────────────────────────────────────────────────────
    corpus_data = []

    for filename in sorted(files):
        filepath = os.path.join(corpus_dir, filename)
        print(f"\n[>] Processing: {filename}")

        try:
            # Extract raw text
            text = extract_text(filepath)
            if not text or not text.strip():
                print(f"    [!] No text extracted from {filename}. Skipping.")
                continue

            # Tokenise into sentences
            sentences = get_sentences(text)
            if not sentences:
                print(f"    [!] No valid sentences in {filename}. Skipping.")
                continue

            print(f"    Sentences: {len(sentences)}")

            # Encode in batches
            all_embeddings = []
            for start in range(0, len(sentences), BATCH_SIZE):
                batch = sentences[start : start + BATCH_SIZE]
                embs  = model.encode(
                    batch,
                    show_progress_bar=False,
                    convert_to_numpy=True,
                    normalize_embeddings=True,
                )
                all_embeddings.append(embs)

            embeddings = np.vstack(all_embeddings).astype(np.float32)

            for i, sent in enumerate(sentences):
                corpus_data.append({
                    "source":    filename,
                    "sentence":  sent,
                    "embedding": embeddings[i],
                })

            print(f"    Embedded: {len(sentences)} sentences ✓")

        except Exception as e:
            print(f"    [ERROR] {filename}: {e}")

    # ── Save ──────────────────────────────────────────────────────────────────
    if not corpus_data:
        print("\n[!] No data to save. Embeddings file not created.")
        return

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    print(f"\n[+] Saving {len(corpus_data)} embedded sentences → {output_path}")
    print(f"[+] Model used: {model_name_used}  |  Embedding dim: {model.get_sentence_embedding_dimension()}")
    with open(output_path, "wb") as f:
        pickle.dump(corpus_data, f, protocol=pickle.HIGHEST_PROTOCOL)

    size_kb = os.path.getsize(output_path) / 1024
    print(f"[+] Done. File size: {size_kb:.1f} KB")
    print("=" * 60)
    print("  Corpus build complete. You can now start the Flask server.")
    print("=" * 60)


# ── CLI ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build corpus embeddings for plagiarism detector.")
    parser.add_argument(
        "--corpus", default=DEFAULT_CORPUS_DIR,
        help=f"Path to corpus directory (default: {DEFAULT_CORPUS_DIR})"
    )
    parser.add_argument(
        "--out", default=DEFAULT_EMBEDDINGS_OUT,
        help=f"Output .pkl file path (default: {DEFAULT_EMBEDDINGS_OUT})"
    )
    args = parser.parse_args()
    build_corpus(args.corpus, args.out)
