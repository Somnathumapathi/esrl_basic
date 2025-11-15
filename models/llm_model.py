import os
from typing import Optional

import requests

class LLMModel:
    def __init__(self, model: Optional[str] = None):
        self.model = model or os.getenv("OLLAMA_MODEL", "llama3.1:8b")
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.url = f"{base_url.rstrip('/')}/api/generate"

    def generate_script(self, pdf_text):
        prompt = f"""
        Convert the following educational content into a clear,
        chapter-wise teaching script suitable for a video narration.
        Cover everything in a structured way:

        - Title
        - Introduction
        - Section-wise explanation
        - Examples
        - Real life analogies
        - Summary

        Content:
        {pdf_text}
        """

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False
        }

        response = requests.post(self.url, json=payload, timeout=60)
        except ValueError as exc:
            raise RuntimeError("Ollama generate response was not valid JSON") from exc

        text = data.get("response") or data.get("message") or data.get("data")
        if not text:
            raise RuntimeError(
                f"Ollama generate response missing text payload: {data}"
            )
        return text
