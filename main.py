"""FastAPI server — AI Agent backend with streaming support."""
import os
import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from fastapi.responses import JSONResponse
from fastapi import UploadFile, File, Form

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("toolzoo")

from ai.router import route
from ai.executor import execute, execute_stream
from session.manager import get_context, add_message, get_history, clear_session, list_sessions, create_session, delete_session as delete_session_sess
from auth.auth import register, login, validate, get_user, update_profile, update_settings

app = FastAPI(title="Mini ToolZoo AI Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


class ChatRequest(BaseModel):
    user_id: str
    token: str
    session_id: str
    message: str


class SessionRequest(BaseModel):
    session_id: str


class AuthRegister(BaseModel):
    username: str
    password: str


class AuthLogin(BaseModel):
    username: str
    password: str


class AuthValidate(BaseModel):
    user_id: str
    token: str


class ProfileUpdate(BaseModel):
    user_id: str
    token: str
    display_name: str = ""
    avatar_url: str = ""


class SettingsUpdate(BaseModel):
    user_id: str
    token: str
    language: str = "ru"
    response_style: str = "normal"
    memory_enabled: bool = True


class ChatDeleteRequest(BaseModel):
    user_id: str
    token: str
    session_id: str


# ─── Auth helpers ───


def _unauthorized():
    return JSONResponse(status_code=401, content={"status": "error", "detail": "Unauthorized"})


def _require_auth(user_id: str, token: str):
    return validate(user_id, token)


def _build_settings_context(user_id: str) -> str:
    user = get_user(user_id)
    if not user:
        return ""
    s = user.get("settings", {})
    lang = s.get("language", "ru")
    style = s.get("response_style", "normal")
    lines = []
    if lang == "en":
        lines.append("IMPORTANT LANGUAGE OVERRIDE: The user uses English. Respond ONLY in English.")
    else:
        lines.append("IMPORTANT LANGUAGE: Always respond in Russian.")
    style_map = {
        "short": "RESPONSE STYLE: Keep answers very short (1-3 sentences). Be concise.",
        "normal": "RESPONSE STYLE: Balanced answers — not too short, not too long.",
        "detailed": "RESPONSE STYLE: Provide detailed, in-depth explanations with examples.",
    }
    lines.append(style_map.get(style, style_map["normal"]))
    return "\n".join(lines)


# ─── Auth endpoints ───


@app.post("/auth/register")
def auth_register(req: AuthRegister):
    if len(req.username) < 3:
        return {"status": "error", "detail": "Имя должно содержать минимум 3 символа"}
    if len(req.password) < 8:
        return {"status": "error", "detail": "Пароль должен содержать минимум 8 символов"}
    result = register(req.username, req.password)
    if result is None:
        return {"status": "error", "detail": "Пользователь уже существует"}
    logger.info("Registered: %s", req.username)
    return {"status": "ok", "detail": "Регистрация успешно завершена"}


@app.post("/auth/login")
def auth_login(req: AuthLogin):
    result = login(req.username, req.password)
    if isinstance(result, str):
        detail = "Пользователь не найден" if result == "user_not_found" else "Неверный пароль"
        return {"status": "error", "detail": detail}
    user = get_user(result["user_id"])
    logger.info("Login: %s", req.username)
    return {
        "status": "ok",
        **result,
        "profile": user.get("profile", {}),
        "settings": user.get("settings", {}),
    }


@app.post("/auth/validate")
def auth_validate(req: AuthValidate):
    ok = _require_auth(req.user_id, req.token)
    return {"status": "ok" if ok else "error"}


# ─── Profile & Settings endpoints ───


@app.post("/profile/get")
def profile_get(req: AuthValidate):
    if not _require_auth(req.user_id, req.token):
        return _unauthorized()
    user = get_user(req.user_id)
    if not user:
        return _unauthorized()
    return {
        "status": "ok",
        "username": user.get("username", ""),
        "profile": user.get("profile", {}),
        "settings": user.get("settings", {}),
    }


@app.post("/profile/update")
def profile_update(req: ProfileUpdate):
    if not _require_auth(req.user_id, req.token):
        return _unauthorized()
    data = {}
    if req.display_name is not None:
        data["display_name"] = req.display_name
    if req.avatar_url:
        data["avatar_url"] = req.avatar_url
    update_profile(req.user_id, data)
    return {"status": "ok"}


@app.post("/settings/update")
def settings_update(req: SettingsUpdate):
    if not _require_auth(req.user_id, req.token):
        return _unauthorized()
    data = {}
    if req.language is not None:
        data["language"] = req.language
    if req.response_style is not None:
        data["response_style"] = req.response_style
    if req.memory_enabled is not None:
        data["memory_enabled"] = req.memory_enabled
    update_settings(req.user_id, data)
    return {"status": "ok"}


@app.post("/profile/avatar")
async def profile_avatar(
    user_id: str = Form(...),
    token: str = Form(...),
    avatar: UploadFile = File(...)
):
    if not _require_auth(user_id, token):
        return _unauthorized()
    uploads_dir = Path(__file__).parent / "uploads"
    uploads_dir.mkdir(exist_ok=True)
    filename = f"user_{user_id}_avatar.png"
    filepath = uploads_dir / filename
    content = await avatar.read()
    with open(filepath, "wb") as f:
        f.write(content)
    avatar_url = f"/uploads/{filename}"
    update_profile(user_id, {"avatar_url": avatar_url})
    return {"status": "ok", "avatar_url": avatar_url}


# ─── Chat endpoints (require auth) ───


@app.post("/chat")
def chat(req: ChatRequest):
    if not _require_auth(req.user_id, req.token):
        return _unauthorized()
    logger.info("Chat request: user=%s.. session=%s.. msg=%s..", req.user_id[:8], req.session_id[:8], req.message[:50])
    settings_ctx = _build_settings_context(req.user_id)
    ctx = get_context(req.session_id, req.user_id)
    if settings_ctx:
        ctx = settings_ctx + "\n\n" + ctx if ctx else settings_ctx
    decision = route(req.message, ctx)
    add_message(req.session_id, "user", req.message, req.user_id)

    def generate():
        full_text = ""
        for line in execute_stream(decision, ctx):
            if line.startswith("DATA:"):
                _, _, data = line.partition("DATA:")
                full_text += data.rstrip("\n")
            elif line == "DONE\n":
                add_message(req.session_id, "assistant", full_text.strip(), req.user_id)
            yield line

    return StreamingResponse(generate(), media_type="text/plain; charset=utf-8")


@app.post("/chat/sync")
def chat_sync(req: ChatRequest):
    if not _require_auth(req.user_id, req.token):
        return _unauthorized()
    settings_ctx = _build_settings_context(req.user_id)
    ctx = get_context(req.session_id, req.user_id)
    if settings_ctx:
        ctx = settings_ctx + "\n\n" + ctx if ctx else settings_ctx
    decision = route(req.message, ctx)
    result = execute(decision, ctx)
    add_message(req.session_id, "user", req.message, req.user_id)
    add_message(req.session_id, "assistant", result, req.user_id)
    return {"response": result, "tool": decision.get("tool", "chat")}


@app.post("/clear_memory")
def clear_memory(req: SessionRequest):
    clear_session(req.session_id)
    return {"status": "ok"}


@app.get("/history")
def history(session_id: str):
    msgs = get_history(session_id)
    return {"messages": msgs}


# ─── Chat list endpoints ───


@app.post("/chats/list")
def chats_list(req: AuthValidate):
    if not _require_auth(req.user_id, req.token):
        return _unauthorized()
    sessions = list_sessions(req.user_id)
    return {"status": "ok", "chats": sessions}


@app.post("/chats/create")
def chats_create(req: AuthValidate):
    if not _require_auth(req.user_id, req.token):
        return _unauthorized()
    import uuid
    session_id = str(uuid.uuid4())
    create_session(session_id, req.user_id)
    return {"status": "ok", "session_id": session_id}


@app.post("/chats/delete")
def chats_delete(req: ChatDeleteRequest):
    if not _require_auth(req.user_id, req.token):
        return _unauthorized()
    delete_session_sess(req.session_id)
    return {"status": "ok"}


uploads_path = Path(__file__).parent / "uploads"
uploads_path.mkdir(exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")

frontend_path = Path(__file__).parent / "frontend"
app.mount("/", StaticFiles(directory=str(frontend_path), html=True), name="frontend")

logger.info("ToolZoo AI agent started")
logger.info("OLLAMA_HOST=%s OLLAMA_MODEL=%s DEBUG=%s",
    os.getenv("OLLAMA_HOST", "http://localhost:11434"),
    os.getenv("OLLAMA_MODEL", "mistral"),
    os.getenv("DEBUG", "false"))

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "10000"))
    logger.info("Starting uvicorn on 0.0.0.0:%d", port)
    uvicorn.run("main:app", host="0.0.0.0", port=port)
