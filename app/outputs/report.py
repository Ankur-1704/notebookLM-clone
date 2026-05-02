# app/outputs/report.py

from app.retrieval.searcher import search
from app.reasoning.llm_client import ask_llm
from loguru import logger


REPORT_PROMPT = """You are an expert analyst and technical writer.

Create a comprehensive report based on the context below.

CONTEXT FROM DOCUMENTS:
{context}

Create a detailed report with these sections:
## Executive Summary
## Key Topics
## Detailed Analysis
## Key Findings
## Conclusion

Use ONLY information from the context. Write the report now:"""


async def generate_report(
    topic: str,
    notebook_id: str,          # ← NEW
    top_k: int = 6,
) -> dict:

    logger.info(f"Generating report for notebook {notebook_id}")

    results = search(
        query=topic,
        notebook_id=notebook_id,
        top_k=top_k,
    )

    if not results:
        return {
            "status": "error",
            "message": "No content found in this notebook.",
            "report": None,
        }

    context = "\n\n".join([
        f"[Source: {r.metadata.get('filename', 'unknown')}]\n{r.text}"
        for r in results
    ])

    prompt = REPORT_PROMPT.format(context=context)
    report_text = await ask_llm(prompt=prompt, temperature=0.4)

    sources = list(set([
        r.metadata.get("filename", "unknown")
        for r in results
    ]))

    return {
        "status": "success",
        "topic": topic,
        "report": report_text,
        "sources": sources,
        "chunks_used": len(results),
        "format": "report",
    }