from ai.llm import generate_stream


def generate_ideas(topic: str):
    """Generate 5 creative ideas about a topic (streaming generator)."""
    prompt = (
        f"Сгенерируй 5 креативных идей на тему: {topic}.\n"
        f"Ответь ТОЛЬКО на русском языке. Никакого английского."
    )
    yield from generate_stream(prompt)
