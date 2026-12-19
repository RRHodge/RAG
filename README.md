*This project has been created as part of the 42 curriculum by RRHodge.*

# RAG against the machine

## Description

This project implements a Retrieval-Augmented Generation (RAG) system that answers questions about a codebase. It ingests a repository, builds a searchable index, retrieves the most relevant snippets for a question, and uses a small local model (Qwen/Qwen3-0.6B) to generate a grounded answer. Retrieval quality is measured with recall@k.

## Instructions

### Prerequisites

- Python 3.10 or later
- `uv` package manager

### Installation

```bash
make install
```

This runs `uv sync` and installs all dependencies, including the local `llm_sdk` kernel.

### Usage

The CLI is built with Python Fire and is invoked as:

```bash
uv run python -m src <command> [options]
```

Available commands:

- `index --max_chunk_size 2000` — ingest `data/raw/` and build the index under `data/processed/`
- `search <query> -k 5` — return the top-k sources for a single query
- `search_dataset --dataset_path <path> -k 5 --save_directory <dir>` — run search over a dataset
- `answer <query> -k 5` — answer a single query using the retrieved context
- `answer_dataset --student_search_results_path <path> --save_directory <dir>` — generate answers for a dataset
- `evaluate --student_search_results_path <path> --dataset_path <path> -k 5` — report recall@k

## Resources

- [Retrieval-Augmented Generation (RAG)](https://arxiv.org/abs/2005.11401)
- [Hugging Face Transformers documentation](https://huggingface.co/docs/transformers/index)
- [Qwen3 model card](https://huggingface.co/Qwen/Qwen3-0.6B)
- [Python Fire documentation](https://github.com/google/python-fire)
- [pydantic documentation](https://docs.pydantic.dev/)

AI was used to help design the chunking strategies, the retrieval pipeline, and the CLI structure, and to review the implementation for correctness and style.

## System architecture

The RAG pipeline has four stages:

1. **Indexing**: read files from `data/raw/`, split them into chunks using two distinct strategies (Python code and Markdown/text), and persist a TF-IDF index under `data/processed/`.
2. **Retrieval**: given a question, rank the chunks by cosine similarity and return the top-k source locations.
3. **Augmenting**: filter the retrieved snippets and place them in the model's context window.
4. **Generating**: use the `llm_sdk` kernel (`Small_LLM_Model`) to generate an answer grounded in the retrieved context.

## Chunking strategy

- **Python files**: split at top-level definitions (`def`, `class`, `async def`, decorators) while respecting the maximum chunk size.
- **Markdown/text files**: split at headers and paragraph boundaries while respecting the maximum chunk size.

The default maximum chunk size is 2000 characters, configurable via `--max_chunk_size`.

## Retrieval method

The retrieval method is TF-IDF with cosine similarity. Each chunk is vectorized using scikit-learn's `TfidfVectorizer`, and queries are matched against the chunk vectors to produce ranked source locations.

## Performance analysis

The system targets:

- Indexing time: at most 5 minutes for the whole corpus.
- Retrieval throughput: at most 90 seconds for 200 questions.
- Recall@5: at least 80% on docs questions and 50% on code questions.

## Design decisions

- Used `uv` for dependency management as required.
- Used pydantic for data validation and type safety.
- Used Python Fire for the CLI and tqdm for progress bars.
- Integrated the local `llm_sdk` kernel for model inference with Qwen/Qwen3-0.6B.

## Challenges faced

- Ensuring chunks never exceed the 2000-character limit while preserving meaningful boundaries.
- Handling degenerate inputs (empty queries, missing files, malformed JSON) gracefully.
- Loading the small language model efficiently on CPU-only machines.

## Example usage

```bash
# Index the corpus
uv run python -m src index --max_chunk_size 2000

# Search a single query
uv run python -m src search "How to configure OpenAI server?" -k 5

# Search a dataset
uv run python -m src search_dataset \
  --dataset_path data/datasets/UnansweredQuestions/dataset_docs_public.json \
  --k 10 \
  --save_directory data/output/search_results/UnansweredQuestions

# Generate answers
uv run python -m src answer_dataset \
  --student_search_results_path data/output/search_results/UnansweredQuestions/dataset_docs_public.json \
  --save_directory data/output/search_results_and_answer/UnansweredQuestions
```
