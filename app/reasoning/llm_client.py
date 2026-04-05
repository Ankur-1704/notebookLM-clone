# app/reasoning/llm_client.py

import httpx
from loguru import logger
from app.core.config import get_settings

settings = get_settings()


async def ask_llm(
    prompt: str,
    temperature: float = 0.3,
) -> str:

    logger.info("Sending prompt to Ollama...")

    # build the request payload
    payload = {
        "model": settings.llm_model_name,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
        }
    }

    # send request to Ollama
    async with httpx.AsyncClient(
        timeout=120.0
    ) as client:
        response = await client.post(
            f"{settings.llm_base_url}/api/generate",
            json=payload,
        )

        response.raise_for_status()
        result = response.json()

        answer = result.get("response", "")
        logger.info("Got response from Ollama!")

        return answer