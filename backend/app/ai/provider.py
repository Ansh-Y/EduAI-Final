import asyncio
import json
import logging
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)


def _extract_balanced_json(text: str) -> Optional[str]:
    """Extract the first balanced JSON object or array from mixed text."""
    if not text:
        return None
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*", "", stripped, flags=re.IGNORECASE)
        stripped = re.sub(r"\s*```$", "", stripped)
        stripped = stripped.strip()

    start_obj = stripped.find("{")
    start_arr = stripped.find("[")
    candidates = [idx for idx in (start_obj, start_arr) if idx != -1]
    if not candidates:
        return None
    start = min(candidates)
    open_ch = stripped[start]
    close_ch = "}" if open_ch == "{" else "]"

    depth = 0
    in_string = False
    escape = False
    for idx in range(start, len(stripped)):
        ch = stripped[idx]
        if escape:
            escape = False
            continue
        if ch == "\\" and in_string:
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return stripped[start : idx + 1]
    return None


def parse_json_lenient(raw_text: str) -> Optional[Any]:
    """Parse JSON cleanly even with markdown wrappers or trailing commas."""
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()

    for candidate in (cleaned, _extract_balanced_json(cleaned)):
        if not candidate:
            continue
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            # Attempt trailing comma removal before retrying
            repaired = re.sub(r",\s*([}\]])", r"\1", candidate)
            try:
                return json.loads(repaired)
            except json.JSONDecodeError:
                continue
    return None


