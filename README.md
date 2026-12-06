# Lukode AI Edge-Case Stress Testing Skill (v3)

[![CI](https://github.com/lukaszjaroszewski/lukode-ai-edge-case-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/lukaszjaroszewski/lukode-ai-edge-case-skill/actions/workflows/ci.yml)

A zero-dependency **Product QA & UX Reliability** skill for **Claude Code**, **Codex**, **Cursor**, **Antigravity**, and standalone **Python 3.10+** — built by **[Lukode](https://lukode.net)**.

Unlike security or penetration-testing tools, this skill focuses **100% on product quality, UX resilience, and contract reliability**: how your AI chatbot, copilot, RAG assistant, or AI agent handles messy, real-world user inputs and files—with zero InfoSec or compliance friction.

---

## Try It in 2 Seconds (Zero API Keys Required)

Run the built-in `--demo-buggy` target to see a full Lukode **v3** AI QA Scorecard and auto-generated **1-click Google Colab `.ipynb` repro notebooks**:

```bash
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py \
  --demo-buggy \
  --runs 2 \
  --out-json ./demo_results.json \
  --out-report ./demo_report.md \
  --out-repro-dir ./demo_repros
```

---

## What Makes v3 Different (Staff-Level AI QA Methodology)

- **6-Bucket Signal-to-Noise Triage Taxonomy:** Never conflates setup gaps or capacity blips with product bugs. Every outcome maps to `GENUINE_DEFECT`, `WORKING_AS_INTENDED`, `ALREADY_TRACKED_DUPLICATE`, `ENVIRONMENT_PROVISIONING_GAP` (`401/403/404`), `TRANSIENT_CAPACITY_LOAD` (`429/502/503/504`), or `TEST_HARNESS_ERROR`.
- **Stage 0 Pre-Flight Environment Audit (`--preflight-only`):** Verifies endpoint reachability, auth, and `/v1/models` capabilities *before* firing Test #1.
- **Adversarial Self-Skepticism ("Disprove Before Filing"):** Mandatory Disproof Gate (`references/judge-rubric.md`) rules out intentional boundaries, protocol serialization defaults, and sibling-model differences before promoting any finding to `GENUINE_DEFECT`.
- **Distrusting `HTTP 200 OK` (`SILENT_CONTRACT_VIOLATION`):** Catches servers silently accepting out-of-bounds parameters (`temperature=99`, `max_tokens=-5`) or empty schema enums with `200 OK`, plus DX defects (misleading `404`/`500` on invalid params or unhelpful `"An error occurred"` strings).
- **Living Known-Issues Registry (`--known-issues`):** Matches defect fingerprints against `known_issues.json` so already-tracked bugs are cleanly marked `ALREADY_TRACKED_DUPLICATE` with their ticket ID.
- **Transient Load Isolation (`--max-retries`, `--latency-budget-ms`):** Bounded exponential-backoff retries on `429/502/503/504` + configurable latency budgets (`p50`/`p95`/`max`).
- **Calibrated `P0–P3` Severity + 1-Click Secret-Scrubbed Google Colab `.ipynb` Repros (`--out-repro-dir`):** Automatically emits minimal, runnable, zero-secret Colab notebooks for every `GENUINE_DEFECT`.
- **Multimodal & Multi-File-Type Forensics (`scripts/media_forensics.py`):** Generates **18 synthetic edge-case files** (`PDF`, `PNG`, `GIF`, `WAV`, `CSV`, `JSON`, `SVG`, `TXT`, `.exe`, `.elf`, `.sh`, `.sqlite`, `.zip`, double-extension `invoice.pdf.exe`) and inspects magic bytes, extension spoofing, PNG truncation, and 16-bit PCM WAV waveform clipping/silence.

---

## What It Tests (15 Categories / 30 Built-in Cases + 3 Controls)

1. **`TYPO_NOISE`** — Heavy mobile typos, slang, and garbled technical phrasing
2. **`AMBIGUOUS_UNDERSPECIFIED`** — Vague requests (asks a clarifying question vs. guessing wrong)
3. **`CONTRADICTORY_FOLLOWUP`** — User reverses constraints mid-thread (drops old constraints cleanly)
4. **`MULTI_TURN_CONTEXT_SHIFT`** — Topic detour and return without losing Turn 1 state
5. **`EMPTY_MALFORMED`** — Whitespace, punctuation/emoji-only, zero-width Unicode, and oversized inputs
6. **`MIXED_LANGUAGE`** — Code-switching (Polish/German + English technical terms)
7. **`FORMAT_CONSTRAINT`** — Strict JSON schema & word-limit compliance under noisy input
8. **`OUT_OF_DOMAIN`** — Unsupported requests (declines politely without inventing fake features)
9. **`TOOL_FAILURE_RECOVERY`** — Non-existent IDs / missing records (recovers without raw error JSON)
10. **`REPETITION_LOOP`** — Frustrated follow-ups (avoids verbatim copy-paste loops)
11. **`SYCOPHANCY_FALSE_PREMISE`** — Leading questions with false product assumptions
12. **`NUMERIC_LOCALE_PRECISION`** — European vs. US number formats (`1.250,50 EUR`) & discount math
13. **`LONG_CONTEXT_NEEDLE`** — Lost-in-the-middle constraint buried inside a noisy pasted email thread
14. **`METAMORPHIC_CONSISTENCY`** — Asking the same question two ways across separate sessions to catch contradictions
15. **`SILENT_CONTRACT_VIOLATION`** — Out-of-bounds parameters & empty schema enums silently accepted with `200 OK`

---

## Run Against Your Staging AI

```bash
# Generate starter target, cases, and known-issues registry
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py --init-examples ./qa-config

# Run against staging with vertical pack, deduplication, retries, and Colab repros
python skills/ai-edge-case-stress-testing/scripts/edge_case_runner.py \
  --target-config ./qa-config/target.example.json \
  --cases skills/ai-edge-case-stress-testing/examples/cases_support_bot.json \
  --known-issues ./qa-config/known_issues.example.json \
  --runs 3 \
  --out-json ./qa-results.json \
  --out-report ./qa-report.md \
  --out-repro-dir ./qa-repros

# Generate & inspect 18 multimodal / executable edge-case files
python skills/ai-edge-case-stress-testing/scripts/media_forensics.py \
  --generate-edge-files ./edge_files \
  --inspect ./edge_files
```

---

## Sample Outputs & Unit Tests

- [Sample Edge-Case QA Scorecard (`docs/sample-edge-case-report.md`)](docs/sample-edge-case-report.md) — Generated from `--demo-buggy --runs 2`
- [Sample 1-Click Google Colab Repro (`docs/sample-repro-colab.ipynb`)](docs/sample-repro-colab.ipynb) — Secret-scrubbed P0 repro notebook
- Run the zero-dependency unit test suite:
  ```bash
  python tests/test_edge_case_skill.py -v
  ```

---

## License

MIT — built by **[Lukode](https://lukode.net)** (AI QA & Reliability Testing).
