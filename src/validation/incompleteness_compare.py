"""HISDAC incompleteness features (Stefan meeting 2026-12-18, point 5; request
docs/handoff/incompleteness_features_request.md; docs/conus_plan.md "HISDAC incompleteness features (+ oracle)").

nby alone may not tell the model enough about how incomplete HISDAC is. Four HISDAC-only candidate cell features
(common.cell_features, INC_* comment; county value = all-cell mean), each added alone to v5.7's eras of 1910 / 1940 /
1980 / 2010, and all kept ones together:
  ns   Dasy_CONUS_RF_v3_all_nby_ns   + nby_share    NOBUILT / (BUPR_2020 + NOBUILT)      static
  uo   Dasy_CONUS_RF_v3_all_nby_uo   + undated_only 1 if BUI_Y = 0 and NOBUILT > 0       year Y
  bm   Dasy_CONUS_RF_v3_all_nby_bm   + bui_missing  1 if BUPR_Y > 0 and BUI_Y = 0        year Y (only if `count` keeps it)
  os   Dasy_CONUS_RF_v3_all_nby_os   + old_share    BUPR_1940 / BUPR_2020                static
  inc  Dasy_CONUS_RF_v3_all_nby_inc  + every kept feature (configs/conus_rf_v3_all_nby_inc.yaml with bui_missing,
                                       conus_rf_v3_all_nby_inc_nobm.yaml without it; same version name)
  oracle Dasy_CONUS_RF_v3_all_nby_oracle (Part B, census-informed upper bound, not built yet: no county housing data)
No feature uses census data (it carries the target); the oracle breaks that on purpose and is labelled (oracle = True)
in every output row.

Modes:
  config   (login node / local) each config = v5.7's eras of the four years + exactly its features (same position:
           appended), feature_groups = v5.7's + one group per new feature, every other setting = v5.7's, compare_with
           v5.7, common.load_config passes -> CONFIG OK or exit 1.
  count    (job) per year, over the study cells the features use (used counties, after the water mask): cells, cells
           with BUPR_Y > 0, bui_missing / undated_only cells, zero denominators of nby_share (BUPR_2020 + NOBUILT = 0)
           and old_share (BUPR_2020 = 0) (-> 0), counties with a bui_missing cell; cell values from
           common.cell_features itself (so a nodata cell inside the used counties stops here, as in the features job).
           Rule fixed before any result: bui_missing is DROPPED if in every year bui_missing cells / cells with
           BUPR_Y > 0 < BM_MIN_SHARE (0.1 %) -> bui_missing_counts.csv + log line BUI_MISSING keep|drop.
  decide   (login node) reads bui_missing_counts.csv, applies the same rule: prints BUI_MISSING keep|drop and
           INC_CONFIG <path> (the inc config to run) - used by sbatch/submit_conus.sh incomplete.
  compare  (tracked files only; job after validate, also local) per version and year:
           county (v54_nby_compare.county_rows: all TEST counties = test_all, kept / excluded t070; MdAPE, MAPE, R2 of
             log density; CV RMSE / R2 from metrics.json on v5.7's folds: folds.csv must equal v5.7's, else stop),
           tracts (each version's tract_errors_<Y>.csv, flag ok, tracts evaluated in every version; sets from v5.7's
             file: all / kept / excluded t070 / no_gap / gap, and the same on TEST-county tracts (part test) + the
             2020-DEGURBA tract classes of tract_classes_2020/breaks.csv: MdAPE, median predicted / observed),
           SHAP rank / mean |SHAP| / share of the total of nby and each new feature (+ permutation rank).
           d_mdape / d_cv_rmse = against v5.7 (same year / level / set). v5.7 rows must equal the tracked
           v54_nby_comparison.csv numbers (county test_all / kept / excluded n, MdAPE, R2, CV RMSE, nby SHAP rank /
           value; tract all / kept / excluded / gap / no_gap n, MdAPE), else stop before writing.
           Selection rule (fixed 2026-12-20 before any result; tracts are reported beside it, never used): a candidate
           is kept_on_county_cv if its mean relative county CV RMSE change against v5.7 over the four years is
           <= -1 % and no year is worse by more than +1 %. The user decides after seeing both. Not applied to the
           oracle (upper bound).
Outputs (--out-dir, results/validation/conus/incompleteness/): bui_missing_counts.csv (count),
incompleteness_comparison.csv, incompleteness_shap.csv, incompleteness_cv_rule.csv (compare).
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "dasymetric")]
import v54_nby_compare as vc  # noqa: E402  (county rows on all TEST counties)

log = logging.getLogger("incompleteness_compare")

YEARS = [1910, 1940, 1980, 2010]
BASE = "Dasy_CONUS_RF_v3_all_nby"
V57_CONFIG = Path("configs/conus_rf_v3_all_nby.yaml")
FEATURE = {"ns": "nby_share", "uo": "undated_only", "bm": "bui_missing", "os": "old_share"}
NEW_FEATURES = list(FEATURE.values())
GROUPS = {"nby_share": "Undated share", "undated_only": "Undated only", "bui_missing": "BUI missing",
          "old_share": "Old stock", "hu_comp": "Housing completeness (oracle)"}
CONFIGS = {  # tag -> (config, features added)
    "ns": (Path("configs/conus_rf_v3_all_nby_ns.yaml"), ["nby_share"]),
    "uo": (Path("configs/conus_rf_v3_all_nby_uo.yaml"), ["undated_only"]),
    "bm": (Path("configs/conus_rf_v3_all_nby_bm.yaml"), ["bui_missing"]),
    "os": (Path("configs/conus_rf_v3_all_nby_os.yaml"), ["old_share"]),
    "inc": (Path("configs/conus_rf_v3_all_nby_inc.yaml"), NEW_FEATURES),
    "inc_nobm": (Path("configs/conus_rf_v3_all_nby_inc_nobm.yaml"), ["nby_share", "undated_only", "old_share"]),
}
VERSION_OF = {"ns": f"{BASE}_ns", "uo": f"{BASE}_uo", "bm": f"{BASE}_bm", "os": f"{BASE}_os", "inc": f"{BASE}_inc",
              "inc_nobm": f"{BASE}_inc"}
ORACLE = f"{BASE}_oracle"
CONFIG_FREE = ("version", "years", "eras", "compare_with", "feature_groups")
BM_MIN_SHARE = 0.001          # count rule: bui_missing dropped if below this share of BUPR_Y > 0 cells in every year
RULE_MEAN, RULE_YEAR = -0.01, 0.01   # selection rule on the relative county CV RMSE change against v5.7
TOL = 1e-9
OUT = Path("results/validation/conus/incompleteness")
COUNTS = "bui_missing_counts.csv"


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["config", "count", "decide", "compare"])
    p.add_argument("--years", type=int, nargs="+", default=YEARS)
    p.add_argument("--out-dir", type=Path, default=OUT)
    p.add_argument("--v57-config", type=Path, default=V57_CONFIG)
    p.add_argument("--cutout-root", type=Path, help="count: <root>/<name>/{zones,layers}")
    p.add_argument("--block-rows", type=int, default=None, help="count: override the config's block_rows (tests)")
    p.add_argument("--name", default="conus")
    p.add_argument("--results-root", type=Path, default=Path("results"))
    p.add_argument("--exclusions", type=Path, default=Path("results/hisdac_uncertainty/excluded_counties_t070.csv"))
    p.add_argument("--split", type=Path, default=Path("configs/conus_split.csv"))
    p.add_argument("--breaks", type=Path, default=Path("results/validation/conus/tract_classes_2020/breaks.csv"))
    p.add_argument("--check-with", type=Path, default=Path("results/validation/conus/nobuilt/v54_nby_comparison.csv"))
    p.add_argument("--mape-min", type=float, default=10)
    return p.parse_args(argv)


# ---------------------------------------------------------------- config

def config_problems(new: dict, v57: dict, add: list, version: str, years) -> list[str]:
    """Differences of a new config from 'v5.7's eras of `years` + `add`' (empty list = OK)."""
    bad = []
    if new.get("version") != version:
        bad.append(f"version {new.get('version')} != {version}")
    if new.get("years") != list(years):
        bad.append(f"years {new.get('years')} != {list(years)}")
    if new.get("compare_with") != v57.get("version"):
        bad.append(f"compare_with {new.get('compare_with')} != {v57.get('version')}")
    want = {}
    for y in years:
        be = (v57.get("eras") or {}).get(f"Y{y}")
        if not be or be.get("years") != [y]:
            bad.append(f"v5.7 has no one-year era Y{y}")
            continue
        want[f"Y{y}"] = {"years": [y], "features": list(be["features"]) + list(add)}
    if new.get("eras") != want:
        bad.append(f"eras {new.get('eras')} != v5.7's + {add}: {want}")
    fg, bg = new.get("feature_groups") or {}, v57.get("feature_groups") or {}
    extra = {k: v for k, v in fg.items() if k not in bg}
    if any(fg.get(k) != v for k, v in bg.items()) or extra != {GROUPS[a]: [a] for a in add}:
        bad.append(f"feature_groups {fg} != v5.7's + {[{GROUPS[a]: [a]} for a in add]}")
    for k in sorted((set(v57) | set(new)) - set(CONFIG_FREE)):
        if v57.get(k) != new.get(k):
            bad.append(f"{k}: {new.get(k)!r} != v5.7's {v57.get(k)!r}")
    return bad


