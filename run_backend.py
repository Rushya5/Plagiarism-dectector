"""
run_backend.py
--------------
Entry-point script to start the Flask backend from the project root.
Run this instead of `python backend/app.py` to avoid import path issues.

Usage:
    python run_backend.py
"""

import os
import sys

# Fix OMP threading conflict on macOS (FAISS + PyTorch)
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

# Ensure project root is on the path
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from backend.app import app

if __name__ == "__main__":
    print("=" * 50)
    print("  Plagiarism Detector — Backend Server")
    print("  http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, port=5000, host="0.0.0.0")
