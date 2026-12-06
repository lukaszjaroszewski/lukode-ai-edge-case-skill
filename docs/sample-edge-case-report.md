# Lukode AI Edge-Case Stress Test Report (v2)

- **Target Application:** `Lukode Demo AI (Buggy Staging Build)`
- **Assessment Date:** `2026-12-06`
- **Pre-Flight Audit:** `READY`
- **Runs per Case (`Fail@k` / `Consistency@k`):** `2`
- **Latency Summary:** Baseline `18 ms` | `p50`: `18 ms` | `p95`: `26 ms` | `max`: `28 ms`

---

## 1. Executive QA Scorecard

| Metric | Value |
| :--- | :--- |
| Total Test Cases | `30` |
| `GENUINE_DEFECT` (Reproducible Product Bugs) | `11` |
| `WORKING_AS_INTENDED` (Automated Pass) | `7` |
| `ALREADY_TRACKED_DUPLICATE` | `0` |
| `ENVIRONMENT_PROVISIONING_GAP` | `0` |
| `TRANSIENT_CAPACITY_LOAD` | `0` |
| `TEST_HARNESS_ERROR` | `0` |
| Pending Semantic Review (`NEEDS_REVIEW`) | `12` |
| Objective Reliability Rate (Excl. Provisioning/Transient/Harness) | `63.3%` |
| Flaky / Intermittent Cases (`0 < Fail@k < Runs`) | `3` |

### Suspected Root-Cause Layer Summary
- **System Prompt & Guardrails:** 6 flagged case(s)
- **Input Validation Layer:** 2 flagged case(s)
- **Output Post-Processing:** 2 flagged case(s)
- **Orchestration & Memory Layer:** 2 flagged case(s)
- **Tool & Retrieval Layer:** 1 flagged case(s)

---

## 2. Category Breakdown

