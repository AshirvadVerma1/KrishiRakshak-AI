"""Cloud LLM providers only (no local model). Without a key, rule-based output still works."""
import json
import os
import re

import httpx

PROVIDERS = [
    ("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "gemini-flash-latest", True),
    ("openai", "https://api.openai.com/v1/chat/completions", "gpt-5-mini", True),
    ("anthropic", "https://api.anthropic.com/v1/chat/completions", "claude-haiku-5-5", True),
    ("groq", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b", False),
    ("mistral", "https://api.mistral.ai/v1/chat/completions", "mistral-small-latest", False),
    ("deepseek", "https://api.deepseek.com/chat/completions", "deepseek-v4-flash", False),
    ("openrouter", "https://openrouter.ai/api/v1/chat/completions", "openrouter/auto", True),
]


def configured():
    return [{"name": n, "vision": v} for n, _, _, v in PROVIDERS if os.getenv(f"{n}ApiKey")]


def ask(system: str, text: str, image: str | None = None) -> str | None:
    for name, url, model, vision in PROVIDERS:
        key = os.getenv(f"{name}ApiKey")
        if not key or (image and not vision):
            continue
        content = [{"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": image}}] if image else text
        try:
            r = httpx.post(url, headers={"Authorization": f"Bearer {key}"}, timeout=25, json={
                "model": os.getenv(f"{name}Model") or model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]})
            if r.is_success:
                out = r.json()["choices"][0]["message"]["content"]
                if out:
                    return out
            print(f"[llm] {name} failed: {r.status_code}")
        except Exception as exc:
            print(f"[llm] {name}: {type(exc).__name__}")
    return None


def parse_json(text: str | None) -> dict | None:
    match = re.search(r"\{.*\}", text or "", re.S)
    try:
        out = json.loads(match.group()) if match else None
        return out if isinstance(out, dict) else None
    except json.JSONDecodeError:
        return None
