import time
import tools.idea
import tools.summary
import tools.translator
import tools.analyzer
from ai.llm import generate_response, generate_stream
from ai.prompts import AGENT_SYSTEM_PROMPT
from config import DEBUG
import history

TOOL_MAP = {
    "idea_generator": tools.idea.generate_ideas,
    "summary": tools.summary.summarize,
    "translator": tools.translator.translate,
    "analyzer": tools.analyzer.analyze,
}

_STREAM_DELAY = 0.03


def execute(decision: dict, memory_context: str = "") -> str:
    """Non-streaming execution (used by CLI / internal calls)."""
    tool_name = decision.get("tool", "chat")
    tool_input = decision.get("input", "")

    if tool_name == "chat" or tool_name not in TOOL_MAP:
        parts = [AGENT_SYSTEM_PROMPT]
        if memory_context:
            parts.append(memory_context)
        parts.append(f"User: {tool_input}")
        result = generate_response("\n\n".join(parts))
    else:
        tool_func = TOOL_MAP[tool_name]
        result = "".join(tool_func(tool_input))

    history.log(tool_name, tool_name, tool_input, result)
    return f"[tool: {tool_name}]\n{result}"


def _build_prompt(tool_input: str, memory_context: str = "") -> str:
    parts = [AGENT_SYSTEM_PROMPT]
    if memory_context:
        parts.append(memory_context)
    parts.append(f"User: {tool_input}")
    return "\n\n".join(parts)


def execute_stream(decision: dict, memory_context: str = ""):
    """
    Unified streaming for ALL tools — yields token by token with throttle.

    Protocol:
        TOOL:<name>
        DATA:<token>
        DATA:<token>
        ...
        DONE
    """
    tool_name = decision.get("tool", "chat")
    tool_input = decision.get("input", "")

    print("[STREAM_START]")
    yield f"TOOL:{tool_name}\n"

    # Choose generator: chat builds prompt + streams, tools stream directly
    if tool_name == "chat" or tool_name not in TOOL_MAP:
        prompt = _build_prompt(tool_input, memory_context)
        gen = generate_stream(prompt)
    else:
        tool_func = TOOL_MAP[tool_name]
        gen = tool_func(tool_input)

    # ─── Unified streaming loop (same for ALL tools) ───
    full_text = ""
    for token in gen:
        full_text += token
        print(f"[CHUNK_SENT] {len(token)}B")
        yield f"DATA:{token}\n"
        time.sleep(_STREAM_DELAY)

    print(f"[STREAM_END] {len(full_text)} chars")
    yield "DONE\n"
    history.log(tool_name, tool_name, tool_input, full_text)
