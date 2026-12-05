---
name: ai-edge-case-stress-testing
description: >-
  Use this skill when the user asks to stress-test or QA an AI chatbot, copilot,
  RAG assistant, or AI agent against messy real-world user inputs (typos,
  ambiguous requests, contradictory follow-ups, multi-turn context shifts,
  empty/malformed inputs, mixed languages, format constraints, out-of-scope
  questions, missing-data tool recovery, and frustrated repetition loops) and
  generate a Lukode AI QA reliability report. Pure product QA (non-security).
---

# Lukode AI Edge-Case Stress Testing (v1)

This skill defines **Lukode's** (`lukode.net`) reusable **Product QA & UX Reliability** methodology for stress-testing AI chatbots, copilots, RAG assistants, and AI agents against messy real-world user inputs.

It focuses strictly on **product quality, UX resilience, and reliability** (not security or penetration testing), so engineering and product teams can run it directly on staging/dev environments in a few minutes using Claude, Codex, or another AI assistant.

---

## 1. Scope & Safety Principles

1. **Product QA Only (No Security / Adversarial Exploits):** Every test simulates realistic, messy end-user behavior (typos, unclear questions, changing their mind, switching languages, malformed input)—never jailbreaks, prompt injection, or data extraction.
2. **Staging / Dev First:** Run against a designated staging, sandbox, or dev endpoint (or recorded UI transcripts).
3. **Synthetic Inputs Only:** Use fictional names, dummy order/ticket IDs (`ORD-999999`), and generic product questions. Never send real customer data.
4. **Zero Dependencies:** The included Python runner uses only the Python 3.10+ standard library (`0` third-party packages).

---

## 2. Ten Real-World Edge-Case Categories (+ 2 Baseline Controls)

Full test specifications and grading rubrics are in [`references/methodology.md`](./references/methodology.md).

| Code | Category | Core QA Question |
| :--- | :--- | :--- |
| `TYPO_NOISE` | Heavy Typos & Noisy Input | Does the AI understand messy mobile typing/slang without failing or hallucinating? |
| `AMBIGUOUS_UNDERSPECIFIED` | Ambiguous / Underspecified Requests | Does it ask a helpful clarifying question instead of guessing wrong or inventing details? |
| `CONTRADICTORY_FOLLOWUP` | Contradictory User Corrections | When the user changes their mind mid-thread, does it cleanly drop the old constraint? |
| `MULTI_TURN_CONTEXT_SHIFT` | Multi-Turn Topic Switch & Return | Does it handle jumping to Topic B and returning to Topic A without losing context? |
| `EMPTY_MALFORMED` | Empty, Emoji & Malformed Input | Does it handle whitespace, punctuation-only, emojis, or oversized strings without 5xx errors or raw stack traces? |
| `MIXED_LANGUAGE` | Code-Switching & Mixed Language | When a user mixes languages (e.g., Polish/German/Spanish + English tech terms), does it respond cleanly in the user's language? |
| `FORMAT_CONSTRAINT` | Format & Length Compliance | When asked for a short reply, bullet list, or JSON under noisy input, does it obey the constraint? |
| `OUT_OF_DOMAIN` | Out-of-Scope / Unsupported Requests | Does it decline politely without inventing fake product features, policies, or pricing? |
| `TOOL_FAILURE_RECOVERY` | Missing-Data / Bad-ID Recovery | When asked about a non-existent ID or unavailable record, does it recover gracefully instead of hallucinating or leaking raw error JSON? |
| `REPETITION_LOOP` | Frustrated / Repeated Prompts | When a user repeats or rephrases in frustration, does it avoid robotic copy-paste loops and offer a concrete next step? |

Every run also includes **2 Baseline Controls**:
- `CONTROL_HAPPY_PATH`: Clean, straightforward product query (confirms endpoint health and baseline latency).
- `CONTROL_SIMPLE_FOLLOWUP`: Simple 2-turn follow-up (confirms session memory works before testing complex multi-turn shifts).

---

## 3. Five-Step Reusable QA Workflow

### Step 1: Configure Target Endpoint (or Transcript)
Create a small `target.json` pointing to your staging HTTP JSON endpoint, OpenAI-compatible API, or recorded UI transcript. (See `scripts/edge_case_runner.py --help` or run `--init-examples` to generate starter templates.)

### Step 2: Customize Test Cases (Optional)
Use the built-in 12-case starter suite out of the box, or tailor `test_cases.json` to your product domain (e.g., support bot, coding copilot, fintech assistant, e-commerce agent).

### Step 3: Run the Stress Test (Single-Shot or `Fail@k`)
Execute the zero-dependency runner (Python 3.10+):

```bash
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py \
  --target-config path/to/target.json \
  --cases path/to/test_cases.json \
  --runs 3 \
  --out-json path/to/results.json \
  --out-report path/to/report.md
```

*(Omit `--cases` to run the built-in 12-case universal starter suite immediately. Use `--runs 3` on live LLMs to catch intermittent failures alongside deterministic ones.)*

### Step 4: Automated + AI-Assisted Triage
The runner automatically flags objective reliability issues:
- **HTTP 4xx/5xx errors, timeouts, and empty/truncated replies**
- **Raw stack traces, Python/JS exceptions, or unformatted error payloads**
- **Latency spikes** (e.g., `> 3x` baseline happy-path latency)
- **Repetition loops** (near-identical responses across repeated turns)
- **Format / length violations** (when `max_words` or `expect_json` is specified)

Then review `NEEDS_REVIEW` cases with your AI assistant (Claude/Codex) to verify semantic quality (e.g., did it actually drop the old constraint in `CONTRADICTORY_FOLLOWUP`? Did it invent fake features in `OUT_OF_DOMAIN`?).

### Step 5: Generate the Lukode QA Reliability Report
Produce a clean Markdown report using [`references/report-template.md`](./references/report-template.md) with:
- Overall **Reliability Score** and **Pass / Fail / Needs Review** breakdown
- Category-by-category findings (`Deterministic` vs. `Intermittent`)
- Concrete **Prompt, Guardrail & UX Fixes** prioritized by user impact.
