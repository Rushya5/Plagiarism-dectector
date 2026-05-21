"""
preprocessing.py  (backend module)
-----------------------------------
Text cleaning and sentence tokenisation pipeline.
Mirrors utils/preprocessing.py but lives inside the backend package
so the engine can import it directly without path gymnastics.
"""

import re
import nltk

# ── Ensure NLTK data is present ────────────────────────────────────────────────
for resource in ("tokenizers/punkt", "tokenizers/punkt_tab"):
    try:
        nltk.data.find(resource)
    except LookupError:
        nltk.download(resource.split("/")[-1])


def clean_text(text: str) -> str:
    """
    Normalise raw text:
      - Collapse newlines / carriage returns to spaces
      - Remove non-printable / control characters
      - Collapse multiple whitespace runs
      - Strip leading / trailing whitespace
    Note: we do NOT lowercase here because SBERT is case-aware and
    lowercasing can hurt semantic quality. Lowercasing is applied only
    when building the corpus index (see corpus_preprocessing_script.py).
    """
    # Replace line breaks with spaces
    text = re.sub(r"[\r\n\t]+", " ", text)
    # Remove non-printable characters
    text = re.sub(r"[^\x20-\x7E\u00A0-\uFFFF]", " ", text)
    # Collapse multiple spaces
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()


def get_sentences(text: str, min_length: int = 15) -> list:
    """
    Tokenise cleaned text into sentences.

    Parameters
    ----------
    text       : raw extracted text
    min_length : discard sentences shorter than this many characters

    Returns
    -------
    List of sentence strings (original casing, cleaned whitespace).
    """
    cleaned   = clean_text(text)
    raw_sents = nltk.sent_tokenize(cleaned)

    sentences = []
    for s in raw_sents:
        s = s.strip()
        if len(s) >= min_length:
            sentences.append(s)

    return sentences


def preprocess_for_index(text: str) -> list:
    """
    Variant used when building the corpus index.
    Applies lowercase + special-character removal for consistent indexing.
    """
    sentences = get_sentences(text)
    result    = []
    for s in sentences:
        s = s.lower()
        # Keep letters, digits, spaces, and basic punctuation
        s = re.sub(r"[^a-z0-9\s.,!?;:'\"-]", " ", s)
        s = re.sub(r"\s{2,}", " ", s).strip()
        if len(s) >= 15:
            result.append(s)
    return result
