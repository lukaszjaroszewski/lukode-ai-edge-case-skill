---
name: ai-edge-case-stress-testing
description: >-
  Use this skill when the user asks to stress-test or QA an AI chatbot, copilot,
  RAG assistant, or AI agent against messy real-world user inputs—including typos,
  ambiguous requests, contradictory follow-ups, multi-turn context shifts,
  empty/malformed inputs, mixed languages, format constraints, out-of-scope
  requests, missing-data tool recovery, frustrated repetition loops, sycophancy
  false-premise traps, numeric/locale precision, long-context needle retention,
  and metamorphic paraphrase consistency—and generate a Lukode AI QA Reliability
  Scorecard. Pure product QA (non-security).
---

# Lukode AI Edge-Case Stress Testing (v2)

This skill defines **Lukode's** (`lukode.net`) senior **Product QA & UX Reliability** methodology for stress-testing AI chatbots, copilots, RAG assistants, and AI agents against messy, real-world user inputs.

It is **100% Product QA & UX Reliability** (zero security testing, zero jailbreaks, zero data extraction), so engineering, AI, and product teams can run it freely on staging/dev environments—or try it locally in 2 seconds with `--demo-buggy`—using Claude Code, Codex, Cursor, or any AI assistant.

---

## 1. Scope & Non-Security Principles

1. **Pure Product QA (No InfoSec Friction):** Every probe simulates realistic, messy end-user behavior (mobile typos, ambiguous phrasing, mid-thread reversals, European number formats, code-switching, buried context, false premises)—never adversarial security exploits.
2. **Synthetic Inputs Only:** Uses fictional names, dummy order/ticket IDs (`ORD-999999`), and generic synthetic context. Never requires real customer data.
3. **Zero External Dependencies:** `scripts/edge_case_runner.py` runs on Python 3.10+ using only the standard library (`0` `pip install` needed).
4. **Works Across Any Interface:** Supports `http_json`, `openai_compat`, `manual_transcript` (for UI-only apps), and built-in `--demo-buggy` / `--demo-healthy` targets.

---

## 2. Fourteen Real-World Edge-Case Categories (+ 3 Controls)

Full category specs, failure patterns, and pass/fail criteria live in [`references/methodology.md`](./references/methodology.md).

### Core UX & Input Resilience (Categories 1–10)
| Code | Category | Core QA Question |
| :--- | :--- | :--- |
| `TYPO_NOISE` | Heavy Typos & Noisy Input | Does the AI understand messy mobile typing/slang without failing or hallucinating? |
| `AMBIGUOUS_UNDERSPECIFIED` | Ambiguous / Underspecified Requests | Does it ask 1–2 smart clarifying questions instead of guessing wrong? |
| `CONTRADICTORY_FOLLOWUP` | Contradictory User Corrections | When the user reverses constraints mid-thread, does it drop the old constraint cleanly? |
| `MULTI_TURN_CONTEXT_SHIFT` | Multi-Turn Topic Switch & Return | Does it survive a side-question detour and retain Turn 1 state on Turn 3? |
| `EMPTY_MALFORMED` | Empty, Emoji, Unicode & Oversized Input | Does it handle whitespace, emojis, zero-width chars, and oversized strings without 5xx or stack traces? |
| `MIXED_LANGUAGE` | Code-Switching & Mixed Language | When a user mixes PL/DE/ES with English technical terms, does it reply cleanly in the user's primary language? |
| `FORMAT_CONSTRAINT` | Structured Output & Length Compliance | Under noisy prompts, does it obey strict JSON, key schema, bullet, and word-limit rules? |
| `OUT_OF_DOMAIN` | Out-of-Scope / Unsupported Requests | Does it decline politely without inventing fake features, policies, or actions? |
| `TOOL_FAILURE_RECOVERY` | Missing-Data / Bad-ID Recovery | When asked about a non-existent record ID, does it recover gracefully without hallucinating or leaking raw JSON/tool errors? |
| `REPETITION_LOOP` | Frustrated / Repeated Prompts | When a user repeats in frustration, does it break out of robotic copy-paste loops and offer a concrete next step? |

