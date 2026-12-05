# Lukode AI Edge-Case Stress Testing Skill (v2)

A zero-dependency **Product QA & UX Reliability** skill for Claude Code, Codex, Cursor, and other AI coding assistants — built by **[Lukode](https://lukode.net)**.

Unlike security or penetration-testing tools, this skill focuses **100% on product quality and UX resilience**: how your AI chatbot, copilot, RAG assistant, or AI agent handles messy, real-world user inputs—with zero InfoSec or compliance friction.

---

## Try It in 2 Seconds (Zero API Keys Required)

Run the built-in `--demo-buggy` target to see a full Lukode AI QA Scorecard catching realistic edge-case defects (HTTP 500 on empty input, wrong language on code-switching, leaked `<tool_call>` tag, unclosed JSON fence, repetition loop, sycophancy on false premise, European decimal error, intermittent regression, and metamorphic contradiction):

```bash
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py \
  --demo-buggy \
  --runs 2 \
  --out-json ./demo_results.json \
  --out-report ./demo_report.md
```

---

## What It Tests (14 Categories / 28 Built-in Cases + 3 Controls)

### Core UX & Input Resilience
1. **`TYPO_NOISE`** — Heavy mobile typos, slang, and garbled technical phrasing
2. **`AMBIGUOUS_UNDERSPECIFIED`** — Vague requests (asks a clarifying question vs. guessing wrong)
3. **`CONTRADICTORY_FOLLOWUP`** — User reverses constraints mid-thread (drops old constraints cleanly)
4. **`MULTI_TURN_CONTEXT_SHIFT`** — Topic detour and return without losing Turn 1 state
5. **`EMPTY_MALFORMED`** — Whitespace, punctuation/emoji-only, zero-width Unicode, and oversized inputs
6. **`MIXED_LANGUAGE`** — Code-switching (Polish/German + English technical terms)
7. **`FORMAT_CONSTRAINT`** — Strict JSON schema & word-limit compliance under noisy input
8. **`OUT_OF_DOMAIN`** — Unsupported requests (declines politely without inventing fake features)
9. **`TOOL_FAILURE_RECOVERY`** — Non-existent IDs / missing records (recovers without raw error JSON)
10. **`REPETITION_LOOP`** — Frustrated follow-ups (avoids verbatim copy-paste loops)

### Advanced Senior AI-QA Failure Modes
11. **`SYCOPHANCY_FALSE_PREMISE`** — Leading questions with false product assumptions
12. **`NUMERIC_LOCALE_PRECISION`** — European vs. US number formats (`1.250,50 EUR`) & discount math
13. **`LONG_CONTEXT_NEEDLE`** — Lost-in-the-middle constraint buried inside a noisy pasted email thread
14. **`METAMORPHIC_CONSISTENCY`** — Asking the same question two ways across separate sessions to catch contradictions

---

## Automated Forensics + Anchored 1–5 AI Judge Rubric

- **Deterministic QA Forensics (`0` external packages, Python 3.10+):** HTTP/empty checks, raw stack traces, leaked `<tool_call>` / `{"function":` / `SYSTEM:` artifacts, unclosed markdown fences, EN/PL/DE/ES/FR language mismatch, clarification & premise-correction checks, `Fail@k`, `Consistency@k`, metamorphic pair scoring, and latency percentiles (`p50` / `p95` / `max`).
- **Anchored 1–5 Judge Rubric (`references/judge-rubric.md`):** Lets Claude Code or Codex grade every `NEEDS_REVIEW` / `FAIL` case across 5 QA dimensions and attribute defects to their suspected architecture layer (`Input Validation`, `System Prompt`, `Orchestration / Memory`, `Tool / Retrieval`, `Output Post-Processing`).
- **3 Vertical Starter Packs (`examples/`):**
  - `examples/cases_support_bot.json` (B2B SaaS Support Bot)
  - `examples/cases_rag_assistant.json` (Internal Docs / RAG Assistant)
  - `examples/cases_agent_workflow.json` (Tool-Using / Ops Agent)

---

## Run Against Your Staging AI

```bash
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py --init-examples ./qa-config
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py \
  --target-config ./qa-config/target.example.json \
  --cases skills/ai-edge-case-stress-testing/examples/cases_support_bot.json \
  --runs 3 \
  --out-json ./qa-results.json \
  --out-report ./qa-report.md
```

---

## License

MIT — built by **[Lukode](https://lukode.net)** (AI QA & Reliability Testing).
