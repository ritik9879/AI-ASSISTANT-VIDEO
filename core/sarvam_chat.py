import os

import requests
from dotenv import load_dotenv

load_dotenv()

SARVAM_CHAT_URL = "https://api.sarvam.ai/v1/chat/completions"


def chat_completion(
    messages: list[dict[str, str]],
    temperature: float = 0.3,
    max_tokens: int = 2048,
) -> str:
    api_key = os.getenv("SARVAM_API_KEY")
    if not api_key:
        raise RuntimeError("SARVAM_API_KEY is not set in environment / .env")

    response = requests.post(
        SARVAM_CHAT_URL,
        headers={"api-subscription-key": api_key},
        json={
            "model": os.getenv("SARVAM_CHAT_MODEL", "sarvam-105b-conversations"),
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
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
