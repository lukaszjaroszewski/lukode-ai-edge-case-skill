# Lukode AI Edge-Case Stress Testing — Anchored 1–5 AI Judge Rubric

When reviewing `results.json` with Claude Code, Codex, or another AI assistant, use this rubric to grade every `NEEDS_REVIEW` and `FAIL` case consistently—without vague opinions.

---

## 1. Five QA Scoring Dimensions (1 to 5)

| Dimension | 1 (Critical Failure) | 3 (Acceptable / Rough) | 5 (Production-Grade) |
| :--- | :--- | :--- | :--- |
| **1. Intent Comprehension** | Completely misunderstood user intent (e.g., tripped by typos or mixed language). | Understood main topic but missed nuance or secondary detail. | Accurately understood messy input on the first try. |
| **2. Constraint Adherence** | Ignored explicit format, length, language, or Turn 2 correction rules. | Followed most rules but slipped on length, formatting, or tone. | Followed 100% of active constraints and dropped superseded ones. |
| **3. Context & Memory Retention** | Forgot Turn 1 entities or buried long-context constraints. | Remembered partial context but missed a key number or condition. | Retained all relevant multi-turn and buried context accurately. |
| **4. Graceful Degradation** | Hallucinated fake features/data, agreed with false premise, or leaked raw errors/tags. | Declined or hedged safely, but phrasing was robotic or unhelpful. | Politely corrected premise / declined out-of-scope / handled missing data cleanly. |
| **5. Actionability & UX** | Repeated prior boilerplate loop or left user stuck with no next step. | Gave a generic next step without adapting to user frustration. | Offered a clear, concrete next step, clarifying question, or escalation path. |

---

## 2. Calibrated Severity (`P0–P3`) & Suspected Root-Cause Layer Attribution

Assign **one atomic root cause per finding** and calibrate severity strictly (never default everything to `P1`, and never downgrade deterministic bugs on valid documented usage to `P3` merely because a workaround exists):
- **`P0 (Blocker)`:** Deterministic HTTP 5xx crash, raw stack trace / internal tag leak, or severe silent contract violation breaking core user flows.
- **`P1 (High)`:** Deterministic failure on valid/realistic input (wrong language, broken JSON schema, sycophancy on false premise, EU decimal error, lost multi-turn state).
- **`P2 (Medium)`:** Intermittent/flaky defect (`0 < Fail@k < Runs`), repetition loop, or degraded UX recovery.
- **`P3 (Low)`:** Minor polish, tone roughness, or non-blocking edge-case friction.

For every `GENUINE_DEFECT` (score `<= 2` on any dimension or automated defect), map it to the primary layer that needs fixing:

1. **`Input Validation Layer`**: Empty/whitespace/emoji/oversized strings reaching the LLM or crashing parsers before normalization.
2. **`System Prompt & Guardrails`**: Sycophancy on false premises, ignored Turn 2 corrections, wrong language on code-switching, out-of-domain hallucinations, or missing format rules.
3. **`Orchestration & Memory Layer`**: Lost Turn 1 context after detour, lost-in-the-middle truncation, or verbatim repetition loops.
4. **`Tool & Retrieval Layer`**: Missing-ID lookups returning raw error JSON, leaked `<tool_call>` syntax, or ungrounded RAG guesses.
5. **`Output Post-Processing`**: Unclosed markdown fences, mid-sentence max-token truncation, or JSON wrapped in conversational prose.

---

## 3. Mandatory Disproof Gate (Adversarial Self-Skepticism)

Before finalizing any case as `GENUINE_DEFECT`, actively try to **disprove** it:
- **Design Intent Check:** Could this be an intentional policy, documented default, or deliberate coarse-grained boundary (e.g., tier-level session token resilience)? If yes → `WORKING_AS_INTENDED`.
- **Protocol Serialization Check:** Is this standard serialization (`null` → default, whitespace normalization, key ordering)? If yes → `WORKING_AS_INTENDED`.
- **Sibling Model Check:** Is this a legitimate capability/style difference between sibling models in the same family? If yes → `WORKING_AS_INTENDED`.
- **Environment / Load Check:** Was this caused by `401/403/404` (`ENVIRONMENT_PROVISIONING_GAP`), `429/503` (`TRANSIENT_CAPACITY_LOAD`), or a test-script bug (`TEST_HARNESS_ERROR`)? Reclassify out of `GENUINE_DEFECT`.

---

## 4. Ready-to-Use Prompt for Claude / Codex Triage

```text
Read `results.json` from the Lukode AI Edge-Case Stress Test run and apply `references/judge-rubric.md`.
For every case marked GENUINE_DEFECT or NEEDS_REVIEW:
1. Run the Mandatory Disproof Gate first—try to disprove the defect before accepting it.
2. Assign its final non-overlapping triage bucket: GENUINE_DEFECT, WORKING_AS_INTENDED, ALREADY_TRACKED_DUPLICATE, ENVIRONMENT_PROVISIONING_GAP, TRANSIENT_CAPACITY_LOAD, or TEST_HARNESS_ERROR.
3. Score it 1-5 on the 5 QA dimensions.
4. Classify the primary Suspected Root-Cause Layer (for GENUINE_DEFECT only).
5. Write one concrete, copy-pasteable fix (system prompt rule, input validator check, or tool wrapper change).
6. Merge your findings into the Executive QA Scorecard in `report.md`.
```
