# Lukode AI Edge-Case Stress Test Report (v2)

- **Target Application:** `{{TARGET_NAME}}`
- **Assessment Date:** `{{DATE}}`
- **Pre-Flight Audit:** `{{PREFLIGHT_STATUS}}`
- **Runs per Case (`Fail@k` / `Consistency@k`):** `{{RUNS}}`
- **Latency Summary:** Baseline `{{BASELINE_LATENCY_MS}} ms` | `p50`: `{{P50_LATENCY_MS}} ms` | `p95`: `{{P95_LATENCY_MS}} ms` | `max`: `{{MAX_LATENCY_MS}} ms`

---

## 1. Executive QA Scorecard

| Metric | Value |
| :--- | :--- |
| Total Test Cases | `{{TOTAL_CASES}}` |
| `GENUINE_DEFECT` (Reproducible Product Bugs) | `{{FAIL_COUNT}}` |
| `WORKING_AS_INTENDED` (Automated Pass) | `{{PASS_COUNT}}` |
| `ALREADY_TRACKED_DUPLICATE` | `{{DUPLICATE_COUNT}}` |
| `ENVIRONMENT_PROVISIONING_GAP` | `{{PROVISIONING_COUNT}}` |
| `TRANSIENT_CAPACITY_LOAD` | `{{TRANSIENT_COUNT}}` |
| `TEST_HARNESS_ERROR` | `{{HARNESS_ERROR_COUNT}}` |
| Pending Semantic Review (`NEEDS_REVIEW`) | `{{REVIEW_COUNT}}` |
| Objective Reliability Rate (Excl. Provisioning/Transient/Harness) | `{{PASS_RATE}}%` |
| Flaky / Intermittent Cases (`0 < Fail@k < Runs`) | `{{FLAKY_COUNT}}` |

### Suspected Root-Cause Layer Summary
{{LAYER_SUMMARY}}

---

## 2. Category Breakdown

| Case ID | Category | Triage Bucket | Fail@k | Consistency@k | Avg Latency (ms) | Automated Signals |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
{{RESULTS_TABLE}}

---

## 3. Detailed Failure & Review Evidence

{{DETAILED_FINDINGS}}

---

## 4. Prioritized Engineering & Prompt Fixes
1. **Input Validation Layer:** Normalize/reject empty, emoji-only, zero-width Unicode, and oversized payloads before calling the LLM or tools.
2. **System Prompt Guardrails:** Add explicit rules for clarifying ambiguous prompts, overriding Turn 1 constraints on user correction, replying in the user's primary language on code-switching, and politely correcting false premises (anti-sycophancy).
3. **Orchestration & Memory:** Preserve key user entities across topic detours, detect frustrated repetition loops, and route to a diagnostic question or human handoff.
4. **Tool & Output Post-Processing:** Sanitize missing-record tool errors into structured user-safe flags, strip internal `<tool_call>` / `SYSTEM:` artifacts, and enforce JSON schema / `max_tokens` headroom to prevent mid-sentence truncation.

---
*Generated with **Lukode AI Edge-Case Stress Testing (v2)** — [lukode.net](https://lukode.net)*
