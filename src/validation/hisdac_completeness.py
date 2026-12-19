"""HISDAC completeness by tract: (records / housing units in year Y) / (records / housing units in the reference year, same place).

Why (docs/conus_plan.md "HISDAC completeness by tract"): in the past v5.7 spreads people too evenly inside cities (dense
tracts get too few people, low-density city-edge tracts two to three times too many). Hypothesis: HISDAC is built from
today's buildings dated back, so buildings demolished in old cores are missing and the past core / edge contrast is too
weak. This script measures, per tract of year Y, how much of the census housing stock HISDAC holds, relative to 2010.

Per tract T of year Y (cells = 250 m cells whose centre lies in T, as tract_validate.py):
  b_Y        sum of HISDAC BUPR_Y (property records with built year <= Y) over T's cells
  hu_Y       census housing units of T (NHGIS nhgis0003; 1940 / 1950 dwelling units)
  r_Y        b_Y / hu_Y
  r_ref      records per housing unit of 2010 on the same cells: each 2010 tract k has r_k = b_2010,k / hu_2010,k; its
             housing units are put on its cells in proportion to BUPR_2010 (hu_cell = BUPR_2010,cell / r_k); over T's
             cells r_ref = sum BUPR_2010 / sum hu_cell (cells of 2010 tracts with b > 0 and hu > 0 only; their share of
             T's BUPR_2010 = ref_cover)
  rel        r_Y / r_ref; 1 = HISDAC holds Y's housing as fully as 2010's on the same place
For Y = 2010 the reference is the tract itself, so rel = 1 for every tract (checked; the run stops otherwise).
Reference year: --ref-year (default 2010 = the outputs of 2026-12-17 byte for byte; "2010" above = the reference year).
2020 (Stefan meeting 2026-12-18, point 4: 2010 records are also incomplete, 2020 is the most complete): run with
--ref-year 2020 --years 1940 ... 2020 --out results/validation/conus/hisdac_completeness_ref2020.
--breaks <breaks.csv> (tract_classes_2020.py): adds class_new (urban / intermediate / rural by the two 2020 DEGURBA
density breaks) next to `class`, summary_class_new.csv and completeness_class_new.png (same layout); without it the
outputs are unchanged.
Records and housing units are different units (one apartment building = one record); dividing by the 2010 ratio of the
same place removes the local record / unit structure. Where old houses became apartments since Y, r_ref is lower and
rel higher, so densification hides losses (the bias goes against the hypothesis).

Tracts: the version's evaluated tracts of Y (tract_errors_<Y>.csv, flag ok), with their own density class (Census urban
area tract thresholds, as county_plural.py: urban >= 1,000 people per sq mi, peri_urban >= 500, rural below) and
v5.7's predicted / observed population. Left out (counted in the log and summary): no housing count, hu = 0, b_Y = 0
with hu > 0 is kept (rel = 0), no 2010 reference cells.

Housing units: 1940 BU1001 (ds76 NT26), 1950 B0S001 (ds82 NT28), 1960 CA5001 (ds92 NTSUP3), else B62001 (NBT41, printed
report; B61001 NBT40 compared in the log only), 1970-2020 A41AA<Y> by GJOIN<Y> (time series A41, nominal).

Outputs (--out): completeness_tracts.csv.gz (one row per tract and year), summary.csv (year x class: n, quartiles of
rel, share of tracts with rel < 0.5, Spearman of rel vs predicted / observed), completeness.png.
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tract_validate as tv  # noqa: E402

YEARS = [1940, 1950, 1960, 1970, 1980, 1990, 2000, 2010]
REF_YEAR = 2010
SQMI_KM2 = 2.589988110336
TRACT_URBAN = 1000 / SQMI_KM2
TRACT_PERI = 500 / SQMI_KM2
CELL_KM2 = 0.0625
CLASSES = ("urban", "peri_urban", "rural")
NEW_CLASSES = ("urban", "intermediate", "rural")    # --breaks (tract_classes_2020.py)
SOURCE = {1940: ("nhgis0003_ds76_1940_tract.csv", ["BU1001"]),
          1950: ("nhgis0003_ds82_1950_tract.csv", ["B0S001"]),
          1960: ("nhgis0003_ds92_1960_tract.csv", ["CA5001", "B62001"])}
TS_FILE = "nhgis0003_ts_nominal_tract.csv"
log = logging.getLogger("hisdac_completeness")


def housing_units(nhgis_dir: Path, year: int) -> pd.Series:
    """GISJOIN -> census housing units of year (NaN rows dropped)."""
    if year in SOURCE:
        fname, cols = SOURCE[year]
        d = pd.read_csv(nhgis_dir / fname, dtype={"GISJOIN": str}, low_memory=False)
        hu = d[cols[0]].astype(float)
        for c in cols[1:]:  # fallback columns fill gaps of the first
            both = hu.notna() & d[c].notna()
            if both.any():
                diff = (hu[both] - d.loc[both, c]).abs()
                log.info("%d: %s vs %s on %d tracts: equal %d, median |diff| %.1f", year, cols[0], c, int(both.sum()),
                         int((diff == 0).sum()), float(diff.median()))
            hu = hu.fillna(d[c].astype(float))
        if year == 1960 and "B61001" in d:
            both = hu.notna() & d["B61001"].notna()
            log.info("1960: NBT40 B61001 vs used total on %d tracts: equal %d (compared only)", int(both.sum()),
                     int((hu[both] == d.loc[both, "B61001"]).sum()))
        out = pd.Series(hu.to_numpy(), index=d["GISJOIN"].to_numpy())
    else:
        d = pd.read_csv(nhgis_dir / TS_FILE, dtype=str, usecols=[f"GJOIN{year}", f"A41AA{year}"])
        d = d.dropna(subset=[f"GJOIN{year}"])
        out = pd.Series(pd.to_numeric(d[f"A41AA{year}"]).to_numpy(), index=d[f"GJOIN{year}"].to_numpy())
    out = out.dropna()
    if out.index.duplicated().any():
        sys.exit(f"ERROR: {year}: duplicated GISJOIN in the housing table")
    return out


def tract_sums(tid: np.ndarray, values: np.ndarray, n: int) -> np.ndarray:
    """Sum of values per tract number 1..n-1 (index 0 = no tract dropped)."""
    m = tid > 0
    return np.bincount(tid[m], weights=values[m], minlength=n)[1:]


def reference(tid_y: np.ndarray, n_y: int, tid_r: np.ndarray, bupr_r: np.ndarray, r_k: np.ndarray):
    """Per tract of Y: r_ref = sum BUPR_ref / sum (BUPR_ref / r_k) over its cells of reference tracts with a finite r_k > 0,
    and ref_cover = the share of the tract's BUPR_ref on those cells. r_k indexed by reference tract number (0 = none)."""
    rk_cell = r_k[tid_r]                                   # NaN where no usable reference tract
    good = np.isfinite(rk_cell) & (rk_cell > 0) & (tid_y > 0)
    b_good = np.where(good, bupr_r, 0.0)
    hu_cell = np.zeros(bupr_r.shape)
    hu_cell[good] = bupr_r[good] / rk_cell[good]
    num = tract_sums(tid_y, b_good, n_y)
    den = tract_sums(tid_y, hu_cell, n_y)
    all_b = tract_sums(tid_y, bupr_r.astype(float), n_y)
    with np.errstate(invalid="ignore", divide="ignore"):
        r_ref = np.where(den > 0, num / den, np.nan)
        cover = np.where(all_b > 0, num / all_b, np.nan)
    return r_ref, cover


