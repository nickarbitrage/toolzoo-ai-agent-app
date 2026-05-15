import json
from datetime import datetime
from pathlib import Path

SESSIONS_FILE = Path(__file__).parent / "sessions.json"
MAX_MESSAGES = 20
SUMMARIZE_AT = 12

_sessions = {}


def _load():
    global _sessions
    if SESSIONS_FILE.exists():
        with open(SESSIONS_FILE, "r", encoding="utf-8") as f:
            _sessions = json.load(f)
    else:
        _sessions = {}


def _save():
    SESSIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(_sessions, f, indent=2, ensure_ascii=False)


def get_or_create(session_id: str, user_id: str = "") -> dict:
    if session_id not in _sessions:
        _sessions[session_id] = {
            "title": "",
            "summary": "",
            "messages": [],
            "user_id": user_id,
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "lang": "ru",
            },
        }
        _save()
    return _sessions[session_id]


def add_message(session_id: str, role: str, content: str, user_id: str = ""):
    session = get_or_create(session_id, user_id)
    session["messages"].append({
        "role": role,
        "content": content,
        "timestamp": datetime.now().isoformat(),
    })
    # Auto-title from first user message
    if role == "user" and not session.get("title"):
        session["title"] = content[:50].strip()
    _maybe_summarize(session)
    _save()


def set_title(session_id: str, title: str):
    if session_id in _sessions:
        _sessions[session_id]["title"] = title[:50]
        _save()


def get_context(session_id: str, user_id: str = "") -> str:
    session = get_or_create(session_id, user_id)
    parts = []
    if session.get("summary"):
        parts.append(f"Conversation summary: {session['summary']}")
    msgs = session.get("messages", [])
    if msgs:
        recent = [f"{m['role']}: {m['content']}" for m in msgs]
        parts.append("Recent messages:\n" + "\n".join(recent))
    return "\n\n".join(parts)


def get_history(session_id: str) -> list:
    session = get_or_create(session_id)
    return session.get("messages", [])


def list_sessions(user_id: str) -> list:
    result = []
    for sid, s in _sessions.items():
        if s.get("user_id") == user_id:
            msgs = s.get("messages", [])
            last = msgs[-1]["content"][:80] if msgs else ""
            result.append({
                "session_id": sid,
                "title": s.get("title", "") or "Новый чат",
                "created_at": s.get("metadata", {}).get("created_at", ""),
                "message_count": len(msgs),
                "last_message": last,
            })
    result.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return result


def create_session(session_id: str, user_id: str) -> dict:
    _sessions[session_id] = {
        "title": "",
        "summary": "",
        "messages": [],
        "user_id": user_id,
        "metadata": {
            "created_at": datetime.now().isoformat(),
            "lang": "ru",
        },
    }
    _save()
    return _sessions[session_id]


def delete_session(session_id: str):
    if session_id in _sessions:
        del _sessions[session_id]
        _save()


def clear_session(session_id: str):
    if session_id in _sessions:
        _sessions[session_id] = {
            "title": "",
            "summary": "",
            "messages": [],
            "user_id": _sessions[session_id].get("user_id", ""),
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "lang": "ru",
            },
        }
        _save()


def _maybe_summarize(session):
    from ai.llm import generate_response
    msgs = session.get("messages", [])
    if len(msgs) < SUMMARIZE_AT:
        return
    keep = msgs[-4:]
    to_summarize = msgs[:-4]
    lines = [f"{m['role']}: {m['content']}" for m in to_summarize]
    prompt = (
        "Кратко опиши суть этого диалога в 2-3 предложениях на русском:\n\n"
        + "\n".join(lines)
    )
    try:
        summary = generate_response(prompt)
        session["summary"] = summary
    except Exception:
        session["summary"] = session.get("summary", "")
    session["messages"] = keep


_load()
