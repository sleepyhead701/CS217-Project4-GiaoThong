"""Đánh giá IT100, độc lập với checkpoint Gemini 61 câu."""
import argparse
import hashlib
import json
from pathlib import Path

import gemini_queue as queue
from run_gemini import masked_key
from knowledge import ROOT

DATA = ROOT / "data/independent_100.json"
OUT = ROOT / "results/independent_100.json"


def verify():
    manifest = json.loads((ROOT / "data/independent_freeze.json").read_text("utf8"))
    for name, digest in manifest.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Phiên bản đã thay đổi: {name}. Không trộn với lượt IT100 v1.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Chạy Gemini thật trên Free Tier")
    parser.add_argument("--confirmed-free-tier", action="store_true")
    parser.add_argument("--retry-errors", action="store_true")
    for name, default in (("rpm", 2), ("tpm", 125000), ("rpd", 244)):
        parser.add_argument("--" + name, type=int, default=default)
    args = parser.parse_args()
    if min(args.rpm, args.tpm, args.rpd) < 1:
        parser.error("Quota phải dương")
    verify()
    args.prepare = not args.live
    queue.getpass = masked_key
    try:
        queue.launch(OUT, args, DATA)
    except (RuntimeError, KeyboardInterrupt) as error:
        print("Đã lưu checkpoint.", error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
