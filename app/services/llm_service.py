import logging

import httpx

from app.core.config import settings


logger = logging.getLogger(__name__)


class GroqService:
    base_url = "https://api.groq.com/openai/v1/chat/completions"

    def generate_answer(self, question: str, contexts: list[dict]) -> str:
        if not settings.groq_api_key:
            logger.error("Groq API key is missing")
            raise RuntimeError("Groq API key is not configured.")

        context_block = "\n\n".join(item["text"] for item in contexts)
        logger.info(
            "Sending %s context chunks to Groq for question=%s total_context_chars=%s",
            len(contexts),
            question,
            len(context_block),
        )

        prompt = (
            "You are a helpful assistant.\n\n"
            "Answer ONLY using the provided context.\n\n"
            f"Context:\n{context_block}\n\n"
            f"Question:\n{question}"
        )

        headers = {
            "Authorization": f"Bearer {settings.groq_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": settings.groq_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
        }

        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.post(self.base_url, headers=headers, json=payload)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.exception("Groq request failed")
            raise RuntimeError(f"Groq request failed: {exc}") from exc

        data = response.json()
        answer = data["choices"][0]["message"]["content"].strip()
        if not answer:
            logger.error("Groq returned an empty answer")
            raise RuntimeError("Groq returned an empty answer.")
        logger.info("Groq returned answer length=%s", len(answer))
        return answer
