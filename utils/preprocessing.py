import re
import nltk
from nltk.tokenize import sent_tokenize

# Ensure the punkt tokenizer is downloaded
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    nltk.download('punkt')
    nltk.download('punkt_tab')

def clean_text(text):
    """
    Lowercases and removes special characters, leaving mostly alphanumeric and basic punctuation
    """
    text = text.lower()
    # Replace newlines with spaces
    text = re.sub(r'[\r\n]+', ' ', text)
    # Remove extra spaces
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def get_sentences(text):
    """
    Tokenizes text into sentences, and cleans each one.
    Returns a list of clean sentences.
    """
    sentences = sent_tokenize(text)
    clean_sentences = [clean_text(s) for s in sentences if len(s.strip()) > 10]
    return clean_sentences
