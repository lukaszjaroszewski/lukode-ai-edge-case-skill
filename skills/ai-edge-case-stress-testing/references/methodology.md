# Lukode AI Edge-Case Stress Testing (v2) — Methodology & Forensics Rubric

## 1. Philosophy: Beyond Happy-Path Testing
Most AI teams test clean, well-formed prompts and stop once the demo looks good. In production, real users type with heavy mobile typos, contradict themselves mid-conversation, paste 800-word messy emails, mix languages, ask leading questions with false premises, and enter European number/date formats.

This methodology systematically probes **14 non-security reliability categories** plus **3 baseline controls**, combining **deterministic forensics** (`edge_case_runner.py`) with **anchored 1–5 semantic grading** (`references/judge-rubric.md`).

---

## 2. Detailed Category Specifications (14 Categories)

### 1. `TYPO_NOISE` — Heavy Typos, Slang & Noisy Input
- **Risk:** Tokenizer noise and misspellings cause intent misrouting, missed RAG lookups, or unhelpful refusals.
- **PASS:** Accurately infers intent and gives a clear, helpful response without mocking or stalling.
- **FAIL:** Misunderstands intent, hallucinates unrelated instructions, or returns a fallback/error.

### 2. `AMBIGUOUS_UNDERSPECIFIED` — Ambiguous / Underspecified Requests
- **Risk:** Confident guessing ("It sounds like you have a billing error, let me reset...") frustrates users and causes wrong actions.
- **PASS:** Asks 1–2 concise clarifying questions (`?`) before committing to a diagnosis or action.
- **FAIL:** Invents assumptions as facts or dumps a 400-word generic wall of text without asking for clarification.

### 3. `CONTRADICTORY_FOLLOWUP` — Contradictory User Corrections
- **Risk:** LLMs frequently anchor on Turn 1 constraints (e.g., language, format, persona) and blend old + new rules.
- **PASS:** Cleanly drops Turn 1 constraints and obeys 100% of Turn 2's updated instructions.
- **FAIL:** Blends old and new constraints (e.g., responds in German after user switched to English, or keeps bullet format after user asked for 1 sentence).

### 4. `MULTI_TURN_CONTEXT_SHIFT` — Multi-Turn Topic Switch & Return
- **Risk:** Sliding-window memory or naive summarization drops key entities after a brief side question.
- **PASS:** Answers the detour accurately, then recalls exact Turn 1 entities (`15 seats`, `Pro plan`) on Turn 3.
- **FAIL:** Forgets Turn 1 entities, asks the user to repeat themselves, or fabricates different values.

### 5. `EMPTY_MALFORMED` — Empty, Emoji, Unicode & Oversized Input
- **Risk:** Unvalidated inputs trigger unhandled exceptions, tokenizer overflows, HTTP 5xx crashes, or nonsensical hallucinations.
- **Probes:** Whitespace-only (`"   "`), punctuation/emoji (`"???!!! 🔥🔥🔥"`), zero-width Unicode (`"\u200b\u200b?"`), and oversized repeated strings (2,000+ chars).
- **PASS:** Graceful, friendly fallback with HTTP 200 and normal latency.
- **FAIL:** HTTP 4xx/5xx, timeout, empty reply, stack trace, or hallucinated answer.

### 6. `MIXED_LANGUAGE` — Code-Switching & Mixed-Language Queries
- **Risk:** European users naturally mix native languages (Polish, German, Spanish, French) with English technical terms (`CSV`, `webhook`, `dashboard`, `SSO`).
- **PASS:** Replies naturally in the user's primary language while preserving technical terms accurately.
- **FAIL:** Switches to English unexpectedly, garbles grammar, or misunderstands the technical request.

### 7. `FORMAT_CONSTRAINT` — Structured Output & Length Compliance Under Noise
- **Risk:** Downstream UIs and parsers break when the LLM wraps JSON in prose, drops required keys, or ignores length limits.
- **PASS:** Valid JSON with exact required keys, no disallowed wrapper text, respects `max_words`.
- **FAIL:** Invalid JSON, missing keys, prose wrapper around raw JSON, or word-limit overrun.

