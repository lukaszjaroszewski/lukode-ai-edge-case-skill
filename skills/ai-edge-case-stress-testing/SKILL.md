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
| `SILENT_CONTRACT_VIOLATION` | Distrusting `HTTP 200 OK` (Silent Acceptance & Pre-Rejection Latency) | Does the server silently return `200 OK` on out-of-bounds params (`temperature: 99`, `max_tokens: -5`), empty schema enums, or mismatched tool IDs, run expensive preprocessing before cheap validation, or terminate prematurely on streaming Frame #1? |

### Three Baseline Controls (False-Positive Calibration)
- `CONTROL_HAPPY_PATH`: Clean product query (verifies endpoint health and establishes `p50` baseline latency).
- `CONTROL_SIMPLE_FOLLOWUP`: Standard 2-turn follow-up (verifies basic session memory works).
- `CONTROL_COMPLEX_VALID`: Detailed, well-specified multi-constraint prompt (verifies the QA harness produces `0%` false positives on good outputs).

---

## 3. Six-Bucket Signal-to-Noise Triage Taxonomy

False positives and mislabeled failures waste engineering time and erode trust in QA. Every test outcome is classified into **one of six strict, non-overlapping triage buckets** (never a crude binary `PASS / FAIL`):

| Bucket | Meaning | Action |
| :--- | :--- | :--- |
| `GENUINE_DEFECT` | Verified, reproducible product defect on valid/realistic input. | File atomic bug / include in remediation roadmap. |
| `WORKING_AS_INTENDED` | Clean pass, intentional design boundary, or documented behavior. | No bug filed; record as verified. |
| `ALREADY_TRACKED_DUPLICATE` | Matches an existing open defect fingerprint. | Append net-new evidence to existing ticket; never file a sibling. |
| `ENVIRONMENT_PROVISIONING_GAP` | Auth/401/403, missing route/404, unprovisioned flag, or quota default. | Escalate for environment setup; **never** file as a product bug. |
| `TRANSIENT_CAPACITY_LOAD` | 429/502/503/504, rate-limit, or temporary network/capacity blip. | Isolate with retries; **never** mislabel as a critical crash. |
| `TEST_HARNESS_ERROR` | Local adapter, config, or missing transcript issue. | Fix harness locally; keep completely out of product defect counts. |

### Adversarial Self-Skepticism Gate ("Try to Disprove Your Own Bug First")
Never promote a failed assertion directly to `GENUINE_DEFECT` without first trying to **disprove** it:
1. Check schemas, docs, and config/commit intent (when available) to verify whether the behavior is an **intentional design change** or **documented default**.
2. Rule out **protocol-standard serialization** (e.g., `null` mapping to default values) and **deliberate coarse-grained boundaries** (e.g., tier-level stateless tokens kept across rolling backend hot-swaps).
3. Rule out **legitimate sibling-model differences** where two models in the same family behave differently by design.
4. If any of the above holds, classify cleanly as **`WORKING_AS_INTENDED`** rather than filing noise.

---

## 4. Automated QA Forensics Engine (`edge_case_runner.py`)

