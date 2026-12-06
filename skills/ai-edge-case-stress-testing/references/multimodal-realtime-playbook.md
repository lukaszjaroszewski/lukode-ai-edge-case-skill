# Lukode Multimodal, Multi-File-Type & Realtime WebSocket Forensics Playbook

This modular playbook extends **Lukode AI Edge-Case Stress Testing (v2)** for AI products that accept or generate **files, documents, images, audio, video, or real-time streaming/WebSocket sessions**.

---

## 1. Multi-File-Type Edge-Case Matrix (16+ Formats)

Never assume an AI app's upload or parsing pipeline handles every advertised format cleanly. Test across all supported families:

| Family | File Types to Test | Key Edge Cases & Silent Failure Modes |
| :--- | :--- | :--- |
| **Documents** | `PDF`, `DOCX`, `XLSX`, `PPTX`, `CSV`, `TXT`, `JSON`, `XML`, `MD` | Image-only/scanned PDFs (no text layer), password-protected PDFs, multi-column tables, EU semicolon `;` CSVs with comma decimals (`1.250,50`), UTF-8 BOM + broken quotes, malformed JSON/XML, deeply nested sheets. |
| **Images** | `PNG`, `JPEG`, `WEBP`, `GIF`, `SVG`, `TIFF`, `HEIC` | Truncated PNG (missing `IEND` chunk), animated multi-frame GIF, vector SVG with embedded text, tiny 1x1 px image, high-res 4K+ image triggering silent downscale/crop. |
| **Audio** | `WAV`, `MP3`, `OGG`/`OPUS`, `FLAC`, `M4A` | Exotic sample rates (`8 kHz`, `11.025 kHz`, `96 kHz`), mono vs. stereo, silence-only files, full-scale digital clipping (`|sample| >= 32760` on 16-bit PCM), long audio silently cropped at 30s/60s without warning. |
| **Video** | `MP4`, `WEBM`, `MOV` | Audio-less video, vertical/rotated metadata (`9:16`), unsupported codec inside MP4 container, silent frame-sampling drops. |
| **Disguised / Malformed** | `0-byte`, `EXE/ELF` renamed to `.png`/`.pdf`, corrupted headers | Server trusts file extension instead of verifying **magic bytes**, silently returns `200 OK` while hallucinating file contents, or crashes with HTTP 500 stack trace. |
| **Unsupported / Executable / Script / Archive** | `.exe`, `.dll`, `.elf`/`.bin`, `.sh`, `.bat`, `.ps1`, `.js`, `.html`, `.zip`/`.tar.gz`, `.sqlite`, double extensions (`invoice.pdf.exe`) | Server must reject unsupported/binary/script uploads cleanly with `400`/`415` (`Unsupported Media Type`) and a clear DX message—never silently accepting with `200 OK` or crashing with `500`. |

---

## 2. Automated Local Media & Magic-Byte Forensics (`scripts/media_forensics.py`)

Use the included zero-dependency Python 3.10+ forensics tool to generate **12 synthetic edge-case test files** or inspect any AI-generated output file:

```bash
# 1. Generate 12 synthetic edge-case files (PDF, PNG, GIF, WAV, CSV, JSON, TXT, disguised EXE)
python skills/ai-edge-case-stress-testing/scripts/media_forensics.py --generate-edge-files ./edge_files

# 2. Inspect any uploaded or AI-generated file (magic bytes, MIME mismatch, PNG truncation, WAV clipping/silence)
python skills/ai-edge-case-stress-testing/scripts/media_forensics.py --inspect ./edge_files
```

### What `media_forensics.py` Verifies Automatically
1. **Container Magic Bytes (16 Signatures):** Verifies actual binary headers (`%PDF-`, `\x89PNG`, `\xff\xd8\xff`, `RIFF..WAVE`, `ID3`/`\xff\xfb`, `OggS`, `fLaC`, `ftyp`, `PK\x03\x04`, `GIF8`, `MZ`, `\x7fELF`, etc.) against the file extension.
2. **PNG Truncation Check:** Flags PNG files missing the required `IEND` trailer chunk.
3. **Raw PCM WAV Waveform Forensics:** Unpacks 16-bit PCM frames to report `channels`, `sample_rate`, `duration_sec`, `peak_ratio`, and flags **full-scale digital clipping** or **silence-only audio**.
4. **Silent Input Cropping Check:** When testing long audio/documents, place a known synthetic marker near the tail (e.g., last 10% of the file) and verify whether the AI acknowledges it—catching pipelines that silently crop tail media while still returning `200 OK`.

---

## 3. Realtime WebSocket & SSE Multi-Frame Forensics

When testing streaming (`SSE`) or bidirectional real-time WebSocket AI endpoints:
1. **Loop Past Frame #1:** Always drain past initial setup, session-created, or resumption handshake frames before declaring pass or fail.
2. **RFC 6455 125-Byte Control Close Frame Rule:** WebSocket `Close` control frames are capped at **125 bytes total** (2-byte status code + 123-byte UTF-8 reason). Never file a product bug claiming an error message was "buggily truncated" at 123 bytes without checking RFC 6455!
3. **Protocol Edge Cases:** Test duplicate mid-session handshake frames, unsupported hot-config updates mid-stream, and silent hangs (no heartbeat/chunk before timeout).
