"""County residuals of a version by Census region and year (diagnosis only, no model).

Question (Stefan meeting 2026-12-08, point 4): is there a regional pattern in the county model's errors? Only a
systematic regional bias would justify splitting by region (feature, weights, merged regions or strata).

Inputs (tracked files only, runs locally):
  results/dasymetric/conus/<version>/Y<year>/oof_predictions.csv   CV (out of fold) log density: oof, y
  results/dasymetric/conus/<version>/Y<year>/test_predictions.csv  TEST log density: y_hat, y
  results/validation/conus/unit_ratios/county_ratios.csv           region (Census region by state FIPS) and
                                                                    county_class_1980 per GISJOIN
Residual r = prediction - census, natural log of density (r = +0.1 ~ 10 % too high).

Output (results/validation/conus/region_residuals/):
  region_residuals.csv  set (cv / test) x year x group (region or county_class_1980): n, bias = mean r, se = sd / sqrt(n),
                        t = bias / se, median r, rmse
  region_bias.png       bias +- 2 se by year, one panel per set, a line per region

Usage: python src/validation/region_residuals.py [--version Dasy_CONUS_RF_v3_all_nby]
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def residuals(version_dir: str) -> pd.DataFrame:
    rows = []
    eras = sorted(glob.glob(os.path.join(version_dir, "Y*")))
    if not eras:
        sys.exit(f"ERROR: no era folders in {version_dir}")
    for era in eras:
        year = int(os.path.basename(era)[1:])
        o = pd.read_csv(os.path.join(era, "oof_predictions.csv"))
        t = pd.read_csv(os.path.join(era, "test_predictions.csv"))
        rows.append(pd.DataFrame({"GISJOIN": o["GISJOIN"], "r": o["oof"] - o["y"], "set": "cv", "year": year}))
        rows.append(pd.DataFrame({"GISJOIN": t["GISJOIN"], "r": t["y_hat"] - t["y"], "set": "test", "year": year}))
    return pd.concat(rows, ignore_index=True)


def summarise(a: pd.DataFrame, by: str) -> pd.DataFrame:
    g = a.groupby(["set", "year", by])["r"]
    out = g.agg(n="size", bias="mean", sd="std", median="median",
                rmse=lambda x: float(np.sqrt(np.mean(x ** 2)))).reset_index()
    out["se"] = out["sd"] / np.sqrt(out["n"])
    out["t"] = out["bias"] / out["se"]
    out = out.rename(columns={by: "group"})
    out.insert(2, "grouping", by)
    return out.drop(columns="sd")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--version", default="Dasy_CONUS_RF_v3_all_nby")
    ap.add_argument("--out", default=os.path.join(ROOT, "results/validation/conus/region_residuals"))
    args = ap.parse_args()

    a = residuals(os.path.join(ROOT, "results/dasymetric/conus", args.version))
    lab = pd.read_csv(os.path.join(ROOT, "results/validation/conus/unit_ratios/county_ratios.csv"),
                      usecols=["GISJOIN", "region", "county_class_1980"]).drop_duplicates("GISJOIN")
    a = a.merge(lab, on="GISJOIN", how="left")
    miss = int(a["region"].isna().sum())
    if miss:
        sys.exit(f"ERROR: {miss} residual rows without a region")
    a["county_class_1980"] = a["county_class_1980"].fillna("none")

    tab = pd.concat([summarise(a, "region"), summarise(a, "county_class_1980")], ignore_index=True)
    os.makedirs(args.out, exist_ok=True)
    tab.to_csv(os.path.join(args.out, "region_residuals.csv"), index=False, float_format="%.4f")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    reg = tab[tab["grouping"] == "region"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, s in zip(axes, ("cv", "test")):
        for name, d in reg[reg["set"] == s].groupby("group"):
            ax.errorbar(d["year"], d["bias"], yerr=2 * d["se"], marker="o", ms=3, capsize=2, label=name)
        ax.axhline(0, color="grey", lw=0.8)
        ax.set_title(f"{args.version}: {s.upper()} counties")
        ax.set_xlabel("census year")
    axes[0].set_ylabel("mean residual, log density (pred - census)")
    axes[1].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(args.out, "region_bias.png"), dpi=150)
    print(f"wrote {args.out}/region_residuals.csv and region_bias.png ({len(a)} residual rows)")


if __name__ == "__main__":
    main()
