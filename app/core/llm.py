import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.db import LLMCall, SessionLocal

T = TypeVar("T", bound=BaseModel)

_PLACEHOLDER_RE = re.compile(r"\{(\w+)\}")
_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)

class LLMError(RuntimeError):
    """Raise when an LLM call fails in mock or across all live providers."""

def _log_call(
        *,
        db: Session | None,
        brand_id: str | None,
        role: str,
        provider: str,
        model: str,
        prompt_name: str,
        ok: bool,
        latency_ms: int,
        tokens: int = 0,
        error: str | None = None,

) -> None:
    row = LLMCall(
        brand_id=brand_id,
        role=role,
        provider=provider,
        model=model,
        prompt_name=prompt_name,
        ok=ok,
        latency_ms=latency_ms,
        tokens=tokens,
        error=error,
    )

    if db is not None:
        db.add(row)
        db.commit()
        return

    session = SessionLocal()
    try:
        session.add(row)
        session.commit()
    finally:
        session.close()

# For rendering the prompt - replacing the placeholders (eg - brandname) with actual variables
def _render_prompt(prompt_name: str, variables: dict[str, Any], prompts_dir: Path) -> str:
    path = prompts_dir / f"{prompt_name}.md"
    if not path.exists():
        raise LLMError(f"Prompt file not found: {path}")
    template = path.read_text(encoding="utf-8")

    def _replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in variables:
            return match.group(0)
        return str(variables[key])

    return _PLACEHOLDER_RE.sub(_replace, template)

# For LLM output cleaning - to get cleaned JSON instead of markdown based LLM output
def _extract_json_text(raw_text: str) -> str:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = _CODE_FENCE_RE.sub("",cleaned).strip()
    return cleaned
# Filepath creation for dev cache - make unique fingerprint json files saving output of different llm prompts as cache
def _cahce_path(cache_dir: Path, provider: str, model: str, prompt_text: str) -> Path:
    digest = hashlib.sha256(f"{provider}:{model}:{prompt_text}".encode("utf-8")).hexdigest()
    return cache_dir/ f"{digest}.json"

# To return mock response data - if brand specific response exist return that else return shared
def _mock_response_path(mock_dir: Path, prompt_name: str, brand_id: str | None) -> Path:
    base = mock_dir / "llm_responses"
    if brand_id:
        candidate = base / brand_id / f"{prompt_name}.json"
        if candidate.exists():
            return candidate
    return base / f"{prompt_name}.json"

def _call_openai_compat(
        *,
        url: str,
        api_key: str, 
        model: str, 
        prompt_text: str,
        schema_json: dict[str, Any],
        timeout: float,
) -> tuple[str, int]:
    system_msg = (
        "Return only a valid JSON object matching the requested schema. "
        "Do not include commentary or markdown fences. "
    )

    payload = {
        "model": model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user",
             "content": f"{prompt_text}\n\nJSON Schema:\n{json.dumps(schema_json)}"},
        ],
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
    content = data["choices"][0]["message"]["content"]
    tokens = int(data.get("usage",{}).get("total_tokens",0) or 0)
    return content, tokens

