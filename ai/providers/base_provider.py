from abc import ABC, abstractmethod
from typing import AsyncGenerator, List, Dict


class BaseProvider(ABC):
    """Unified interface for all AI providers (Ollama, OpenAI, Anthropic)."""

    @abstractmethod
    async def generate_stream(
        self, messages: List[Dict], **kwargs
    ) -> AsyncGenerator[str, None]:
        ...

    @abstractmethod
    async def generate(self, messages: List[Dict], **kwargs) -> str:
        ...

    @abstractmethod
    def get_model_name(self) -> str:
        ...
