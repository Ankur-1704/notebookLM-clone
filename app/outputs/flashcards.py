# app/outputs/flashcards.py

from app.retrieval.searcher import search
from app.reasoning.llm_client import ask_llm
from loguru import logger
import json
import re


FLASHCARD_PROMPT = """Create 10 flashcards based on the context below.
Respond with ONLY valid JSON. No other text.

{{
    "flashcards": [
        {{
            "id": 1,
            "question": "question here?",
            "answer": "answer here"
        }}
    ]
}}

CONTEXT:
{context}

ONLY JSON. Start with {{ and end with }}:"""


def parse_flashcards(raw_text: str) -> list:
    raw_text = raw_text.strip()
    raw_text = raw_text.replace("```json", "")
    raw_text = raw_text.replace("```", "")
    raw_text = raw_text.strip()

    try:
        data = json.loads(raw_text)
        return data.get("flashcards", [])
    except json.JSONDecodeError:
        pass

    try:
        json_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            return data.get("flashcards", [])
    except Exception:
        pass

    return []


async def generate_flashcards(
    topic: str,
    notebook_id: str,          # ← NEW
    top_k: int = 5,
) -> dict:

    results = search(
        query=topic,
        notebook_id=notebook_id,
        top_k=top_k,
    )

    if not results:
        return {
            "status": "error",
            "message": "No content found in this notebook.",
            "flashcards": [],
        }

    context = "\n\n".join([
        f"[Source: {r.metadata.get('filename', 'unknown')}]\n{r.text}"
        for r in results
    ])

    prompt = FLASHCARD_PROMPT.format(context=context[:2000])
    raw_response = await ask_llm(prompt=prompt, temperature=0.3)
    flashcards = parse_flashcards(raw_response)

    return {
        "status": "success",
        "topic": topic,
        "total_flashcards": len(flashcards),
        "flashcards": flashcards,
        "format": "flashcards",
    }