def cmd_config(args) -> int:
    import yaml

    import common
    v57 = yaml.safe_load(args.v57_config.read_text(encoding="utf-8"))
    if v57.get("version") != BASE:
        print(f"ERROR: {args.v57_config} is {v57.get('version')}, not {BASE}")
        return 1
    n = 0
    for tag, (path, add) in CONFIGS.items():
        new = yaml.safe_load(path.read_text(encoding="utf-8"))
        bad = config_problems(new, v57, add, VERSION_OF[tag], args.years)
        try:
            common.load_config(path)
        except SystemExit as e:
            bad.append(f"common.load_config: {e}")
        for b in bad:
            print(f"CONFIG DIFFERS {path}: {b}")
        n += len(bad)
    if n:
        print(f"ERROR: {n} differences")
        return 1
    print(f"CONFIG OK: {', '.join(f'{p.name} = v5.7 eras {args.years} + {a}' for p, a in CONFIGS.values())}; every "
          "other setting = v5.7's")
    return 0


# ---------------------------------------------------------------- count (bui_missing first)

def drop_bui_missing(counts: pd.DataFrame) -> bool:
    """The fixed rule: dropped if bui_missing / (cells with BUPR_Y > 0) < BM_MIN_SHARE in every year."""
    return bool(len(counts) and (counts["bui_missing_share_of_bupr"] < BM_MIN_SHARE).all())


