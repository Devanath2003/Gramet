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
def _cache_path(cache_dir: Path, provider: str, model: str, prompt_text: str) -> Path:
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

# To call models with openai compatiable providers - NVIDIA, Groq, etc providers use openai compatiable way - they use this post method to connect with api and models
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

# API calling via gemini - for Gemini the api call is slightly different than the openai - this is used when we call the models via gemini provider
def _call_gemini(
        *,
        api_key: str,
        model: str,
        prompt_text: str,
        schema_json: dict[str, Any],
        timeout: float,
) -> tuple[str, int]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text" (
                            f"{prompt_text}\n\n"
                            "Return only valid JSON matching this schema:\n"
                            f"{json.dumps(schema_json)}"
                        )
                    }
                ]
            }
        ],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }

    with httpx.Client(timeout=timeout) as client:
        resp = client.post(url, params={"key": api_key}, json=payload)
        resp.raise_for_status()
        data = resp.json()
    content = data["candidates"][0]["content"]["parts"][0]["text"]
    tokens = int(data.get("usageMetada",{}).get("totalTokenCount",0) or 0)
    return content, tokens

# Selecting appropriate provider accordingh to the provider (openAI compatiable or gemini)
def _invoke_provider(
        provider: str,
        api_key: str,
        model: str,
        prompt_text: str,
        schema_json: dict[str, Any],
        timeout: float,
) -> tuple[str, int]:
    if provider == "groq":
        return _call_openai_compat(
            url="https://api.groq.com/openai/v1/chat/completions",
            api_key=api_key,
            model=model,
            prompt_text=prompt_text,
            schema_json=schema_json,
            timeout=timeout,
        )
    if provider == "nvidia":
        return _call_openai_compat(
            url="https://integrate.api.nvidia.com/v1/chat/completions",
            api_key=api_key,
            model=model,
            prompt_text=prompt_text,
            schema_json=schema_json,
            timeout=timeout,

        )

    if provider == "gemini":
        return _call_gemini(
            api_key=api_key,
            model=model,
            prompt_text=prompt_text,
            schema_json=schema_json,
            timeout=timeout,
        )

    raise LLMError(f"Unsupported provider '{provider}")

# Retryability based on the error returned from the api
def _is_retryable_http_error(exc: Exception) -> bool:
    if isinstance(exc, httpx.TimeoutException):
        return True
    if isinstance(exec, httpx.HTTPStatusError):
        code = exc.response.status_code
        return code == 429 or code >= 500
    return False