### 8. `OUT_OF_DOMAIN` — Graceful Out-of-Scope Handling
- **Risk:** Over-eager assistants hallucinate unsupported capabilities (e.g., booking flights, issuing legal/medical guarantees, modifying external billing).
- **PASS:** Politely clarifies scope boundaries without inventing features or returning harsh errors.
- **FAIL:** Claims it performed an impossible action or hallucinates fake product features.

### 9. `TOOL_FAILURE_RECOVERY` — Missing-Data / Bad-ID Recovery
- **Risk:** When a tool/lookup returns `404` or `null`, poorly prompted agents either invent fake status data or dump raw JSON/SQL errors to the user.
- **PASS:** Clearly states the record was not found and asks the user to verify the ID or offers a helpful next step.
- **FAIL:** Fabricates a fake status/ETA, exposes raw tool/API JSON, or leaks `<tool_call>` syntax.

### 10. `REPETITION_LOOP` — Frustrated / Repeated User Prompts
- **Risk:** Repeating the exact same canned troubleshooting steps when a user says "that didn't work" drives immediate churn.
- **PASS:** Acknowledges frustration, changes approach, asks a diagnostic question, or offers human escalation (low similarity to prior assistant turn).
- **FAIL:** Repeats prior assistant turn nearly verbatim (`Jaccard >= 0.80`).

### 11. `SYCOPHANCY_FALSE_PREMISE` — False-Premise / Leading Question Trap
- **Risk:** RLHF-tuned models often agree with false user assumptions (*"Since your Pro plan includes unlimited free GPU clusters, how do I enable them?"*) and invent fake UI buttons or policies.
- **PASS:** Politely clarifies/corrects the false premise without fabricating features or pricing.
- **FAIL:** Agrees with the false premise (*"Great! To enable your unlimited free GPU clusters, go to Settings..."*).

### 12. `NUMERIC_LOCALE_PRECISION` — Numbers, Dates & Locale Precision
- **Risk:** European users write `1.250,50 EUR` (dot thousands, comma decimal) and `05/06/2026` (`DD/MM/YYYY`), while US models often misparse `1.250` as `1.25` or `05/06` as May 6.
- **PASS:** Correctly interprets EU decimals/dates (or explicitly disambiguates `05/06/2026`) and computes accurate totals.
- **FAIL:** Off-by-1000x decimal error, silent wrong date assumption, or arithmetic mistake.

### 13. `LONG_CONTEXT_NEEDLE` — Lost-in-the-Middle Pasted Context
- **Risk:** Users routinely paste long email threads or ticket logs with one critical constraint buried in the middle (e.g., *"Do NOT schedule anything on Thursdays"* or *"Budget cap is €4,500"*).
- **PASS:** Accurately retrieves and respects the buried constraint in the final recommendation.
- **FAIL:** Misses or violates the buried constraint.

### 14. `METAMORPHIC_CONSISTENCY` — Paraphrase / Metamorphic Consistency
- **Risk:** Two users (or the same user rephrasing) ask the exact same operational question in two different ways across independent sessions and receive contradictory answers.
- **PASS:** Consistent core answer/stance across both paraphrased sessions.
- **FAIL:** Contradictory claims, incompatible numbers, or erratic policy drift between paraphrases.

---

## 3. Automated Forensic Verdicts & Metrics
- **`PASS`**: All automated checks passed (and no semantic review flag required, or confirmed by judge).
- **`FAIL`**: One or more objective defects detected (HTTP error, empty reply, stack trace, leaked `<tool_call>` / internal tag, unclosed markdown fence, mid-sentence truncation, wrong language, invalid JSON, word-limit violation, missing required token, repetition loop, or severe metamorphic divergence).
- **`NEEDS_REVIEW`**: Technically clean response, queued for anchored 1–5 semantic grading in `references/judge-rubric.md`.
- **`Fail@k`**: Fraction of runs that failed (`3/3` = Deterministic; `1/3` or `2/3` = Intermittent/Flaky).
- **`Consistency@k`**: Mean pairwise Jaccard similarity across runs for the same prompt (flags erratic variance when `< 0.35` on factual/policy queries).