def read_layer(path: Path, grid: dict | None):
    with rasterio.open(path) as src:
        a = src.read(1).astype(float)
        if src.nodata is not None:
            a[a == src.nodata] = 0.0
        g = {"transform": src.transform, "crs": src.crs, "shape": a.shape}
    if grid is not None and (g["shape"] != grid["shape"] or g["transform"] != grid["transform"]):
        sys.exit(f"ERROR: {path} is not on the grid of the first layer")
    a[a < 0] = 0.0
    return a, g


def density_class(dens: np.ndarray) -> np.ndarray:
    return np.where(dens >= TRACT_URBAN, "urban", np.where(dens >= TRACT_PERI, "peri_urban", "rural"))


def new_class(dens: np.ndarray, t_urban: float, t_rural: float) -> np.ndarray:
    """Classes of tract_classes_2020.classes_new (2020 DEGURBA density breaks, people per km2)."""
    return np.where(dens >= t_urban, "urban", np.where(dens >= t_rural, "intermediate", "rural"))


def summary(allt: pd.DataFrame, col: str) -> pd.DataFrame:
    """year x class (column col) + all: n, quartiles of rel, share rel < 0.5, Spearman of rel vs predicted / observed."""
    from scipy.stats import spearmanr
    summ = []
    for (y, k), g in list(allt.groupby(["year", col])) + [((y, "all"), g) for y, g in allt.groupby("year")]:
        q = g["rel"].quantile([0.25, 0.5, 0.75]).to_numpy()
        pr = g["pred_ratio"].replace([np.inf, -np.inf], np.nan)
        m = pr.notna()
        rho = float(spearmanr(g.loc[m, "rel"], pr[m])[0]) if m.sum() > 2 else np.nan
        summ.append({"year": y, "class": k, "n": len(g), "rel_q25": q[0], "rel_median": q[1], "rel_q75": q[2],
                     "share_rel_below_0_5": float((g["rel"] < 0.5).mean()), "spearman_rel_pred_ratio": rho,
                     "median_ref_cover": float(g["ref_cover"].median())})
    return pd.DataFrame(summ).sort_values(["year", "class"])


