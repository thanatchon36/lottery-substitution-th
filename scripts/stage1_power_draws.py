"""Stage 1 supplement: Design A power if the residual noise were averaged over m downloads.

Upper bound on the gain: it treats all day-level residual noise as Google sampling
noise, which averaging removes; the true gain is smaller if part of it is real
day-to-day variation in interest. V5 (two draws) identifies the split.
"""
import sys
from pathlib import Path
import pandas as pd
import yaml
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import stage1 as S  # noqa: E402

cal = yaml.safe_load(open(ROOT / "outputs/stage1/params_stage1.yaml"))["design_a_U"]
rows = []
for m in (2, 4):
    c = {**cal, "ar1": {"rho": cal["ar1"]["rho"], "sd": cal["ar1"]["sd"] / m ** 0.5}}
    pw = S.power_rerun(c, reps=150)
    pw["downloads"] = m
    rows.append(pw)
out = pd.concat(rows)
out.to_csv(ROOT / "outputs/stage1/power_design_a_by_downloads.csv", index=False)
print(out.to_string())