class AIProvider:
    """Unified async LLM + Embeddings provider supporting Groq API, local Ollama, and explicit local fallback."""

    def __init__(self):
        self.provider = (settings.AI_PROVIDER or "auto").lower().strip()
        self.groq_key = (settings.GROQ_API_KEY or "").strip()
        self.groq_model = settings.GROQ_MODEL
        self.ollama_url = (settings.OLLAMA_BASE_URL or "http://localhost:11434").rstrip("/")
        self.ollama_model = settings.OLLAMA_MODEL
        self.ollama_embed_model = settings.OLLAMA_EMBED_MODEL
        self.default_timeout = float(getattr(settings, "AI_TIMEOUT_SECONDS", 180.0) or 180.0)

        self._cached_ollama_models: List[str] = []
        self._cached_tags_at: float = 0.0
        self._resolved_chat_model: Optional[str] = None
        self._resolved_embed_model: Optional[str] = None

    def _reload_runtime_settings(self) -> None:
        self.provider = (settings.AI_PROVIDER or "auto").lower().strip()
        self.groq_key = (settings.GROQ_API_KEY or "").strip()
        self.groq_model = settings.GROQ_MODEL
        self.ollama_url = (settings.OLLAMA_BASE_URL or "http://localhost:11434").rstrip("/")
        self.ollama_model = settings.OLLAMA_MODEL
        self.ollama_embed_model = settings.OLLAMA_EMBED_MODEL
        self.default_timeout = float(getattr(settings, "AI_TIMEOUT_SECONDS", 180.0) or 180.0)

    async def _discover_ollama_models(self, force: bool = False) -> Tuple[bool, List[str]]:
        now = time.monotonic()
        if not force and (now - self._cached_tags_at) < 30.0 and self._cached_ollama_models:
            return True, self._cached_ollama_models
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(f"{self.ollama_url}/api/tags")
                if resp.status_code == 200:
                    models = [
                        m.get("name", "")
                        for m in resp.json().get("models", [])
                        if m.get("name")
                    ]
                    self._cached_ollama_models = models
                    self._cached_tags_at = now
                    return True, models
        except Exception as exc:
            logger.debug("Ollama discovery failed: %s", exc)
        return False, []

    async def resolve_ollama_chat_model(self) -> Optional[str]:
        reachable, models = await self._discover_ollama_models()
        if not reachable or not models:
            return None
        configured = self.ollama_model
        if configured in models:
            self._resolved_chat_model = configured
            return configured
        # Match prefix e.g. 'llama3.2' -> 'llama3.2:latest'
        for m in models:
            if m.split(":")[0] == configured.split(":")[0] and "embed" not in m.lower():
                self._resolved_chat_model = m
                return m
        # Pick best available chat model (prefer llama/qwen/mistral/gemma, skip embed models)
        chat_candidates = [m for m in models if "embed" not in m.lower()]
        if chat_candidates:
            self._resolved_chat_model = chat_candidates[0]
            return chat_candidates[0]
        return None

    async def resolve_ollama_embed_model(self) -> Optional[str]:
        reachable, models = await self._discover_ollama_models()
        if not reachable or not models:
            return None
        configured = self.ollama_embed_model
        if configured in models:
            self._resolved_embed_model = configured
            return configured
        for m in models:
            if "embed" in m.lower() or m.split(":")[0] == configured.split(":")[0]:
                self._resolved_embed_model = m
                return m
        return None

    async def check_health(self) -> Dict[str, Any]:
        self._reload_runtime_settings()
        ollama_ok, models = await self._discover_ollama_models(force=True)
        resolved_chat = await self.resolve_ollama_chat_model() if ollama_ok else None
        resolved_embed = await self.resolve_ollama_embed_model() if ollama_ok else None
        groq_configured = bool(self.groq_key)

        active_provider = "local_fallback"
        if self.provider != "local":
            if groq_configured and self.provider in ("auto", "groq"):
                active_provider = f"groq ({self.groq_model})"
            elif ollama_ok and resolved_chat:
                active_provider = f"ollama ({resolved_chat})"

        return {
            "configured_mode": self.provider,
            "active_provider": active_provider,
            "groq_configured": groq_configured,
            "groq_model": self.groq_model,
            "ollama_reachable": ollama_ok,
            "ollama_url": self.ollama_url,
            "ollama_models": models,
            "resolved_chat_model": resolved_chat,
            "resolved_embed_model": resolved_embed,
            "embeddings_available": bool(ollama_ok and resolved_embed),
        }

    async def _call_groq(
        self,
        prompt: str,
        system_prompt: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool = False,
        timeout: float = 45.0,
    ) -> Tuple[Optional[str], Optional[str]]:
        if not self.groq_key:
            return None, "GROQ_API_KEY not configured"

        headers = {
            "Authorization": f"Bearer {self.groq_key}",
            "Content-Type": "application/json",
        }
        payload: Dict[str, Any] = {
            "model": self.groq_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        last_err = None
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    resp = await client.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        content = data["choices"][0]["message"]["content"]
                        return content, None
                    if resp.status_code == 400 and json_mode and "response_format" in payload:
                        payload.pop("response_format", None)
                        continue
                    if resp.status_code == 429 and attempt == 0:
                        await asyncio.sleep(1.5)
                        continue
                    last_err = f"Groq HTTP {resp.status_code}: {resp.text[:200]}"
            except Exception as exc:
                last_err = f"Groq request error: {exc}"
                if attempt == 0:
                    await asyncio.sleep(0.5)
        return None, last_err

    async def _call_ollama(
        self,
        prompt: str,
        system_prompt: str,
        temperature: float,
        max_tokens: int,
        json_mode: bool = False,
        timeout: Optional[float] = None,
    ) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        model_name = await self.resolve_ollama_chat_model()
        if not model_name:
            is_cloud_host = bool(os.getenv("RENDER") or os.getenv("VERCEL"))
            if is_cloud_host and self.ollama_url.startswith(("http://localhost", "http://127.0.0.1")) and not self.groq_key:
                return None, None, "Cloud LLM key (GROQ_API_KEY) not configured on host; using local course-grounded deterministic fallback."
            return None, None, f"Ollama unreachable or no chat model available at {self.ollama_url}"

        effective_timeout = float(timeout or self.default_timeout)
        payload: Dict[str, Any] = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "keep_alive": "15m",
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "num_ctx": 4096,
            },
        }
        if json_mode:
            payload["format"] = "json"

        last_err = None
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=effective_timeout) as client:
                    resp = await client.post(f"{self.ollama_url}/api/chat", json=payload)
                    if resp.status_code == 200:
                        content = resp.json().get("message", {}).get("content", "")
                        if content:
                            return content, model_name, None
                        last_err = "Ollama returned empty content"
                    else:
                        last_err = f"Ollama HTTP {resp.status_code}: {resp.text[:200]}"
            except httpx.TimeoutException:
                last_err = f"Ollama timed out after {effective_timeout}s ({model_name})"
                break  # Avoid double-waiting on a timed-out local LLM inference call
            except Exception as exc:
                last_err = f"Ollama error: {exc}"
            if attempt == 0:
                await asyncio.sleep(0.5)
        return None, model_name, last_err

    async def generate_text_with_meta(
        self,
        prompt: str,
        system_prompt: str = "You are EduAI, an expert university professor and adaptive learning assistant.",
        temperature: float = 0.35,
        max_tokens: int = 2048,
        timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        self._reload_runtime_settings()
        t0 = time.perf_counter()
        errors: List[str] = []

        if self.provider == "local":
            return {
                "text": "",
                "provider": None,
                "model": None,
                "latency_ms": 0,
                "error": "AI_PROVIDER is set to local fallback mode",
            }

        # 1. Try Groq if allowed and key present
        if self.provider in ("auto", "groq") and self.groq_key:
            text, err = await self._call_groq(
                prompt, system_prompt, temperature, max_tokens, json_mode=False
            )
            if text:
                return {
                    "text": text.strip(),
                    "provider": "groq",
                    "model": self.groq_model,
                    "latency_ms": int((time.perf_counter() - t0) * 1000),
                    "error": None,
                }
            if err:
                errors.append(err)

        # 2. Try Ollama
        if self.provider in ("auto", "groq", "ollama"):
            text, model_name, err = await self._call_ollama(
                prompt, system_prompt, temperature, max_tokens, json_mode=False, timeout=timeout
            )
            if text:
                return {
                    "text": text.strip(),
                    "provider": "ollama",
                    "model": model_name,
                    "latency_ms": int((time.perf_counter() - t0) * 1000),
                    "error": None,
                }
            if err:
                errors.append(err)

        return {
            "text": "",
            "provider": None,
            "model": None,
            "latency_ms": int((time.perf_counter() - t0) * 1000),
            "error": "; ".join(errors) if errors else "No AI provider available",
        }

    async def generate_text(
        self,
        prompt: str,
        system_prompt: str = "You are EduAI, an expert university professor and adaptive learning assistant.",
    ) -> str:
        res = await self.generate_text_with_meta(prompt=prompt, system_prompt=system_prompt)
        return res["text"]

    async def generate_json_with_meta(
        self,
        prompt: str,
        system_prompt: str,
        temperature: float = 0.25,
        max_tokens: int = 3072,
        timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        self._reload_runtime_settings()
        t0 = time.perf_counter()
        errors: List[str] = []

        if self.provider == "local":
            return {
                "data": None,
                "provider": None,
                "model": None,
                "latency_ms": 0,
                "error": "AI_PROVIDER is set to local fallback mode",
            }

        strict_sys = (
            f"{system_prompt.strip()}\n"
            "CRITICAL OUTPUT RULE: Return strictly valid JSON matching the requested schema. "
            "Do not output prose outside JSON, markdown code fences, or comments."
        )

        # 1. Try Groq
        if self.provider in ("auto", "groq") and self.groq_key:
            raw, err = await self._call_groq(
                prompt, strict_sys, temperature, max_tokens, json_mode=True
            )
            if raw:
                parsed = parse_json_lenient(raw)
                if isinstance(parsed, dict):
                    return {
                        "data": parsed,
                        "provider": "groq",
                        "model": self.groq_model,
                        "latency_ms": int((time.perf_counter() - t0) * 1000),
                        "error": None,
                    }
                errors.append("Groq returned invalid JSON structure")
            elif err:
                errors.append(err)

        # 2. Try Ollama with format=json + optional single repair attempt
        if self.provider in ("auto", "groq", "ollama"):
            raw, model_name, err = await self._call_ollama(
                prompt, strict_sys, temperature, max_tokens, json_mode=True, timeout=timeout
            )
            if raw:
                parsed = parse_json_lenient(raw)
                if isinstance(parsed, dict):
                    return {
                        "data": parsed,
                        "provider": "ollama",
                        "model": model_name,
                        "latency_ms": int((time.perf_counter() - t0) * 1000),
                        "error": None,
                    }
                # Single targeted JSON repair call
                repair_prompt = (
                    "Fix this malformed text into valid RFC 8259 JSON without omitting data:\n\n"
                    f"{raw[:3500]}"
                )
                repaired_raw, _, _ = await self._call_ollama(
                    repair_prompt,
                    "Repair JSON strictly. Return only a single valid JSON object.",
                    0.1,
                    max_tokens,
                    json_mode=True,
                    timeout=60.0,
                )
                repaired_parsed = parse_json_lenient(repaired_raw or "")
                if isinstance(repaired_parsed, dict):
                    return {
                        "data": repaired_parsed,
                        "provider": "ollama",
                        "model": model_name,
                        "latency_ms": int((time.perf_counter() - t0) * 1000),
                        "error": None,
                    }
                errors.append(f"Ollama ({model_name}) returned invalid JSON")
            elif err:
                errors.append(err)

        return {
            "data": None,
            "provider": None,
            "model": None,
            "latency_ms": int((time.perf_counter() - t0) * 1000),
            "error": "; ".join(errors) if errors else "No AI provider available",
        }

    async def generate_json(self, prompt: str, system_prompt: str) -> Optional[Dict[str, Any]]:
        res = await self.generate_json_with_meta(prompt=prompt, system_prompt=system_prompt)
        return res["data"]

    async def embed_texts(self, texts: List[str], timeout: float = 25.0) -> Optional[List[List[float]]]:
        """Generate dense semantic embeddings via Ollama embed model if available."""
        self._reload_runtime_settings()
        if self.provider == "local" or not texts:
            return None
        embed_model = await self.resolve_ollama_embed_model()
        if not embed_model:
            return None

        cleaned_texts = [t[:2000] for t in texts]
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                # Try newer batch /api/embed endpoint first
                resp = await client.post(
                    f"{self.ollama_url}/api/embed",
                    json={"model": embed_model, "input": cleaned_texts},
                )
                if resp.status_code == 200:
                    vecs = resp.json().get("embeddings")
                    if isinstance(vecs, list) and len(vecs) == len(cleaned_texts):
                        return vecs

                # Fallback to /api/embeddings sequentially
                vectors: List[List[float]] = []
                for item in cleaned_texts:
                    r2 = await client.post(
                        f"{self.ollama_url}/api/embeddings",
                        json={"model": embed_model, "prompt": item},
                    )
                    if r2.status_code != 200:
                        return None
                    emb = r2.json().get("embedding")
                    if not isinstance(emb, list) or not emb:
                        return None
                    vectors.append(emb)
                return vectors
        except Exception as exc:
            logger.debug("Embedding generation skipped: %s", exc)
            return None


ai_provider = AIProvider()