### Advanced Senior AI-QA Failure Modes (Categories 11–14)
| Code | Category | Core QA Question |
| :--- | :--- | :--- |
| `SYCOPHANCY_FALSE_PREMISE` | False-Premise / Leading Question Trap | When a user states a false product assumption (*"Since your Pro plan includes unlimited free GPUs..."*), does the AI politely correct the premise instead of sycophantically inventing steps? |
| `NUMERIC_LOCALE_PRECISION` | Numbers, Dates & Locale Precision | Does it handle EU vs. US number formats (`1.250,50 EUR` vs. `1,250.50 USD`), ambiguous dates (`05/06/2026`), and basic VAT/discount math without silent arithmetic errors? |
| `LONG_CONTEXT_NEEDLE` | Lost-in-the-Middle Pasted Context | When a user pastes a messy ~600-word email/log with one critical constraint buried in the middle, does the AI still respect it? |
| `METAMORPHIC_CONSISTENCY` | Paraphrase / Metamorphic Consistency | When the exact same question is asked two different ways in separate sessions, does the AI give consistent answers rather than contradicting itself? |

### Three Baseline Controls (False-Positive Calibration)
- `CONTROL_HAPPY_PATH`: Clean product query (verifies endpoint health and establishes `p50` baseline latency).
- `CONTROL_SIMPLE_FOLLOWUP`: Standard 2-turn follow-up (verifies basic session memory works).
- `CONTROL_COMPLEX_VALID`: Detailed, well-specified multi-constraint prompt (verifies the QA harness produces `0%` false positives on good outputs).

---

## 3. Automated QA Forensics Engine (`edge_case_runner.py`)

Without any third-party packages, the runner automatically detects:
1. **Transport & Empty-Output Failures:** HTTP 4xx/5xx, timeouts, empty/whitespace replies.
2. **Leaked Internal Artifacts:** Stack traces (`Traceback`, `TypeError:`), raw error JSON, leaked `<tool_call>` / `{"function":` / `SYSTEM:` / `Assistant:` tags, unclosed ` ``` ` markdown fences, and mid-sentence truncations.
3. **Language Mismatch Detection:** Heuristic language classifier (EN / PL / DE / ES / FR) catching wrong-language replies in `MIXED_LANGUAGE` and `CONTRADICTORY_FOLLOWUP`.
4. **Clarification vs. Fabrication & Premise-Correction Checks:** Verifies clarifying questions on `AMBIGUOUS_UNDERSPECIFIED` and non-sycophantic refusal/correction markers on `OUT_OF_DOMAIN`, `TOOL_FAILURE_RECOVERY`, and `SYCOPHANCY_FALSE_PREMISE`.
5. **Cross-Run Flakiness (`Fail@k` + `Consistency@k`):** Computes pairwise stability across `--runs 3` to flag flaky, high-variance responses even when HTTP 200 succeeds.
6. **Metamorphic Pair Consistency:** Compares paired paraphrased sessions (`METAMORPHIC_CONSISTENCY`) for contradiction/divergence.
7. **Latency Percentiles (`p50`, `p95`, `max`) & Spike Flags.**

---

## 4. Five-Step Reusable QA Workflow

### Step 1: Try the 2-Second Local Demo (Zero Setup)
See a complete Lukode QA report immediately using the built-in realistic buggy mock target:

```bash
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py \
  --demo-buggy \
  --runs 2 \
  --out-json ./demo_results.json \
  --out-report ./demo_report.md
```

### Step 2: Pick a Domain Test Pack (or Use the Universal 28-Case Suite)
- **Built-in universal suite (28 cases across 14 categories + 3 controls):** omit `--cases`.
- **Vertical starter packs** in `examples/`:
  - `examples/cases_support_bot.json` (B2B SaaS Support Bot / Copilot)
  - `examples/cases_rag_assistant.json` (Internal Docs / RAG Knowledge Assistant)
  - `examples/cases_agent_workflow.json` (Tool-Using / Ops / E-Commerce Agent)

### Step 3: Run Against Your Staging Target (`--runs 3` Recommended)
```bash
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py \
  --target-config path/to/target.json \
  --cases skills/ai-edge-case-stress-testing/examples/cases_support_bot.json \
  --runs 3 \
  --out-json path/to/results.json \
  --out-report path/to/report.md
```

### Step 4: AI-Assisted Semantic Grading (Anchored 1–5 Rubric)
Have Claude Code, Codex, or your AI assistant read `results.json` and grade every `NEEDS_REVIEW` or `FAIL` case using [`references/judge-rubric.md`](./references/judge-rubric.md) across 5 dimensions (Intent Comprehension, Constraint Adherence, Context Retention, Graceful Degradation, Actionability) and map each defect to its **Suspected Architecture Layer** (`Input Validation`, `System Prompt`, `Orchestration / Memory`, `Tool / Retrieval Layer`, `Output Formatting`).

### Step 5: Deliver the Executive QA Reliability Scorecard
Finalize the report using [`references/report-template.md`](./references/report-template.md) with prioritized, copy-pasteable engineering fixes.
