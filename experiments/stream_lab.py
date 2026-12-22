"""Streaming transport for the frozen Flash requests. No generation parameter changes."""

import json
import threading
import time

import requests

from rtl_opt_agent.llm_client import LLMResponse


class StreamClient:
    def __init__(self, cfg):
        self.cfg = cfg
        self.local = threading.local()

    def chat(
        self, messages, model, temperature, max_tokens, enable_thinking=False, retries=0
    ):
        assert not retries and not enable_thinking
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "thinking": {"type": "disabled"},
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if not hasattr(self.local, "session"):
            self.local.session = requests.Session()
        headers = {
            "Authorization": f"Bearer {self.cfg.llm_api_key}",
            "Accept": "text/event-stream",
        }
        start = time.monotonic()
        parts = []
        usage = None
        finish = False
        try:
            with self.local.session.post(
                "https://api.deepseek.com/chat/completions",
                json=payload,
                headers=headers,
                timeout=(12, self.cfg.llm_timeout),
                stream=True,
                allow_redirects=False,
            ) as res:
                if res.status_code != 200:
                    error = (
                        "rejected"
                        if res.status_code in {400, 401, 402, 403, 404, 422}
                        else "network"
                    )
                    raise RuntimeError(f"{error} HTTP {res.status_code}")
                for raw in res.iter_lines():
                    if not raw.startswith(b"data:"):
                        continue
                    value = raw[5:].strip()
                    if value == b"[DONE]":
                        continue
                    packet = json.loads(value)
                    if packet.get("model", model) != model:
                        raise RuntimeError("rejected unexpected model")
                    if packet.get("usage"):
                        usage = packet["usage"]
                    for item in packet.get("choices", []):
                        parts.append(item.get("delta", {}).get("content") or "")
                        finish = finish or bool(item.get("finish_reason"))
        except (OSError, ValueError, requests.RequestException) as exc:
            raise RuntimeError(type(exc).__name__) from None
        if not usage or not finish:
            raise RuntimeError("incomplete stream")
        return LLMResponse(
            "".join(parts),
            "",
            model,
            usage["prompt_tokens"],
            usage["completion_tokens"],
            usage["total_tokens"],
            time.monotonic() - start,
        )