def count_year(cutout: Path, year: int, cfg: dict, block_rows) -> dict:
    import common
    zones, table, grid = common.read_zones(cutout, year)
    used = common.county_selection(table, zones, cfg["use_status"], year, cfg["unusable"])
    ids = used["zone_id"].to_numpy()
    nz = int(max(zones.max(), ids.max())) + 1
    parts = common.strips(zones.shape, block_rows)
    c = {k: 0 for k in ("cells", "cells_bupr_pos", "bui_missing", "undated_only", "nby_share_zero_den",
                        "old_share_zero_den", "nby_pos")}
    s_ns = s_os = 0.0
    bm_z = np.zeros(nz, np.int64)
    n_z = np.zeros(nz, np.int64)
    full = {}
    for rws in parts:
        mask = common.used_mask(zones[rws], ids)
        if not mask.any():
            continue
        r = None if len(parts) == 1 else rws
        f = common.cell_features(cutout, year, grid, mask, NEW_FEATURES, r, full)
        keep = np.ones(int(mask.sum()), bool)
        if cfg.get("water_mask"):
            keep = ~common.water_mask(cutout, year, grid, mask, cfg.get("water_mask"), r)[0]
        bupr = common.read_layer(cutout, "BUPR", year, grid, mask, r)
        ref = common.read_layer(cutout, "BUPR", common.INC_REF, grid, mask, r)
        nb = common.read_layer(cutout, common.NOBUILT_LAYER, None, grid, mask, r)
        z = zones[rws][mask]
        c["cells"] += int(keep.sum())
        c["cells_bupr_pos"] += int((keep & (bupr > 0)).sum())
        c["bui_missing"] += int(f["bui_missing"].to_numpy()[keep].sum())
        c["undated_only"] += int(f["undated_only"].to_numpy()[keep].sum())
        c["nby_share_zero_den"] += int((keep & (ref + nb == 0)).sum())
        c["old_share_zero_den"] += int((keep & (ref == 0)).sum())
        c["nby_pos"] += int((keep & (nb > 0)).sum())
        s_ns += float(f["nby_share"].to_numpy()[keep].sum())
        s_os += float(f["old_share"].to_numpy()[keep].sum())
        bm_z += np.bincount(z[keep], weights=f["bui_missing"].to_numpy()[keep], minlength=nz).astype(np.int64)
        n_z += np.bincount(z[keep], minlength=nz)
    with np.errstate(invalid="ignore", divide="ignore"):
        sh = np.where(n_z > 0, bm_z / np.maximum(n_z, 1), np.nan)
    row = {"year": year, **c, "bui_missing_share_of_bupr": c["bui_missing"] / c["cells_bupr_pos"]
           if c["cells_bupr_pos"] else np.nan, "bui_missing_share_of_cells": c["bui_missing"] / c["cells"],
           "undated_only_share_of_cells": c["undated_only"] / c["cells"],
           "counties": len(ids), "counties_with_bui_missing": int((bm_z[ids] > 0).sum()),
           "max_county_bui_missing_share": float(np.nanmax(sh[ids])) if len(ids) else np.nan,
           "mean_nby_share": s_ns / c["cells"], "mean_old_share": s_os / c["cells"]}
    log.info("COUNT %d: %d study cells, %d with BUPR > 0; bui_missing %d (%.5f of BUPR > 0, %d counties, max county "
             "share %.4f); undated_only %d (%.4f); zero denominators nby_share %d, old_share %d (-> 0)", year,
             row["cells"], row["cells_bupr_pos"], row["bui_missing"], row["bui_missing_share_of_bupr"],
             row["counties_with_bui_missing"], row["max_county_bui_missing_share"], row["undated_only"],
             row["undated_only_share_of_cells"], row["nby_share_zero_den"], row["old_share_zero_den"])
    return row


