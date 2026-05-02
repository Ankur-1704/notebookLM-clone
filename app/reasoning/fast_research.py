# app/reasoning/fast_research.py

from app.retrieval.searcher import search
from app.reasoning.prompt_builder import build_rag_prompt
from app.reasoning.llm_client import ask_llm
from loguru import logger


async def fast_research(
    question: str,
    notebook_id: str,          # ← NEW
    top_k: int = 3,
) -> dict:

    logger.info(f"Fast research in notebook {notebook_id}: '{question}'")

    # search only in this notebook
    search_results = search(
        query=question,
        notebook_id=notebook_id,
        top_k=top_k,
    )

    if not search_results:
        return {
            "answer": "No relevant information found in this notebook.",
            "sources": [],
            "mode": "fast",
        }

    prompt = build_rag_prompt(
        question=question,
        search_results=search_results,
    )

    answer = await ask_llm(
        prompt=prompt,
        temperature=0.3,
    )

    sources = [
        {
            "filename": r.metadata.get("filename", "unknown"),
            "score": round(r.score, 3),
            "chunk_index": r.metadata.get("chunk_index", 0),
        }
        for r in search_results
    ]

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "mode": "fast",
        "chunks_used": len(search_results),
    }