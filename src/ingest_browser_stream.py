"""Reassemble several binary files sent as one base64 stream in numbered chunks.

Usage
-----
python -I src/ingest_browser_stream.py <raw_subdir> <chunk_file_1> ... <chunk_file_N>

Chunk 1 carries an index of files: [{url, name, sha256, bytes, start, end}], with
start/end as offsets into the concatenated base64 stream. Every file is decoded
and its SHA-256 (computed in the browser before transfer) is re-checked. Any
missing chunk or hash mismatch aborts before anything is written.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = RAW / "manifest.csv"


def load(path: Path) -> dict:
    wrapper = json.loads(path.read_text(encoding="utf-8"))
    text = wrapper[0]["text"] if isinstance(wrapper, list) else wrapper
    if "[truncated: content too large" in text:
        raise SystemExit(f"{path} was truncated by the device bridge.")
    text = text.split("\n\n(captured at origin")[0]
    return json.loads(text, strict=False)


def safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")


def main() -> None:
    subdir, files = sys.argv[1], [Path(p) for p in sys.argv[2:]]
    chunks = sorted((load(p) for p in files), key=lambda d: d["chunk"])
    total = chunks[0]["total_chunks"]
    if [c["chunk"] for c in chunks] != list(range(1, total + 1)):
        raise SystemExit(f"Missing chunks: {[c['chunk'] for c in chunks]} of {total}")
    head = chunks[0]
    stream = "".join(c["b64"] for c in chunks)
    decoded = []
    for f in head["index"]:
        data = base64.b64decode(stream[f["start"]:f["end"]])
        sha = hashlib.sha256(data).hexdigest()
        if sha != f["sha256"] or len(data) != f["bytes"]:
            raise SystemExit(f"Hash/size mismatch for {f['name']}")
        decoded.append((f, data, sha))
    out_dir = RAW / subdir
    out_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    new = not MANIFEST.exists()
    with MANIFEST.open("a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["file", "batch", "retrieved_utc", "origin", "ingested_utc", "sha256", "bytes"])
        for f, data, sha in decoded:
            out = out_dir / safe_name(f["name"])
            if out.exists():
                raise SystemExit(f"Refusing to overwrite {out}")
            out.write_bytes(data)
            w.writerow([str(out.relative_to(ROOT)), head.get("batch", ""), head.get("retrieved_utc", ""),
                        f["url"], now, sha, len(data)])
            print(f"wrote {out.name} ({len(data):,} bytes) sha256 verified")
    (out_dir / "_index.provenance.json").write_text(
        json.dumps({k: v for k, v in head.items() if k != "b64"}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
