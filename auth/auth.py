import json
import hashlib
import uuid
import secrets
import os
from datetime import datetime
from pathlib import Path

USERS_FILE = Path(__file__).parent / "users.json"
SALT = os.getenv("AUTH_SALT", "mini-toolzoo-auth-v1")

DEFAULT_PROFILE = {"display_name": "", "avatar_url": ""}
DEFAULT_SETTINGS = {"language": "ru", "response_style": "normal", "memory_enabled": True}

_users = {}


def _load():
    global _users
    if USERS_FILE.exists():
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            _users = json.load(f)
    else:
        _users = {}


def _save():
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(_users, f, indent=2, ensure_ascii=False)


def _hash_password(password: str) -> str:
    return hashlib.sha256((password + SALT).encode()).hexdigest()


def register(username: str, password: str) -> dict | None:
    if username in _users:
        return None
    user_id = str(uuid.uuid4())
    _users[username] = {
        "user_id": user_id,
        "username": username,
        "password_hash": _hash_password(password),
        "token": secrets.token_hex(32),
        "created_at": datetime.now().isoformat(),
        "profile": dict(DEFAULT_PROFILE),
        "settings": dict(DEFAULT_SETTINGS),
    }
    _save()
    return {"user_id": user_id, "username": username}


def login(username: str, password: str) -> dict | str:
    user = _users.get(username)
    if not user:
        return "user_not_found"
    if user["password_hash"] != _hash_password(password):
        return "wrong_password"
    user["token"] = secrets.token_hex(32)
    _save()
    return {"user_id": user["user_id"], "token": user["token"], "username": username}


def validate(user_id: str, token: str) -> bool:
    for u in _users.values():
        if u["user_id"] == user_id and u["token"] == token:
            return True
    return False


def get_user(user_id: str) -> dict | None:
    for u in _users.values():
        if u["user_id"] == user_id:
            return u
    return None


def update_profile(user_id: str, data: dict) -> bool:
    user = get_user(user_id)
    if not user:
        return False
    user["profile"].update(data)
    _save()
    return True


def update_settings(user_id: str, data: dict) -> bool:
    user = get_user(user_id)
    if not user:
        return False
    user["settings"].update(data)
    _save()
    return True


_load()
