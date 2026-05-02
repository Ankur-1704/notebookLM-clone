# app/outputs/quiz.py

from app.retrieval.searcher import search
from app.reasoning.llm_client import ask_llm
from loguru import logger
import json
import re


QUIZ_PROMPT = """Create 5 quiz questions based on the context below.
Respond with ONLY valid JSON. No other text.

{{
    "quiz": [
        {{
            "id": 1,
            "question": "question here?",
            "options": {{
                "A": "option 1",
                "B": "option 2",
                "C": "option 3",
                "D": "option 4"
            }},
            "correct_answer": "A",
            "explanation": "explanation here"
        }}
    ]
}}

CONTEXT:
{context}

ONLY JSON. Start with {{ and end with }}:"""


def parse_quiz(raw_text: str) -> list:
    raw_text = raw_text.strip()
    raw_text = raw_text.replace("```json", "")
    raw_text = raw_text.replace("```", "")
    raw_text = raw_text.strip()

    try:
        data = json.loads(raw_text)
        return data.get("quiz", [])
    except json.JSONDecodeError:
        pass

    try:
        json_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            return data.get("quiz", [])
    except Exception:
        pass

    return []


async def generate_quiz(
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
            "quiz": [],
        }

    context = "\n\n".join([
        f"[Source: {r.metadata.get('filename', 'unknown')}]\n{r.text}"
        for r in results
    ])

    prompt = QUIZ_PROMPT.format(context=context[:2000])
    raw_response = await ask_llm(prompt=prompt, temperature=0.3)
    questions = parse_quiz(raw_response)

    return {
        "status": "success",
        "topic": topic,
        "total_questions": len(questions),
        "quiz": questions,
        "format": "quiz",
    }