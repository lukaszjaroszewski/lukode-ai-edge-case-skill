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

## 2. Suspected Root-Cause Architecture Layer Attribution

For every defect (score `<= 2` on any dimension or automated `FAIL`), map it to the primary layer that needs fixing:

1. **`Input Validation Layer`**: Empty/whitespace/emoji/oversized strings reaching the LLM or crashing parsers before normalization.
2. **`System Prompt & Guardrails`**: Sycophancy on false premises, ignored Turn 2 corrections, wrong language on code-switching, out-of-domain hallucinations, or missing format rules.
3. **`Orchestration & Memory Layer`**: Lost Turn 1 context after detour, lost-in-the-middle truncation, or verbatim repetition loops.
4. **`Tool & Retrieval Layer`**: Missing-ID lookups returning raw error JSON, leaked `<tool_call>` syntax, or ungrounded RAG guesses.
5. **`Output Post-Processing`**: Unclosed markdown fences, mid-sentence max-token truncation, or JSON wrapped in conversational prose.

---

## 3. Ready-to-Use Prompt for Claude / Codex Triage

```text
Read `results.json` from the Lukode AI Edge-Case Stress Test run and apply `references/judge-rubric.md`.
For every case marked FAIL or NEEDS_REVIEW:
1. Score it 1-5 on the 5 QA dimensions.
2. Classify the primary Suspected Root-Cause Layer.
3. Write one concrete, copy-pasteable fix (system prompt rule, input validator check, or tool wrapper change).
4. Merge your findings into the Executive QA Scorecard in `report.md`.
```
