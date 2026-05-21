"""
pan_loader.py
-------------
PAN Plagiarism Corpus loader.

Handles two PAN dataset layouts:
  Layout A (XML-annotated, PAN 2009-2013):
    source-documents/      *.txt  (plain text, may have XML annotations)
    suspicious-documents/  *.txt  (plain text, may have XML annotations)

  Layout B (raw text, PAN 2014+):
    source-documents/      *.txt  (clean plain text)
    suspicious-documents/  *.txt  (clean plain text)

Each loaded document is returned as a dict:
    {
        "doc_id":      str,          # filename without extension
        "source_type": str,          # "source" | "suspicious"
        "text":        str,          # cleaned plain text
        "filepath":    str,          # absolute path
    }

Usage
-----
    from backend.pan_loader import PANLoader
    loader = PANLoader("/path/to/pan_dataset")
    docs   = loader.load_all()          # list of dicts
    stats  = loader.stats()             # summary dict
"""

import os
import re
from typing import List, Dict, Optional


class PANLoader:
    """
    Loads and cleans documents from a PAN Plagiarism Corpus directory.

    Parameters
    ----------
    pan_dir : str
        Root directory containing source-documents/ and suspicious-documents/
    max_docs_per_type : int | None
        Cap on documents per type (None = load all).
        Use this to limit memory when the corpus is very large (PAN has 50k+ docs).
    min_text_length : int
        Discard documents with fewer characters than this after cleaning.
    """

    SOURCE_DIR     = "source-documents"
    SUSPICIOUS_DIR = "suspicious-documents"
    SUPPORTED_EXT  = {".txt", ".xml"}

    def __init__(
        self,
        pan_dir: str,
        max_docs_per_type: Optional[int] = None,
        min_text_length: int = 50,
    ):
        self.pan_dir           = os.path.abspath(pan_dir)
        self.max_docs_per_type = max_docs_per_type
        self.min_text_length   = min_text_length

        self._source_dir     = os.path.join(self.pan_dir, self.SOURCE_DIR)
        self._suspicious_dir = os.path.join(self.pan_dir, self.SUSPICIOUS_DIR)

    # ── Public API ─────────────────────────────────────────────────────────────

    def load_all(self) -> List[Dict]:
        """
        Load all documents from both source and suspicious directories.
        Returns a flat list of document dicts.
        """
        docs = []
        docs.extend(self._load_directory(self._source_dir,     "source"))
        docs.extend(self._load_directory(self._suspicious_dir, "suspicious"))
        return docs

    def load_source(self) -> List[Dict]:
        """Load only source (original) documents."""
        return self._load_directory(self._source_dir, "source")

    def load_suspicious(self) -> List[Dict]:
        """Load only suspicious (plagiarized) documents."""
        return self._load_directory(self._suspicious_dir, "suspicious")

    def stats(self) -> Dict:
        """Return a summary of what's available in the dataset directory."""
        def _count(d):
            if not os.path.isdir(d):
                return 0
            return sum(
                1 for f in os.listdir(d)
                if os.path.splitext(f)[1].lower() in self.SUPPORTED_EXT
            )

        return {
            "pan_dir":          self.pan_dir,
            "source_dir":       self._source_dir,
            "suspicious_dir":   self._suspicious_dir,
            "source_exists":    os.path.isdir(self._source_dir),
            "suspicious_exists":os.path.isdir(self._suspicious_dir),
            "source_count":     _count(self._source_dir),
            "suspicious_count": _count(self._suspicious_dir),
        }

    # ── Internal helpers ───────────────────────────────────────────────────────

    def _load_directory(self, directory: str, source_type: str) -> List[Dict]:
        """Load all supported files from a directory."""
        if not os.path.isdir(directory):
            print(f"[PANLoader] Directory not found: {directory}")
            return []

        files = sorted([
            f for f in os.listdir(directory)
            if os.path.splitext(f)[1].lower() in self.SUPPORTED_EXT
        ])

        if self.max_docs_per_type is not None:
            files = files[: self.max_docs_per_type]

        docs = []
        for filename in files:
            filepath = os.path.join(directory, filename)
            doc_id   = os.path.splitext(filename)[0]

            try:
                raw_text = self._read_file(filepath)
                clean    = self._clean_text(raw_text)

                if len(clean) < self.min_text_length:
                    continue

                docs.append({
                    "doc_id":      doc_id,
                    "source_type": source_type,
                    "text":        clean,
                    "filepath":    filepath,
                })
            except Exception as e:
                print(f"[PANLoader] Error reading {filename}: {e}")

        print(
            f"[PANLoader] Loaded {len(docs)} {source_type} documents "
            f"from {os.path.basename(directory)}"
        )
        return docs

    def _read_file(self, filepath: str) -> str:
        """Read a file trying multiple encodings."""
        for enc in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
            try:
                with open(filepath, "r", encoding=enc) as f:
                    return f.read()
            except (UnicodeDecodeError, LookupError):
                continue
        raise ValueError(f"Cannot decode file: {filepath}")

    @staticmethod
    def _clean_text(text: str) -> str:
        """
        Remove XML/HTML tags and normalise whitespace.
        Handles both annotated PAN XML files and plain text files.
        """
        # Remove XML/HTML tags (PAN annotation tags like <feature .../>)
        text = re.sub(r"<[^>]+>", " ", text)
        # Remove XML declarations and processing instructions
        text = re.sub(r"<\?[^?]*\?>", " ", text)
        # Collapse multiple whitespace / newlines
        text = re.sub(r"[\r\n\t]+", " ", text)
        text = re.sub(r"\s{2,}", " ", text)
        return text.strip()
