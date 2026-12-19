"""Entry point for the RAG CLI."""

import fire

from src.cli import RAGCLI

if __name__ == "__main__":
    fire.Fire(RAGCLI)
