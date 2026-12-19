"""Answer generation using the local llm_sdk kernel."""

from typing import Any, List, Optional

from src.models import MinimalSource
from src.retriever import get_chunk_text

_MODEL_CACHE: Optional[Any] = None


def _get_model(model_name: str = "Qwen/Qwen3-0.6B") -> Any:
    """Load and cache the Small_LLM_Model instance."""
    global _MODEL_CACHE
    if _MODEL_CACHE is None:
        from llm_sdk import Small_LLM_Model  # type: ignore

        _MODEL_CACHE = Small_LLM_Model(model_name=model_name)
    return _MODEL_CACHE


def _greedy_generate(
    model: Any, prompt: str, max_new_tokens: int = 200
) -> str:
    """Generate text greedily using the model's logits."""
    input_ids = model.encode(prompt)[0].tolist()
    generated = list(input_ids)
    for _ in range(max_new_tokens):
        logits = model.get_logits_from_input_ids(generated)
        next_token = max(range(len(logits)), key=lambda i: logits[i])
        generated.append(next_token)
    new_ids = generated[len(input_ids):]
    return str(model.decode(new_ids))


def generate_answer(
    query: str,
    sources: List[MinimalSource],
    processed_dir: str,
    model_name: str = "Qwen/Qwen3-0.6B",
) -> str:
    """Generate an answer grounded in the retrieved sources.

    Args:
        query: The question to answer.
        sources: Retrieved source locations.
        processed_dir: Directory containing the index.
        model_name: Model identifier for the local kernel.

    Returns:
        The generated answer as a string.
    """
    if not sources:
        return "No relevant sources were retrieved."
    context_parts: List[str] = []
    for source in sources:
        text = get_chunk_text(source, processed_dir)
        if text:
            context_parts.append(f"File: {source.file_path}\n{text}")
    context = "\n\n".join(context_parts)
    prompt = (
        "Answer the question based on the following context.\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {query}\n"
        "Answer:"
    )
    try:
        model = _get_model(model_name)
        return _greedy_generate(model, prompt)
    except Exception as exc:  # pragma: no cover
        return f"Error generating answer: {exc}"