def draw(summ: pd.DataFrame, classes, ref: int, what: str, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"urban": "#c0392b", "peri_urban": "#e69f00", "intermediate": "#e69f00", "rural": "#2e7d32",
              "all": "#444444"}
    fig, ax = plt.subplots(figsize=(7, 4))
    for k in tuple(classes) + ("all",):
        s = summ[summ["class"] == k]
        ax.plot(s["year"], s["rel_median"], marker="o", color=colors[k], ls="--" if k == "all" else "-", label=k)
        if k != "all":
            ax.fill_between(s["year"], s["rel_q25"], s["rel_q75"], color=colors[k], alpha=0.12)
    ax.axhline(1, color="grey", lw=0.8)
    ax.set_xlabel(f"census year (tracts of that year, {what})")
    ax.set_ylabel("relative completeness (median, IQR)")
    ax.set_title(f"HISDAC records per housing unit, relative to {ref} on the same cells")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--cutout", type=Path, required=True, help="cutout folder (layers/BUPR/<Y>_BUPR.tif)")
    p.add_argument("--tract-dir", type=Path, required=True, help="folder with tracts_{YEAR}.gpkg")
    p.add_argument("--nhgis-dir", type=Path, required=True, help="nhgis0003_csv folder")
    p.add_argument("--tract-errors", type=Path, required=True, help="results/validation/conus/<version>")
    p.add_argument("--years", type=int, nargs="+", default=YEARS)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--ref-year", type=int, default=REF_YEAR, help="reference year (default 2010)")
    p.add_argument("--breaks", type=Path, default=None,
                   help="tract_classes_2020 breaks.csv: adds class_new (urban / intermediate / rural)")
    a = p.parse_args(argv)
    ref = a.ref_year
    new_b = None
    if a.breaks is not None:
        b = pd.read_csv(a.breaks).set_index("name")
        new_b = (float(b.loc["t_urban", "per_km2"]), float(b.loc["t_rural", "per_km2"]))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    a.out.mkdir(parents=True, exist_ok=True)

    # reference year: r_k per reference-year tract
    bupr_r, grid = read_layer(a.cutout / "layers" / "BUPR" / f"{ref}_BUPR.tif", None)
    t_r = tv.read_tracts(a.tract_dir / f"tracts_{ref}.gpkg", grid, "")
    tid_r = tv.tract_ids(t_r, grid)
    n_r = len(t_r) + 1
    b_r = tract_sums(tid_r, bupr_r, n_r)
    hu_r = housing_units(a.nhgis_dir, ref).reindex(t_r["GISJOIN"]).to_numpy()
    r_k = np.full(n_r, np.nan)
    ok = np.isfinite(hu_r) & (hu_r > 0) & (b_r > 0)
    r_k[1:][ok] = b_r[ok] / hu_r[ok]
    log.info("%d reference tracts, %d with housing units, %d usable (b > 0, hu > 0); median records per unit %.3f",
             len(t_r), int(np.isfinite(hu_r).sum()), int(ok.sum()), float(np.nanmedian(r_k)))

    rows, notes = [], []
    for y in a.years:
        log.info("===== %d =====", y)
        bupr_y = bupr_r if y == ref else read_layer(a.cutout / "layers" / "BUPR" / f"{y}_BUPR.tif", grid)[0]
        t = t_r if y == ref else tv.read_tracts(a.tract_dir / f"tracts_{y}.gpkg", grid, "")
        tid = tid_r if y == ref else tv.tract_ids(t, grid)
        n = len(t) + 1
        d = pd.DataFrame({"GISJOIN": t["GISJOIN"].to_numpy(), "b": tract_sums(tid, bupr_y, n)})
        d["r_ref"], d["ref_cover"] = reference(tid, n, tid_r, bupr_r, r_k)
        hu = housing_units(a.nhgis_dir, y)
        d["hu"] = hu.reindex(d["GISJOIN"]).to_numpy()
        te = pd.read_csv(a.tract_errors / f"tract_errors_{y}.csv",
                         usecols=["GISJOIN", "county_gisjoin", "flag", "n_cells", "pop_obs", "pop_model"])
        te = te[te["flag"] == "ok"].drop(columns="flag")
        d = te.merge(d, on="GISJOIN", how="left")
        n0 = len(d)
        no_hu = d["hu"].isna() | (d["hu"] <= 0)
        no_ref = ~np.isfinite(d["r_ref"])
        notes.append({"year": y, "evaluated_tracts": n0, "matched_housing": int((~d["hu"].isna()).sum()),
                      "dropped_no_housing": int(no_hu.sum()), "dropped_no_reference": int((no_ref & ~no_hu).sum())})
        d = d[~no_hu & ~no_ref].copy()
        d["r_y"] = d["b"] / d["hu"]
        d["rel"] = d["r_y"] / d["r_ref"]
        d["dens"] = d["pop_obs"] / (d["n_cells"] * CELL_KM2)
        d["class"] = density_class(d["dens"].to_numpy())
        if new_b is not None:
            d["class_new"] = new_class(d["dens"].to_numpy(), *new_b)
        with np.errstate(divide="ignore", invalid="ignore"):
            d["pred_ratio"] = np.where(d["pop_obs"] > 0, d["pop_model"] / d["pop_obs"], np.nan)
        d["year"] = y
        log.info("%d: %d evaluated tracts, housing matched %d, kept %d; median rel %.3f", y, n0,
                 notes[-1]["matched_housing"], len(d), float(d["rel"].median()))
        if y == ref and not np.allclose(d["rel"], 1.0, rtol=1e-9):
            sys.exit(f"ERROR: {ref}: rel != 1 on {int((~np.isclose(d['rel'], 1.0)).sum())} tracts")
        rows.append(d)

    allt = pd.concat(rows, ignore_index=True)
    cols = ["year", "GISJOIN", "county_gisjoin", "class", *(["class_new"] if new_b is not None else []), "dens", "hu", "b", "r_y", "r_ref", "ref_cover", "rel",
            "pop_obs", "pop_model", "pred_ratio"]
    allt[cols].to_csv(a.out / "completeness_tracts.csv.gz", index=False, float_format="%.6g")
    pd.DataFrame(notes).to_csv(a.out / "tract_counts.csv", index=False)

    summ = summary(allt, "class")
    summ.to_csv(a.out / "summary.csv", index=False, float_format="%.4f")
    log.info("summary:\n%s", summ.to_string(index=False))
    draw(summ, CLASSES, ref, "own density class", a.out / "completeness.png")
    if new_b is not None:
        log.info("class_new: 2020 DEGURBA density breaks t_urban %.3f, t_rural %.3f per km2 (%s)", *new_b, a.breaks)
        sn = summary(allt, "class_new")
        sn.to_csv(a.out / "summary_class_new.csv", index=False, float_format="%.4f")
        log.info("summary by class_new:\n%s", sn.to_string(index=False))
        draw(sn, NEW_CLASSES, ref, "density class from 2020 DEGURBA breaks", a.out / "completeness_class_new.png")
    log.info("wrote %s", a.out)


if __name__ == "__main__":
    main()
