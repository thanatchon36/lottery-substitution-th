"""Rebuild everything that does not need outcome data: tests, simulations, figures, tables, paper."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = {
    "tests": [sys.executable, "-m", "pytest", "-q", "tests/"],
    "mc_a": [sys.executable, "scripts/mc_design_a.py"],
    "mc_measurement": [sys.executable, "scripts/mc_measurement.py"],
    "mc_b": [sys.executable, "scripts/mc_design_b.py"],
    "mc_c": [sys.executable, "scripts/mc_design_c.py"],
    "fig_data": [sys.executable, "scripts/fig_data.py"],
    "fig_mc": [sys.executable, "scripts/fig_mc.py"],
    "tables": [sys.executable, "scripts/make_tables.py"],
    "paper": ["latexmk", "-xelatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
}

if __name__ == "__main__":
    which = sys.argv[1:] or ["tests", "fig_data", "fig_mc", "tables", "paper"]
    if which == ["all"]:
        which = list(STEPS)
    for name in which:
        print(f"== {name}", flush=True)
        cwd = ROOT / "paper" if name == "paper" else ROOT
        subprocess.run(STEPS[name], cwd=cwd, check=True)
