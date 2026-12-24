"""DeepSeek OpenAI-compatible LLM client with token telemetry & thinking control."""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Optional

from .config import AppConfig


@dataclass
class LLMResponse:
    content: str
    reasoning_content: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    elapsed_s: float
    calls: int = 1


class GenerationUnavailable(RuntimeError):
    """No usable model response after transport retries."""


class DeepSeekClient:
    """Zero-overhead OpenAI-compatible HTTP client tuned for DeepSeek MaaS endpoints."""

    def __init__(self, cfg: AppConfig) -> None:
        self.cfg = cfg
        self._billing_blocked = False

    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        enable_thinking: bool = False,
        reasoning_effort: str = "low",
        temperature: float = 0.15,
        max_tokens: int = 4096,
        retries: int = 2,
    ) -> LLMResponse:
        if self._billing_blocked:
            raise GenerationUnavailable("Billing unavailable for this client")
        chosen_model = model or self.cfg.llm_model_fast
        url = self.cfg.llm_base_url.rstrip("/") + "/chat/completions"

        payload: Dict[str, object] = {
            "model": chosen_model,
            "messages": messages,
            "max_tokens": max_tokens,
        }
        if enable_thinking:
            payload["enable_thinking"] = True
            if reasoning_effort:
                payload["reasoning_effort"] = reasoning_effort
        else:
            payload["enable_thinking"] = False
            payload["temperature"] = temperature

        headers = {
            "Authorization": f"Bearer {self.cfg.llm_api_key}",
            "Content-Type": "application/json",
        }

        last_err: Optional[Exception] = None
        for attempt in range(retries + 1):
            t0 = time.perf_counter()
            try:
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=self.cfg.llm_timeout) as resp:
                    raw = json.loads(resp.read().decode("utf-8"))
                elapsed = time.perf_counter() - t0
                msg = raw["choices"][0]["message"]
                usage = raw.get("usage", {}) or {}
                return LLMResponse(
                    content=(msg.get("content") or "").strip(),
                    reasoning_content=(msg.get("reasoning_content") or "").strip(),
                    model=raw.get("model") or chosen_model,
                    prompt_tokens=int(usage.get("prompt_tokens", 0)),
                    completion_tokens=int(usage.get("completion_tokens", 0)),
                    total_tokens=int(usage.get("total_tokens", 0)),
                    elapsed_s=elapsed,
                )
            except urllib.error.HTTPError as e:
                body = ""
                try:
                    body = e.read().decode("utf-8", errors="replace")[:300]
                except Exception:
                    pass
                if "Arrearage" in body or e.code == 402:
                    self._billing_blocked = True
                if self._billing_blocked or e.code in (401, 403):
                    last_err = RuntimeError(f"HTTP {e.code}: {body}")
                    break
                # Fallback if endpoint rejects enable_thinking/reasoning_effort on some model
                if e.code == 400 and ("reasoning_effort" in payload or "enable_thinking" in payload):
                    payload.pop("reasoning_effort", None)
                    payload.pop("enable_thinking", None)
                    last_err = RuntimeError(f"HTTP 400: {body}")
                    continue
                last_err = RuntimeError(f"HTTP {e.code}: {body}")
                if attempt < retries:
                    time.sleep(1.5 * (attempt + 1))
            except Exception as e:
                last_err = e
                if attempt < retries:
                    time.sleep(1.5 * (attempt + 1))
        raise GenerationUnavailable(f"LLM API call failed after retries: {last_err}")


def extract_verilog_and_note(text: str, top_module: str = "") -> tuple[str, str]:
    """Extract the final Verilog code block and a concise optimization rationale."""
    blocks = re.findall(r"```(?:verilog|systemverilog|sv|v)?\s*\n(.*?)```", text, re.S | re.I)
    if blocks:
        # Prefer the last block containing the top module declaration
        chosen = blocks[-1].strip()
        if top_module:
            pat = re.compile(r"\bmodule\s+" + re.escape(top_module) + r"\b")
            for blk in reversed(blocks):
                if pat.search(blk):
                    chosen = blk.strip()
                    break
        # Extract brief note outside code blocks, or from // OPT_PLAN comments inside code
        outside = re.sub(r"```.*?```", "", text, flags=re.S).strip()
        note_lines = [ln.strip() for ln in outside.splitlines() if ln.strip()]
        if not note_lines:
            note_lines = [
                ln.strip().lstrip("/").strip()
                for ln in chosen.splitlines()[:6]
                if ln.strip().startswith("//")
            ]
        note = " ".join(note_lines)[:260]
        return chosen, note
    return text.strip(), ""
