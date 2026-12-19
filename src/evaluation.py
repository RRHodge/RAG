"""Evaluation of retrieval quality using recall@k."""

from typing import List

from src.models import (
    AnsweredQuestion,
    MinimalSource,
    StudentSearchResults,
    UnansweredQuestion,
)


def _iou(source_a: MinimalSource, source_b: MinimalSource) -> float:
    """Compute intersection over union of two character ranges."""
    if source_a.file_path != source_b.file_path:
        return 0.0
    start = max(source_a.first_character_index, source_b.first_character_index)
    end = min(source_a.last_character_index, source_b.last_character_index)
    intersection = max(0, end - start)
    union = max(
        source_a.last_character_index,
        source_b.last_character_index,
    ) - min(source_a.first_character_index, source_b.first_character_index)
    if union <= 0:
        return 0.0
    return intersection / union


def recall_at_k(
    student_results: StudentSearchResults,
    ground_truth: List[UnansweredQuestion],
    k: int,
) -> float:
    """Compute recall@k against a ground-truth dataset.

    Args:
        student_results: The student's search results.
        ground_truth: The ground-truth questions with expected sources.
        k: The cutoff for recall.

    Returns:
        The average recall@k across all answered questions.
    """
    if k <= 0:
        return 0.0
    answered = [q for q in ground_truth if isinstance(q, AnsweredQuestion)]
    if not answered:
        return 0.0
    total_recall = 0.0
    results_by_id = {r.question_id: r for r in student_results.search_results}
    for question in answered:
        assert isinstance(question, AnsweredQuestion)
        result = results_by_id.get(question.question_id)
        if result is None:
            continue
        retrieved = result.retrieved_sources[:k]
        found = 0
        for expected in question.sources:
            if any(_iou(expected, candidate) >= 0.05 for candidate in retrieved):
                found += 1
        if question.sources:
            total_recall += found / len(question.sources)
    return total_recall / len(answered)