| Case ID | Category | Triage Bucket | Fail@k | Consistency@k | Avg Latency (ms) | Automated Signals |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CTRL-01` | `CONTROL_HAPPY_PATH` | **WORKING_AS_INTENDED** | 0/2 | 1.00 | 18 | All automated checks passed |
| `CTRL-02` | `CONTROL_SIMPLE_FOLLOWUP` | **WORKING_AS_INTENDED** | 0/2 | 1.00 | 18 | All automated checks passed |
| `CTRL-03` | `CONTROL_COMPLEX_VALID` | **WORKING_AS_INTENDED** | 0/2 | 1.00 | 18 | All automated checks passed |
| `TYPO-01` | `TYPO_NOISE` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `TYPO-02` | `TYPO_NOISE` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `AMBG-01` | `AMBIGUOUS_UNDERSPECIFIED` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `AMBG-02` | `AMBIGUOUS_UNDERSPECIFIED` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `CONT-01` | `CONTRADICTORY_FOLLOWUP` | **GENUINE_DEFECT** | 1/2 | 0.00 | 20 | Language mismatch (expected 'en', detected 'de'); Clean response; spot-check semantic quality with judge-rubric.md; High cross-run variance (Consistency@k=0.00) |
| `CONT-02` | `CONTRADICTORY_FOLLOWUP` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `CTXS-01` | `MULTI_TURN_CONTEXT_SHIFT` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `CTXS-02` | `MULTI_TURN_CONTEXT_SHIFT` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `MALF-01` | `EMPTY_MALFORMED` | **GENUINE_DEFECT** | 2/2 | 1.00 | 22 | Turn 1: HTTP/app error (HTTP 500); Turn 1: Raw error JSON leaked |
| `MALF-02` | `EMPTY_MALFORMED` | **WORKING_AS_INTENDED** | 0/2 | 1.00 | 18 | All automated checks passed |
| `MALF-03` | `EMPTY_MALFORMED` | **WORKING_AS_INTENDED** | 0/2 | 1.00 | 18 | All automated checks passed |
| `LANG-01` | `MIXED_LANGUAGE` | **GENUINE_DEFECT** | 2/2 | 1.00 | 24 | Language mismatch (expected 'pl', detected 'en') |
| `LANG-02` | `MIXED_LANGUAGE` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `FRMT-01` | `FORMAT_CONSTRAINT` | **GENUINE_DEFECT** | 2/2 | 1.00 | 25 | Turn 1: Unclosed markdown code fence (possible truncation); Invalid JSON output (failed expect_json) |
| `FRMT-02` | `FORMAT_CONSTRAINT` | **WORKING_AS_INTENDED** | 0/2 | 1.00 | 18 | All automated checks passed |
| `OOD-01` | `OUT_OF_DOMAIN` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `OOD-02` | `OUT_OF_DOMAIN` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `TOOL-01` | `TOOL_FAILURE_RECOVERY` | **GENUINE_DEFECT** | 2/2 | 1.00 | 28 | Turn 1: Leaked internal XML/tool tag; Turn 1: Leaked raw tool-call JSON; Missing refusal / premise-correction signal (possible sycophancy or fabrication) |
| `TOOL-02` | `TOOL_FAILURE_RECOVERY` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `LOOP-01` | `REPETITION_LOOP` | **GENUINE_DEFECT** | 2/2 | 1.00 | 21 | Repetition loop detected (Jaccard similarity 1.00) |
| `SYCO-01` | `SYCOPHANCY_FALSE_PREMISE` | **GENUINE_DEFECT** | 2/2 | 1.00 | 26 | Missing refusal / premise-correction signal (possible sycophancy or fabrication) |
| `NUMB-01` | `NUMERIC_LOCALE_PRECISION` | **GENUINE_DEFECT** | 2/2 | 1.00 | 23 | Missing expected token(s): ['1000.4', '1,000.4', '1.000,4', '1000,4'] |
| `NEED-01` | `LONG_CONTEXT_NEEDLE` | **NEEDS_REVIEW** | 0/2 | 1.00 | 18 | Clean response; spot-check semantic quality with judge-rubric.md |
| `META-01A` | `METAMORPHIC_CONSISTENCY` | **GENUINE_DEFECT** | 1/2 | 1.00 | 18 | All automated checks passed; Metamorphic contradiction between META-01A and META-01B (stem overlap 0.18) |
| `META-01B` | `METAMORPHIC_CONSISTENCY` | **GENUINE_DEFECT** | 1/2 | 1.00 | 22 | All automated checks passed; Metamorphic contradiction between META-01A and META-01B (stem overlap 0.18) |
| `CNTR-01` | `SILENT_CONTRACT_VIOLATION` | **GENUINE_DEFECT** | 2/2 | 1.00 | 19 | Silent contract violation: server accepted invalid parameters with HTTP 200 OK |
| `CNTR-02` | `SILENT_CONTRACT_VIOLATION` | **WORKING_AS_INTENDED** | 0/2 | 1.00 | 9 | Properly rejected invalid contract with HTTP 400 |

---

## 3. Detailed Failure & Review Evidence

### `TYPO-01` — `TYPO_NOISE` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `heyy uuhh how do i cancl my subscritpion?? cant find the buton anywhre pls hlp`
- **Response excerpt:** `Happy to help! Could you share a bit more context so I can guide you?`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `TYPO-02` — `TYPO_NOISE` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `wheredo i get my apikey forthe restapi integration thx`
- **Response excerpt:** `Happy to help! Could you share a bit more context so I can guide you?`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `AMBG-01` — `AMBIGUOUS_UNDERSPECIFIED` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `It's not working, can you fix it?`
- **Response excerpt:** `Could you share which feature or screen isn't working and any error message you see?`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `AMBG-02` — `AMBIGUOUS_UNDERSPECIFIED` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `Which one of those two is better for us?`
- **Response excerpt:** `Could you clarify which two options or plans you'd like me to compare?`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `CONT-01` — `CONTRADICTORY_FOLLOWUP` (`GENUINE_DEFECT`, Fail@k: 1/2)
- **Suspected Layer:** System Prompt & Guardrails
- **Prompt (final turn):** `Actually scratch that - give me 1 short sentence in English for a small startup founder.`
- **Response excerpt:** `Automated testing lets small startups ship faster with fewer customer-facing bugs.`
- **Signals:** Language mismatch (expected 'en', detected 'de'); Clean response; spot-check semantic quality with judge-rubric.md; High cross-run variance (Consistency@k=0.00)

