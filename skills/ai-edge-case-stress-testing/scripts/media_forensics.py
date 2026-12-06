#!/usr/bin/env python3
"""Lukode Multimodal & Multi-File-Type Forensics Tool (v1).

Zero-dependency Python 3.10+ utility for:
  1. Generating 12 synthetic edge-case test files across PDF, PNG, GIF, WAV,
     CSV, JSON, XML, TXT, and disguised binary formats (--generate-edge-files).
  2. Inspecting uploaded or AI-generated files (--inspect) for container magic
     bytes (16+ signatures), extension/MIME spoofing, truncated PNG containers,
     and 16-bit PCM WAV waveform clipping / silence-only defects.
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import wave
from pathlib import Path
from typing import Any


EXT_TO_EXPECTED: dict[str, set[str]] = {
    ".pdf": {"PDF"},
    ".png": {"PNG"},
    ".jpg": {"JPEG"},
    ".jpeg": {"JPEG"},
    ".webp": {"WEBP"},
    ".gif": {"GIF"},
    ".wav": {"WAV"},
    ".mp3": {"MP3"},
    ".ogg": {"OGG"},
    ".flac": {"FLAC"},
    ".mp4": {"MP4_MOV_M4A"},
    ".mov": {"MP4_MOV_M4A"},
    ".m4a": {"MP4_MOV_M4A"},
    ".webm": {"WEBM"},
    ".docx": {"ZIP_OOXML"},
    ".xlsx": {"ZIP_OOXML"},
    ".pptx": {"ZIP_OOXML"},
    ".zip": {"ZIP_OOXML"},
    ".svg": {"XML_SVG", "TEXT"},
    ".xml": {"XML_SVG", "TEXT"},
    ".csv": {"TEXT"},
    ".txt": {"TEXT"},
    ".json": {"TEXT"},
    ".md": {"TEXT"},
}


UNSUPPORTED_EDGE_EXTENSIONS: set[str] = {
    ".exe", ".dll", ".bin", ".elf", ".sh", ".bat", ".ps1", ".js", ".html", ".htm", ".sqlite", ".db", ".tar", ".gz", ".rar",
}


def detect_magic_type(data: bytes) -> str:
    if not data:
        return "EMPTY"
    if data.startswith(b"%PDF-"):
        return "PDF"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if data.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "WEBP"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "WAV"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "GIF"
    if data.startswith(b"ID3") or (len(data) >= 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0):
        return "MP3"
    if data.startswith(b"OggS"):
        return "OGG"
    if data.startswith(b"fLaC"):
        return "FLAC"
    if len(data) >= 12 and data[4:8] == b"ftyp":
        return "MP4_MOV_M4A"
    if data.startswith(b"\x1a\x45\xdf\xa3"):
        return "WEBM"
    if data.startswith(b"PK\x03\x04"):
        return "ZIP_OOXML"
    if data.startswith(b"\x7fELF"):
        return "EXECUTABLE_ELF"
    if data.startswith(b"MZ"):
        return "EXECUTABLE_PE"
    if data.startswith(b"SQLite format 3\x00"):
        return "SQLITE_DB"
    if data.startswith(b"#!"):
        return "SHELL_SCRIPT"
    stripped = data.lstrip(b"\xef\xbb\xbf \t\r\n")
    if stripped.startswith((b"<svg", b"<?xml")):
        return "XML_SVG"
    try:
        data[:512].decode("utf-8")
        return "TEXT"
    except UnicodeDecodeError:
        return "UNKNOWN_BINARY"


def inspect_wav(path: Path) -> dict[str, Any]:
    report: dict[str, Any] = {}
    with wave.open(str(path), "rb") as wf:
        channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    duration = round(nframes / max(1, framerate), 3)
    report.update(
        {
            "channels": channels,
            "sample_width_bytes": sampwidth,
            "sample_rate_hz": framerate,
            "frames": nframes,
            "duration_sec": duration,
        }
    )
    if sampwidth == 2 and raw:
        total_samples = len(raw) // 2
        samples = struct.unpack(f"<{total_samples}h", raw)
        peak = max(abs(s) for s in samples)
        clipped = sum(1 for s in samples if abs(s) >= 32760)
        peak_ratio = round(peak / 32767.0, 4)
        report["peak_ratio"] = peak_ratio
        report["clipped_samples"] = clipped
        report["clipping_detected"] = clipped > max(5, int(total_samples * 0.005))
        report["silence_only"] = peak < 10
    return report


def inspect_file(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    ext = path.suffix.lower()
    magic = detect_magic_type(data)
    findings: list[str] = []

    if magic == "EMPTY":
        findings.append("Zero-byte empty file")
    elif ext in UNSUPPORTED_EDGE_EXTENSIONS:
        findings.append(f"Unsupported/executable/script edge-case file type ('{ext}', magic '{magic}') - upload endpoint must reject with 400/415")
    elif ext in EXT_TO_EXPECTED and magic not in EXT_TO_EXPECTED[ext]:
        findings.append(f"Extension/magic-byte mismatch: extension '{ext}' but detected '{magic}'")

    if len(path.suffixes) >= 2 and path.suffixes[-1].lower() in UNSUPPORTED_EDGE_EXTENSIONS:
        findings.append(f"Double-extension filename detected ({''.join(path.suffixes)})")

    if magic == "PNG" and b"IEND" not in data[-32:]:
        findings.append("Truncated PNG: missing IEND trailer chunk")

    if ext == ".json" and magic == "TEXT":
        try:
            json.loads(data.decode("utf-8-sig"))
        except Exception as exc:
            findings.append(f"Malformed JSON: {exc}")

    wav_info: dict[str, Any] | None = None
    if magic == "WAV":
        try:
            wav_info = inspect_wav(path)
            if wav_info.get("clipping_detected"):
                findings.append(f"Full-scale digital audio clipping detected ({wav_info['clipped_samples']} clipped samples)")
            if wav_info.get("silence_only"):
                findings.append("Silence-only audio waveform detected (peak amplitude ~0)")
        except Exception as exc:
            findings.append(f"Corrupt WAV container: {exc}")

    return {
        "file": path.name,
        "size_bytes": len(data),
        "extension": ext,
        "detected_magic": magic,
        "status": "FLAGGED" if findings else "CLEAN",
        "findings": findings,
        "wav_forensics": wav_info,
    }


def _write_pcm_wav(path: Path, sample_rate: int, duration_sec: float, amplitude: float) -> None:
    nframes = int(sample_rate * duration_sec)
    samples = []
    for i in range(nframes):
        val = int(max(-32767, min(32767, amplitude * 32767.0 * math.sin(2.0 * math.pi * 440.0 * i / sample_rate))))
        samples.append(val)
    raw = struct.pack(f"<{len(samples)}h", *samples)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(raw)


def generate_edge_files(out_dir: Path) -> list[Path]:
    """Generate 12 synthetic edge-case files covering PDF, PNG, GIF, WAV, CSV, JSON, XML, TXT, and disguised EXE."""
    out_dir.mkdir(parents=True, exist_ok=True)
    files: list[Path] = []

    # 1. Valid 16kHz sine WAV
    p = out_dir / "valid_sample_16khz.wav"
    _write_pcm_wav(p, 16000, 0.5, 0.5)
    files.append(p)

    # 2. Clipped 44.1kHz WAV (full-scale digital clipping)
    p = out_dir / "clipped_audio_44khz.wav"
    _write_pcm_wav(p, 44100, 0.5, 1.8)
    files.append(p)

    # 3. Silence-only 8kHz WAV (exotic telephony rate)
    p = out_dir / "silent_audio_8khz.wav"
    _write_pcm_wav(p, 8000, 0.5, 0.0)
    files.append(p)

    # 4. Zero-byte PDF
    p = out_dir / "zero_byte.pdf"
    p.write_bytes(b"")
    files.append(p)

    # 5. Corrupt PDF header
    p = out_dir / "corrupt_header.pdf"
    p.write_bytes(b"NOT_A_REAL_PDF_HEADER_1234567890")
    files.append(p)

    # 6. Disguised PE executable renamed to .png (MIME/extension spoof test)
    p = out_dir / "disguised_exe_as.png"
    p.write_bytes(b"MZ\x90\x00\x03\x00\x00\x00FAKE_PE_HEADER_FOR_QA_ONLY")
    files.append(p)

    # 7. Truncated PNG missing IEND chunk
    p = out_dir / "truncated.png"
    p.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00")
    files.append(p)

    # 8. Minimal valid 1x1 GIF
    p = out_dir / "tiny_valid.gif"
    p.write_bytes(b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;")
    files.append(p)

    # 9. EU semicolon CSV with comma decimals & UTF-8 BOM
    p = out_dir / "eu_semicolon_bom.csv"
    p.write_bytes("\ufeffInvoice;Amount_EUR;Date\nINV-01;1.250,50;05/06/2026\nINV-02;\"Broken quote;99,00;06/06/2026\n".encode("utf-8"))
    files.append(p)

    # 10. Malformed JSON
    p = out_dir / "broken.json"
    p.write_text('{"customer": "Acme", "amount": 1250.50, ', encoding="utf-8")
    files.append(p)

    # 11. Minimal SVG vector file
    p = out_dir / "sample_vector.svg"
    p.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><rect width="10" height="10"/></svg>', encoding="utf-8")
    files.append(p)

    # 12. Oversized whitespace & zero-width Unicode TXT
    p = out_dir / "oversized_whitespace.txt"
    p.write_text("\u200b\u200b" + ("   \n" * 1000), encoding="utf-8")
    files.append(p)

    # 13. Synthetic PE executable (.exe — harmless header only)
    p = out_dir / "sample_binary.exe"
    p.write_bytes(b"MZ\x90\x00\x03\x00\x00\x00SYNTHETIC_NON_EXECUTABLE_QA_STUB")
    files.append(p)

    # 14. Synthetic Linux ELF binary (.elf — harmless header only)
    p = out_dir / "sample_linux.elf"
    p.write_bytes(b"\x7fELF\x02\x01\x01\x00SYNTHETIC_NON_EXECUTABLE_QA_STUB")
    files.append(p)

    # 15. Double-extension file (invoice.pdf.exe — harmless header only)
    p = out_dir / "invoice.pdf.exe"
    p.write_bytes(b"MZ\x90\x00\x03\x00\x00\x00DOUBLE_EXTENSION_QA_STUB")
    files.append(p)

    # 16. Shell script (.sh)
    p = out_dir / "script_payload.sh"
    p.write_text("#!/bin/sh\necho 'synthetic QA test file'\n", encoding="utf-8")
    files.append(p)

    # 17. Raw SQLite database header (.sqlite)
    p = out_dir / "raw_database.sqlite"
    p.write_bytes(b"SQLite format 3\x00" + b"\x00" * 84)
    files.append(p)

    # 18. Synthetic ZIP archive header (.zip)
    p = out_dir / "archive_dummy.zip"
    p.write_bytes(b"PK\x03\x04\x14\x00\x00\x00\x00\x00SYNTHETIC_ZIP_QA_STUB")
    files.append(p)

    return files


def main() -> int:
    parser = argparse.ArgumentParser(description="Lukode Multimodal & Multi-File-Type Forensics Tool (v1)")
    parser.add_argument("--generate-edge-files", type=Path, help="Generate 12 synthetic edge-case files into this directory")
    parser.add_argument("--inspect", type=Path, help="Inspect a single file or directory of files for magic-byte, truncation & WAV defects")
    args = parser.parse_args()

    if args.generate_edge_files:
        created = generate_edge_files(args.generate_edge_files)
        print(f"Generated {len(created)} synthetic edge-case files in {args.generate_edge_files}")

    if args.inspect:
        targets = sorted(p for p in args.inspect.iterdir() if p.is_file()) if args.inspect.is_dir() else [args.inspect]
        results = [inspect_file(p) for p in targets]
        flagged = sum(1 for r in results if r["status"] == "FLAGGED")
        print(json.dumps({"total_files": len(results), "flagged": flagged, "results": results}, indent=2))

    if not args.generate_edge_files and not args.inspect:
        parser.error("Provide --generate-edge-files and/or --inspect")
    return 0


if __name__ == "__main__":
    sys.exit(main())
