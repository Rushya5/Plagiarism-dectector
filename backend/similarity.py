"""
similarity.py
-------------
Standalone similarity utilities.
Used by the engine and can be imported independently for testing.
"""

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity as sklearn_cosine


def cosine_sim(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """
    Compute cosine similarity between two 1-D vectors.
    Returns a float in [-1, 1].
    """
    vec_a = vec_a.reshape(1, -1)
    vec_b = vec_b.reshape(1, -1)
    return float(sklearn_cosine(vec_a, vec_b)[0][0])


def batch_cosine_sim(
    query_matrix: np.ndarray, corpus_matrix: np.ndarray
) -> np.ndarray:
    """
    Compute cosine similarity between every query vector and every corpus vector.

    Parameters
    ----------
    query_matrix  : shape (N_query,  D)
    corpus_matrix : shape (N_corpus, D)

    Returns
    -------
    similarity matrix of shape (N_query, N_corpus)
    """
    return sklearn_cosine(query_matrix, corpus_matrix)


def top_k_indices(similarity_row: np.ndarray, k: int) -> np.ndarray:
    """
    Return indices of the top-k highest values in a 1-D similarity array.
    """
    k = min(k, len(similarity_row))
    return np.argsort(similarity_row)[::-1][:k]


def classify_sentence(
    score: float, threshold: float
) -> str:
    """
    Map a similarity score to a status label.

    Labels
    ------
    plagiarized : score >= threshold
    suspicious  : score >= 0.80 * threshold
    clean       : otherwise
    """
    if score >= threshold:
        return "plagiarized"
    if score >= threshold * 0.80:
        return "suspicious"
    return "clean"