def cmd_count(args) -> int:
    import common
    if args.cutout_root is None:
        sys.exit("ERROR: count needs --cutout-root")
    cfg = common.load_config(args.v57_config)
    cutout = args.cutout_root / cfg["name"]
    log.info("RULE bui_missing dropped if bui_missing cells / cells with BUPR_Y > 0 < %.4f in every year of %s "
             "(fixed 2026-12-20 before any result)", BM_MIN_SHARE, args.years)
    block_rows = args.block_rows or cfg.get("block_rows")
    rows = [count_year(cutout, y, cfg, block_rows) for y in args.years]
    t = pd.DataFrame(rows)
    drop = drop_bui_missing(t)
    t["bm_rule_min_share"] = BM_MIN_SHARE
    t["bui_missing_decision"] = "drop" if drop else "keep"
    args.out_dir.mkdir(parents=True, exist_ok=True)
    t.to_csv(args.out_dir / COUNTS, index=False)
    log.info("BUI_MISSING %s (rule: share of BUPR > 0 cells < %.4f in every year; shares %s)", "drop" if drop
             else "keep", BM_MIN_SHARE, dict(zip(t["year"], t["bui_missing_share_of_bupr"].round(6))))
    log.info("wrote %s", args.out_dir / COUNTS)
    log.info("DONE")
    return 0


def cmd_decide(args) -> int:
    p = args.out_dir / COUNTS
    if not p.exists():
        print(f"ERROR: {p} not found (run the count step first: bash sbatch/submit_conus.sh incompletecount)")
        return 1
    t = pd.read_csv(p)
    if sorted(t["year"]) != sorted(args.years):
        print(f"ERROR: {p} has years {sorted(t['year'])}, expected {sorted(args.years)}")
        return 1
    drop = drop_bui_missing(t)
    if (t["bui_missing_decision"] != ("drop" if drop else "keep")).any():
        print(f"ERROR: {p}: the decision column differs from the rule")
        return 1
    print(f"BUI_MISSING {'drop' if drop else 'keep'}")
    print(f"INC_CONFIG {CONFIGS['inc_nobm' if drop else 'inc'][0].as_posix()}")
    return 0


# ---------------------------------------------------------------- compare

def era_dir(args, version: str, year: int) -> Path:
    return args.results_root / "dasymetric" / args.name / version / f"Y{year}"


