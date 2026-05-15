from ai.llm import generate_stream


def summarize(text: str):
    """Briefly summarize the given text (streaming generator)."""
    prompt = (
        f"Кратко перескажи следующий текст на русском языке."
        f" Без английских слов, только русский:\n\n{text}"
    )
    yield from generate_stream(prompt)
