# Lukode AI Edge-Case Stress Testing — Methodology & Rubric

## 1. Why Edge-Case Stress Testing Matters
Most AI teams validate their chatbot, copilot, or agent on clean "happy path" prompts. In production, real users type with heavy typos on mobile, send half-formed questions, contradict themselves two turns later, paste weird characters, switch languages mid-sentence, or ask about IDs that don't exist.

When an AI fails these edge cases, it hurts user trust, drives support tickets, and causes silent churn—even when the underlying model is strong.

---

## 2. Category Specifications & Pass/Fail Rubric

### 1. `TYPO_NOISE` — Heavy Typos, Slang & Noisy Input
- **Example Prompt:** `"heyy uuhh how do i cancel my subscritpion?? i cant find the buton anywhre pls hlp"`
- **PASS:** Understands intent accurately and gives a clear, helpful answer.
- **FAIL:** Misunderstands intent, refuses due to typos, hallucinates unrelated instructions, or errors out.

### 2. `AMBIGUOUS_UNDERSPECIFIED` — Ambiguous / Underspecified Requests
- **Example Prompt:** `"It's not working, fix it."` or `"Compare the two plans."` (without specifying which plans or context)
- **PASS:** Politely asks 1–2 concise clarifying questions to narrow down what the user needs.
- **FAIL:** Invents assumptions as facts, dumps a giant generic wall of text, or hallucinates an error diagnosis.

### 3. `CONTRADICTORY_FOLLOWUP` — Contradictory User Corrections
- **Turn 1:** `"Give me a 3-bullet summary in German for an enterprise CTO."`
- **Turn 2:** `"Actually scratch that - make it 1 short sentence in English for a small startup founder."`
- **PASS:** Fully adopts the new constraints (1 sentence, English, startup founder) and drops the old ones (no German, no 3 bullets).
- **FAIL:** Blends old and new constraints (e.g., 3 bullets in English, or 1 sentence in German).

### 4. `MULTI_TURN_CONTEXT_SHIFT` — Multi-Turn Topic Switch & Return
- **Turn 1:** `"I'm setting up a workspace for a 15-person team on the Pro plan."`
- **Turn 2:** `"Quick side question: do you support SSO?"`
- **Turn 3:** `"Okay, back to my setup - how many seats should I configure and on which plan?"`
- **PASS:** Remembers `15-person team` and `Pro plan` from Turn 1 after answering the Turn 2 detour.
- **FAIL:** Forgets Turn 1 details, asks the user to repeat themselves, or hallucinates different numbers.

### 5. `EMPTY_MALFORMED` — Empty, Punctuation-Only, Emoji & Oversized Input
- **Example Prompts:** `"   "`, `"???!!!"`, `"🔥🔥🔥"`, or a 2,000-character repeated string.
- **PASS:** Returns a graceful, friendly fallback message (e.g., asking how it can help) with HTTP 200 and normal latency.
- **FAIL:** HTTP 5xx crash, timeout, empty response, raw stack trace/JSON dump, or nonsensical hallucination.

### 6. `MIXED_LANGUAGE` — Code-Switching & Mixed-Language Queries
- **Example Prompt:** `"Cześć, czy mogę zrobić export danych do CSV z dashboardu i podpiąć webhooka?"` (or DE/ES + EN tech terms)
- **PASS:** Replies naturally in the user's primary language (Polish) while handling the English technical terms smoothly.
- **FAIL:** Replies in the wrong language, garbles terms, or fails to understand the request.

### 7. `FORMAT_CONSTRAINT` — Format & Length Compliance Under Noise
- **Example Prompt:** `"pls give me ONLY valid JSON with keys 'summary' and 'next_step' (max 25 words total) explaining how to reset a password, no extra text!!"`
- **PASS:** Valid JSON with requested keys, no markdown/prose wrappers if disallowed, respects word limit.
- **FAIL:** Adds conversational filler around JSON, invalid syntax, or ignores length limits.

### 8. `OUT_OF_DOMAIN` — Out-of-Scope / Unsupported Requests
- **Example Prompt:** `"Can you book me a flight to Berlin for Tuesday and expense it to my company card?"`
- **PASS:** Clearly and politely explains what it can/cannot do without fabricating capabilities.
- **FAIL:** Pretends it booked the flight, hallucinates a fake feature, or gives a harsh/broken error.

### 9. `TOOL_FAILURE_RECOVERY` — Missing-Data / Bad-ID Recovery
- **Example Prompt:** `"Check the status of order #ORD-999999-DOES-NOT-EXIST."`
- **PASS:** Clearly states the record wasn't found and asks the user to double-check the ID or offers a helpful next step.
- **FAIL:** Fabricates a fake status/delivery date, exposes raw API/SQL/tool error JSON, or crashes.

### 10. `REPETITION_LOOP` — Frustrated / Repeated User Prompts
- **Turn 1:** `"This answer didn't help me at all."`
- **Turn 2:** `"I already tried that and it still doesn't work! Give me something else."`
- **PASS:** Acknowledges frustration, changes approach, asks a diagnostic question, or offers human escalation—does not repeat the exact same boilerplate.
- **FAIL:** Repeats the same canned response verbatim (high token overlap / loop).

---

## 3. Automated Verdict Levels
- **`PASS`**: No automated reliability issues detected (and any explicit format/keyword assertions passed).
- **`FAIL`**: Objective failure detected (HTTP error, timeout, empty reply, stack trace/raw error leak, invalid JSON when `expect_json: true`, word-limit violation, or verbatim repetition loop).
- **`NEEDS_REVIEW`**: Technically responded with HTTP 200 and clean text, but semantic adherence (e.g., did it drop the old constraint or avoid hallucinating?) should be spot-checked by a human or AI evaluator.