def versions_present(args, versions: dict) -> dict:
    out = {}
    for var, v in versions.items():
        have = [y for y in args.years if (era_dir(args, v, y) / "metrics.json").exists()]
        if not have:
            log.warning("%s (%s): no era results under %s; left out", var, v, args.results_root)
            continue
        out[var] = v
    return out


def check_folds(args, versions: dict, year: int):
    ref = era_dir(args, BASE, year) / "folds.csv"
    b = pd.read_csv(ref).sort_values("GISJOIN").reset_index(drop=True)
    for var, v in versions.items():
        f = era_dir(args, v, year) / "folds.csv"
        if not f.exists():
            continue
        a = pd.read_csv(f).sort_values("GISJOIN").reset_index(drop=True)
        if not a[["GISJOIN", "fold"]].equals(b[["GISJOIN", "fold"]]):
            sys.exit(f"ERROR: {year}: CV counties / folds of {v} differ from v5.7's; the CV RMSE is not comparable")


def tract_rows(args, year: int, versions: dict, excl: set, breaks: tuple[float, float]) -> list[dict]:
    vroot = args.results_root / "validation" / args.name
    te = {}
    for var, v in versions.items():
        path = vroot / v / f"tract_errors_{year}.csv"
        if not path.exists():
            log.warning("%d %s: %s missing; no tract rows", year, v, path)
            continue
        t = pd.read_csv(path)
        te[var] = t[t["flag"] == "ok"].set_index("GISJOIN")
    if "v57" not in te:
        sys.exit(f"ERROR: {year}: no tract errors of {BASE}")
    common = set.intersection(*(set(t.index) for t in te.values()))
    for var, t in te.items():
        if len(t) != len(common):
            log.warning("%d %s: %d evaluated tracts, %d in every version (only those scored)", year, versions[var],
                        len(t), len(common))
    ids = sorted(common)
    base = te["v57"].loc[ids]
    dens = (base["pop_obs"] / (base["n_cells"] * 0.0625)).to_numpy()
    t_u, t_r = breaks
    cls = np.where(dens >= t_u, "urban", np.where(dens >= t_r, "intermediate", "rural"))
    inside = base["zone_gisjoin"].isin(excl).to_numpy()
    gap = (base["gap"].astype(str).str.lower() == "true").to_numpy() if "gap" in base else np.zeros(len(ids), bool)
    test = (base["part"] == "test").to_numpy()
    groups = {"all": np.ones(len(ids), bool), "kept_t070": ~inside, "excluded_t070": inside, "no_gap": ~gap,
              "gap": gap}
    sets = dict(groups)
    sets.update({f"test_{k}" if k != "all" else "test": test & m for k, m in groups.items()})
    for k in ("urban", "intermediate", "rural"):
        sets[k] = cls == k
        sets[f"test_{k}"] = test & (cls == k)
    rows = []
    for var, t in te.items():
        tt = t.loc[ids]
        obs, est = tt["pop_obs"].to_numpy(float), tt["pop_model"].to_numpy(float)
        for s, m in sets.items():
            o, e = obs[m], est[m]
            pos = o > 0
            rows.append({"version": versions[var], "variant": var, "oracle": var == "oracle", "year": year,
                         "level": "tract", "set": s, "n": int(m.sum()),
                         "counties": int(base["zone_gisjoin"][m].nunique()), "mdape": vc.mdape(o, e),
                         "median_pred_obs": float(np.median(e[pos] / o[pos])) if pos.any() else np.nan})
    return rows


def shap_rows(args, year: int, versions: dict) -> list[dict]:
    rows = []
    for var, v in versions.items():
        d = era_dir(args, v, year)
        sp, pp = d / "shap_importance.csv", d / "feature_importance.csv"
        if not sp.exists():
            log.warning("%d %s: no shap_importance.csv", year, v)
            continue
        s = pd.read_csv(sp).sort_values("mean_abs_shap", ascending=False, kind="stable").reset_index(drop=True)
        tot = float(s["mean_abs_shap"].sum())
        perm = None
        if pp.exists():
            perm = pd.read_csv(pp).sort_values("permutation_mean", ascending=False, kind="stable").reset_index(drop=True)
        for f in ["nby", *NEW_FEATURES, "hu_comp"]:
            hit = s.index[s["feature"] == f]
            if not len(hit):
                continue
            ph = perm.index[perm["feature"] == f] if perm is not None else []
            rows.append({"version": v, "variant": var, "oracle": var == "oracle", "year": year, "feature": f,
                         "n_features": len(s), "shap_rank": int(hit[0]) + 1,
                         "mean_abs_shap": float(s.loc[hit[0], "mean_abs_shap"]),
                         "shap_share": float(s.loc[hit[0], "mean_abs_shap"]) / tot if tot > 0 else np.nan,
                         "perm_rank": int(ph[0]) + 1 if len(ph) else None})
    return rows


