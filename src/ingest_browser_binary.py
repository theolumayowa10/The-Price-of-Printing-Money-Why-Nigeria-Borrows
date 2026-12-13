"""Reassemble a binary file (xlsx, pdf) sent by the desktop browser as base64 chunks.

Usage
-----
python -I src/ingest_browser_binary.py <raw_subdir> <file_name> <tool_result_1> [<tool_result_2> ...]

Each tool result holds {chunk, total_chunks, sha256, b64, url, ...}. Chunks are
concatenated in chunk order, decoded, and the SHA-256 computed in the browser is
re-checked here. A mismatch aborts: nothing is written. The decoded file goes to
data/raw/<raw_subdir>/<file_name> with a sidecar <file_name>.provenance.json and
a manifest row.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import json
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


def main() -> None:
    subdir, name, parts = sys.argv[1], sys.argv[2], [Path(p) for p in sys.argv[3:]]
    payloads = sorted((load(p) for p in parts), key=lambda d: d["chunk"])
    total = payloads[0]["total_chunks"]
    if [d["chunk"] for d in payloads] != list(range(1, total + 1)):
        raise SystemExit(f"Missing chunks: got {[d['chunk'] for d in payloads]} of {total}")
    data = base64.b64decode("".join(d["b64"] for d in payloads))
    sha = hashlib.sha256(data).hexdigest()
    if sha != payloads[0]["sha256"]:
        raise SystemExit(f"SHA-256 mismatch: browser {payloads[0]['sha256']} vs local {sha}")
    out_dir = RAW / subdir
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / name
    if out.exists():
        raise SystemExit(f"Refusing to overwrite raw file {out}")
    out.write_bytes(data)
    meta = {k: v for k, v in payloads[0].items() if k not in ("b64", "chunk")}
    meta["ingested_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (out_dir / f"{name}.provenance.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    new = not MANIFEST.exists()
    with MANIFEST.open("a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["file", "batch", "retrieved_utc", "origin", "ingested_utc", "sha256", "bytes"])
        w.writerow([str(out.relative_to(ROOT)), meta.get("batch", ""), meta.get("retrieved_utc", ""),
                    meta.get("url", meta.get("origin", "")), meta["ingested_utc"], sha, len(data)])
    print(f"wrote {out} ({len(data):,} bytes) sha256 verified {sha[:12]}")


if __name__ == "__main__":
    main()
