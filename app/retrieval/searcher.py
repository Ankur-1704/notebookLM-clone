from qdrant_client import QdrantClient
from loguru import logger
from dataclasses import dataclass
from typing import List
from app.core.config import get_settings
from app.ingestion.embedder import embed_texts
from app.ingestion.vector_store import get_qdrant_client

settings = get_settings()
@dataclass
class SearchResult:
    text: str      # actual chunk text
    score: float   # relevance 0.0 to 1.0
    metadata: dict # filename, page, chunk_index
def search(
    query: str,
    top_k: int = 5,
) -> List[SearchResult]:

    logger.info(f"Searching for: '{query}'")

    # ── Stage 1: Convert question to vector ──
    query_vector = embed_texts([query])[0]

    # ── Stage 2: Search Qdrant ───────────────
    client = get_qdrant_client()

    results = client.search(
        collection_name=settings.qdrant_collection_name,
        query_vector=query_vector,
        limit=top_k,
        with_payload=True,
    )

    if not results:
        logger.info("No results found")
        return []

    # ── Stage 3: Convert to SearchResult ─────
    search_results = []

    for result in results:
        search_result = SearchResult(
            text=result.payload.get("text", ""),
            score=result.score,
            metadata={
                key: value
                for key, value in result.payload.items()
                if key != "text"
            }
        )
        search_results.append(search_result)

    logger.info(
        f"Found {len(search_results)} results. "
        f"Top score: {search_results[0].score:.3f}"
    )

    return search_results 
def build_context(
    search_results: List[SearchResult]
) -> str:

    context_parts = []

    for i, result in enumerate(search_results, start=1):

        filename = result.metadata.get(
            "filename", "unknown"
        )
        chunk_part = (
            f"[Source {i} | "
            f"File: {filename} | "
            f"Relevance: {result.score:.2f}]\n"
            f"{result.text}"
        )

        context_parts.append(chunk_part)

    return "\n\n---\n\n".join(context_parts)   