"""Verify the exact RC2 inputs, including archived paths, without changing the demo."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RELEASE = "7e7edac15c0cd05fc48da894b86ef0c863ee237204409768d7688d689cbdd8b0"


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"RC2 checksum mismatch: {path}")
    return data


def check_source(root=HERE, *, audit=False, strict_env=False):
    """Reconstruct just the recorded files in a temporary tree for the historical audit."""
    lock = checked(root / "execution.lock.json", RELEASE)
    hashes = json.loads(lock)["sha256"]
    manifest = checked(root / "dataset/manifest.json", hashes["dataset/manifest.json"])
    sources = {root.parent / name: digest
               for name, digest in json.loads(manifest)["sha256"].items()}
    sources.update({(root / name).resolve(): digest for name, digest in hashes.items()})
    with TemporaryDirectory(prefix="cs217-rc2-") as folder:
        workspace = Path(folder)
        bench = workspace / "benchmark_300"
        for original, digest in sources.items():
            name = original.relative_to(root.parent)
            if name.as_posix() == "app.py":
                source = root / "rc2_reference/app.py.txt"
            elif name.parts[0] == "data" and not original.exists():
                source = root / "rc2_reference" / name
            else:
                source = original
            data = checked(source, digest)
            if audit or strict_env:
                dest = workspace / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
        if audit or strict_env:
            (bench / "execution.lock.json").write_bytes(lock)
        if audit:
            subprocess.run([sys.executable, "-B", "-X", "utf8", "validate_dataset.py"],
                           cwd=bench, check=True)
        if strict_env:
            subprocess.run([sys.executable, "-B", "-X", "utf8", "release_lock.py"],
                           cwd=bench, check=True)
    return RELEASE


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", action="store_true", help="Also check dataset separation (openpyxl).")
    parser.add_argument("--strict-env", action="store_true", help="Require the original RC2 Python and packages.")
    args = parser.parse_args()
    print("RC2 source OK:", check_source(audit=args.audit, strict_env=args.strict_env))
