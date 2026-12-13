"""Ingest a JSON payload captured by the desktop browser into the raw layer.

Why this exists
---------------
The analysis workspace cannot reach World Bank, IMF, CBN, NBS or DMO servers
(egress policy returns HTTP 403). Data is therefore fetched by the Claude
desktop app's built-in browser on the analyst's PC, and the browser tool's
JSON result is saved by the harness to a local file. This script copies that
payload, byte-for-byte as parsed JSON, into data/raw/ and records provenance.

Usage
-----
python -I src/ingest_browser_payload.py <tool_result_file> <raw_subdir> <batch_name>

The raw layer is never edited after ingest. Every file gets a SHA-256 hash and
a manifest row (data/raw/manifest.csv).
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = RAW / "manifest.csv"


def extract_payload(tool_result_path: Path) -> dict:
    """The harness stores results as [{type:'text', text:'<json>\\n\\n(captured at origin ...)'}, ...]."""
    wrapper = json.loads(tool_result_path.read_text(encoding="utf-8"))
    text = wrapper[0]["text"] if isinstance(wrapper, list) else wrapper
    # The device bridge truncates results above ~256 KB and appends a notice.
    # A truncated payload must never enter the raw layer.
    if "[truncated: content too large" in text:
        raise SystemExit("Payload was truncated by the device bridge; re-fetch in smaller chunks.")
    # Strip the trailing provenance note the browser tool appends after the JSON body.
    marker = "\n\n(captured at origin"
    if marker in text:
        text = text.split(marker)[0]
    # strict=False: some source labels contain raw control characters (tabs/newlines)
    # that the browser tool emits unescaped inside strings.
    return json.loads(text, strict=False)


def main() -> None:
    src, subdir, batch = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    payload = extract_payload(src)
    out_dir = RAW / subdir
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{batch}.json"
    if out.exists():
        raise SystemExit(f"Refusing to overwrite raw file {out}; raw layer is append-only.")
    body = json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True)
    out.write_text(body, encoding="utf-8")
    sha = hashlib.sha256(body.encode("utf-8")).hexdigest()

    new = not MANIFEST.exists()
    with MANIFEST.open("a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["file", "batch", "retrieved_utc", "origin", "ingested_utc", "sha256", "bytes"])
        w.writerow([
            str(out.relative_to(ROOT)), batch, payload.get("retrieved_utc", ""),
            payload.get("origin", ""), datetime.now(timezone.utc).isoformat(timespec="seconds"),
            sha, len(body.encode("utf-8")),
        ])
    print(f"wrote {out} ({len(body):,} chars) sha256={sha[:12]}")


if __name__ == "__main__":
    main()
