import json
import asyncio
import requests
from typing import AsyncGenerator, List, Dict
from ai.providers.base_provider import BaseProvider
from config import OLLAMA_HOST, OLLAMA_MODEL


class OllamaProvider(BaseProvider):
    def __init__(self):
        self.host = OLLAMA_HOST
        self.model = OLLAMA_MODEL
        self.api_key = ""

    def get_model_name(self) -> str:
        return self.model

    async def generate_stream(
        self, messages: List[Dict], **kwargs
    ) -> AsyncGenerator[str, None]:
        model = kwargs.get("model", self.model)
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
        }
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: requests.post(
                f"{self.host}/api/chat",
                json=payload,
                stream=True,
                timeout=120,
            ),
        )
        response.raise_for_status()
        for line in response.iter_lines(decode_unicode=True):
            if not line:
                continue
            try:
                data = json.loads(line)
                if "message" in data and "content" in data["message"]:
                    yield data["message"]["content"]
            except json.JSONDecodeError:
                continue

    async def generate(self, messages: List[Dict], **kwargs) -> str:
        model = kwargs.get("model", self.model)
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
        }
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: requests.post(
                f"{self.host}/api/chat",
                json=payload,
                timeout=120,
            ),
        )
        response.raise_for_status()
        data = response.json()
        return data.get("message", {}).get("content", "")
