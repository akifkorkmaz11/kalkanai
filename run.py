"""Cross-platform task runner: the same targets as the Makefile, without `make`.

Usage:
    python run.py <task> [<task> ...]
    python run.py --list

Example:
    python run.py test benchmark
"""

from __future__ import annotations

# subprocess only runs the fixed commands in TASKS below (reviewed for bandit).
import subprocess  # nosec B404
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable  # the interpreter running this script (e.g. the venv one)

# Each task is a list of commands; each command is a list of arguments.
# Keep this table in sync with the Makefile.
TASKS: dict[str, list[list[str]]] = {
    "data": [[PY, "data/build_dataset.py"]],
    "test": [[PY, "-m", "pytest", "-q"]],
    "lint": [[PY, "-m", "ruff", "check", "src", "tests", "data", "benchmarks", "report",
                       "presentation"]],
    "security": [
        [PY, "-m", "bandit", "-q", "-r", "src"],
        [PY, "-m", "pip_audit", "-r", "requirements.txt"],
    ],
    "benchmark": [[PY, "data/build_dataset.py"], [PY, "benchmarks/evaluate.py"],
                  [PY, "benchmarks/in_domain.py"]],
    "indomain": [[PY, "benchmarks/in_domain.py"]],
    "figures": [[PY, "benchmarks/evaluate.py", "--figures-only"]],
    "demo": [
        [PY, "src/agent_demo/run_demo.py", "--shield", "off", "--scenario", "all"],
        [PY, "src/agent_demo/run_demo.py", "--shield", "on", "--scenario", "all"],
    ],
    "report": [[PY, "report/build_docx.py"], [PY, "report/check_report.py"]],
    "presentation": [[PY, "presentation/build_pptx.py"]],
}
# "all" runs other tasks in order.
TASKS["all"] = TASKS["test"] + TASKS["benchmark"] + TASKS["report"] + TASKS["presentation"]


def run_task(name: str) -> int:
    """Run every command of one task; stop at the first failure."""
    for cmd in TASKS[name]:
        # A script that is not written yet gives a clear message, not a traceback.
        script = next((a for a in cmd[1:] if a.endswith(".py")), None)
        if script and not (ROOT / script).exists():
            print(f"[run.py] {script} does not exist yet - skipping task '{name}'.")
            return 1
        print(f"[run.py] $ {' '.join(cmd[1:])}", flush=True)
        # Fixed argument list, no shell: no command injection is possible.
        code = subprocess.run(cmd, cwd=ROOT, check=False).returncode  # nosec B603
        if code != 0:
            return code
    return 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help", "--list"):
        print(__doc__)
        print("Tasks:", ", ".join(TASKS))
        return 0
    unknown = [a for a in argv if a not in TASKS]
    if unknown:
        print(f"Unknown task(s): {', '.join(unknown)}. Available: {', '.join(TASKS)}")
        return 2
    for name in argv:
        code = run_task(name)
        if code != 0:
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
