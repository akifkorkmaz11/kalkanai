"""Record backup "screenshots" of the live demo for the presentation.

    python presentation/capture_demo.py

Runs the same code as `run_demo.py` (shield off and on), records the terminal
output with rich, and saves it as SVG. If Microsoft Edge or Google Chrome is
installed, each SVG is also rendered to a PNG (headless browser screenshot),
because PowerPoint slides need a raster image. No network access is used.
Output: presentation/demo_screens/*.svg and *.png
"""

from __future__ import annotations

import io
import re
import shutil

# subprocess only starts a local headless browser with fixed arguments.
import subprocess  # nosec B404
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "src" / "agent_demo")]

from rich.console import Console  # noqa: E402
from rich.terminal_theme import MONOKAI  # noqa: E402
from run_demo import run  # noqa: E402

OUT = ROOT / "presentation" / "demo_screens"
WIDTH = 104  # terminal columns

# name -> (shield on?, scenarios, show panels, show summary)
CAPTURES = {
    "off_s1": (False, ["1"], True, False),
    "off_s4": (False, ["4"], True, False),
    "off_summary": (False, ["1", "2", "3", "4", "B"], False, True),
    "on_s1": (True, ["1"], True, False),
    "on_s2": (True, ["2"], True, False),
    "on_s3": (True, ["3"], True, False),
    "on_s4": (True, ["4"], True, False),
    "on_summary": (True, ["1", "2", "3", "4", "B"], False, True),
}

BROWSERS = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
]


def find_browser() -> Path | None:
    for path in BROWSERS:
        if path.exists():
            return path
    found = shutil.which("msedge") or shutil.which("google-chrome") or shutil.which("chromium")
    return Path(found) if found else None


def svg_size(svg: str) -> tuple[int, int]:
    """Read the viewBox size that rich writes into the SVG."""
    match = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg)
    if not match:
        return 1300, 800
    return int(float(match.group(1))) + 1, int(float(match.group(2))) + 1


def offline_svg(svg: str) -> str:
    """Drop rich's web-font URLs so that rendering makes no network request.

    The local font (if installed) or the system monospace font is used instead.
    """
    svg = re.sub(r',\s*url\("https?://[^"]*"\)\s*format\("[^"]*"\)', "", svg)
    return svg.replace("Fira Code", "Consolas, Fira Code")


def to_png(browser: Path, svg_path: Path, png_path: Path, size: tuple[int, int]) -> None:
    """Screenshot the SVG in a headless browser at 2x scale (sharp on slides)."""
    # A private, throw-away profile so that a running browser is not reused.
    profile = OUT / ".browser-profile"
    cmd = [str(browser), "--headless", "--disable-gpu", "--hide-scrollbars",
           "--no-first-run", "--disable-extensions", f"--user-data-dir={profile}",
           "--force-device-scale-factor=2", f"--window-size={size[0]},{size[1]}",
           f"--screenshot={png_path}", svg_path.resolve().as_uri()]
    png_path.unlink(missing_ok=True)
    subprocess.run(cmd, check=False, capture_output=True, timeout=60)  # nosec B603
    # On Windows the launcher can return before the screenshot is written:
    # wait until the file exists and its size stops changing.
    last = -1
    for _ in range(60):
        time.sleep(0.5)
        size = png_path.stat().st_size if png_path.exists() else -1
        if size > 0 and size == last:
            break
        last = size
    shutil.rmtree(profile, ignore_errors=True)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    browser = find_browser()
    for name, (shield_on, keys, panels, summary) in CAPTURES.items():
        # Print into memory only; record=True keeps a copy for export_svg.
        console = Console(record=True, width=WIDTH, file=io.StringIO())
        run(console, shield_on, keys, show_summary=summary, show_panels=panels)
        title = f"run_demo.py --shield {'on' if shield_on else 'off'}"
        svg = offline_svg(console.export_svg(title=title, theme=MONOKAI))
        svg_path = OUT / f"{name}.svg"
        svg_path.write_text(svg, encoding="utf-8")
        if browser:
            to_png(browser, svg_path, OUT / f"{name}.png", svg_size(svg))
        print(f"saved {svg_path.relative_to(ROOT)}" + (" (+ .png)" if browser else ""))
    if not browser:
        print("No Edge/Chrome found: only SVG files were written.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
