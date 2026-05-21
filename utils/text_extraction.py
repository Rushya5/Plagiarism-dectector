"""
text_extraction.py
------------------
Extract plain text from PDF, DOCX, and TXT files.
Handles common edge cases: encrypted PDFs, empty pages, encoding issues.
"""

import os


def extract_text(file_path: str) -> str:
    """
    Dispatch to the correct extractor based on file extension.

    Parameters
    ----------
    file_path : absolute or relative path to the file

    Returns
    -------
    Extracted text as a single string.

    Raises
    ------
    ValueError   : unsupported file extension
    Exception    : extraction failure (wrapped with context)
    """
    ext = os.path.splitext(file_path)[1].lower()

    extractors = {
        ".pdf":  _extract_from_pdf,
        ".docx": _extract_from_docx,
        ".txt":  _extract_from_txt,
    }

    if ext not in extractors:
        raise ValueError(
            f"Unsupported file extension '{ext}'. "
            "Supported formats: PDF, DOCX, TXT."
        )

    try:
        return extractors[ext](file_path)
    except Exception as e:
        raise Exception(f"Text extraction failed for '{os.path.basename(file_path)}': {e}") from e


# ── PDF ────────────────────────────────────────────────────────────────────────

def _extract_from_pdf(file_path: str) -> str:
    """
    Extract text from a PDF using PyPDF2.
    Skips encrypted pages gracefully.
    """
    from PyPDF2 import PdfReader

    text_parts = []
    with open(file_path, "rb") as f:
        reader = PdfReader(f)

        if reader.is_encrypted:
            try:
                reader.decrypt("")   # Try empty password
            except Exception:
                raise ValueError("PDF is password-protected and cannot be read.")

        for page_num, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
            except Exception:
                # Skip unreadable pages silently
                continue

    full_text = "\n".join(text_parts)
    if not full_text.strip():
        raise ValueError("No readable text found in the PDF. It may be image-based.")

    return full_text


# ── DOCX ───────────────────────────────────────────────────────────────────────

def _extract_from_docx(file_path: str) -> str:
    """
    Extract text from a DOCX file.
    Includes paragraph text and table cell text.
    """
    from docx import Document

    doc   = Document(file_path)
    parts = []

    # Paragraphs
    for para in doc.paragraphs:
        if para.text.strip():
            parts.append(para.text)

    # Tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    parts.append(cell.text)

    full_text = "\n".join(parts)
    if not full_text.strip():
        raise ValueError("No readable text found in the DOCX file.")

    return full_text


# ── TXT ────────────────────────────────────────────────────────────────────────

def _extract_from_txt(file_path: str) -> str:
    """
    Read a plain-text file.
    Tries UTF-8 first, falls back to latin-1.
    """
    for encoding in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
        try:
            with open(file_path, "r", encoding=encoding) as f:
                text = f.read()
            if text.strip():
                return text
        except (UnicodeDecodeError, LookupError):
            continue

    raise ValueError("Could not decode the text file with any supported encoding.")
