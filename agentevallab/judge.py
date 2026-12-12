"""LLM as judge for free text fields.

Exact match is too strict for fields like a key message: "Relief from week 2"
and "Paincure works from the second week" can mean the same thing. The judge
asks Claude whether two values are equivalent, and falls back to exact match
for structured fields. Judge calls are cached so reruns are free and stable.
"""

from __future__ import annotations

import os

from .core import Matcher, normalise

JUDGE_PROMPT = """You are grading an AI agent's output against a reference.
Field: {field}
Reference: {expected}
Agent output: {predicted}

Do they state the same fact, with no extra or missing claims that matter?
Answer with exactly one word: MATCH or MISMATCH."""


def claude_judge(free_text_fields: set[str], client=None, model: str | None = None) -> Matcher:
    if client is None:
        import anthropic  # optional dependency
        client = anthropic.Anthropic()
    model = model or os.environ.get("AGENTEVAL_JUDGE_MODEL", "claude-haiku-5-5")
    cache: dict[tuple[str, str, str], bool] = {}

    def match(field_name: str, expected: str, predicted: str) -> bool:
        if normalise(expected) == normalise(predicted):
            return True
        if field_name not in free_text_fields:
            return False
        key = (field_name, expected, predicted)
        if key not in cache:
            msg = client.messages.create(
                model=model, max_tokens=5,
                messages=[{"role": "user", "content": JUDGE_PROMPT.format(
                    field=field_name, expected=expected, predicted=predicted)}],
            )
            text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip().upper()
            cache[key] = text.startswith("MATCH")
        return cache[key]

    return match
