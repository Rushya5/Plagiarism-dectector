"""
utils/preprocessing.py
-----------------------
Text cleaning and sentence tokenisation.
Used by both the corpus builder and the Flask backend.
"""

import re
import nltk

# ── Ensure NLTK punkt tokeniser is available ──────────────────────────────────
for _resource in ("tokenizers/punkt", "tokenizers/punkt_tab"):
    try:
        nltk.data.find(_resource)
    except LookupError:
        nltk.download(_resource.split("/")[-1], quiet=True)


def clean_text(text: str) -> str:
    """
    Normalise raw text without lowercasing.
    (SBERT is case-aware; lowercasing is applied separately for corpus indexing.)
    """
    # Collapse line breaks and tabs to spaces
    text = re.sub(r"[\r\n\t]+", " ", text)
    # Remove non-printable / control characters
    text = re.sub(r"[^\x20-\x7E\u00A0-\uFFFF]", " ", text)
    # Collapse multiple spaces
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()


def get_sentences(text: str, min_length: int = 15) -> list:
    """
    Tokenise text into sentences.

    Parameters
    ----------
    text       : raw extracted text
    min_length : minimum character length to keep a sentence

    Returns
    -------
    List of cleaned sentence strings.
    """
    cleaned   = clean_text(text)
    raw_sents = nltk.sent_tokenize(cleaned)
    return [s.strip() for s in raw_sents if len(s.strip()) >= min_length]
