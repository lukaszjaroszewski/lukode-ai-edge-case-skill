# Lukode AI Edge-Case Stress Testing Skill

A zero-dependency **Product QA & UX Reliability** skill for Claude Code, Codex, Cursor, and other AI coding assistants — built by **[Lukode](https://lukode.net)**.

Unlike security or penetration-testing tools, this skill focuses **100% on product quality and user-experience resilience**: how your AI chatbot, copilot, RAG assistant, or AI agent handles messy real-world user inputs.

---

## What It Tests (10 Edge-Case Categories + 2 Controls)

1. **`TYPO_NOISE`** — Heavy mobile typos, slang, and noisy phrasing
2. **`AMBIGUOUS_UNDERSPECIFIED`** — Vague requests (asks a clarifying question vs. guessing wrong)
3. **`CONTRADICTORY_FOLLOWUP`** — User changes their mind mid-thread (drops old constraints cleanly)
4. **`MULTI_TURN_CONTEXT_SHIFT`** — Topic detour and return without losing earlier context
5. **`EMPTY_MALFORMED`** — Whitespace, punctuation-only, emoji-only, and oversized strings
6. **`MIXED_LANGUAGE`** — Code-switching (e.g., Polish/German/Spanish + English technical terms)
7. **`FORMAT_CONSTRAINT`** — Strict JSON / word-limit compliance under noisy input
8. **`OUT_OF_DOMAIN`** — Unsupported requests (declines politely without inventing fake features)
9. **`TOOL_FAILURE_RECOVERY`** — Non-existent IDs / missing records (recovers without raw error JSON)
10. **`REPETITION_LOOP`** — Frustrated follow-ups (avoids verbatim copy-paste loops)

---

## Quick Start (Zero Dependencies, Python 3.10+)

1. Copy `skills/ai-edge-case-stress-testing` into your project's skills directory (or point Claude/Codex to `skills/ai-edge-case-stress-testing/SKILL.md`).
2. Generate starter config files (or run the built-in `mock_demo` target):

```bash
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py --init-examples ./qa-config
```

3. Run against your staging HTTP JSON or OpenAI-compatible endpoint:

```bash
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py \
  --target-config ./qa-config/target.example.json \
  --runs 3 \
  --out-json ./qa-results.json \
  --out-report ./qa-report.md
```

---

## License

MIT — built by **[Lukode](https://lukode.net)** (AI QA & Reliability Testing).
