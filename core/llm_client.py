import os

import requests
from dotenv import load_dotenv
from langchain_core.runnables import RunnableLambda

load_dotenv()

SARVAM_CHAT_URL = "https://api.sarvam.ai/v1/chat/completions"


def get_llm(temperature: float = 0.3) -> RunnableLambda:
    api_key = os.getenv("SARVAM_API_KEY")
    if not api_key:
        raise RuntimeError("SARVAM_API_KEY is not set in environment / .env")

    model = os.getenv("SARVAM_CHAT_MODEL", "sarvam-105b-conversations")

    def invoke(prompt_value) -> str:
        messages = [
            {
                "role": {"system": "system", "human": "user", "ai": "assistant"}.get(
                    message.type, "user"
                ),
                "content": message.content,
            }
            for message in prompt_value.to_messages()
        ]
        response = requests.post(
            SARVAM_CHAT_URL,
            headers={"api-subscription-key": api_key},
            json={
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": 2048,
            },
            timeout=120,
        )

        if not response.ok:
            try:
                body = response.json()
            except requests.exceptions.JSONDecodeError:
                body = {}
            message = response.text
            if isinstance(body, dict):
                error = body.get("error")
                if isinstance(error, dict):
                    message = error.get("message", message)
                else:
                    message = body.get("detail", message)
            raise RuntimeError(
                f"Sarvam chat failed (HTTP {response.status_code}): {message}"
            )

        result = response.json()
        try:
            content = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise RuntimeError("Sarvam returned an invalid chat response.") from error
        if not isinstance(content, str):
            raise RuntimeError("Sarvam returned a non-text chat response.")
        return content

    return RunnableLambda(invoke)
