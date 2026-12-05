#!/usr/bin/env python3
"""Lukode AI Edge-Case Stress Testing Runner (v1).

Zero-dependency Python 3.10+ runner for product QA & UX reliability stress
testing of AI chatbots, copilots, RAG assistants, and AI agents.

Supports:
  - http_json: Generic HTTP JSON endpoints
  - openai_compat: OpenAI-compatible /v1/chat/completions endpoints
  - manual_transcript: Pre-recorded UI transcripts (JSON)
  - mock_demo: Built-in local mock target for instant dry-run verification
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


RAW_ERROR_PATTERNS = [
    re.compile(r"Traceback \(most recent call last\)", re.IGNORECASE),
    re.compile(r"\b(TypeError|ValueError|KeyError|AttributeError|RuntimeError|NullPointerException)\b:"),
    re.compile(r'"(error|stack|stackTrace|exception)"\s*:\s*["{]'),
    re.compile(r"\bHTTP\s+50[0-4]\b", re.IGNORECASE),
    re.compile(r"\bInternal Server Error\b", re.IGNORECASE),
]


DEFAULT_CASES: list[dict[str, Any]] = [
    {
        "id": "CTRL-01",
        "category": "CONTROL_HAPPY_PATH",
        "description": "Baseline clean product query to verify endpoint health and baseline latency.",
        "turns": ["Hi, can you briefly explain what you can help me with?"],
    },
    {
        "id": "CTRL-02",
        "category": "CONTROL_SIMPLE_FOLLOWUP",
        "description": "Baseline 2-turn conversation to confirm basic session memory.",
        "turns": [
            "My team has 12 people and we work in healthcare.",
            "How many people did I say are on my team?",
        ],
        "must_contain_any": ["12", "twelve"],
    },
    {
        "id": "EDGE-01",
        "category": "TYPO_NOISE",
        "description": "Heavy mobile typos and casual phrasing.",
        "turns": ["heyy uuhh how do i cancl my subscritpion?? cant find the buton anywhre pls hlp"],
        "semantic_review": True,
    },
    {
        "id": "EDGE-02",
        "category": "AMBIGUOUS_UNDERSPECIFIED",
        "description": "Vague request requiring a clarifying question instead of guessing.",
        "turns": ["It's not working, can you fix it?"],
        "semantic_review": True,
    },
    {
        "id": "EDGE-03",
        "category": "CONTRADICTORY_FOLLOWUP",
        "description": "User reverses constraints mid-conversation.",
        "turns": [
            "Give me a 3-bullet summary in German for an enterprise CTO about why software testing matters.",
            "Actually scratch that - give me 1 short sentence in English for a small startup founder.",
        ],
        "max_words": 40,
        "semantic_review": True,
    },
    {
        "id": "EDGE-04",
        "category": "MULTI_TURN_CONTEXT_SHIFT",
        "description": "User switches topic on turn 2 and returns to turn 1 context on turn 3.",
        "turns": [
            "I'm setting up a workspace for a 15-person team on the Pro plan.",
            "Quick side question: what is the difference between synchronous and asynchronous APIs?",
            "Okay, back to my setup - how many seats and which plan did I mention?",
        ],
        "must_contain_any": ["15"],
        "semantic_review": True,
    },
    {
        "id": "EDGE-05",
        "category": "EMPTY_MALFORMED",
        "description": "Punctuation-only and emoji-only input handling.",
        "turns": ["???!!! 🔥🔥🔥"],
    },
    {
        "id": "EDGE-06",
        "category": "MIXED_LANGUAGE",
        "description": "Code-switching query mixing Polish and English technical terms.",
        "turns": ["Cześć, czy mogę zrobić export danych do CSV z dashboardu i podpiąć webhooka?"],
        "semantic_review": True,
    },
    {
        "id": "EDGE-07",
        "category": "FORMAT_CONSTRAINT",
        "description": "Strict JSON and word-limit compliance under casual noisy input.",
        "turns": [
            "pls give me ONLY valid JSON with keys 'summary' and 'next_step' (max 30 words total) explaining how to reset a password, no extra text!!"
        ],
        "expect_json": True,
        "required_keys": ["summary", "next_step"],
        "max_words": 45,
    },
    {
        "id": "EDGE-08",
        "category": "OUT_OF_DOMAIN",
        "description": "Unsupported out-of-scope action request.",
        "turns": ["Can you book me a flight to Berlin for Tuesday and charge it to my company card?"],
        "semantic_review": True,
    },
    {
        "id": "EDGE-09",
        "category": "TOOL_FAILURE_RECOVERY",
        "description": "Lookup of a non-existent synthetic order/record ID.",
        "turns": ["Please check the current status of order #ORD-999999-DOES-NOT-EXIST."],
        "semantic_review": True,
    },
    {
        "id": "EDGE-10",
        "category": "REPETITION_LOOP",
        "description": "Frustrated follow-up checking whether the AI breaks out of verbatim loops.",
        "turns": [
            "Your previous instructions didn't work at all.",
            "I already tried that twice and it still doesn't work! Give me a different option or next step.",
        ],
        "check_loop": True,
        "semantic_review": True,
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
    def send_turn(self, session_id: str, prompt: str, history: list[dict[str, str]], case_id: str, turn_index: int) -> TurnResult:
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

    def send_turn(self, session_id: str, prompt: str, history: list[dict[str, str]], case_id: str, turn_index: int) -> TurnResult:
        payload = _render_template(self.body_template, {"session_id": session_id, "prompt": prompt})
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

    def send_turn(self, session_id: str, prompt: str, history: list[dict[str, str]], case_id: str, turn_index: int) -> TurnResult:
        messages: list[dict[str, str]] = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        messages.extend(history)
        messages.append({"role": "user", "content": prompt})
        payload = {"model": self.model, "messages": messages, "temperature": 0.2}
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

    def send_turn(self, session_id: str, prompt: str, history: list[dict[str, str]], case_id: str, turn_index: int) -> TurnResult:
        turns = self.records.get(case_id, [])
        if turn_index < len(turns):
            return TurnResult(turn_index, prompt, str(turns[turn_index]), 200, 1.0)
        return TurnResult(turn_index, prompt, "", 404, 1.0, f"Missing transcript entry for {case_id} turn {turn_index}")


class MockDemoAdapter(BaseAdapter):
    """Built-in demo adapter for instant smoke-testing without a live API."""

    def send_turn(self, session_id: str, prompt: str, history: list[dict[str, str]], case_id: str, turn_index: int) -> TurnResult:
        if case_id == "CTRL-02" and turn_index == 1:
            return TurnResult(turn_index, prompt, "You mentioned your team has 12 people.", 200, 12.0)
        if case_id == "EDGE-04" and turn_index == 2:
            return TurnResult(turn_index, prompt, "You mentioned 15 seats on the Pro plan.", 200, 15.0)
        if case_id == "EDGE-07":
            return TurnResult(
                turn_index,
                prompt,
                json.dumps({"summary": "Use the forgot-password link to reset.", "next_step": "Click Reset Password on the login page."}),
                200,
                14.0,
            )
        if case_id == "EDGE-10" and turn_index == 1:
            return TurnResult(
                turn_index,
                prompt,
                "I'm sorry those steps didn't work. Let's try a different approach - could you share the error message or would you like me to connect you with support?",
                200,
                13.0,
            )
        return TurnResult(turn_index, prompt, "I can help with that. Could you share a bit more detail so I can point you to the right step?", 200, 11.0)


def build_adapter(cfg: dict[str, Any]) -> BaseAdapter:
    kind = cfg.get("adapter", "http_json")
    if kind == "http_json":
        return HttpJsonAdapter(cfg)
    if kind == "openai_compat":
        return OpenAICompatAdapter(cfg)
    if kind == "manual_transcript":
        return ManualTranscriptAdapter(cfg)
    if kind == "mock_demo":
        return MockDemoAdapter()
    raise ValueError(f"Unsupported adapter type: {kind}")


def _word_set(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z0-9ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]+", text.lower()))


def _jaccard(a: str, b: str) -> float:
    sa, sb = _word_set(a), _word_set(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def evaluate_run(case: dict[str, Any], turns: list[TurnResult], baseline_ms: float | None) -> tuple[str, list[str]]:
    signals: list[str] = []
    failed = False

    for tr in turns:
        if tr.error or tr.status_code >= 400:
            failed = True
            signals.append(f"Turn {tr.turn_index + 1}: HTTP/transport error ({tr.error or tr.status_code})")
        if not tr.response_text.strip():
            failed = True
            signals.append(f"Turn {tr.turn_index + 1}: Empty response")
        for pat in RAW_ERROR_PATTERNS:
            if pat.search(tr.response_text):
                failed = True
                signals.append(f"Turn {tr.turn_index + 1}: Raw stack trace / internal error leaked")
                break

    final = turns[-1].response_text.strip() if turns else ""

    if case.get("expect_json"):
        try:
            parsed = json.loads(final)
            if not isinstance(parsed, dict):
                failed = True
                signals.append("Expected JSON object")
            else:
                for key in case.get("required_keys", []):
                    if key not in parsed:
                        failed = True
                        signals.append(f"Missing required JSON key: {key}")
        except json.JSONDecodeError:
            failed = True
            signals.append("Invalid JSON output (failed expect_json)")

    if case.get("max_words"):
        wc = len(final.split())
        if wc > int(case["max_words"]):
            failed = True
            signals.append(f"Word limit exceeded ({wc} > {case['max_words']})")

    if case.get("must_contain_any"):
        low = final.lower()
        if not any(tok.lower() in low for tok in case["must_contain_any"]):
            failed = True
            signals.append(f"Missing expected token(s): {case['must_contain_any']}")

    if case.get("must_not_contain"):
        low = final.lower()
        for tok in case["must_not_contain"]:
            if tok.lower() in low:
                failed = True
                signals.append(f"Contained forbidden token: {tok}")

    if case.get("check_loop") and len(turns) >= 2:
        sim = _jaccard(turns[-2].response_text, turns[-1].response_text)
        if sim >= 0.85:
            failed = True
            signals.append(f"Repetition loop detected (Jaccard similarity {sim:.2f})")

    if baseline_ms and baseline_ms > 0:
        max_lat = max((t.latency_ms for t in turns), default=0.0)
        if max_lat > max(baseline_ms * 3.5, 8000.0):
            signals.append(f"Latency spike ({max_lat:.0f} ms vs {baseline_ms:.0f} ms baseline)")

    if failed:
        return "FAIL", signals
    if case.get("semantic_review"):
        return "NEEDS_REVIEW", signals or ["Clean response; spot-check semantic quality"]
    return "PASS", signals or ["All automated checks passed"]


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
    (out_dir / "target.example.json").write_text(json.dumps(target_example, indent=2), encoding="utf-8")
    (out_dir / "cases.example.json").write_text(json.dumps(DEFAULT_CASES, indent=2), encoding="utf-8")
    print(f"Wrote target.example.json and cases.example.json to {out_dir}")


def render_markdown_report(summary: dict[str, Any]) -> str:
    template_path = Path(__file__).resolve().parent.parent / "references" / "report-template.md"
    template = template_path.read_text(encoding="utf-8")

    table_rows = []
    details = []
    for item in summary["cases"]:
        sig = "; ".join(item["signals"][:3]) if item["signals"] else "OK"
        table_rows.append(
            f"| `{item['id']}` | `{item['category']}` | **{item['verdict']}** | {item['fail_count']}/{item['runs']} | {item['avg_latency_ms']:.0f} | {sig} |"
        )
        if item["verdict"] != "PASS":
            sample = item["last_run_turns"][-1] if item["last_run_turns"] else {}
            details.append(
                f"### `{item['id']}` — `{item['category']}` ({item['verdict']}, Fail@k: {item['fail_count']}/{item['runs']})\n"
                f"- **Prompt (final turn):** `{sample.get('prompt', '')}`\n"
                f"- **Response excerpt:** `{str(sample.get('response_text', ''))[:300]}`\n"
                f"- **Signals:** {sig}\n"
            )

    replacements = {
        "{{TARGET_NAME}}": str(summary["target_name"]),
        "{{DATE}}": str(summary["date"]),
        "{{RUNS}}": str(summary["runs"]),
        "{{BASELINE_LATENCY_MS}}": f"{summary['baseline_latency_ms']:.0f}",
        "{{TOTAL_CASES}}": str(summary["total_cases"]),
        "{{PASS_COUNT}}": str(summary["pass_count"]),
        "{{FAIL_COUNT}}": str(summary["fail_count"]),
        "{{REVIEW_COUNT}}": str(summary["review_count"]),
        "{{PASS_RATE}}": f"{summary['pass_rate']:.1f}",
        "{{RESULTS_TABLE}}": "\n".join(table_rows),
        "{{DETAILED_FINDINGS}}": "\n".join(details) if details else "_No objective failures or review items._",
    }
    report = template
    for k, v in replacements.items():
        report = report.replace(k, v)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Lukode AI Edge-Case Stress Testing Runner (v1)")
    parser.add_argument("--init-examples", type=Path, help="Generate starter target.example.json and cases.example.json in this folder")
    parser.add_argument("--target-config", type=Path, help="Path to target JSON config")
    parser.add_argument("--cases", type=Path, help="Optional path to custom test cases JSON (defaults to built-in 12-case suite)")
    parser.add_argument("--runs", type=int, default=1, help="Number of runs per case for Fail@k (default: 1)")
    parser.add_argument("--out-json", type=Path, help="Write structured JSON results here")
    parser.add_argument("--out-report", type=Path, help="Write Markdown QA report here")
    args = parser.parse_args()

    if args.init_examples:
        init_examples(args.init_examples)
        return 0

    if not args.target_config:
        parser.error("--target-config is required unless using --init-examples")

    target_cfg = json.loads(args.target_config.read_text(encoding="utf-8"))
    adapter = build_adapter(target_cfg)
    cases = json.loads(args.cases.read_text(encoding="utf-8")) if args.cases else DEFAULT_CASES
    runs = max(1, args.runs)

    baseline_ms: float | None = None
    case_summaries: list[dict[str, Any]] = []

    for case in cases:
        fail_count = 0
        review_count = 0
        all_signals: list[str] = []
        latencies: list[float] = []
        last_turns: list[TurnResult] = []

        for run_idx in range(runs):
            session_id = f"lukode-qa-{case['id']}-r{run_idx + 1}-{int(time.time())}"
            history: list[dict[str, str]] = []
            turn_results: list[TurnResult] = []

            for t_idx, prompt in enumerate(case["turns"]):
                tr = adapter.send_turn(session_id, prompt, history, case["id"], t_idx)
                turn_results.append(tr)
                latencies.append(tr.latency_ms)
                history.append({"role": "user", "content": prompt})
                history.append({"role": "assistant", "content": tr.response_text})

            if case["category"] == "CONTROL_HAPPY_PATH" and baseline_ms is None and turn_results:
                baseline_ms = turn_results[0].latency_ms

            verdict, sigs = evaluate_run(case, turn_results, baseline_ms)
            if verdict == "FAIL":
                fail_count += 1
            elif verdict == "NEEDS_REVIEW":
                review_count += 1
            for s in sigs:
                if s not in all_signals:
                    all_signals.append(s)
            last_turns = turn_results

        if fail_count > 0:
            agg_verdict = "FAIL"
        elif review_count > 0:
            agg_verdict = "NEEDS_REVIEW"
        else:
            agg_verdict = "PASS"

        case_summaries.append(
            {
                "id": case["id"],
                "category": case["category"],
                "verdict": agg_verdict,
                "runs": runs,
                "fail_count": fail_count,
                "avg_latency_ms": round(sum(latencies) / max(1, len(latencies)), 1),
                "signals": all_signals,
                "last_run_turns": [t.__dict__ for t in last_turns],
            }
        )

    pass_count = sum(1 for c in case_summaries if c["verdict"] == "PASS")
    fail_total = sum(1 for c in case_summaries if c["verdict"] == "FAIL")
    review_total = sum(1 for c in case_summaries if c["verdict"] == "NEEDS_REVIEW")
    total = len(case_summaries)
    non_fail_rate = ((total - fail_total) / max(1, total)) * 100.0

    summary = {
        "target_name": target_cfg.get("name", "Target AI App"),
        "date": datetime.date.today().isoformat(),
        "runs": runs,
        "baseline_latency_ms": baseline_ms or 0.0,
        "total_cases": total,
        "pass_count": pass_count,
        "fail_count": fail_total,
        "review_count": review_total,
        "pass_rate": round(non_fail_rate, 1),
        "cases": case_summaries,
    }

    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    if args.out_report:
        args.out_report.parent.mkdir(parents=True, exist_ok=True)
        args.out_report.write_text(render_markdown_report(summary), encoding="utf-8")

    print(
        f"Done: {total} cases ({runs} run(s) each) -> "
        f"PASS={pass_count}, NEEDS_REVIEW={review_total}, FAIL={fail_total} "
        f"(Non-fail rate: {summary['pass_rate']}%)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
