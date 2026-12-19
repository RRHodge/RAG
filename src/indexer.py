"""Indexing of the codebase into a searchable TF-IDF index."""

import json
import os
import pickle
from typing import Any, Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from tqdm import tqdm

from src.chunking import chunk_file

CHUNKS_FILE = "chunks.json"
VECTORIZER_FILE = "tfidf_vectorizer.pkl"
MATRIX_FILE = "tfidf_matrix.pkl"


def _iter_files(raw_dir: str) -> List[str]:
    """Recursively list all files under *raw_dir*."""
    files: List[str] = []
    for root, _, names in os.walk(raw_dir):
        for name in names:
            if name.startswith("."):
                continue
            files.append(os.path.join(root, name))
    return sorted(files)


def build_index(raw_dir: str, processed_dir: str, max_chunk_size: int) -> None:
    """Build a TF-IDF index from the corpus under *raw_dir*.

    Args:
        raw_dir: Directory containing the raw corpus.
        processed_dir: Directory where the index will be saved.
        max_chunk_size: Maximum number of characters per chunk.
    """
    os.makedirs(processed_dir, exist_ok=True)
    project_root = os.getcwd()
    chunks: List[Dict[str, Any]] = []

    files = _iter_files(raw_dir)
    for file_path in tqdm(files, desc="Indexing files"):
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except OSError:
            continue
        relative_path = os.path.relpath(file_path, project_root)
        for start, end, text in chunk_file(relative_path, content, max_chunk_size):
            chunks.append(
                {
                    "file_path": relative_path,
                    "first_character_index": start,
                    "last_character_index": end,
                    "text": text,
                }
            )

    chunks_path = os.path.join(processed_dir, CHUNKS_FILE)
    with open(chunks_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    texts = [chunk["text"] for chunk in chunks]
    vectorizer = TfidfVectorizer()
    matrix = vectorizer.fit_transform(texts)

    with open(os.path.join(processed_dir, VECTORIZER_FILE), "wb") as f:
        pickle.dump(vectorizer, f)
    with open(os.path.join(processed_dir, MATRIX_FILE), "wb") as f:
        pickle.dump(matrix, f)

    print(f"Indexing complete! Indices saved under {processed_dir}")
