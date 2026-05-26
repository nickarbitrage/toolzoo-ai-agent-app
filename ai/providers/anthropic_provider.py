import os
from typing import AsyncGenerator, List, Dict
from ai.providers.base_provider import BaseProvider


class AnthropicProvider(BaseProvider):
    def __init__(self):
        self.api_key = os.getenv("ANTHROPIC_API_KEY", "")
        self.model = os.getenv("ANTHROPIC_MODEL", "claude-3-haiku-20240307")
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from anthropic import AsyncAnthropic
                self._client = AsyncAnthropic(api_key=self.api_key)
            except ImportError:
                raise RuntimeError(
                    "anthropic package not installed. Run: pip install anthropic"
                )
        return self._client

    def get_model_name(self) -> str:
        return self.model

    @staticmethod
    def _convert_messages(messages: List[Dict]):
        system = None
        converted = []
        for m in messages:
            if m["role"] == "system":
                system = m["content"]
            else:
                converted.append({"role": m["role"], "content": m["content"]})
        return system, converted

    async def generate_stream(
        self, messages: List[Dict], **kwargs
    ) -> AsyncGenerator[str, None]:
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")
        client = self._get_client()
        model = kwargs.get("model", self.model)
        system, converted = self._convert_messages(messages)
        async with client.messages.stream(
            model=model,
            messages=converted,
            system=system,
            max_tokens=4096,
        ) as stream:
            async for text in stream.text_stream:
                yield text

    async def generate(self, messages: List[Dict], **kwargs) -> str:
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set")
        client = self._get_client()
        model = kwargs.get("model", self.model)
        system, converted = self._convert_messages(messages)
        message = await client.messages.create(
            model=model,
            messages=converted,
            system=system,
            max_tokens=4096,
        )
        return message.content[0].text if message.content else ""
