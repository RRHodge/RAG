"""Retrieval of the most relevant source locations."""

import json
import os
import pickle
from typing import Any, Dict, List

from src.models import MinimalSource

CHUNKS_FILE = "chunks.json"
VECTORIZER_FILE = "tfidf_vectorizer.pkl"
MATRIX_FILE = "tfidf_matrix.pkl"


def load_index(processed_dir: str) -> tuple[List[Dict[str, Any]], Any, Any]:
    """Load chunks, vectorizer, and matrix from *processed_dir*."""
    with open(os.path.join(processed_dir, CHUNKS_FILE), "r", encoding="utf-8") as f:
        chunks = json.load(f)
    with open(os.path.join(processed_dir, VECTORIZER_FILE), "rb") as f:
        vectorizer = pickle.load(f)
    with open(os.path.join(processed_dir, MATRIX_FILE), "rb") as f:
        matrix = pickle.load(f)
    return chunks, vectorizer, matrix


def search_index(
    query: str, processed_dir: str, k: int
) -> List[MinimalSource]:
    """Return the top-k most relevant sources for *query*.

    Args:
        query: The search query.
        processed_dir: Directory containing the index.
        k: Number of results to return.

    Returns:
        A list of MinimalSource objects.
    """
    if not query.strip() or k <= 0:
        return []
    chunks, vectorizer, matrix = load_index(processed_dir)
    if not chunks:
        return []
    query_vector = vectorizer.transform([query])
    similarities = (query_vector @ matrix.T).toarray().flatten()
    top_indices = similarities.argsort()[-k:][::-1]
    results: List[MinimalSource] = []
    for idx in top_indices:
        chunk = chunks[idx]
        results.append(
            MinimalSource(
                file_path=chunk["file_path"],
                first_character_index=chunk["first_character_index"],
                last_character_index=chunk["last_character_index"],
            )
        )
    return results


def get_chunk_text(source: MinimalSource, processed_dir: str) -> str:
    """Return the text of a chunk matching *source*."""
    chunks, _, _ = load_index(processed_dir)
    for chunk in chunks:
        if (
            chunk["file_path"] == source.file_path
            and chunk["first_character_index"] == source.first_character_index
            and chunk["last_character_index"] == source.last_character_index
        ):
            return str(chunk["text"])
    return ""
