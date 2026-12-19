"""Command-line interface for the RAG pipeline."""

import os
from typing import List

from tqdm import tqdm

from src.evaluation import recall_at_k
from src.generator import generate_answer
from src.indexer import build_index
from src.models import (
    MinimalAnswer,
    MinimalSearchResults,
    RagDataset,
    StudentSearchResults,
    StudentSearchResultsAndAnswer,
)
from src.retriever import search_index

DEFAULT_PROCESSED_DIR = "data/processed"
DEFAULT_SEARCH_OUTPUT_DIR = "data/output/search_results"
DEFAULT_ANSWER_OUTPUT_DIR = "data/output/search_results_and_answer"


class RAGCLI:
    """CLI commands for the RAG pipeline."""

    def index(self, max_chunk_size: int = 2000) -> None:
        """Ingest data/raw/ and build the index under data/processed/."""
        try:
            build_index("data/raw", DEFAULT_PROCESSED_DIR, max_chunk_size)
        except Exception as exc:
            print(f"Error during indexing: {exc}")

    def search(self, query: str, k: int = 5) -> None:
        """Return the top-k sources for a single query."""
        try:
            sources = search_index(query, DEFAULT_PROCESSED_DIR, k)
            result = MinimalSearchResults(
                question_id="single",
                question=query,
                retrieved_sources=sources,
            )
            print(result.model_dump_json(indent=2))
        except Exception as exc:
            print(f"Error during search: {exc}")

    def search_dataset(
        self,
        dataset_path: str,
        k: int = 5,
        save_directory: str = DEFAULT_SEARCH_OUTPUT_DIR,
    ) -> None:
        """Run search over a dataset and write StudentSearchResults JSON."""
        try:
            with open(dataset_path, "r", encoding="utf-8") as f:
                dataset = RagDataset.model_validate_json(f.read())
            questions = dataset.rag_questions
            search_results: List[MinimalSearchResults] = []
            for question in tqdm(questions, desc="Searching dataset"):
                sources = search_index(question.question, DEFAULT_PROCESSED_DIR, k)
                search_results.append(
                    MinimalSearchResults(
                        question_id=question.question_id,
                        question=question.question,
                        retrieved_sources=sources,
                    )
                )
            output = StudentSearchResults(search_results=search_results, k=k)
            os.makedirs(save_directory, exist_ok=True)
            output_path = os.path.join(save_directory, os.path.basename(dataset_path))
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(output.model_dump_json(indent=2))
            print(f"Saved student_search_results to {output_path}")
        except Exception as exc:
            print(f"Error during dataset search: {exc}")

    def answer(self, query: str, k: int = 5) -> None:
        """Answer a single query using the retrieved context."""
        try:
            sources = search_index(query, DEFAULT_PROCESSED_DIR, k)
            answer = generate_answer(query, sources, DEFAULT_PROCESSED_DIR)
            result = MinimalAnswer(
                question_id="single",
                question=query,
                retrieved_sources=sources,
                answer=answer,
            )
            print(result.model_dump_json(indent=2))
        except Exception as exc:
            print(f"Error during answer generation: {exc}")

    def answer_dataset(
        self,
        student_search_results_path: str,
        save_directory: str = DEFAULT_ANSWER_OUTPUT_DIR,
    ) -> None:
        """Generate answers for a dataset and write the JSON output."""
        try:
            with open(
                student_search_results_path, "r", encoding="utf-8"
            ) as f:
                student_results = StudentSearchResults.model_validate_json(f.read())
            answers: List[MinimalAnswer] = []
            for result in tqdm(
                student_results.search_results, desc="Generating answers"
            ):
                answer = generate_answer(
                    result.question, result.retrieved_sources, DEFAULT_PROCESSED_DIR
                )
                answers.append(
                    MinimalAnswer(
                        question_id=result.question_id,
                        question=result.question,
                        retrieved_sources=result.retrieved_sources,
                        answer=answer,
                    )
                )
            output = StudentSearchResultsAndAnswer(
                search_results=answers, k=student_results.k
            )
            os.makedirs(save_directory, exist_ok=True)
            output_path = os.path.join(
                save_directory, os.path.basename(student_search_results_path)
            )
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(output.model_dump_json(indent=2))
            print(f"Saved student_search_results_and_answer to {output_path}")
        except Exception as exc:
            print(f"Error during answer dataset generation: {exc}")

    def evaluate(
        self,
        student_search_results_path: str,
        dataset_path: str,
        k: int = 5,
    ) -> None:
        """Report your own recall@k against a ground-truth dataset."""
        try:
            with open(
                student_search_results_path, "r", encoding="utf-8"
            ) as f:
                student_results = StudentSearchResults.model_validate_json(f.read())
            with open(dataset_path, "r", encoding="utf-8") as f:
                ground_truth = RagDataset.model_validate_json(f.read())
            score = recall_at_k(
                student_results, ground_truth.rag_questions, k
            )
            print(f"Recall@{k}: {score:.3f}")
        except Exception as exc:
            print(f"Error during evaluation: {exc}")
