# app/reasoning/fast_research.py

from app.retrieval.searcher import search
from app.reasoning.prompt_builder import build_rag_prompt
from app.reasoning.llm_client import ask_llm
from loguru import logger


async def fast_research(
    question: str,
    top_k: int = 3,
) -> dict:

    logger.info(f"Fast research: '{question}'")

    # Step 1 — find relevant chunks
    logger.info("Step 1/3: Searching relevant chunks...")
    search_results = search(
        query=question,
        top_k=top_k,
    )

    if not search_results:
        return {
            "answer": "No relevant information found in the uploaded documents.",
            "sources": [],
            "mode": "fast",
        }

    # Step 2 — build prompt
    logger.info("Step 2/3: Building prompt...")
    prompt = build_rag_prompt(
        question=question,
        search_results=search_results,
    )

    # Step 3 — ask LLM
    logger.info("Step 3/3: Asking Llama...")
    answer = await ask_llm(
        prompt=prompt,
        temperature=0.3,
    )

    # build sources list
    sources = [
        {
            "filename": r.metadata.get("filename", "unknown"),
            "score": round(r.score, 3),
            "chunk_index": r.metadata.get("chunk_index", 0),
        }
        for r in search_results
    ]

    result = {
        "question": question,
        "answer": answer,
        "sources": sources,
        "mode": "fast",
        "chunks_used": len(search_results),
    }

    logger.info("Fast research complete!")
    return result




