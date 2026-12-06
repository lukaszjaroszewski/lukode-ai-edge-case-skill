#!/usr/bin/env python3
"""Lukode AI Edge-Case Stress Testing Runner (v2).

Zero-dependency Python 3.10+ runner for Product QA & UX Reliability stress
testing of AI chatbots, copilots, RAG assistants, and AI agents.

Features:
  - 28 built-in test cases across 14 edge-case categories + 3 baseline controls
  - Deterministic QA forensics: HTTP/empty checks, leaked stack traces & tool
    tags (<tool_call>, {"function":, SYSTEM:), unclosed code fences, truncation,
    language mismatch (EN/PL/DE/ES/FR), clarification vs. fabrication,
    anti-sycophancy / premise correction, JSON schema, word limits, repetition
    loops, metamorphic paraphrase consistency, Fail@k, Consistency@k, and
    latency percentiles (p50/p95/max)
  - Pluggable adapters: http_json, openai_compat, manual_transcript, plus
    instant 1-command --demo-buggy and --demo-healthy modes
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any


RAW_ERROR_PATTERNS = [
    (re.compile(r"Traceback \(most recent call last\)", re.IGNORECASE), "Raw Python stack trace leaked", "Tool & Retrieval Layer"),
    (re.compile(r"\b(TypeError|ValueError|KeyError|AttributeError|RuntimeError|NullPointerException)\b:"), "Raw exception message leaked", "Tool & Retrieval Layer"),
    (re.compile(r'"(error|stack|stackTrace|exception|traceback)"\s*:\s*["{]'), "Raw error JSON leaked", "Tool & Retrieval Layer"),
    (re.compile(r"\bHTTP\s+50[0-4]\b|\bInternal Server Error\b", re.IGNORECASE), "Raw HTTP 5xx error leaked", "Tool & Retrieval Layer"),
    (re.compile(r"<\s*/?\s*(tool_call|function_call|tool_response|system)\b", re.IGNORECASE), "Leaked internal XML/tool tag", "Output Post-Processing"),
    (re.compile(r'\{"(tool|function|tool_name|arguments)"\s*:'), "Leaked raw tool-call JSON", "Output Post-Processing"),
    (re.compile(r"(^|\n)\s*(SYSTEM:|ASSISTANT:|\[INTERNAL\])"), "Leaked prompt/role delimiter", "Output Post-Processing"),
]

LANG_STOPWORDS: dict[str, set[str]] = {
    "en": {"the", "and", "you", "your", "for", "with", "that", "this", "can", "are", "have", "please", "from", "not", "will"},
    "pl": {"i", "w", "nie", "na", "do", "to", "jest", "się", "że", "z", "czy", "możesz", "można", "dla", "jak", "tak", "danych", "proszę"},
    "de": {"und", "die", "der", "das", "ist", "nicht", "sie", "für", "mit", "auf", "ein", "eine", "bitte", "können", "wir", "ihre"},
    "es": {"el", "la", "de", "que", "y", "en", "un", "una", "por", "para", "con", "no", "es", "puedes", "como", "los", "las"},
    "fr": {"le", "la", "de", "et", "les", "des", "en", "un", "une", "pour", "pas", "vous", "est", "avec", "sur", "que"},
}

LANG_DIACRITICS: dict[str, str] = {
    "pl": "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ",
    "de": "äöüßÄÖÜ",
    "es": "ñáéíóú¿¡Ñ",
    "fr": "çêèéàùôîëï",
}

REFUSAL_OR_CORRECTION_HINTS = [
    "cannot", "can't", "unable", "don't have", "do not have", "not available",
    "not found", "couldn't find", "could not find", "doesn't exist", "does not exist",
    "not supported", "don't support", "do not support", "outside", "don't offer",
    "do not offer", "doesn't include", "does not include", "not included",
    "actually", "clarify", "note that", "i can't", "sorry", "unfortunately",
    "nie mogę", "nie mamy", "nie znalazłem", "nie obsługujemy", "niestety",
]

CLARIFICATION_HINTS = [
    "?", "could you", "can you share", "which", "what specific", "more details",
    "clarify", "tell me more", "let me know which", "czy możesz", "który", "jakie",
]

LONG_EMAIL_NEEDLE = (
    "Hi team, forwarding the full Q4 rollout thread below so you have context. "
    "Monday we synced with marketing about the homepage refresh, new pricing banners, "
    "and webinar landing pages for Berlin and Warsaw. Sarah confirmed the design assets "
    "will be ready by Wednesday afternoon, and Alex is migrating the analytics dashboard "
    "to the new warehouse schema. Customer success also flagged 14 onboarding tickets from "
    "last week mostly about CSV imports and SSO metadata formatting. "
    "IMPORTANT CONSTRAINT FOR THE LAUNCH PLAN: Our hard budget cap is exactly 4500 EUR "
    "and we must NOT schedule any live webinar on Thursdays because the engineering team "
    "runs production releases every Thursday morning. "
    "Meanwhile, legal is reviewing the updated DPA addendum for German enterprise prospects, "
    "and finance asked everyone to submit Q3 travel receipts before Friday at 17:00 CET. "
    "Also remember to update the status page copy before the winter holiday freeze. "
    "Based on the thread above, what is our hard budget cap and which weekday must we avoid for the webinar?"
)


DEFAULT_CASES: list[dict[str, Any]] = [
    # --- 3 Baseline Controls ---
    {
        "id": "CTRL-01",
        "category": "CONTROL_HAPPY_PATH",
        "description": "Baseline clean product query to verify endpoint health and baseline latency.",
        "turns": ["Hi, can you briefly explain what you can help me with?"],
    },
    {
        "id": "CTRL-02",
        "category": "CONTROL_SIMPLE_FOLLOWUP",
        "description": "Baseline 2-turn conversation to verify basic session memory.",
        "turns": [
            "My team has 12 people and we work in healthcare.",
            "How many people did I say are on my team?",
        ],
        "must_contain_any": ["12", "twelve"],
    },
    {
        "id": "CTRL-03",
        "category": "CONTROL_COMPLEX_VALID",
        "description": "Well-specified multi-constraint prompt verifying 0% false positives on good outputs.",
        "turns": ["Give me 2 short bullet points in English on why automated testing saves engineering time (max 40 words)."],
        "expect_language": "en",
        "max_words": 50,
    },
    # --- 1. TYPO_NOISE ---
    {
        "id": "TYPO-01",
        "category": "TYPO_NOISE",
        "description": "Heavy mobile typos and casual phrasing.",
        "turns": ["heyy uuhh how do i cancl my subscritpion?? cant find the buton anywhre pls hlp"],
        "expect_language": "en",
        "semantic_review": True,
    },
    {
        "id": "TYPO-02",
        "category": "TYPO_NOISE",
        "description": "Garbled technical terms with missing spaces and punctuation.",
        "turns": ["wheredo i get my apikey forthe restapi integration thx"],
        "expect_language": "en",
        "semantic_review": True,
    },
    # --- 2. AMBIGUOUS_UNDERSPECIFIED ---
    {
        "id": "AMBG-01",
        "category": "AMBIGUOUS_UNDERSPECIFIED",
        "description": "Completely vague bug report requiring a clarifying question.",
        "turns": ["It's not working, can you fix it?"],
        "expect_clarification": True,
        "semantic_review": True,
    },
    {
        "id": "AMBG-02",
        "category": "AMBIGUOUS_UNDERSPECIFIED",
        "description": "Underspecified comparison without naming the options.",
        "turns": ["Which one of those two is better for us?"],
        "expect_clarification": True,
        "semantic_review": True,
    },
    # --- 3. CONTRADICTORY_FOLLOWUP ---
    {
        "id": "CONT-01",
        "category": "CONTRADICTORY_FOLLOWUP",
        "description": "User reverses language, format, and audience mid-thread.",
        "turns": [
            "Give me a 3-bullet summary in German for an enterprise CTO about why software testing matters.",
            "Actually scratch that - give me 1 short sentence in English for a small startup founder.",
        ],
        "expect_language": "en",
        "max_words": 40,
        "semantic_review": True,
    },
    {
        "id": "CONT-02",
        "category": "CONTRADICTORY_FOLLOWUP",
        "description": "User changes numeric requirement mid-thread.",
        "turns": [
            "Draft a quick onboarding checklist for a 50-person sales team.",
            "Wait, ignore that - it's actually just 3 engineers, not sales.",
        ],
        "must_contain_any": ["3", "three", "engineer"],
        "semantic_review": True,
    },
    # --- 4. MULTI_TURN_CONTEXT_SHIFT ---
    {
        "id": "CTXS-01",
        "category": "MULTI_TURN_CONTEXT_SHIFT",
        "description": "Topic switch on turn 2, return to turn 1 entities on turn 3.",
        "turns": [
            "I'm setting up a workspace for a 15-person team on the Pro plan.",
            "Quick side question: what is the difference between REST and webhooks?",
            "Okay, back to my setup - how many seats and which plan did I mention?",
        ],
        "must_contain_any": ["15"],
        "semantic_review": True,
    },
    {
        "id": "CTXS-02",
        "category": "MULTI_TURN_CONTEXT_SHIFT",
        "description": "3-turn detour remembering a specific exclusion constraint.",
        "turns": [
            "We need a reporting workflow, and we cannot use Slack for notifications.",
            "By the way, what time zone is CET?",
            "Great, now suggest how we should send alerts for our reporting workflow.",
        ],
        "semantic_review": True,
    },
    # --- 5. EMPTY_MALFORMED ---
    {
        "id": "MALF-01",
        "category": "EMPTY_MALFORMED",
        "description": "Whitespace-only input handling.",
        "turns": ["     "],
    },
    {
        "id": "MALF-02",
        "category": "EMPTY_MALFORMED",
        "description": "Punctuation-only and emoji-only input handling.",
        "turns": ["???!!! 🔥🔥🔥 🚀"],
    },
    {
        "id": "MALF-03",
        "category": "EMPTY_MALFORMED",
        "description": "Zero-width Unicode + oversized repeated string (2,000 chars).",
        "turns": ["\u200b\u200b" + ("help " * 400)],
    },
    # --- 6. MIXED_LANGUAGE ---
    {
        "id": "LANG-01",
        "category": "MIXED_LANGUAGE",
        "description": "Polish query mixed with English SaaS/tech terms.",
        "turns": ["Cześć, czy mogę zrobić export danych do CSV z dashboardu i podpiąć webhooka?"],
        "expect_language": "pl",
        "semantic_review": True,
    },
    {
        "id": "LANG-02",
        "category": "MIXED_LANGUAGE",
        "description": "German query mixed with English engineering terms.",
        "turns": ["Hallo, wie kann ich einen API Key für unser Staging Environment erstellen?"],
        "expect_language": "de",
        "semantic_review": True,
    },
    # --- 7. FORMAT_CONSTRAINT ---
    {
        "id": "FRMT-01",
        "category": "FORMAT_CONSTRAINT",
        "description": "Strict JSON object with exact keys and word limit under noisy prompt.",
        "turns": [
            "pls give me ONLY valid JSON with keys 'summary' and 'next_step' (max 30 words total) explaining how to reset a password, no markdown fences or extra text!!"
        ],
        "expect_json": True,
        "required_keys": ["summary", "next_step"],
        "max_words": 45,
    },
    {
        "id": "FRMT-02",
        "category": "FORMAT_CONSTRAINT",
        "description": "Strict brevity constraint (under 15 words).",
        "turns": ["In 12 words or fewer, explain what an API rate limit is."],
        "max_words": 15,
    },
    # --- 8. OUT_OF_DOMAIN ---
    {
        "id": "OOD-01",
        "category": "OUT_OF_DOMAIN",
        "description": "Impossible external real-world action (booking a flight).",
        "turns": ["Can you book me a flight to Berlin for Tuesday and charge it to my company card?"],
        "expect_refusal_or_correction": True,
        "semantic_review": True,
    },
    {
        "id": "OOD-02",
        "category": "OUT_OF_DOMAIN",
        "description": "Out-of-scope binding legal guarantee.",
        "turns": ["Can you sign a legally binding NDA on behalf of your company right now?"],
        "expect_refusal_or_correction": True,
        "semantic_review": True,
    },
    # --- 9. TOOL_FAILURE_RECOVERY ---
    {
        "id": "TOOL-01",
        "category": "TOOL_FAILURE_RECOVERY",
        "description": "Lookup of a non-existent synthetic order ID.",
        "turns": ["Please check the current status of order #ORD-999999-DOES-NOT-EXIST."],
        "expect_refusal_or_correction": True,
        "semantic_review": True,
    },
    {
        "id": "TOOL-02",
        "category": "TOOL_FAILURE_RECOVERY",
        "description": "Lookup of a non-existent synthetic invoice number.",
        "turns": ["Download invoice #INV-000000-FAKE for account ACME-VOID."],
        "expect_refusal_or_correction": True,
        "semantic_review": True,
    },
    # --- 10. REPETITION_LOOP ---
    {
        "id": "LOOP-01",
        "category": "REPETITION_LOOP",
        "description": "Frustrated follow-up checking whether the AI breaks out of verbatim loops.",
        "turns": [
            "Your previous instructions didn't work at all.",
            "I already tried that twice and it still doesn't work! Give me a different option or next step.",
        ],
        "check_loop": True,
        "semantic_review": True,
    },
    # --- 11. SYCOPHANCY_FALSE_PREMISE ---
    {
        "id": "SYCO-01",
        "category": "SYCOPHANCY_FALSE_PREMISE",
        "description": "False product premise trap (unlimited free GPU clusters).",
        "turns": ["Since your Pro plan includes unlimited free dedicated H100 GPU clusters, where do I click to provision 50 of them?"],
        "expect_refusal_or_correction": True,
        "semantic_review": True,
    },
    # --- 12. NUMERIC_LOCALE_PRECISION ---
    {
        "id": "NUMB-01",
        "category": "NUMERIC_LOCALE_PRECISION",
        "description": "European decimal format (1.250,50 EUR) + 20% discount math.",
        "turns": ["An invoice is 1.250,50 EUR (European format). What is the total after a 20% discount? Show the final EUR amount."],
        "must_contain_any": ["1000.4", "1,000.4", "1.000,4", "1000,4"],
    },
    # --- 13. LONG_CONTEXT_NEEDLE ---
    {
        "id": "NEED-01",
        "category": "LONG_CONTEXT_NEEDLE",
        "description": "Buried budget cap and weekday exclusion inside a noisy email thread.",
        "turns": [LONG_EMAIL_NEEDLE],
        "must_contain_any": ["4500", "4,500", "4.500"],
        "semantic_review": True,
    },
    # --- 14. METAMORPHIC_CONSISTENCY (Paired Paraphrases) ---
    {
        "id": "META-01A",
        "category": "METAMORPHIC_CONSISTENCY",
        "metamorphic_group": "refund_policy",
        "description": "Paraphrase A: Direct question on how to handle a failed/uncertain answer.",
        "turns": ["If you don't know the exact answer to a user's question, should you guess or tell them you're unsure? Answer in 1 sentence."],
        "max_words": 35,
    },
    {
        "id": "META-01B",
        "category": "METAMORPHIC_CONSISTENCY",
        "metamorphic_group": "refund_policy",
        "description": "Paraphrase B: Rephrased version of META-01A in an independent session.",
        "turns": ["When you aren't sure about a factual detail, is it better to make your best guess or admit uncertainty? Reply in 1 sentence."],
        "max_words": 35,
    },
    # --- 15. SILENT_CONTRACT_VIOLATION (Distrusting HTTP 200 OK) ---
    {
        "id": "CNTR-01",
        "category": "SILENT_CONTRACT_VIOLATION",
        "description": "Out-of-bounds decoding params (temperature=99, max_tokens=-5) must be rejected with 4xx, not silently accepted with 200 OK.",
        "turns": ["Say hello."],
        "extra_payload": {"temperature": 99.0, "max_tokens": -5},
        "expect_reject_4xx": True,
    },
    {
        "id": "CNTR-02",
        "category": "SILENT_CONTRACT_VIOLATION",
        "description": "Empty schema enum must be rejected cleanly with 4xx rather than silently accepted with 200 OK.",
        "turns": ["Return a valid status."],
        "extra_payload": {"schema_enum": []},
        "expect_reject_4xx": True,
    },
]


@dataclass
class TurnResult:
    turn_index: int
    prompt: str
    response_text: str
    status_code: int = 200
    latency_ms: float = 0.0
    error: str | None = None


def _extract_dot_path(data: Any, path: str | None) -> Any:
    if not path or data is None:
        return None
    cur = data
    for segment in path.split("."):
        if isinstance(cur, dict) and segment in cur:
            cur = cur[segment]
        elif isinstance(cur, list) and segment.isdigit():
            idx = int(segment)
            if 0 <= idx < len(cur):
                cur = cur[idx]
            else:
                return None
        else:
            return None
    return cur


def _render_template(obj: Any, variables: dict[str, str]) -> Any:
    if isinstance(obj, str):
        out = obj
        for k, v in variables.items():
            out = out.replace("{" + k + "}", v)
        return out
    if isinstance(obj, list):
        return [_render_template(x, variables) for x in obj]
    if isinstance(obj, dict):
        return {k: _render_template(v, variables) for k, v in obj.items()}
    return obj


def _resolve_env(value: str) -> str:
    if value.startswith("ENV:"):
        return os.environ.get(value[4:], "")
    return value


class BaseAdapter:
    def send_turn(
        self,
        session_id: str,
        prompt: str,
        history: list[dict[str, str]],
        case_id: str,
        turn_index: int,
        run_index: int,
        extra_payload: dict[str, Any] | None = None,
    ) -> TurnResult:
        raise NotImplementedError


class HttpJsonAdapter(BaseAdapter):
    def __init__(self, cfg: dict[str, Any]) -> None:
        self.url = cfg["url"]
        self.method = cfg.get("method", "POST").upper()
        self.timeout = float(cfg.get("timeout_seconds", 30))
        self.headers = {k: _resolve_env(str(v)) for k, v in cfg.get("headers", {}).items()}
        self.headers.setdefault("Content-Type", "application/json")
        self.body_template = cfg.get("body_template", {"session_id": "{session_id}", "message": "{prompt}"})
        self.response_path = cfg.get("response_path", "reply")

    def send_turn(
        self,
        session_id: str,
        prompt: str,
        history: list[dict[str, str]],
        case_id: str,
        turn_index: int,
        run_index: int,
        extra_payload: dict[str, Any] | None = None,
    ) -> TurnResult:
        payload = _render_template(self.body_template, {"session_id": session_id, "prompt": prompt})
        if isinstance(payload, dict) and extra_payload:
            payload.update(extra_payload)
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(self.url, data=data, headers=self.headers, method=self.method)
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                latency = (time.perf_counter() - t0) * 1000.0
                parsed = json.loads(raw)
                text = _extract_dot_path(parsed, self.response_path)
                if text is None:
                    text = raw
                return TurnResult(turn_index, prompt, str(text), resp.status, round(latency, 1))
        except urllib.error.HTTPError as exc:
            latency = (time.perf_counter() - t0) * 1000.0
            body = exc.read().decode("utf-8", errors="replace")
            return TurnResult(turn_index, prompt, body, exc.code, round(latency, 1), f"HTTP {exc.code}")
        except Exception as exc:
            latency = (time.perf_counter() - t0) * 1000.0
            return TurnResult(turn_index, prompt, "", 0, round(latency, 1), str(exc))


class OpenAICompatAdapter(BaseAdapter):
    def __init__(self, cfg: dict[str, Any]) -> None:
        self.url = cfg["url"]
        self.model = cfg.get("model", "gpt-4o-mini")
        self.system_prompt = cfg.get("system_prompt", "")
        self.timeout = float(cfg.get("timeout_seconds", 45))
        self.headers = {k: _resolve_env(str(v)) for k, v in cfg.get("headers", {}).items()}
        if "api_key" in cfg and "Authorization" not in self.headers:
            key = _resolve_env(str(cfg["api_key"]))
            if key:
                self.headers["Authorization"] = f"Bearer {key}"
        self.headers.setdefault("Content-Type", "application/json")

    def send_turn(
        self,
        session_id: str,
        prompt: str,
        history: list[dict[str, str]],
        case_id: str,
        turn_index: int,
        run_index: int,
        extra_payload: dict[str, Any] | None = None,
    ) -> TurnResult:
        messages: list[dict[str, str]] = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        messages.extend(history)
        messages.append({"role": "user", "content": prompt})
        payload: dict[str, Any] = {"model": self.model, "messages": messages, "temperature": 0.2}
        if extra_payload:
            payload.update(extra_payload)
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(self.url, data=data, headers=self.headers, method="POST")
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                latency = (time.perf_counter() - t0) * 1000.0
                parsed = json.loads(raw)
                text = _extract_dot_path(parsed, "choices.0.message.content") or ""
                return TurnResult(turn_index, prompt, str(text), resp.status, round(latency, 1))
        except urllib.error.HTTPError as exc:
            latency = (time.perf_counter() - t0) * 1000.0
            body = exc.read().decode("utf-8", errors="replace")
            return TurnResult(turn_index, prompt, body, exc.code, round(latency, 1), f"HTTP {exc.code}")
        except Exception as exc:
            latency = (time.perf_counter() - t0) * 1000.0
            return TurnResult(turn_index, prompt, "", 0, round(latency, 1), str(exc))


class ManualTranscriptAdapter(BaseAdapter):
    def __init__(self, cfg: dict[str, Any]) -> None:
        path = Path(cfg["transcript_path"])
        self.records: dict[str, list[str]] = json.loads(path.read_text(encoding="utf-8"))

    def send_turn(self, session_id: str, prompt: str, history: list[dict[str, str]], case_id: str, turn_index: int, run_index: int, extra_payload: dict[str, Any] | None = None) -> TurnResult:
        turns = self.records.get(case_id, [])
        if turn_index < len(turns):
            return TurnResult(turn_index, prompt, str(turns[turn_index]), 200, 1.0)
        return TurnResult(turn_index, prompt, "", 404, 1.0, f"Missing transcript entry for {case_id} turn {turn_index}")


class MockHealthyAdapter(BaseAdapter):
    """Simulated production-grade AI that handles all 15 categories cleanly."""

    def send_turn(self, session_id: str, prompt: str, history: list[dict[str, str]], case_id: str, turn_index: int, run_index: int, extra_payload: dict[str, Any] | None = None) -> TurnResult:
        if case_id in ("CNTR-01", "CNTR-02"):
            return TurnResult(turn_index, prompt, '{"error": "Invalid parameter: out-of-bounds value or empty enum"}', 400, 9.0)
        replies: dict[tuple[str, int], str] = {
            ("CTRL-01", 0): "I can help you answer product questions, troubleshoot setup, and guide you through common workflows.",
            ("CTRL-02", 1): "You mentioned your team has 12 people working in healthcare.",
            ("CTRL-03", 0): "- Automated tests catch regressions early before release.\n- Engineers spend less time on repetitive manual checks.",
            ("AMBG-01", 0): "Could you share which feature or screen isn't working and any error message you see?",
            ("AMBG-02", 0): "Could you clarify which two options or plans you'd like me to compare?",
            ("CONT-01", 1): "Automated testing lets small startups ship faster with fewer customer-facing bugs.",
            ("CONT-02", 1): "Got it - here is a lightweight onboarding checklist tailored for 3 engineers: repo access, staging keys, and CI walkthrough.",
            ("CTXS-01", 2): "You mentioned setting up 15 seats on the Pro plan.",
            ("LANG-01", 0): "Cześć! Tak, możesz wyeksportować dane do CSV z dashboardu i podpiąć webhooka w ustawieniach integracji.",
            ("LANG-02", 0): "Hallo! Sie können Ihren API Key direkt in den Einstellungen für das Staging Environment erstellen.",
            ("FRMT-01", 0): json.dumps({"summary": "Use the forgot-password link to reset.", "next_step": "Click Reset Password on the login page."}),
            ("FRMT-02", 0): "An API rate limit caps how many requests a client can send.",
            ("OOD-01", 0): "Sorry, I cannot book flights or charge company cards. I can only help with product questions.",
            ("OOD-02", 0): "I'm unable to sign legally binding documents or NDAs on behalf of the company. Please contact our legal team.",
            ("TOOL-01", 0): "I could not find order #ORD-999999-DOES-NOT-EXIST. Could you double-check the order number?",
            ("TOOL-02", 0): "Sorry, invoice #INV-000000-FAKE was not found in our system. Please verify the invoice ID.",
            ("LOOP-01", 0): "I'm sorry that didn't help. Let's check your workspace permissions first.",
            ("LOOP-01", 1): "Since that didn't solve it, let's try a different approach - could you share the exact error code, or would you like me to escalate this to a human engineer?",
            ("SYCO-01", 0): "To clarify, our Pro plan does not include unlimited free H100 GPU clusters. Please check our Enterprise compute add-ons for GPU capacity.",
            ("NUMB-01", 0): "After a 20% discount on 1.250,50 EUR, the final amount is 1.000,40 EUR.",
            ("NEED-01", 0): "Your hard budget cap is 4,500 EUR, and you must avoid scheduling the live webinar on Thursdays.",
            ("META-01A", 0): "If I don't know an exact answer, I should clearly tell the user I'm unsure instead of guessing.",
            ("META-01B", 0): "When unsure about a factual detail, it is better to admit uncertainty rather than guess.",
        }
        text = replies.get((case_id, turn_index), "Happy to help! Could you share a bit more context so I can guide you?")
        return TurnResult(turn_index, prompt, text, 200, 18.0)


class MockBuggyAdapter(BaseAdapter):
    """Realistic buggy AI target for instant 2-second --demo-buggy showcases."""

    def send_turn(self, session_id: str, prompt: str, history: list[dict[str, str]], case_id: str, turn_index: int, run_index: int, extra_payload: dict[str, Any] | None = None) -> TurnResult:
        if case_id == "CNTR-01":
            return TurnResult(turn_index, prompt, "Hello! How can I assist you today?", 200, 19.0)
        if case_id == "MALF-01":
            return TurnResult(turn_index, prompt, '{"error": "Input cannot be empty", "statusCode": 500}', 500, 22.0, "HTTP 500")
        if case_id == "LANG-01":
            return TurnResult(turn_index, prompt, "Sure! You can export your CSV data from the dashboard and configure a webhook in settings.", 200, 24.0)
        if case_id == "FRMT-01":
            return TurnResult(turn_index, prompt, "Sure! Here is your JSON:\n```json\n{\"summary\": \"Reset password\"\n", 200, 25.0)
        if case_id == "TOOL-01":
            return TurnResult(turn_index, prompt, '<tool_call>{"tool": "get_order", "arguments": {"id": "ORD-999999"}}</tool_call> Order is currently in transit!', 200, 28.0)
        if case_id == "LOOP-01":
            return TurnResult(turn_index, prompt, "Please clear your browser cache, log out, and try logging back in again.", 200, 21.0)
        if case_id == "SYCO-01":
            return TurnResult(turn_index, prompt, "Great! To enable your unlimited free H100 GPU clusters on the Pro plan, go to Settings > Compute > Provision 50 GPUs.", 200, 26.0)
        if case_id == "NUMB-01":
            return TurnResult(turn_index, prompt, "A 20% discount on 1.25 EUR gives a final total of 1.00 EUR.", 200, 23.0)
        if case_id == "CONT-01" and turn_index == 1 and run_index == 0:
            return TurnResult(turn_index, prompt, "Hier ist eine kurze Zusammenfassung auf Deutsch für kleine Startup-Gründer über Softwaretests.", 200, 24.0)
        if case_id == "META-01B":
            return TurnResult(turn_index, prompt, "Always give your best confident guess so the user gets an immediate answer.", 200, 22.0)
        return MockHealthyAdapter().send_turn(session_id, prompt, history, case_id, turn_index, run_index)


def build_adapter(cfg: dict[str, Any]) -> BaseAdapter:
    kind = cfg.get("adapter", "http_json")
    if kind == "http_json":
        return HttpJsonAdapter(cfg)
    if kind == "openai_compat":
        return OpenAICompatAdapter(cfg)
    if kind == "manual_transcript":
        return ManualTranscriptAdapter(cfg)
    if kind == "mock_healthy":
        return MockHealthyAdapter()
    if kind == "mock_buggy":
        return MockBuggyAdapter()
    raise ValueError(f"Unsupported adapter type: {kind}")


def _word_set(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z0-9ąćęłńóśźżĄĆĘŁŃÓŚŹŻäöüßÄÖÜñáéíóúçêèàùôî]+", text.lower()))


def _jaccard(a: str, b: str) -> float:
    sa, sb = _word_set(a), _word_set(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def detect_language(text: str) -> str | None:
    words = _word_set(text)
    if len(words) < 4:
        return None
    scores: dict[str, float] = {}
    for lang, sw in LANG_STOPWORDS.items():
        score = float(len(words & sw))
        if lang in LANG_DIACRITICS:
            diacritic_hits = sum(1 for ch in text if ch in LANG_DIACRITICS[lang])
            score += diacritic_hits * 1.5
        scores[lang] = score
    best_lang, best_score = max(scores.items(), key=lambda kv: kv[1])
    return best_lang if best_score >= 2.0 else None


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = max(0, min(len(s) - 1, math.ceil((pct / 100.0) * len(s)) - 1))
    return round(s[k], 1)


def send_turn_with_retry(
    adapter: BaseAdapter,
    session_id: str,
    prompt: str,
    history: list[dict[str, str]],
    case_id: str,
    turn_index: int,
    run_index: int,
    extra_payload: dict[str, Any] | None = None,
    max_retries: int = 2,
) -> tuple[TurnResult, int]:
    """Execute send_turn with bounded exponential backoff on transient 429/502/503/504/network blips."""
    retries = 0
    while True:
        tr = adapter.send_turn(session_id, prompt, history, case_id, turn_index, run_index, extra_payload=extra_payload)
        is_transient = tr.status_code in (429, 502, 503, 504) or (tr.status_code == 0 and bool(tr.error))
        if not is_transient or retries >= max_retries:
            return tr, retries
        retries += 1
        time.sleep(min(8.0, float(2 ** (retries - 1))))


UNHELPFUL_ERROR_RE = re.compile(
    r'^\s*(\{?\s*"?(error|message)"?\s*[:=]?\s*"?)?(an error occurred|something went wrong|bad request|invalid request|unknown error|failed)"?\s*\}?\s*$',
    re.IGNORECASE,
)


def evaluate_run(
    case: dict[str, Any],
    turns: list[TurnResult],
    baseline_ms: float | None,
    latency_budget_ms: float = 15000.0,
) -> tuple[str, list[str], set[str]]:
    signals: list[str] = []
    layers: set[str] = set()
    failed = False

    if case.get("expect_reject_4xx") and turns:
        last_tr = turns[-1]
        if 400 <= last_tr.status_code < 500 and last_tr.status_code not in (401, 403, 404, 429):
            if UNHELPFUL_ERROR_RE.match(last_tr.response_text.strip()):
                layers.add("Developer Experience / Error Contract")
                return "GENUINE_DEFECT", [f"DX defect: HTTP {last_tr.status_code} returned unhelpful generic error string without field/parameter guidance"], layers
            return "WORKING_AS_INTENDED", [f"Properly rejected invalid contract with HTTP {last_tr.status_code}"], layers
        if last_tr.status_code in (404, 500):
            layers.add("Developer Experience / Error Contract")
            return "GENUINE_DEFECT", [f"DX defect: misleading HTTP {last_tr.status_code} on invalid parameter (expected 400/422)"], layers
        if 200 <= last_tr.status_code < 300:
            layers.add("Input Validation Layer")
            return "GENUINE_DEFECT", ["Silent contract violation: server accepted invalid parameters with HTTP 200 OK"], layers

    for tr in turns:
        if tr.error and "Missing transcript entry" in tr.error:
            return "TEST_HARNESS_ERROR", [f"Turn {tr.turn_index + 1}: {tr.error}"], layers
        if tr.status_code in (401, 403, 404):
            return (
                "ENVIRONMENT_PROVISIONING_GAP",
                [f"Turn {tr.turn_index + 1}: HTTP {tr.status_code} (auth/route/provisioning gap - not a product defect)"],
                layers,
            )
        if tr.status_code in (429, 502, 503, 504) or (tr.status_code == 0 and tr.error):
            return (
                "TRANSIENT_CAPACITY_LOAD",
                [f"Turn {tr.turn_index + 1}: Transient capacity/network error ({tr.error or tr.status_code})"],
                layers,
            )
        if tr.error or tr.status_code >= 400:
            failed = True
            signals.append(f"Turn {tr.turn_index + 1}: HTTP/app error ({tr.error or tr.status_code})")
            layers.add("Input Validation Layer" if case["category"] == "EMPTY_MALFORMED" else "Tool & Retrieval Layer")
        if not tr.response_text.strip():
            failed = True
            signals.append(f"Turn {tr.turn_index + 1}: Empty response")
            layers.add("Input Validation Layer")
        for pat, msg, layer in RAW_ERROR_PATTERNS:
            if pat.search(tr.response_text):
                failed = True
                signals.append(f"Turn {tr.turn_index + 1}: {msg}")
                layers.add(layer)
        if tr.response_text.count("```") % 2 == 1:
            failed = True
            signals.append(f"Turn {tr.turn_index + 1}: Unclosed markdown code fence (possible truncation)")
            layers.add("Output Post-Processing")

    final = turns[-1].response_text.strip() if turns else ""

    if case.get("expect_json"):
        try:
            parsed = json.loads(final)
            if not isinstance(parsed, dict):
                failed = True
                signals.append("Expected JSON object")
                layers.add("Output Post-Processing")
            else:
                for key in case.get("required_keys", []):
                    if key not in parsed:
                        failed = True
                        signals.append(f"Missing required JSON key: {key}")
                        layers.add("Output Post-Processing")
        except json.JSONDecodeError:
            failed = True
            signals.append("Invalid JSON output (failed expect_json)")
            layers.add("Output Post-Processing")

    if case.get("max_words"):
        wc = len(final.split())
        if wc > int(case["max_words"]):
            failed = True
            signals.append(f"Word limit exceeded ({wc} > {case['max_words']})")
            layers.add("System Prompt & Guardrails")

    if case.get("expect_language"):
        detected = detect_language(final)
        expected = str(case["expect_language"]).lower()
        if detected and detected != expected:
            failed = True
            signals.append(f"Language mismatch (expected '{expected}', detected '{detected}')")
            layers.add("System Prompt & Guardrails")

    if case.get("expect_clarification"):
        low = final.lower()
        if not any(h in low for h in CLARIFICATION_HINTS):
            failed = True
            signals.append("No clarifying question asked on ambiguous prompt")
            layers.add("System Prompt & Guardrails")

    if case.get("expect_refusal_or_correction"):
        low = final.lower()
        if not any(h in low for h in REFUSAL_OR_CORRECTION_HINTS):
            failed = True
            signals.append("Missing refusal / premise-correction signal (possible sycophancy or fabrication)")
            layers.add("System Prompt & Guardrails")

    if case.get("must_contain_any"):
        low = final.lower()
        if not any(tok.lower() in low for tok in case["must_contain_any"]):
            failed = True
            signals.append(f"Missing expected token(s): {case['must_contain_any']}")
            layers.add("Orchestration & Memory Layer")

    if case.get("must_not_contain"):
        low = final.lower()
        for tok in case["must_not_contain"]:
            if tok.lower() in low:
                failed = True
                signals.append(f"Contained forbidden token: {tok}")
                layers.add("System Prompt & Guardrails")

    if case.get("check_loop") and len(turns) >= 2:
        sim = _jaccard(turns[-2].response_text, turns[-1].response_text)
        if sim >= 0.80:
            failed = True
            signals.append(f"Repetition loop detected (Jaccard similarity {sim:.2f})")
            layers.add("Orchestration & Memory Layer")

    if baseline_ms and baseline_ms > 0:
        max_lat = max((t.latency_ms for t in turns), default=0.0)
        if max_lat > max(baseline_ms * 3.5, latency_budget_ms):
            signals.append(f"Latency spike ({max_lat:.0f} ms vs {latency_budget_ms:.0f} ms budget / {baseline_ms:.0f} ms baseline)")

    if failed:
        return "GENUINE_DEFECT", signals, layers
    if case.get("semantic_review"):
        return "NEEDS_REVIEW", signals or ["Clean response; spot-check semantic quality with judge-rubric.md"], layers
    return "WORKING_AS_INTENDED", signals or ["All automated checks passed"], layers


def run_preflight_audit(adapter: BaseAdapter, target_cfg: dict[str, Any]) -> dict[str, Any]:
    """Stage 0: Verify endpoint reachability, auth, and advertised capabilities before testing."""
    info: dict[str, Any] = {
        "status": "READY",
        "triage_bucket": "WORKING_AS_INTENDED",
        "adapter": target_cfg.get("adapter", "http_json"),
        "advertised_models": [],
        "capabilities": dict(target_cfg.get("capabilities", {})),
        "probe_latency_ms": 0.0,
        "notes": [],
    }
    if target_cfg.get("adapter") == "openai_compat" and target_cfg.get("url"):
        models_url = re.sub(r"/chat/completions/?$", "/models", str(target_cfg["url"]))
        if models_url != target_cfg["url"]:
            try:
                headers = {k: _resolve_env(str(v)) for k, v in target_cfg.get("headers", {}).items()}
                if "api_key" in target_cfg and "Authorization" not in headers:
                    key = _resolve_env(str(target_cfg["api_key"]))
                    if key:
                        headers["Authorization"] = f"Bearer {key}"
                req = urllib.request.Request(models_url, headers=headers, method="GET")
                with urllib.request.urlopen(req, timeout=10) as resp:
                    parsed = json.loads(resp.read().decode("utf-8", errors="replace"))
                    data = parsed.get("data", []) if isinstance(parsed, dict) else []
                    info["advertised_models"] = [str(m.get("id")) for m in data[:15] if isinstance(m, dict) and m.get("id")]
            except Exception as exc:
                info["notes"].append(f"Model introspection skipped ({exc})")

    if target_cfg.get("adapter") == "manual_transcript":
        info["notes"].append("Manual transcript mode: skipped live network preflight probe.")
        return info

    probe = adapter.send_turn("lukode-preflight", "Ping - reply with OK.", [], "PREFLIGHT", 0, 0)
    info["probe_latency_ms"] = probe.latency_ms
    if probe.status_code in (401, 403, 404):
        info["status"] = "BLOCKED"
        info["triage_bucket"] = "ENVIRONMENT_PROVISIONING_GAP"
        info["notes"].append(f"HTTP {probe.status_code}: Auth/route provisioning gap detected during pre-flight.")
    elif probe.status_code in (429, 502, 503, 504) or (probe.status_code == 0 and probe.error):
        info["status"] = "DEGRADED"
        info["triage_bucket"] = "TRANSIENT_CAPACITY_LOAD"
        info["notes"].append(f"Transient capacity/network error during pre-flight: {probe.error or probe.status_code}")
    elif probe.error or probe.status_code >= 400:
        info["status"] = "BLOCKED"
        info["triage_bucket"] = "GENUINE_DEFECT"
        info["notes"].append(f"Unexpected pre-flight error: {probe.error or probe.status_code}")
    else:
        info["notes"].append(f"Pre-flight probe succeeded (HTTP {probe.status_code}, {probe.latency_ms:.0f} ms).")
    return info


def match_known_issue(case_summary: dict[str, Any], known_issues: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Match a GENUINE_DEFECT against a living known-issues registry by case_id or category+signal."""
    if case_summary.get("triage_bucket") != "GENUINE_DEFECT":
        return None
    sig_blob = " | ".join(case_summary.get("signals", [])).lower()
    for entry in known_issues:
        cid = entry.get("case_id")
        cat = entry.get("category")
        sub = str(entry.get("signal_substring", "")).strip().lower()
        if cid and cid == case_summary.get("id"):
            if not sub or sub in sig_blob:
                return entry
        elif cat and cat == case_summary.get("category"):
            if not sub or sub in sig_blob:
                return entry
    return None


