"""OpenAI-compatible LLM client with token tracking.

Targets any chat-completions endpoint that speaks the OpenAI v1 protocol —
Xiaomi MiMo (`platform.xiaomimimo.com/v1`), DeepSeek, OpenAI, Together,
OpenRouter, vLLM, llama.cpp server. Swap LLM_BASE_URL + LLM_MODEL in `.env`.
"""

from __future__ import annotations

import json
import time
from typing import Any

from openai import OpenAI

from .config import Config
from .tracker import Tracker


class LLMClient:
    """Thin wrapper around the OpenAI Python SDK that also records every
    call into the tracker DB so token usage is fully auditable."""

    def __init__(self, cfg: Config | None = None, tracker: Tracker | None = None) -> None:
        self.cfg = cfg or Config.load()
        self.tracker = tracker or Tracker(self.cfg.tracker_db)
        self.client = OpenAI(
            api_key=self.cfg.llm_api_key or "sk-no-key-needed",
            base_url=self.cfg.llm_base_url,
        )

    def chat(
        self,
        agent: str,
        messages: list[dict[str, str]],
        seed: str = "",
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 1500,
    ) -> dict[str, Any]:
        """Send a chat completion. Returns dict with `content`, `usage`, `raw`."""
        t0 = time.time()
        kwargs: dict[str, Any] = {
            "model": self.cfg.llm_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        resp = self.client.chat.completions.create(**kwargs)
        duration_ms = int((time.time() - t0) * 1000)

        content = resp.choices[0].message.content or ""
        usage = getattr(resp, "usage", None)
        prompt_t = int(getattr(usage, "prompt_tokens", 0) or 0)
        completion_t = int(getattr(usage, "completion_tokens", 0) or 0)
        total_t = int(getattr(usage, "total_tokens", 0) or (prompt_t + completion_t))

        self.tracker.record_call(
            agent=agent,
            model=self.cfg.llm_model,
            prompt_tokens=prompt_t,
            completion_tokens=completion_t,
            total_tokens=total_t,
            duration_ms=duration_ms,
            seed=seed,
        )

        return {
            "content": content,
            "prompt_tokens": prompt_t,
            "completion_tokens": completion_t,
            "total_tokens": total_t,
            "duration_ms": duration_ms,
        }

    @staticmethod
    def parse_json(content: str) -> dict[str, Any]:
        """Best-effort JSON extraction. Models occasionally wrap output in
        ```json fences``` even when asked not to — strip those before parsing."""
        s = content.strip()
        if s.startswith("```"):
            s = s.strip("`")
            # drop the optional 'json' language tag
            if s.lower().startswith("json"):
                s = s[4:]
            s = s.strip()
        # If extra prose sits around the JSON, slice between the first { and last }.
        if not s.startswith("{"):
            i = s.find("{")
            j = s.rfind("}")
            if i >= 0 and j > i:
                s = s[i : j + 1]
        return json.loads(s)