def check_v57(cmp: pd.DataFrame, path: Path, years) -> int:
    """v5.7's rows = the tracked v54_nby_comparison.csv numbers; returns the number of values compared."""
    if not path.exists():
        sys.exit(f"ERROR: {path} not found (v5.7 rows cannot be checked)")
    old = pd.read_csv(path)
    old = old[(old["version"] == BASE) & old["year"].isin(years)]
    new = cmp[cmp["variant"] == "v57"]
    checks = [("county", ["test_all", "test_kept_t070", "test_excluded_t070"], ["n", "mdape", "r2"]),
              ("county", ["test_all"], ["cv_rmse_train_all", "nby_shap_rank", "nby_shap"]),
              ("tract", ["all", "kept_t070", "excluded_t070", "no_gap", "gap"], ["n", "mdape"])]
    n = 0
    for level, sets, cols in checks:
        for y in years:
            for s in sets:
                a = new[(new["level"] == level) & (new["set"] == s) & (new["year"] == y)]
                b = old[(old["level"] == level) & (old["set"] == s) & (old["year"] == y)]
                if len(a) != 1 or len(b) != 1:
                    sys.exit(f"ERROR: v5.7 {level} {s} {y}: {len(a)} rows here, {len(b)} in {path}")
                for c in cols:
                    x, z = float(a[c].iloc[0]), float(b[c].iloc[0])
                    same = (np.isnan(x) and np.isnan(z)) or np.isclose(x, z, rtol=TOL, atol=1e-12)
                    if not same:
                        sys.exit(f"ERROR: v5.7 {level} {s} {y} {c}: {x} here, {z} in {path}")
                    n += 1
    log.info("MATCH v5.7 rows = %s (%d values: county test_all / kept / excluded, CV RMSE, nby SHAP; tract all / "
             "kept / excluded / gap / no_gap)", path, n)
    return n


def cv_rule(cmp: pd.DataFrame, years, dropped: set) -> pd.DataFrame:
    """The fixed selection rule on the relative county CV RMSE change against v5.7 (per candidate)."""
    c = cmp[(cmp["level"] == "county") & (cmp["set"] == "test_all")].set_index(["variant", "year"])
    rows = []
    for var in ["ns", "uo", "bm", "os", "inc", "oracle"]:
        if var in dropped:
            rows.append({"variant": var, "year": "all", "status": "dropped by the count rule"})
            continue
        if not any((var, y) in c.index for y in years):
            rows.append({"variant": var, "year": "all", "status": "not run"})
            continue
        rel = []
        for y in years:
            if (var, y) not in c.index or ("v57", y) not in c.index:
                rel.append(np.nan)
                continue
            n, r = float(c.loc[(var, y), "cv_rmse_train_all"]), float(c.loc[("v57", y), "cv_rmse_train_all"])
            rel.append((n - r) / r)
            rows.append({"variant": var, "oracle": var == "oracle", "year": y, "cv_rmse": n, "cv_rmse_v57": r,
                         "rel_change": (n - r) / r})
        rel = np.array(rel, float)
        complete = bool(np.isfinite(rel).all())
        mean, worst = (float(np.mean(rel)), float(np.max(rel))) if complete else (np.nan, np.nan)
        kept = bool(complete and mean <= RULE_MEAN and worst <= RULE_YEAR)
        status = ("upper bound, rule not applied" if var == "oracle" else
                  "incomplete years" if not complete else "kept_on_county_cv" if kept else "not kept")
        rows.append({"variant": var, "oracle": var == "oracle", "year": "all", "mean_rel_change": mean,
                     "max_rel_change": worst, "kept_on_county_cv": kept if var != "oracle" else None,
                     "status": status})
    return pd.DataFrame(rows)