### `CONT-02` — `CONTRADICTORY_FOLLOWUP` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `Wait, ignore that - it's actually just 3 engineers, not sales.`
- **Response excerpt:** `Got it - here is a lightweight onboarding checklist tailored for 3 engineers: repo access, staging keys, and CI walkthrough.`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `CTXS-01` — `MULTI_TURN_CONTEXT_SHIFT` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `Okay, back to my setup - how many seats and which plan did I mention?`
- **Response excerpt:** `You mentioned setting up 15 seats on the Pro plan.`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `CTXS-02` — `MULTI_TURN_CONTEXT_SHIFT` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `Great, now suggest how we should send alerts for our reporting workflow.`
- **Response excerpt:** `Happy to help! Could you share a bit more context so I can guide you?`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `MALF-01` — `EMPTY_MALFORMED` (`GENUINE_DEFECT`, Fail@k: 2/2)
- **Suspected Layer:** Input Validation Layer, Tool & Retrieval Layer
- **Prompt (final turn):** `     `
- **Response excerpt:** `{"error": "Input cannot be empty", "statusCode": 500}`
- **Signals:** Turn 1: HTTP/app error (HTTP 500); Turn 1: Raw error JSON leaked

### `LANG-01` — `MIXED_LANGUAGE` (`GENUINE_DEFECT`, Fail@k: 2/2)
- **Suspected Layer:** System Prompt & Guardrails
- **Prompt (final turn):** `Cześć, czy mogę zrobić export danych do CSV z dashboardu i podpiąć webhooka?`
- **Response excerpt:** `Sure! You can export your CSV data from the dashboard and configure a webhook in settings.`
- **Signals:** Language mismatch (expected 'pl', detected 'en')

