"""Simple in-memory request history tracker."""
from datetime import datetime

# List of logged entries (in-memory, cleared on restart)
_history = []


def log(command: str, tool: str, text: str, result: str):
    """Record a request in the history."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "command": command,
        "tool": tool,
        "text": text,
        "result": result,
    }
    _history.append(entry)


def show_history() -> str:
    """Return a human-readable history string."""
    if not _history:
        return "History is empty."
    lines = []
    for i, entry in enumerate(_history, 1):
        lines.append(f"{i}. [{entry['timestamp']}] {entry['command']} -> {entry['tool']}")
    return "\n".join(lines)
