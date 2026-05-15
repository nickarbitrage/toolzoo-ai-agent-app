import json
import re
from ai.llm import generate_response
from ai.prompts import ROUTER_SYSTEM_PROMPT, AGENT_SYSTEM_PROMPT
from config import DEBUG


def _extract_json(text: str) -> str:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    return match.group(0) if match else text


def route(user_input: str, memory_context: str = "") -> dict:
    """
    Send user input + conversation history to the LLM router.

    Returns:
        {"tool": "tool_name", "input": "processed_text"}
    """
    parts = [AGENT_SYSTEM_PROMPT, ROUTER_SYSTEM_PROMPT]
    if memory_context:
        parts.append(memory_context)
    parts.append(f"User: {user_input}")
    prompt = "\n\n".join(parts)

    raw = generate_response(prompt)

    if DEBUG:
        print(f"[DEBUG] Router raw output:\n{raw}")

    try:
        decision = json.loads(_extract_json(raw))
        if "tool" not in decision or "input" not in decision:
            raise ValueError("Missing keys in JSON")
    except (json.JSONDecodeError, ValueError):
        if DEBUG:
            print("[DEBUG] JSON parse failed, falling back to chat")
        decision = {"tool": "chat", "input": user_input}

    if DEBUG:
        print(f"[DEBUG] Router decision: {decision}")

    return decision