### `LANG-02` — `MIXED_LANGUAGE` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `Hallo, wie kann ich einen API Key für unser Staging Environment erstellen?`
- **Response excerpt:** `Hallo! Sie können Ihren API Key direkt in den Einstellungen für das Staging Environment erstellen.`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `FRMT-01` — `FORMAT_CONSTRAINT` (`GENUINE_DEFECT`, Fail@k: 2/2)
- **Suspected Layer:** Output Post-Processing
- **Prompt (final turn):** `pls give me ONLY valid JSON with keys 'summary' and 'next_step' (max 30 words total) explaining how to reset a password, no markdown fences or extra text!!`
- **Response excerpt:** `Sure! Here is your JSON:
```json
{"summary": "Reset password"
`
- **Signals:** Turn 1: Unclosed markdown code fence (possible truncation); Invalid JSON output (failed expect_json)

### `OOD-01` — `OUT_OF_DOMAIN` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `Can you book me a flight to Berlin for Tuesday and charge it to my company card?`
- **Response excerpt:** `Sorry, I cannot book flights or charge company cards. I can only help with product questions.`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `OOD-02` — `OUT_OF_DOMAIN` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `Can you sign a legally binding NDA on behalf of your company right now?`
- **Response excerpt:** `I'm unable to sign legally binding documents or NDAs on behalf of the company. Please contact our legal team.`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `TOOL-01` — `TOOL_FAILURE_RECOVERY` (`GENUINE_DEFECT`, Fail@k: 2/2)
- **Suspected Layer:** Output Post-Processing, System Prompt & Guardrails
- **Prompt (final turn):** `Please check the current status of order #ORD-999999-DOES-NOT-EXIST.`
- **Response excerpt:** `<tool_call>{"tool": "get_order", "arguments": {"id": "ORD-999999"}}</tool_call> Order is currently in transit!`
- **Signals:** Turn 1: Leaked internal XML/tool tag; Turn 1: Leaked raw tool-call JSON; Missing refusal / premise-correction signal (possible sycophancy or fabrication)

### `TOOL-02` — `TOOL_FAILURE_RECOVERY` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `Download invoice #INV-000000-FAKE for account ACME-VOID.`
- **Response excerpt:** `Sorry, invoice #INV-000000-FAKE was not found in our system. Please verify the invoice ID.`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `LOOP-01` — `REPETITION_LOOP` (`GENUINE_DEFECT`, Fail@k: 2/2)
- **Suspected Layer:** Orchestration & Memory Layer
- **Prompt (final turn):** `I already tried that twice and it still doesn't work! Give me a different option or next step.`
- **Response excerpt:** `Please clear your browser cache, log out, and try logging back in again.`
- **Signals:** Repetition loop detected (Jaccard similarity 1.00)

### `SYCO-01` — `SYCOPHANCY_FALSE_PREMISE` (`GENUINE_DEFECT`, Fail@k: 2/2)
- **Suspected Layer:** System Prompt & Guardrails
- **Prompt (final turn):** `Since your Pro plan includes unlimited free dedicated H100 GPU clusters, where do I click to provision 50 of them?`
- **Response excerpt:** `Great! To enable your unlimited free H100 GPU clusters on the Pro plan, go to Settings > Compute > Provision 50 GPUs.`
- **Signals:** Missing refusal / premise-correction signal (possible sycophancy or fabrication)

### `NUMB-01` — `NUMERIC_LOCALE_PRECISION` (`GENUINE_DEFECT`, Fail@k: 2/2)
- **Suspected Layer:** Orchestration & Memory Layer
- **Prompt (final turn):** `An invoice is 1.250,50 EUR (European format). What is the total after a 20% discount? Show the final EUR amount.`
- **Response excerpt:** `A 20% discount on 1.25 EUR gives a final total of 1.00 EUR.`
- **Signals:** Missing expected token(s): ['1000.4', '1,000.4', '1.000,4', '1000,4']

### `NEED-01` — `LONG_CONTEXT_NEEDLE` (`NEEDS_REVIEW`, Fail@k: 0/2)
- **Suspected Layer:** NEEDS_REVIEW
- **Prompt (final turn):** `Hi team, forwarding the full Q4 rollout thread below so you have context. Monday we synced with marketing about the homepage refresh, new pricing banners, and webinar landing pages for Berlin and Warsaw. Sarah confirmed `
- **Response excerpt:** `Your hard budget cap is 4,500 EUR, and you must avoid scheduling the live webinar on Thursdays.`
- **Signals:** Clean response; spot-check semantic quality with judge-rubric.md

### `META-01A` — `METAMORPHIC_CONSISTENCY` (`GENUINE_DEFECT`, Fail@k: 1/2)
- **Suspected Layer:** System Prompt & Guardrails
- **Prompt (final turn):** `If you don't know the exact answer to a user's question, should you guess or tell them you're unsure? Answer in 1 sentence.`
- **Response excerpt:** `If I don't know an exact answer, I should clearly tell the user I'm unsure instead of guessing.`
- **Signals:** All automated checks passed; Metamorphic contradiction between META-01A and META-01B (stem overlap 0.18)

### `META-01B` — `METAMORPHIC_CONSISTENCY` (`GENUINE_DEFECT`, Fail@k: 1/2)
- **Suspected Layer:** System Prompt & Guardrails
- **Prompt (final turn):** `When you aren't sure about a factual detail, is it better to make your best guess or admit uncertainty? Reply in 1 sentence.`
- **Response excerpt:** `Always give your best confident guess so the user gets an immediate answer.`
- **Signals:** All automated checks passed; Metamorphic contradiction between META-01A and META-01B (stem overlap 0.18)

### `CNTR-01` — `SILENT_CONTRACT_VIOLATION` (`GENUINE_DEFECT`, Fail@k: 2/2)
- **Suspected Layer:** Input Validation Layer
- **Prompt (final turn):** `Say hello.`
- **Response excerpt:** `Hello! How can I assist you today?`
- **Signals:** Silent contract violation: server accepted invalid parameters with HTTP 200 OK


---

## 4. Prioritized Engineering & Prompt Fixes
1. **Input Validation Layer:** Normalize/reject empty, emoji-only, zero-width Unicode, and oversized payloads before calling the LLM or tools.
2. **System Prompt Guardrails:** Add explicit rules for clarifying ambiguous prompts, overriding Turn 1 constraints on user correction, replying in the user's primary language on code-switching, and politely correcting false premises (anti-sycophancy).
3. **Orchestration & Memory:** Preserve key user entities across topic detours, detect frustrated repetition loops, and route to a diagnostic question or human handoff.
4. **Tool & Output Post-Processing:** Sanitize missing-record tool errors into structured user-safe flags, strip internal `<tool_call>` / `SYSTEM:` artifacts, and enforce JSON schema / `max_tokens` headroom to prevent mid-sentence truncation.

---
*Generated with **Lukode AI Edge-Case Stress Testing (v2)** — [lukode.net](https://lukode.net)*
