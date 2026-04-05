# app/reasoning/prompt_builder.py

from app.retrieval.searcher import SearchResult
from typing import List


def build_rag_prompt(
    question: str,
    search_results: List[SearchResult],
) -> str:

    # build context from search results
    context_parts = []

    for i, result in enumerate(search_results, start=1):
        filename = result.metadata.get(
            "filename", "unknown"
        )
        part = (
            f"[Source {i} from {filename}]\n"
            f"{result.text}"
        )
        context_parts.append(part)

    context = "\n\n".join(context_parts)

    # build the final prompt
    prompt = f"""You are a helpful AI assistant.
Your job is to answer questions based on the provided context.

IMPORTANT RULES:
- Answer ONLY using information from the context below.
- If the answer is not in the context, say "I could not find this information in the provided documents."
- Be clear, concise and helpful.
- Always mention which source your answer came from.

CONTEXT:
{context}

QUESTION:
{question}

ANSWER:"""

    return prompt