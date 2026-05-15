from ai.llm import generate_stream


def translate(text: str):
    """Translate text to English (streaming generator)."""
    prompt = f"Translate the following text to English:\n\n{text}"
    yield from generate_stream(prompt)
