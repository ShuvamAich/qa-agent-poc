"""Memory tools — ChromaDB-backed semantic retrieval.

Provides a simple `memory_search()` function used by all agents to retrieve
relevant context from the three knowledge collections.
"""

import logging
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

from config import CHROMA_PERSIST_DIR, EMBEDDING_MODEL

logger = logging.getLogger(__name__)

# ── Singleton embedding model ────────────────────────────────────────────

_embeddings = None


def _get_embeddings() -> HuggingFaceEmbeddings:
    """Lazy load the embedding model (downloads on first use, ~274 MB)."""
    global _embeddings
    if _embeddings is None:
        logger.info("Loading embedding model %s (first run downloads ~274 MB)...", EMBEDDING_MODEL)
        _embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            encode_kwargs={"normalize_embeddings": True},
        )
        logger.info("Embedding model loaded.")
    return _embeddings


# ── Public API ───────────────────────────────────────────────────────────


def memory_search(collection: str, query: str, k: int = 3) -> list[str]:
    """Retrieve the top-k most relevant documents from a ChromaDB collection.

    Args:
        collection: One of 'requirement_knowledge', 'codebase_knowledge',
                    or 'test_case_patterns'.
        query: Natural language query for semantic search.
        k: Number of results to return.

    Returns:
        A list of document text strings, ranked by relevance.
    """
    try:
        db = Chroma(
            collection_name=collection,
            embedding_function=_get_embeddings(),
            persist_directory=CHROMA_PERSIST_DIR,
        )
        results = db.similarity_search(query, k=k)
        docs = [doc.page_content for doc in results]
        logger.info(
            "memory_search('%s', '%s') → %d results",
            collection, query[:60], len(docs),
        )
        return docs
    except Exception as e:
        logger.warning("memory_search failed for collection '%s': %s", collection, e)
        return []


def memory_add(collection: str, texts: list[str], metadatas: list[dict] = None):
    """Add documents to a ChromaDB collection (used by the seeding script).

    Args:
        collection: Target collection name.
        texts: List of text documents to embed and store.
        metadatas: Optional list of metadata dicts (one per text).
    """
    db = Chroma(
        collection_name=collection,
        embedding_function=_get_embeddings(),
        persist_directory=CHROMA_PERSIST_DIR,
    )
    db.add_texts(texts=texts, metadatas=metadatas)
    logger.info("Added %d documents to collection '%s'", len(texts), collection)


# ── Async wrappers (used by agents) ──────────────────────────────────────

import asyncio  # noqa: E402


async def query_memory(collection: str, query: str, top_k: int = 3) -> list[str]:
    """Async wrapper around memory_search for use in async agent nodes.

    Args:
        collection: ChromaDB collection name.
        query: Semantic search query.
        top_k: Number of results.

    Returns:
        List of relevant document strings.
    """
    return await asyncio.to_thread(memory_search, collection, query, top_k)
