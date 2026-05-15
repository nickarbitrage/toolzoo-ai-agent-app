import json
import requests
from config import OLLAMA_HOST, OLLAMA_MODEL


def generate_response(prompt: str) -> str:
    """Non-streaming call — returns full response text."""
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
    }
    resp = requests.post(f"{OLLAMA_HOST}/api/generate", json=payload, timeout=120)
    resp.raise_for_status()
    return resp.json()["response"].strip()


def generate_stream(prompt: str):
    """Streaming call — yields text tokens as they arrive from Ollama."""
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": True,
    }
    with requests.post(
        f"{OLLAMA_HOST}/api/generate", json=payload, stream=True, timeout=120
    ) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines(decode_unicode=True):
            if not line:
                continue
            chunk = json.loads(line)
            token = chunk.get("response", "")
            if token:
                yield token
