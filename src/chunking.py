"""Chunking strategies for Python and Markdown/text files."""

import re
from typing import List, Tuple

Chunk = Tuple[int, int, str]


def _chunk_with_breakpoints(
    content: str, max_chunk_size: int, breakpoints: List[int]
) -> List[Chunk]:
    """Split content into chunks not exceeding *max_chunk_size*.

    Args:
        content: The text to split.
        max_chunk_size: Maximum number of characters per chunk.
        breakpoints: Sorted list of preferred split positions.

    Returns:
        A list of (start, end, text) tuples.
    """
    chunks: List[Chunk] = []
    start = 0
    while start < len(content):
        end = min(start + max_chunk_size, len(content))
        if end < len(content):
            candidates = [b for b in breakpoints if start < b <= end]
            if candidates:
                end = max(candidates)
        chunks.append((start, end, content[start:end]))
        start = end
    return chunks


def chunk_python(content: str, max_chunk_size: int) -> List[Chunk]:
    """Split Python code at top-level definitions.

    Args:
        content: Python source code.
        max_chunk_size: Maximum number of characters per chunk.

    Returns:
        A list of (start, end, text) tuples.
    """
    pattern = re.compile(r"^(def |class |async def |@)", re.MULTILINE)
    breakpoints = [0] + [m.start() for m in pattern.finditer(content)] + [len(content)]
    return _chunk_with_breakpoints(content, max_chunk_size, sorted(set(breakpoints)))


def chunk_markdown(content: str, max_chunk_size: int) -> List[Chunk]:
    """Split Markdown/text at headers and paragraph boundaries.

    Args:
        content: Markdown or plain text.
        max_chunk_size: Maximum number of characters per chunk.

    Returns:
        A list of (start, end, text) tuples.
    """
    header_pattern = re.compile(r"^#{1,6} ", re.MULTILINE)
    paragraph_pattern = re.compile(r"\n\s*\n")
    breakpoints = [0]
    breakpoints.extend(m.start() for m in header_pattern.finditer(content))
    breakpoints.extend(m.end() for m in paragraph_pattern.finditer(content))
    breakpoints.append(len(content))
    return _chunk_with_breakpoints(content, max_chunk_size, sorted(set(breakpoints)))


def chunk_file(
    file_path: str, content: str, max_chunk_size: int
) -> List[Chunk]:
    """Choose a chunking strategy based on the file extension.

    Args:
        file_path: Path to the file.
        content: File content.
        max_chunk_size: Maximum number of characters per chunk.

    Returns:
        A list of (start, end, text) tuples.
    """
    if file_path.endswith(".py"):
        return chunk_python(content, max_chunk_size)
    return chunk_markdown(content, max_chunk_size)
