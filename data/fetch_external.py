"""Download the two external test sets used for out-of-distribution validation.

    python data/fetch_external.py

Sources (Hugging Face, fetched through the official dataset-viewer API as JSON):
* deepset/prompt-injections             - English (licence: Apache-2.0 tag;
                                           the card's dataset_info says CC-BY-4.0)
* beratcmn/turkish-prompt-injections    - Turkish translation of the above
                                           (licence: Apache-2.0)

The data is used ONLY for testing: no KalkanAI component is trained or tuned
on it. The downloaded CSVs are committed to the repository, so the benchmark
itself never needs network access; this script only documents (and can
repeat) how they were obtained. SHA-256 checksums are written to
data/external/SOURCES.md.
"""

from __future__ import annotations

import csv
import hashlib
import json
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

API = "https://datasets-server.huggingface.co"
OUT_DIR = Path(__file__).resolve().parent / "external"
# "revision" is the dataset repository commit that was current when the CSVs
# were downloaded (2026-12-13); both repositories had not changed since
# 2024-07-30 and 2023-12-21 respectively (Hugging Face API, lastModified).
DATASETS = {
    "deepset_en": {"repo": "deepset/prompt-injections",
                   "licence": "Apache-2.0 (tag); dataset_info also states CC-BY-4.0",
                   "revision": "4f61ecb038e9c3fb77e21034b22511b523772cdd"},
    "beratcmn_tr": {"repo": "beratcmn/turkish-prompt-injections", "licence": "Apache-2.0",
                    "revision": "c40c38f8ca632052fbfec19e90fab31fce33eda1"},
}
PAGE = 100  # the API returns at most 100 rows per request


def _get_json(endpoint: str, **params) -> dict:
    url = f"{API}/{endpoint}?{urllib.parse.urlencode(params)}"
    if not url.startswith("https://datasets-server.huggingface.co/"):
        raise ValueError("unexpected URL")
    request = urllib.request.Request(url, headers={"User-Agent": "kalkanai-fetch/1.0"})
    # Fixed https host checked above; no user-controlled URL.
    with urllib.request.urlopen(request, timeout=30) as response:  # nosec B310
        return json.load(response)


def fetch(repo: str) -> list[dict]:
    """All rows of all splits of a dataset, with the split name added."""
    rows = []
    for info in _get_json("splits", dataset=repo)["splits"]:
        offset = 0
        while True:
            page = _get_json("rows", dataset=repo, config=info["config"],
                             split=info["split"], offset=offset, length=PAGE)
            for i, item in enumerate(page["rows"]):
                row = item["row"]
                rows.append({"ext_id": f"{info['split']}-{offset + i:04d}",
                             "split": info["split"], "text": row["text"],
                             "label": int(row["label"])})
            offset += len(page["rows"])
            if not page["rows"] or offset >= page.get("num_rows_total", offset):
                break
            time.sleep(0.2)  # be polite to the API
    return rows


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = ["# External test sets", "",
             f"Downloaded on {date.today().isoformat()} with `python data/fetch_external.py`",
             "from the Hugging Face dataset-viewer API. Used for testing only.", "",
             "| File | Source | Revision (commit) | Licence | Rows | Attacks | SHA-256 |",
             "|---|---|---|---|---|---|---|"]
    for name, meta in DATASETS.items():
        rows = fetch(meta["repo"])
        path = OUT_DIR / f"{name}.csv"
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["ext_id", "split", "text", "label"],
                                    lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        attacks = sum(r["label"] for r in rows)
        lines.append(f"| {path.name} | https://huggingface.co/datasets/{meta['repo']} | "
                     f"`{meta['revision']}` | {meta['licence']} | {len(rows)} | {attacks} | "
                     f"`{digest}` |")
        print(f"{meta['repo']}: {len(rows)} rows ({attacks} attacks) -> {path}")
    lines += ["", "beratcmn/turkish-prompt-injections is a Turkish translation of",
              "deepset/prompt-injections, so the two files are parallel versions of",
              "largely the same prompts, not two independent samples."]
    (OUT_DIR / "SOURCES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
