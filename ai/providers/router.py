import os
import logging
from ai.providers.base_provider import BaseProvider

logger = logging.getLogger("toolzoo.providers")

_provider_instance = None
_provider_name = None


def get_provider() -> BaseProvider:
    global _provider_instance, _provider_name

    selected = os.getenv("DEFAULT_PROVIDER", "ollama").lower()

    if _provider_instance is not None and _provider_name == selected:
        return _provider_instance

    logger.info("Initializing AI provider: %s", selected)

    if selected == "openai":
        from ai.providers.openai_provider import OpenAIProvider
        _provider_instance = OpenAIProvider()
    elif selected == "anthropic":
        from ai.providers.anthropic_provider import AnthropicProvider
        _provider_instance = AnthropicProvider()
    else:
        from ai.providers.ollama_provider import OllamaProvider
        _provider_instance = OllamaProvider()

    _provider_name = selected

    logger.info(
        "Provider: %s | Model: %s",
        selected,
        _provider_instance.get_model_name(),
    )
    return _provider_instance


def reset_provider():
    global _provider_instance, _provider_name
    _provider_instance = None
    _provider_name = None
