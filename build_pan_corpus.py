"""
build_pan_corpus.py
-------------------
One-shot script to build the PAN corpus embeddings and FAISS index.

Steps
-----
1. Load documents from corpus/pan_dataset/ using PANLoader
2. Generate sentence embeddings using EmbeddingGenerator
3. Save to models/pan_embeddings.pkl
4. Build and save FAISS index to models/faiss_index.index

Usage
-----
    # Full build (all documents)
    python build_pan_corpus.py

    # Limit to 500 docs per type (for testing)
    python build_pan_corpus.py --max-docs 500

    # Custom paths
    python build_pan_corpus.py --pan-dir /path/to/pan --out models/pan_embeddings.pkl

    # Resume interrupted build
    python build_pan_corpus.py --resume

    # Force rebuild from scratch
    python build_pan_corpus.py --no-resume
"""

import os
import sys
import argparse

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from backend.pan_loader        import PANLoader
from backend.embedding_generator import EmbeddingGenerator


def main():
    parser = argparse.ArgumentParser(
        description="Build PAN corpus embeddings and FAISS index."
    )
    parser.add_argument(
        "--pan-dir",
        default=os.path.join(ROOT, "corpus", "pan_dataset"),
        help="Path to PAN dataset root (contains source-documents/ and suspicious-documents/)",
    )
    parser.add_argument(
        "--out",
        default=os.path.join(ROOT, "models", "pan_embeddings.pkl"),
        help="Output path for embeddings pkl",
    )
    parser.add_argument(
        "--faiss-out",
        default=os.path.join(ROOT, "models", "faiss_index.index"),
        help="Output path for FAISS index",
    )
    parser.add_argument(
        "--max-docs",
        type=int,
        default=None,
        help="Max documents per type to load (None = all). Use for testing.",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        default=True,
        help="Resume from existing pkl (skip already-processed docs)",
    )
    parser.add_argument(
        "--no-resume",
        dest="resume",
        action="store_false",
        help="Force rebuild from scratch",
    )
    parser.add_argument(
        "--source-only",
        action="store_true",
        default=False,
        help="Only load source documents (skip suspicious)",
    )
    args = parser.parse_args()

    print("=" * 65)
    print("  PAN Corpus Builder")
    print("=" * 65)
    print(f"  PAN dir   : {args.pan_dir}")
    print(f"  Output pkl: {args.out}")
    print(f"  FAISS out : {args.faiss_out}")
    print(f"  Max docs  : {args.max_docs or 'all'}")
    print(f"  Resume    : {args.resume}")
    print("=" * 65)

    # ── Step 1: Load PAN documents ─────────────────────────────────────────────
    loader = PANLoader(
        pan_dir           = args.pan_dir,
        max_docs_per_type = args.max_docs,
    )

    stats = loader.stats()
    print(f"\n[Loader] Dataset stats:")
    print(f"  source-documents/    exists: {stats['source_exists']}  "
          f"({stats['source_count']} files)")
    print(f"  suspicious-documents/ exists: {stats['suspicious_exists']}  "
          f"({stats['suspicious_count']} files)")

    if not stats["source_exists"] and not stats["suspicious_exists"]:
        print("\n[!] No PAN documents found.")
        print(f"    Place your PAN dataset files in:")
        print(f"      {args.pan_dir}/source-documents/")
        print(f"      {args.pan_dir}/suspicious-documents/")
        print("\n    Download PAN corpus from: https://pan.webis.de/data.html")
        print("    (PAN-PC-11 or PAN-PC-12 are recommended for plagiarism detection)")
        sys.exit(1)

    if args.source_only:
        docs = loader.load_source()
    else:
        docs = loader.load_all()

    if not docs:
        print("[!] No documents loaded. Check your PAN dataset directory.")
        sys.exit(1)

    print(f"\n[Loader] Total documents loaded: {len(docs)}")

    # ── Step 2: Generate embeddings ────────────────────────────────────────────
    gen = EmbeddingGenerator(
        pkl_path   = args.out,
        faiss_path = args.faiss_out,
    )

    gen.build(docs, resume=args.resume)

    # ── Step 3: Save pkl + FAISS index ─────────────────────────────────────────
    gen.save()

    # ── Step 4: Print final stats ──────────────────────────────────────────────
    stats = gen.stats()
    print("\n" + "=" * 65)
    print("  Build Complete")
    print("=" * 65)
    print(f"  Total sentences  : {stats['total_sentences']}")
    print(f"  Unique documents : {stats['unique_documents']}")
    print(f"  Source sentences : {stats['source_sentences']}")
    print(f"  Suspicious sents : {stats['suspicious_sentences']}")
    print(f"  Model            : {stats['model']}")
    print(f"  Embedding dim    : {stats['embedding_dim']}")
    print(f"  FAISS available  : {stats['faiss_available']}")
    print(f"  pkl path         : {stats['pkl_path']}")
    print(f"  FAISS path       : {stats['faiss_path']}")
    print("=" * 65)
    print("\n  Next step: start the Flask server")
    print("  python run_backend.py")
    print("=" * 65)


if __name__ == "__main__":
    main()
