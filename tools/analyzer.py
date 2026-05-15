from ai.llm import generate_stream


def analyze(text: str):
    """Analyze the meaning and structure of text (streaming generator)."""
    prompt = (
        f"Проанализируй смысл и структуру следующего текста."
        f" Выдели ключевые тезисы. Ответь ТОЛЬКО на русском языке:\n\n{text}"
    )
    yield from generate_stream(prompt)
