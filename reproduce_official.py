"""Reproduce CS217-Official-v1 offline without modifying the demo or saved results."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
OFFICIAL = "09a17bd98c525ef1792ecd8bcd6fdabe3fa1dc15"
STEPS = (
    "official_benchmark.py",  # No arguments: preflight only.
    "verify_holdout30.py",
    "analyze_official_offline.py",
    "build_evaluation_charts.py",
    "build_report.py",
)
CHECK = (
    "report/DE_CUONG_PROJECT4.md",
    "report/bao_cao.md",
    "results/official_v1/evaluation/strict_metrics.csv",
    "results/official_v1/evaluation/rw50_rubric.csv",
    "results/official_v1/evaluation/it100_comparison.csv",
    "results/official_v1/evaluation/rules_ablation.csv",
)


def main():
    if len(sys.argv) != 1:
        raise SystemExit("Run without arguments. This command only verifies archived results.")
    env = dict(os.environ, PYTHONUTF8="1", RUN_LLM_LIVE="0", GIT_NO_LAZY_FETCH="1")
    for key in list(env):
        if key.upper().startswith(("KAGGLE_", "OPENAI_", "GEMINI_", "GOOGLE_API_KEY")):
            del env[key]
    with tempfile.TemporaryDirectory(prefix="cs217-check-") as tmp:
        work = Path(tmp) / "v1"
        subprocess.run(["git", "clone", "--quiet", "--local", "--no-checkout",
                        "--no-hardlinks", str(ROOT), str(work)], env=env, check=True)
        checkout = subprocess.run(["git", "checkout", "--quiet", "--detach", OFFICIAL],
                                  cwd=work, env=env)
        if checkout.returncode:
            raise SystemExit(f"Local Git history must contain {OFFICIAL}.")
        original = {name: (work / name).read_bytes() for name in CHECK}
        for script in STEPS:
            run = subprocess.run([sys.executable, "-B", script], cwd=work, env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 encoding="utf-8", errors="replace")
            if run.returncode:
                raise SystemExit(f"{script} failed\n{run.stdout[-2000:]}")
            print(f"OK  {script}", flush=True)
        changed = [name for name, data in original.items() if (work / name).read_bytes() != data]
        if changed:
            raise SystemExit("Reproduction mismatch: " + ", ".join(changed))
        print(f"CS217-Official-v1 {OFFICIAL[:7]}: 4 CSV and 2 Markdown files match.")


if __name__ == "__main__":
    main()