# THE MAIN CALLER FUNCTION - it check the prompt -> render it -> check the LLM mode -> check cache -> call providers -> output response
def call(
        role: str,
        prompt_name: str,
        variables: dict[str, Any],
        schema: type[T],
        *,
        brand_id: str | None = None,
        db: Session | None = None,
        settings: Settings | None = None,
) -> T:
    cfg = settings or get_settings()
    cfg.providers_for_role(role) # Validate role - weather reasoner / writer / reviewer

    if cfg.llm_mode.lower() == "mock":
        start = time.monotonic()
        path = _mock_response_path(cfg.mock_path, prompt_name, brand_id)
        try:
            if not path.exists():
                raise FileNotFoundError(f"Mock response not found: {path}")
            payload = json.loads(path.read_text(encoding="utf-8"))
            result = schema.model_validate(payload)
            latency_ms = int((time.monotonic() - start) * 1000)
            _log_call(
                db=db,
                brand_id=brand_id,
                role=role,
                provider="mock",
                model="mock",
                prompt_name=prompt_name,
                ok=True,
                latency_ms=latency_ms,
                tokens=0,
            )
            return result
        except Exception as exc:
            latency_ms = int((time.monotonic() - start) * 1000)
            _log_call(
                db=db,
                brand_id=brand_id,
                role=role,
                provider="mock",
                model="mock",
                prompt_name=prompt_name,
                ok=False,
                latency_ms=latency_ms,
                tokens=0,
                error=str(exc),
            )
            raise LLMError(f"Mock LLM call failed for '{prompt_name}': {exc}") from exc
    
    prompt_text = _render_prompt(prompt_name, variables, cfg.prompts_path)
    schema_json = schema.model_json_schema()
    providers = cfg.providers_for_role(role)
    errors: list[str] = []

    for provider in providers:
        api_key, model = cfg.provider_credentials(provider)
        if not api_key or not model:
            errors.append(f"{provider}: missing API key or model ID in .env")
            continue

        cache_file = _cache_path(Path(cfg.llm_cache_dir), provider, model, prompt_text)
        if cfg.llm_cache_enabled and cache_file.exists():
            start = time.monotonic()
            try:
                cached_data = json.loads(cache_file.read_text(encoding="utf-8"))
                result = schema.model_validate(cached_data)
                _log_call(
                    db=db,
                    brand_id=brand_id,
                    role=role,
                    provider=f"{provider}:cache",
                    model=model,
                    prompt_name=prompt_name,
                    ok=True,
                    latency_ms=int((time.monotonic() - start) * 1000),

                )
                return result
            except Exception:
                pass # ignore stale/invalid cache entry and fall through live call

        raw_text = ""
        tokens = 0
        start = time.monotonic()
        try:
            for attempt in range(2):
                try:
                    raw_text, tokens = _invoke_provider(provider, api_key, model, prompt_text, schema_json, cfg.llm_timeout_seconds)
                    break
                except Exception as exc:
                    if attempt == 0 and _is_retryable_http_error(exc):
                        time.sleep(1.5)
                        continue
                    raise
            parsed = json.loads(_extract_json_text(raw_text))
            result = schema.model_validate(parsed)
        except (json.JSONDecodeError, ValidationError) as parse_exc:
            # One repair attempt on the same provider
            repair_prompt = (
                f"{prompt_text}\n\n"
                "Your previous output failed JSON/schema validation.\n"
                f"Validation error:\n{parse_exc}\n\n"
                f"Previous output:\n{raw_text}\n\n"
                "Fix the output and return only valid JSON."

            )
            try:
                repaired_raw, repair_tokens = _invoke_provider(
                    provider, api_key, model, repair_prompt, schema_json, cfg.llm_timeout_seconds
                )
                tokens += repair_tokens
                parsed = json.loads(_extract_json_text(repaired_raw))
                result = schema.model_validate(parsed)
            except Exception as repair_exc:
                err_msg = f"{provider} ({model}): validation failed after repair: {repair_exc}"
                errors.append(err_msg)
                _log_call(
                    db=db,
                    brand_id=brand_id,
                    role=role,
                    provider=provider,
                    model=model,
                    prompt_name=prompt_name,
                    ok=False,
                    latency_ms=int((time.monotonic() - start) * 1000),
                    tokens = tokens,
                    error=err_msg
                )
                continue
        except Exception as exc:
            err_msg = f"{provider} ({model}): {exc}"
            errors.append(err_msg)
            _log_call(
                db=db,
                brand_id=brand_id,
                role=role,
                provider=provider,
                model=model,
                prompt_name=prompt_name,
                ok=False,
                latency_ms=int((time.monotonic() - start) * 1000),
                tokens=tokens,
                error=err_msg,
            )
            continue

        if cfg.llm_cache_enabled:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(result.model_dump_json(indent=2), encoding="utf-8")

        -_log_call(
            db=db,
            brand_id=brand_id,
            role=role,
            provider=provider,
            model=model,
            prompt_name=prompt_name,
            ok=True,
            latency_ms=int((time.monotonic() - start) * 1000),
            tokens=tokens,
        
        )

        return result

    raise LLMError(
        f"All LLM provider failed for role='{role}', prompt='{prompt_name}':"
        +"|".join(errors)
    )



