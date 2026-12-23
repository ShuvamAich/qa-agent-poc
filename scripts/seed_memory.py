#!/usr/bin/env python3
"""One-time memory seeding script.

Loads seed data from memory/seed_data/, chunks it, embeds it with
nomic-embed-text, and stores it in ChromaDB.

Usage:
    python scripts/seed_memory.py
"""

import json
import logging
import sys
from pathlib import Path

# Ensure project root is on the path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.memory_tools import memory_add
from memory.collections import get_collection_names

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
logger = logging.getLogger("seed_memory")

SEED_DIR = Path(__file__).resolve().parent.parent / "memory" / "seed_data"


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping chunks by word count."""
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        if chunk.strip():
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


def seed_requirement_knowledge():
    """Seed the requirement_knowledge collection from domain_glossary.json."""
    glossary_file = SEED_DIR / "domain_glossary.json"
    if not glossary_file.exists():
        logger.warning("Skipping requirement_knowledge — %s not found", glossary_file)
        return

    with open(glossary_file) as f:
        entries = json.load(f)

    texts = [
        f"{entry['term']}: {entry['definition']}"
        for entry in entries
    ]
    metadatas = [{"source": "domain_glossary", "term": e["term"]} for e in entries]

    memory_add("domain_glossary", texts, metadatas)
    logger.info("Seeded domain_glossary with %d glossary entries", len(texts))


def seed_codebase_knowledge():
    """Seed the codebase_knowledge collection from architecture.md."""
    arch_file = SEED_DIR / "architecture.md"
    if not arch_file.exists():
        logger.warning("Skipping codebase_knowledge — %s not found", arch_file)
        return

    text = arch_file.read_text()
    chunks = chunk_text(text, chunk_size=300, overlap=30)
    metadatas = [{"source": "architecture.md", "chunk_index": i} for i in range(len(chunks))]

    memory_add("architecture", chunks, metadatas)
    logger.info("Seeded architecture with %d chunks from architecture.md", len(chunks))


def seed_test_case_patterns():
    """Seed the test_case_patterns collection from test_patterns.json."""
    patterns_file = SEED_DIR / "test_patterns.json"
    if not patterns_file.exists():
        logger.warning("Skipping test_case_patterns — %s not found", patterns_file)
        return

    with open(patterns_file) as f:
        patterns = json.load(f)

    texts = [
        f"[{p['category']}] {p['pattern']}"
        for p in patterns
    ]
    metadatas = [{"source": "test_patterns", "category": p["category"]} for p in patterns]

    memory_add("test_patterns", texts, metadatas)
    logger.info("Seeded test_patterns with %d patterns", len(texts))


def main():
    logger.info("Starting memory seeding...")
    logger.info("Seed data directory: %s", SEED_DIR)
    logger.info("Collections to seed: %s", get_collection_names())

    seed_requirement_knowledge()
    seed_codebase_knowledge()
    seed_test_case_patterns()

    logger.info("Memory seeding complete.")


if __name__ == "__main__":
    main()
