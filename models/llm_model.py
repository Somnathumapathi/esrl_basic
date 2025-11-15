import requests
import json

class LLMModel:
    def __init__(self, model="llama3.1:8b"):
        self.model = model
        self.url = "http://localhost:11434/api/generate"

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

        response = requests.post(self.url, data=json.dumps(payload))
        data = response.json()

        return data["response"]
