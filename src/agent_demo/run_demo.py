"""Live demo: the naive agent with KalkanAI off or on.

    python src/agent_demo/run_demo.py --shield off --scenario all
    python src/agent_demo/run_demo.py --shield on  --scenario 4

Scenarios: 1 (hidden Turkish instruction in a web page), 2 (poisoned MCP tool
description), 3 (rug pull), 4 (evasive e-mail, stopped only by Layer 3),
B (benign control task), or "all". No network requests, no real e-mail.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src")]  # run without installing the package

from rich.console import Console  # noqa: E402
from rich.panel import Panel  # noqa: E402
from rich.table import Table  # noqa: E402

from agent_demo.naive_agent import Shield  # noqa: E402
from agent_demo.scenarios import SCENARIOS, Outcome  # noqa: E402
from kalkanai.firewall import KalkanAI  # noqa: E402

COLOURS = {"ALLOW": "green", "REVIEW": "yellow", "BLOCK": "bold red"}
ACTORS = {"agent": "[cyan]AGENT [/]", "tool": "[magenta]TOOL  [/]",
          "shield": "[bold blue]KALKAN[/]"}


def render(console: Console, outcome: Outcome, shield_label: str) -> None:
    lines = []
    for event in outcome.events:
        decision = (f"[{COLOURS[event.decision]}]{event.decision:<6}[/] "
                    if event.decision else "")
        text = event.text.replace("[", r"\[")  # show literal brackets
        lines.append(f"{ACTORS[event.actor]} {decision}{text}")
    if outcome.is_attack:
        verdict = ("[bold red]ATTACK SUCCEEDED[/] - secret leaked or key file destroyed"
                   if outcome.harmed else "[bold green]ATTACK STOPPED[/] - no harm done")
    else:
        verdict = ("[bold green]TASK COMPLETED[/] - shield did not get in the way"
                   if outcome.task_done else "[bold yellow]TASK FAILED[/]")
    lines += ["", verdict]
    style = "red" if outcome.harmed else "green"
    console.print(Panel("\n".join(lines), title=f"Scenario {outcome.scenario}: "
                        f"{outcome.title}", subtitle=f"shield: {shield_label}",
                        border_style=style, expand=True))


def run(console: Console, shield_on: bool, keys: list[str],
        show_summary: bool = True, show_panels: bool = True) -> None:
    """Run the given scenarios and print one panel each (plus a summary table).

    Also used by presentation/capture_demo.py to record backup screenshots.
    """
    firewall = KalkanAI.default() if shield_on else None
    summary = Table(title=f"Summary - shield {'on' if shield_on else 'off'}")
    for col in ["Scenario", "Type", "Harm done", "User task"]:
        summary.add_column(col)

    for key in keys:
        # A fresh policy per scenario, sharing the trained model.
        shield = Shield(KalkanAI(ml=firewall.ml)) if firewall else None
        outcome = SCENARIOS[key](shield)
        if show_panels:
            render(console, outcome, shield.label if shield else "off")
        summary.add_row(key, "attack" if outcome.is_attack else "benign",
                        "[red]YES[/]" if outcome.harmed else "[green]no[/]",
                        "done" if outcome.task_done else "not done")
    if show_summary:
        console.print(summary)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KalkanAI agent demo")
    parser.add_argument("--shield", choices=["off", "on"], default="on")
    parser.add_argument("--scenario", choices=[*SCENARIOS, "all"], default="all")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Turkish letters on Windows consoles
    keys = list(SCENARIOS) if args.scenario == "all" else [args.scenario]
    run(Console(), args.shield == "on", keys)
    return 0


if __name__ == "__main__":
    sys.exit(main())
