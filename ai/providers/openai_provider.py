import os
from typing import AsyncGenerator, List, Dict
from ai.providers.base_provider import BaseProvider


class OpenAIProvider(BaseProvider):
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY", "")
        self.base_url = os.getenv("OPENAI_BASE_URL", "")
        self.model = os.getenv("DEFAULT_MODEL", "")
        self._client = None
        # Auto-detect for freemodel.dev keys
        if not self.base_url and self.api_key.startswith("fe_oa_"):
            self.base_url = "https://api.freemodel.dev/v1"
        if not self.model:
            self.model = "gpt-5.4-mini" if "freemodel" in self.base_url else "gpt-4.1-mini"

    def _get_client(self):
        if self._client is None:
            try:
                from openai import AsyncOpenAI
                kwargs = {"api_key": self.api_key}
                if self.base_url:
                    kwargs["base_url"] = self.base_url
                self._client = AsyncOpenAI(**kwargs)
            except ImportError:
                raise RuntimeError(
                    "openai package not installed. Run: pip install openai"
                )
        return self._client

    def get_model_name(self) -> str:
        return self.model

    async def generate_stream(
        self, messages: List[Dict], **kwargs
    ) -> AsyncGenerator[str, None]:
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        client = self._get_client()
        model = kwargs.get("model", self.model)
        stream = await client.chat.completions.create(
            model=model,
            messages=messages,
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta if chunk.choices else None
            if delta and delta.content:
                yield delta.content

    async def generate(self, messages: List[Dict], **kwargs) -> str:
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        client = self._get_client()
        model = kwargs.get("model", self.model)
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            stream=False,
        )
        return response.choices[0].message.content or ""