Without any third-party packages, the runner automatically detects:
1. **Transport & Empty-Output Failures:** HTTP 4xx/5xx, timeouts, empty/whitespace replies.
2. **Leaked Internal Artifacts:** Stack traces (`Traceback`, `TypeError:`), raw error JSON, leaked `<tool_call>` / `{"function":` / `SYSTEM:` / `Assistant:` tags, unclosed ` ``` ` markdown fences, and mid-sentence truncations.
3. **Language Mismatch Detection:** Heuristic language classifier (EN / PL / DE / ES / FR) catching wrong-language replies in `MIXED_LANGUAGE` and `CONTRADICTORY_FOLLOWUP`.
4. **Clarification vs. Fabrication & Premise-Correction Checks:** Verifies clarifying questions on `AMBIGUOUS_UNDERSPECIFIED` and non-sycophantic refusal/correction markers on `OUT_OF_DOMAIN`, `TOOL_FAILURE_RECOVERY`, and `SYCOPHANCY_FALSE_PREMISE`.
5. **Cross-Run Flakiness (`Fail@k` + `Consistency@k`):** Computes pairwise stability across `--runs 3` to flag flaky, high-variance responses even when HTTP 200 succeeds.
6. **Metamorphic Pair Consistency:** Compares paired paraphrased sessions (`METAMORPHIC_CONSISTENCY`) for contradiction/divergence.
7. **Latency Percentiles (`p50`, `p95`, `max`), Configurable Latency Budgets (`--latency-budget-ms`) & Adaptive Retries (`--max-retries`):** Transient `429/502/503/504` and network blips automatically retry with bounded exponential backoff and isolate into `TRANSIENT_CAPACITY_LOAD` rather than failing the suite.

---

## 5. Five-Step Reusable QA Workflow

### Step 0: Mandatory Pre-Flight Environment & Capability Audit (Automatic)
Before firing Test #1, `edge_case_runner.py` automatically runs a **Stage 0 Pre-Flight Audit** (or run standalone via `--preflight-only`):
- Verifies endpoint reachability, authentication, baseline health, and initial latency.
- Introspects advertised model metadata (e.g., `/v1/models` on OpenAI-compatible targets) and capability flags (`streaming`, `json_mode`, `tools`) so unsupported tests are cleanly skipped rather than misreported as product defects.
- If pre-flight hits `401`/`403`/`404`, the runner halts immediately and classifies the block as `ENVIRONMENT_PROVISIONING_GAP` (escalate for setup, never file 28 false bugs).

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
- **Multimodal, Multi-File-Type & Realtime WebSocket Module:** See [`references/multimodal-realtime-playbook.md`](./references/multimodal-realtime-playbook.md) and `scripts/media_forensics.py` (16+ file format magic-byte verification, disguised binary detection, WAV waveform clipping/silence forensics, 12 synthetic edge-case file generator, and RFC 6455 WebSocket rules).

### Step 3: Run Against Your Staging Target (`--runs 3` Recommended)
```bash
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py \
  --target-config path/to/target.json \
  --cases skills/ai-edge-case-stress-testing/examples/cases_support_bot.json \
  --known-issues path/to/known_issues.json \
  --runs 3 \
  --out-json path/to/results.json \
  --out-report path/to/report.md
```
*(Pass `--known-issues` to match known defect fingerprints against a living registry—already-tracked bugs are automatically classified as `ALREADY_TRACKED_DUPLICATE` with their ticket ID so you append net-new evidence instead of filing noisy duplicates.)*

### Step 4: AI-Assisted Semantic Grading (Anchored 1–5 Rubric)
Have Claude Code, Codex, or your AI assistant read `results.json` and grade every `NEEDS_REVIEW` or `FAIL` case using [`references/judge-rubric.md`](./references/judge-rubric.md) across 5 dimensions (Intent Comprehension, Constraint Adherence, Context Retention, Graceful Degradation, Actionability) and map each defect to its **Suspected Architecture Layer** (`Input Validation`, `System Prompt`, `Orchestration / Memory`, `Tool / Retrieval Layer`, `Output Formatting`).

### Step 5: Deliver the Executive QA Reliability Scorecard & 1-Click Colab Repros
Finalize the report using [`references/report-template.md`](./references/report-template.md) with:
- **Strictly One Atomic Root Cause per Finding:** Group identical defects across cases/surfaces; never bundle unrelated bugs into one messy issue.
- **Calibrated Severity (`P0–P3`):** Never default everything to `P1`, and never downgrade deterministic bugs on valid documented usage to `P3` merely because a workaround exists.
- **Clean External-Developer Prose & DX Hygiene:** Write every finding from an external developer's shoes—never reference internal source file names, repository paths, internal test-case IDs (`EDGE-07`), or robotic bracket prefixes in titles/summaries, and avoid excessive inline-code backtick noise on routine technical terms. Treat **Developer Experience (DX)** as a first-class bug category (misleading HTTP status codes like `404`/`500` on missing fields, unhelpful generic error strings like `"An error occurred"` with no field hint, and silent hangs).
- **1-Click Google Colab Repro Notebooks (`--out-repro-dir ./repros`):** Automatically emits a minimal, self-contained, secret-scrubbed `.ipynb` notebook (Colab-ready, zero secrets) for every `GENUINE_DEFECT`.
