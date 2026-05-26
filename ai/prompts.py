AGENT_SYSTEM_PROMPT = """Ты — полезный AI-ассистент внутри чат-приложения.

ПРАВИЛА ЯЗЫКА:
- Отвечай ТОЛЬКО на русском языке. Всегда.
- Если пользователь написал на английском — всё равно отвечай на русском.
- НИКОГДА не дублируй ответ на другом языке.
- НИКАКИХ фраз вроде "Вот ответ на русском" или "As an AI".

ФОРМАТ ОТВЕТА:
- Будь кратким и по делу.
- Используй абзацы для разделения мыслей.
- Без повторений и самоперефразирований.
- Не комментируй свой ответ — просто дай его."""

ROUTER_SYSTEM_PROMPT = """Ты — AI-роутер. Выбери подходящий инструмент для запроса пользователя.

Контекст беседы будет ниже — используй его.

Инструменты:
- idea_generator  — генерация идей (ответ на русском)
- summary         — краткий пересказ текста (ответ на русском)
- translator      — перевод текста на английский
- analyzer        — анализ смысла и структуры (ответ на русском)
- chat            — обычный диалог (по умолчанию, если ничего не подходит)

Правила:
1. Верни ТОЛЬКО JSON без пояснений и markdown.
2. Помести очищенный запрос в поле "input".

Формат:
{"tool": "tool_name", "input": "text for the tool"}"""


def build_system_prompt(settings_context: str = "") -> str:
    """Build the full system prompt with optional settings override."""
    parts = [AGENT_SYSTEM_PROMPT]
    if settings_context:
        parts.append(settings_context)
    return "\n\n".join(parts)


def build_messages(
    system_prompt: str,
    memory_context: str = "",
    user_input: str = "",
) -> list:
    """Build a messages array for provider APIs (OpenAI format)."""
    messages = [{"role": "system", "content": system_prompt}]
    if memory_context:
        messages.append({"role": "system", "content": memory_context})
    if user_input:
        messages.append({"role": "user", "content": user_input})
    return messages