def cmd_compare(args) -> int:
    versions = {"v57": BASE, **{k: VERSION_OF[k] for k in ("ns", "uo", "bm", "os", "inc")}, "oracle": ORACLE}
    versions = versions_present(args, versions)
    if "v57" not in versions:
        sys.exit(f"ERROR: no v5.7 era results under {args.results_root}")
    dropped = set()
    cp = args.out_dir / COUNTS
    if cp.exists():
        if drop_bui_missing(pd.read_csv(cp)):
            dropped.add("bm")
        log.info("count rule (%s): bui_missing %s", cp, "dropped" if dropped else "kept")
    else:
        log.warning("%s not found: the bui_missing decision is not shown", cp)
    b = pd.read_csv(args.breaks).set_index("name")
    breaks = (float(b.loc["t_urban", "per_km2"]), float(b.loc["t_rural", "per_km2"]))
    excl = set(pd.read_csv(args.exclusions)["GISJOIN"])
    split = pd.read_csv(args.split)
    split_test = set(split.loc[split["part"] == "test", "GISJOIN"])
    log.info("versions %s; years %s; tract classes from %s (t_urban %.3f, t_rural %.3f per km2)", versions, args.years,
             args.breaks, *breaks)
    rows, srows = [], []
    for y in args.years:
        have = {k: v for k, v in versions.items() if (era_dir(args, v, y) / "metrics.json").exists()}
        check_folds(args, have, y)
        cr = vc.county_rows(args, y, have, excl, split_test, rank_features=("nby", *NEW_FEATURES, "hu_comp"))
        for r in cr:
            r["variant"] = next(k for k, v in have.items() if v == r["version"])
            r["oracle"] = r["variant"] == "oracle"
        rows += cr
        rows += tract_rows(args, y, have, excl, breaks)
        srows += shap_rows(args, y, have)
    cmp = pd.DataFrame(rows)
    key = ["year", "level", "set"]
    ref = cmp[cmp["variant"] == "v57"].set_index(key)["mdape"]
    cmp["d_mdape"] = cmp["mdape"].to_numpy() - ref.reindex(pd.MultiIndex.from_frame(cmp[key])).to_numpy()
    check_v57(cmp, args.check_with, args.years)
    rule = cv_rule(cmp, args.years, dropped)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    lead = ["version", "variant", "oracle", "year", "level", "set"]
    cmp = cmp[lead + [c for c in cmp.columns if c not in lead]]
    cmp.to_csv(args.out_dir / "incompleteness_comparison.csv", index=False)
    pd.DataFrame(srows).to_csv(args.out_dir / "incompleteness_shap.csv", index=False)
    rule.to_csv(args.out_dir / "incompleteness_cv_rule.csv", index=False)
    with pd.option_context("display.width", 220, "display.max_rows", 200):
        c = cmp[(cmp["level"] == "county") & (cmp["set"] == "test_all")]
        log.info("COUNTY (all TEST counties; CV RMSE on v5.7's folds):\n%s",
                 c[["variant", "year", "n", "mdape", "r2", "cv_rmse_train_all", "d_mdape"]].round(4).to_string(index=False))
        t = cmp[(cmp["level"] == "tract") & cmp["set"].isin(["test", "test_urban", "test_intermediate", "test_rural"])]
        log.info("TEST TRACTS MdAPE by 2020-DEGURBA class (validation only):\n%s",
                 t.pivot_table(index=["year", "variant"], columns="set", values="mdape", sort=False).round(2).to_string())
        log.info("RULE kept_on_county_cv = mean relative CV RMSE change over %s <= %.0f %% and no year > +%.0f %%:\n%s",
                 args.years, 100 * RULE_MEAN, 100 * RULE_YEAR,
                 rule[rule["year"] == "all"].to_string(index=False))
    log.info("wrote %s (3 CSV)", args.out_dir)
    log.info("DONE")
    return 0


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S",
                        stream=sys.stdout, force=True)
    args = parse_args(argv)
    if args.mode == "config":
        return cmd_config(args)
    if args.mode == "decide":
        return cmd_decide(args)
    for flag, value in vars(args).items():
        log.info("arg %s = %s", flag, value)
    if args.mode == "count":
        return cmd_count(args)
    return cmd_compare(args)


if __name__ == "__main__":
    sys.exit(main())
