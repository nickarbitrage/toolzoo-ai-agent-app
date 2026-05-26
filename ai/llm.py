import asyncio
import logging
from typing import List, Dict

from ai.providers.router import get_provider

logger = logging.getLogger("toolzoo.llm")


def _to_messages(prompt: str) -> List[Dict]:
    """Convert a raw prompt string to OpenAI-format messages list."""
    return [{"role": "user", "content": prompt}]


def generate_response(prompt: str) -> str:
    """Non-streaming call — returns full response text.
    Backward-compatible: accepts a raw prompt string.
    """
    provider = get_provider()
    messages = _to_messages(prompt)
    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(provider.generate(messages))
        return result
    except Exception as e:
        logger.error("generate_response failed: %s", e)
        raise
    finally:
        loop.close()


def generate_stream(prompt: str):
    """Streaming call — yields text tokens as they arrive.
    Backward-compatible: accepts a raw prompt string.
    """
    provider = get_provider()
    messages = _to_messages(prompt)
    loop = asyncio.new_event_loop()
    try:
        async def stream():
            async for token in provider.generate_stream(messages):
                yield token

        gen = stream()
        while True:
            try:
                token = loop.run_until_complete(gen.__anext__())
                yield token
            except StopAsyncIteration:
                break
    except Exception as e:
        logger.error("generate_stream failed: %s", e)
        raise
    finally:
        loop.close()


# ─── New: messages-based API (used by future code) ───


def generate_with_messages(messages: List[Dict]) -> str:
    """Non-streaming call with full messages array (system + history + user)."""
    provider = get_provider()
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(provider.generate(messages))
    except Exception as e:
        logger.error("generate_with_messages failed: %s", e)
        raise
    finally:
        loop.close()


def generate_with_messages_stream(messages: List[Dict]):
    """Streaming call with full messages array."""
    provider = get_provider()
    loop = asyncio.new_event_loop()
    try:
        async def stream():
            async for token in provider.generate_stream(messages):
                yield token

        gen = stream()
        while True:
            try:
                token = loop.run_until_complete(gen.__anext__())
                yield token
            except StopAsyncIteration:
                break
    except Exception as e:
        logger.error("generate_with_messages_stream failed: %s", e)
        raise
    finally:
        loop.close()