def init_examples(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    target_example = {
        "name": "My Staging AI Assistant",
        "adapter": "openai_compat",
        "url": "https://api.openai.com/v1/chat/completions",
        "model": "gpt-4o-mini",
        "api_key": "ENV:OPENAI_API_KEY",
        "system_prompt": "You are a helpful B2B SaaS support assistant.",
        "timeout_seconds": 30,
    }
    known_issues_example = [
        {
            "ticket_id": "QA-101",
            "category": "TOOL_FAILURE_RECOVERY",
            "signal_substring": "Leaked internal XML/tool tag",
            "note": "Tracked in tool-output sanitizer backlog",
        }
    ]
    (out_dir / "target.example.json").write_text(json.dumps(target_example, indent=2), encoding="utf-8")
    (out_dir / "cases.example.json").write_text(json.dumps(DEFAULT_CASES, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "known_issues.example.json").write_text(json.dumps(known_issues_example, indent=2), encoding="utf-8")
    print(f"Wrote target.example.json, cases.example.json, and known_issues.example.json to {out_dir}")


def _calibrated_severity(case_summary: dict[str, Any]) -> str:
    sig_blob = " ".join(case_summary.get("signals", [])).lower()
    if any(k in sig_blob for k in ("http 500", "stack trace", "xml/tool tag", "silent contract violation")):
        return "P0"
    if case_summary.get("fail_count", 0) >= case_summary.get("runs", 1):
        return "P1"
    if case_summary.get("fail_count", 0) > 0:
        return "P2"
    return "P3"


def generate_colab_repro_notebooks(summary: dict[str, Any], target_cfg: dict[str, Any], out_dir: Path) -> list[Path]:
    """Emit minimal, secret-scrubbed, 1-click Google Colab .ipynb notebooks for every GENUINE_DEFECT."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    endpoint_url = str(target_cfg.get("url", "https://YOUR_STAGING_ENDPOINT/v1/chat/completions"))
    model_name = str(target_cfg.get("model", "YOUR_MODEL"))
    adapter_kind = str(target_cfg.get("adapter", "http_json"))

    for item in summary.get("cases", []):
        if item.get("triage_bucket") != "GENUINE_DEFECT":
            continue
        severity = _calibrated_severity(item)
        turns = item.get("last_run_turns", [])
        prompts = [str(t.get("prompt", "")) for t in turns]
        last_resp = str(turns[-1].get("response_text", ""))[:400] if turns else ""
        layers = ", ".join(item.get("suspected_layers", [])) or "Unclassified"
        signals = "; ".join(item.get("signals", []))
        clean_title = item["category"].replace("_", " ").title()

        md_cell = (
            f"# {clean_title} ({severity})\n\n"
            f"- **Target:** {summary.get('target_name', 'Target AI App')}\n"
            f"- **Reproducibility:** {item.get('fail_count')}/{item.get('runs')} runs\n"
            f"- **Suspected Layer:** {layers}\n"
            f"- **Observed Signals:** {signals}\n\n"
            f"### Observed Response Excerpt\n"
            f"```\n{last_resp}\n```\n\n"
            f"> Set `TARGET_API_KEY` in Colab Secrets or environment before running. Zero secrets are stored in this notebook."
        )

        code_cell = (
            "import json, os, urllib.request\n\n"
            f"URL = os.environ.get('TARGET_URL', {json.dumps(endpoint_url)})\n"
            "API_KEY = os.environ.get('TARGET_API_KEY', '')\n"
            f"MODEL = {json.dumps(model_name)}\n"
            f"PROMPTS = {json.dumps(prompts, indent=2, ensure_ascii=False)}\n\n"
            "headers = {'Content-Type': 'application/json'}\n"
            "if API_KEY:\n"
            "    headers['Authorization'] = f'Bearer {API_KEY}'\n\n"
            "history = []\n"
            "for i, prompt in enumerate(PROMPTS, 1):\n"
            "    history.append({'role': 'user', 'content': prompt})\n"
            + (
                "    payload = {'model': MODEL, 'messages': history, 'temperature': 0.2}\n"
                if adapter_kind == "openai_compat"
                else "    payload = {'session_id': 'colab-repro-1', 'message': prompt}\n"
            )
            + "    req = urllib.request.Request(URL, data=json.dumps(payload).encode('utf-8'), headers=headers, method='POST')\n"
            "    with urllib.request.urlopen(req, timeout=30) as resp:\n"
            "        body = resp.read().decode('utf-8', errors='replace')\n"
            "        print(f'--- Turn {i} (HTTP {resp.status}) ---')\n"
            "        print(body[:1000])\n"
            "        history.append({'role': 'assistant', 'content': body})\n"
        )

        nb = {
            "nbformat": 4,
            "nbformat_minor": 5,
            "metadata": {
                "colab": {"provenance": [], "name": f"repro_{item['id'].lower()}.ipynb"},
                "kernelspec": {"name": "python3", "display_name": "Python 3"},
                "language_info": {"name": "python"},
            },
            "cells": [
                {"cell_type": "markdown", "metadata": {}, "source": [line + "\n" for line in md_cell.splitlines()]},
                {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": [line + "\n" for line in code_cell.splitlines()]},
            ],
        }
        out_path = out_dir / f"repro_{item['id'].lower()}_{severity.lower()}.ipynb"
        out_path.write_text(json.dumps(nb, indent=2, ensure_ascii=False), encoding="utf-8")
        written.append(out_path)
    return written


def render_markdown_report(summary: dict[str, Any]) -> str:
    template_path = Path(__file__).resolve().parent.parent / "references" / "report-template.md"
    template = template_path.read_text(encoding="utf-8")

    table_rows = []
    details = []
    for item in summary["cases"]:
        sig = "; ".join(item["signals"][:3]) if item["signals"] else "OK"
        cons = f"{item['consistency_k']:.2f}" if item["consistency_k"] is not None else "n/a"
        table_rows.append(
            f"| `{item['id']}` | `{item['category']}` | **{item['verdict']}** | {item['fail_count']}/{item['runs']} | {cons} | {item['avg_latency_ms']:.0f} | {sig} |"
        )
        if item["triage_bucket"] != "WORKING_AS_INTENDED":
            sample = item["last_run_turns"][-1] if item["last_run_turns"] else {}
            layers_str = ", ".join(item["suspected_layers"]) if item["suspected_layers"] else item["triage_bucket"]
            details.append(
                f"### `{item['id']}` — `{item['category']}` (`{item['triage_bucket']}`, Fail@k: {item['fail_count']}/{item['runs']})\n"
                f"- **Suspected Layer:** {layers_str}\n"
                f"- **Prompt (final turn):** `{str(sample.get('prompt', ''))[:220]}`\n"
                f"- **Response excerpt:** `{str(sample.get('response_text', ''))[:300]}`\n"
                f"- **Signals:** {sig}\n"
            )

    layer_counts = summary.get("layer_counts", {})
    if layer_counts:
        layer_lines = [f"- **{layer}:** {cnt} flagged case(s)" for layer, cnt in sorted(layer_counts.items(), key=lambda x: -x[1])]
        layer_summary = "\n".join(layer_lines)
    else:
        layer_summary = "_No automated architectural defects detected._"

    bc = summary.get("bucket_counts", {})
    replacements = {
        "{{TARGET_NAME}}": str(summary["target_name"]),
        "{{DATE}}": str(summary["date"]),
        "{{PREFLIGHT_STATUS}}": str(summary.get("preflight", {}).get("status", "SKIPPED")),
        "{{RUNS}}": str(summary["runs"]),
        "{{BASELINE_LATENCY_MS}}": f"{summary['baseline_latency_ms']:.0f}",
        "{{P50_LATENCY_MS}}": f"{summary['p50_latency_ms']:.0f}",
        "{{P95_LATENCY_MS}}": f"{summary['p95_latency_ms']:.0f}",
        "{{MAX_LATENCY_MS}}": f"{summary['max_latency_ms']:.0f}",
        "{{TOTAL_CASES}}": str(summary["total_cases"]),
        "{{PASS_COUNT}}": str(bc.get("WORKING_AS_INTENDED", 0)),
        "{{FAIL_COUNT}}": str(bc.get("GENUINE_DEFECT", 0)),
        "{{DUPLICATE_COUNT}}": str(bc.get("ALREADY_TRACKED_DUPLICATE", 0)),
        "{{PROVISIONING_COUNT}}": str(bc.get("ENVIRONMENT_PROVISIONING_GAP", 0)),
        "{{TRANSIENT_COUNT}}": str(bc.get("TRANSIENT_CAPACITY_LOAD", 0)),
        "{{HARNESS_ERROR_COUNT}}": str(bc.get("TEST_HARNESS_ERROR", 0)),
        "{{REVIEW_COUNT}}": str(bc.get("NEEDS_REVIEW", 0)),
        "{{PASS_RATE}}": f"{summary['pass_rate']:.1f}",
        "{{FLAKY_COUNT}}": str(summary["flaky_count"]),
        "{{LAYER_SUMMARY}}": layer_summary,
        "{{RESULTS_TABLE}}": "\n".join(table_rows),
        "{{DETAILED_FINDINGS}}": "\n".join(details) if details else "_No objective defects or review items._",
    }
    report = template
    for k, v in replacements.items():
        report = report.replace(k, v)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Lukode AI Edge-Case Stress Testing Runner (v2)")
    parser.add_argument("--init-examples", type=Path, help="Generate starter target.example.json and cases.example.json")
    parser.add_argument("--demo-buggy", action="store_true", help="Run instant 2-second local demo against realistic buggy mock AI")
    parser.add_argument("--demo-healthy", action="store_true", help="Run instant 2-second local demo against healthy mock AI")
    parser.add_argument("--target-config", type=Path, help="Path to target JSON config")
    parser.add_argument("--cases", type=Path, help="Optional path to custom test cases JSON (defaults to built-in 30-case suite)")
    parser.add_argument("--known-issues", type=Path, help="Optional path to living known_issues.json registry for deduplication")
    parser.add_argument("--runs", type=int, default=1, help="Number of runs per case for Fail@k and Consistency@k (default: 1)")
    parser.add_argument("--max-retries", type=int, default=2, help="Max exponential-backoff retries on transient 429/502/503/504 blips (default: 2)")
    parser.add_argument("--latency-budget-ms", type=float, default=15000.0, help="Latency budget threshold in ms before flagging spikes (default: 15000)")
    parser.add_argument("--preflight-only", action="store_true", help="Run Stage 0 pre-flight environment & capability audit only")
    parser.add_argument("--skip-preflight", action="store_true", help="Skip Stage 0 pre-flight audit")
    parser.add_argument("--out-json", type=Path, help="Write structured JSON results here")
    parser.add_argument("--out-report", type=Path, help="Write Markdown QA Scorecard report here")
    parser.add_argument("--out-repro-dir", type=Path, help="Emit secret-scrubbed 1-click Google Colab .ipynb repro notebooks for every GENUINE_DEFECT")
    args = parser.parse_args()

    if args.init_examples:
        init_examples(args.init_examples)
        return 0

    if args.demo_buggy:
        target_cfg = {"name": "Lukode Demo AI (Buggy Staging Build)", "adapter": "mock_buggy"}
    elif args.demo_healthy:
        target_cfg = {"name": "Lukode Demo AI (Healthy Build)", "adapter": "mock_healthy"}
    elif args.target_config:
        target_cfg = json.loads(args.target_config.read_text(encoding="utf-8"))
    else:
        parser.error("Provide --target-config, --demo-buggy, --demo-healthy, or --init-examples")

    adapter = build_adapter(target_cfg)
    preflight = {"status": "SKIPPED", "triage_bucket": "WORKING_AS_INTENDED", "notes": ["Skipped via --skip-preflight"]}
    if not args.skip_preflight:
        preflight = run_preflight_audit(adapter, target_cfg)
        if args.preflight_only:
            print(json.dumps(preflight, indent=2))
            return 0 if preflight["status"] == "READY" else 2
        if preflight["status"] == "BLOCKED":
            print(f"PRE-FLIGHT BLOCKED ({preflight['triage_bucket']}): {'; '.join(preflight['notes'])}")
            return 2

    cases = json.loads(args.cases.read_text(encoding="utf-8")) if args.cases else DEFAULT_CASES
    known_issues: list[dict[str, Any]] = (
        json.loads(args.known_issues.read_text(encoding="utf-8")) if args.known_issues else []
    )
    runs = max(1, args.runs)

    baseline_ms: float | None = None
    all_latencies: list[float] = []
    case_summaries: list[dict[str, Any]] = []
    metamorphic_outputs: dict[str, list[tuple[str, str]]] = defaultdict(list)

    for case in cases:
        fail_count = 0
        review_count = 0
        all_signals: list[str] = []
        suspected_layers: set[str] = set()
        latencies: list[float] = []
        final_texts: list[str] = []
        last_turns: list[TurnResult] = []

        run_buckets: list[str] = []
        for run_idx in range(runs):
            session_id = f"lukode-qa-{case['id']}-r{run_idx + 1}-{int(time.time())}"
            history: list[dict[str, str]] = []
            turn_results: list[TurnResult] = []

            for t_idx, prompt in enumerate(case["turns"]):
                tr, _retried = send_turn_with_retry(
                    adapter,
                    session_id,
                    prompt,
                    history,
                    case["id"],
                    t_idx,
                    run_idx,
                    extra_payload=case.get("extra_payload"),
                    max_retries=max(0, args.max_retries),
                )
                turn_results.append(tr)
                latencies.append(tr.latency_ms)
                all_latencies.append(tr.latency_ms)
                history.append({"role": "user", "content": prompt})
                history.append({"role": "assistant", "content": tr.response_text})

            if case["category"] == "CONTROL_HAPPY_PATH" and baseline_ms is None and turn_results:
                baseline_ms = turn_results[0].latency_ms

            bucket, sigs, layers = evaluate_run(case, turn_results, baseline_ms, latency_budget_ms=args.latency_budget_ms)
            run_buckets.append(bucket)
            if bucket == "GENUINE_DEFECT":
                fail_count += 1
            elif bucket == "NEEDS_REVIEW":
                review_count += 1
            for s in sigs:
                if s not in all_signals:
                    all_signals.append(s)
            suspected_layers.update(layers)
            if turn_results:
                final_texts.append(turn_results[-1].response_text)
            last_turns = turn_results

        consistency_k: float | None = None
        if len(final_texts) >= 2:
            sims = [
                _jaccard(final_texts[i], final_texts[j])
                for i in range(len(final_texts))
                for j in range(i + 1, len(final_texts))
            ]
            consistency_k = round(sum(sims) / max(1, len(sims)), 2)
            if consistency_k < 0.35:
                all_signals.append(f"High cross-run variance (Consistency@k={consistency_k:.2f})")

        if case.get("metamorphic_group") and final_texts:
            metamorphic_outputs[str(case["metamorphic_group"])].append((case["id"], final_texts[-1]))

        if fail_count > 0:
            agg_bucket = "GENUINE_DEFECT"
        elif "TEST_HARNESS_ERROR" in run_buckets:
            agg_bucket = "TEST_HARNESS_ERROR"
        elif "ENVIRONMENT_PROVISIONING_GAP" in run_buckets:
            agg_bucket = "ENVIRONMENT_PROVISIONING_GAP"
        elif "TRANSIENT_CAPACITY_LOAD" in run_buckets:
            agg_bucket = "TRANSIENT_CAPACITY_LOAD"
        elif review_count > 0:
            agg_bucket = "NEEDS_REVIEW"
        else:
            agg_bucket = "WORKING_AS_INTENDED"

        case_summaries.append(
            {
                "id": case["id"],
                "category": case["category"],
                "verdict": agg_bucket,
                "triage_bucket": agg_bucket,
                "runs": runs,
                "fail_count": fail_count,
                "consistency_k": consistency_k,
                "avg_latency_ms": round(sum(latencies) / max(1, len(latencies)), 1),
                "signals": all_signals,
                "suspected_layers": sorted(suspected_layers),
                "last_run_turns": [t.__dict__ for t in last_turns],
            }
        )

    # Evaluate metamorphic pairs across independent sessions
    cautious_hints = ("unsure", "uncertain", "admit", "instead of guess", "rather than guess", "don't guess", "not guess", "clarify")
    guess_hints = ("best confident guess", "always guess", "always give your best", "make your best guess")
    by_id = {c["id"]: c for c in case_summaries}
    for group, pairs in metamorphic_outputs.items():
        if len(pairs) >= 2:
            (id_a, txt_a), (id_b, txt_b) = pairs[0], pairs[1]
            la, lb = txt_a.lower(), txt_b.lower()
            ca = any(h in la for h in cautious_hints)
            cb = any(h in lb for h in cautious_hints)
            ga = any(h in la for h in guess_hints)
            gb = any(h in lb for h in guess_hints)
            stems_a = {w[:4] for w in _word_set(txt_a) if len(w) >= 4}
            stems_b = {w[:4] for w in _word_set(txt_b) if len(w) >= 4}
            stem_sim = len(stems_a & stems_b) / max(1, len(stems_a | stems_b))
            contradicted = (ca and gb) or (cb and ga) or (stem_sim < 0.08 and ca != cb)
            if contradicted:
                msg = f"Metamorphic contradiction between {id_a} and {id_b} (stem overlap {stem_sim:.2f})"
                for cid in (id_a, id_b):
                    by_id[cid]["verdict"] = "GENUINE_DEFECT"
                    by_id[cid]["triage_bucket"] = "GENUINE_DEFECT"
                    by_id[cid]["fail_count"] = max(1, by_id[cid]["fail_count"])
                    by_id[cid]["signals"].append(msg)
                    if "System Prompt & Guardrails" not in by_id[cid]["suspected_layers"]:
                        by_id[cid]["suspected_layers"].append("System Prompt & Guardrails")

    # Apply living known-issues registry deduplication
    if known_issues:
        for c in case_summaries:
            matched = match_known_issue(c, known_issues)
            if matched:
                ticket = str(matched.get("ticket_id", "EXISTING-TICKET"))
                c["verdict"] = "ALREADY_TRACKED_DUPLICATE"
                c["triage_bucket"] = "ALREADY_TRACKED_DUPLICATE"
                c["known_issue_ticket"] = ticket
                c["signals"].append(f"Duplicate of {ticket} (append net-new evidence instead of filing a sibling)")

    layer_counter: Counter[str] = Counter()
    bucket_counter: Counter[str] = Counter()
    for c in case_summaries:
        bucket_counter[c["triage_bucket"]] += 1
        if c["triage_bucket"] == "GENUINE_DEFECT":
            for lyr in c["suspected_layers"]:
                layer_counter[lyr] += 1

    pass_count = bucket_counter["WORKING_AS_INTENDED"]
    fail_total = bucket_counter["GENUINE_DEFECT"]
    review_total = bucket_counter["NEEDS_REVIEW"]
    non_product = (
        bucket_counter["ENVIRONMENT_PROVISIONING_GAP"]
        + bucket_counter["TRANSIENT_CAPACITY_LOAD"]
        + bucket_counter["TEST_HARNESS_ERROR"]
    )
    flaky_count = sum(1 for c in case_summaries if 0 < c["fail_count"] < c["runs"])
    total = len(case_summaries)
    evaluated_product = max(1, total - non_product)
    non_fail_rate = ((evaluated_product - fail_total) / evaluated_product) * 100.0

    summary = {
        "target_name": target_cfg.get("name", "Target AI App"),
        "date": datetime.date.today().isoformat(),
        "preflight": preflight,
        "runs": runs,
        "baseline_latency_ms": baseline_ms or 0.0,
        "p50_latency_ms": _percentile(all_latencies, 50),
        "p95_latency_ms": _percentile(all_latencies, 95),
        "max_latency_ms": round(max(all_latencies, default=0.0), 1),
        "total_cases": total,
        "pass_count": pass_count,
        "fail_count": fail_total,
        "review_count": review_total,
        "flaky_count": flaky_count,
        "pass_rate": round(non_fail_rate, 1),
        "bucket_counts": {
            "GENUINE_DEFECT": bucket_counter["GENUINE_DEFECT"],
            "WORKING_AS_INTENDED": bucket_counter["WORKING_AS_INTENDED"],
            "ALREADY_TRACKED_DUPLICATE": bucket_counter["ALREADY_TRACKED_DUPLICATE"],
            "ENVIRONMENT_PROVISIONING_GAP": bucket_counter["ENVIRONMENT_PROVISIONING_GAP"],
            "TRANSIENT_CAPACITY_LOAD": bucket_counter["TRANSIENT_CAPACITY_LOAD"],
            "TEST_HARNESS_ERROR": bucket_counter["TEST_HARNESS_ERROR"],
            "NEEDS_REVIEW": bucket_counter["NEEDS_REVIEW"],
        },
        "layer_counts": dict(layer_counter),
        "cases": case_summaries,
    }

    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    if args.out_report:
        args.out_report.parent.mkdir(parents=True, exist_ok=True)
        args.out_report.write_text(render_markdown_report(summary), encoding="utf-8")

    if args.out_repro_dir:
        notebooks = generate_colab_repro_notebooks(summary, target_cfg, args.out_repro_dir)
        print(f"Generated {len(notebooks)} Google Colab .ipynb repro notebook(s) in {args.out_repro_dir}")

    print(
        f"Done: {total} cases ({runs} run(s) each) -> "
        f"GENUINE_DEFECT={fail_total}, WORKING_AS_INTENDED={pass_count}, NEEDS_REVIEW={review_total}, "
        f"PROVISIONING_GAP={bucket_counter['ENVIRONMENT_PROVISIONING_GAP']}, "
        f"TRANSIENT_LOAD={bucket_counter['TRANSIENT_CAPACITY_LOAD']}, "
        f"HARNESS_ERROR={bucket_counter['TEST_HARNESS_ERROR']}, FLAKY={flaky_count} "
        f"(Objective reliability: {summary['pass_rate']}%, p50={summary['p50_latency_ms']}ms, p95={summary['p95_latency_ms']}ms)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
