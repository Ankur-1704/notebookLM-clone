# app/retrieval/searcher.py

from loguru import logger
from dataclasses import dataclass
from typing import List
from app.core.config import get_settings
from app.ingestion.embedder import embed_texts
from app.ingestion.vector_store import search_chunks

settings = get_settings()


@dataclass
class SearchResult:
    text: str
    score: float
    metadata: dict


def search(
    query: str,
    notebook_id: str,
    top_k: int = 5,
) -> List[SearchResult]:

    logger.info(f"Searching notebook {notebook_id} for: '{query}'")
    logger.info(f"DEBUG: notebook_id = '{notebook_id}' type = {type(notebook_id)}")

    # convert question to vector
    query_vector = embed_texts([query])[0]

    # search with notebook filter
    results = search_chunks(
        query_vector=query_vector,
        notebook_id=notebook_id,
        top_k=top_k,
    )

    logger.info(f"DEBUG: search_chunks returned {len(results)} results")

    if not results:
        logger.info("No results found")
        return []

    # convert to SearchResult objects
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


def build_context(search_results: List[SearchResult]) -> str:
    context_parts = []

    for i, result in enumerate(search_results, start=1):
        filename = result.metadata.get("filename", "unknown")
        part = (
            f"[Source {i} | File: {filename} | "
            f"Relevance: {result.score:.2f}]\n"
            f"{result.text}"
        )
        context_parts.append(part)

    return "\n\n---\n\n".join(context_parts)