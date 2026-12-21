"""County-class models (Stefan meeting 2026-12-18 point 3; request docs/handoff/class_models_request.md; design
docs/conus_plan.md "County-class models"). Class = the fixed 2010 DEGURBA level 1 class of the county (degurba_2010 of
county_type/county_type.csv: city / town_suburb -> intermediate / rural), the same in every year; a class with fewer
than 60 TRAIN counties in a year is merged into intermediate (common.merge_classes). Choices on county CV only; tracts
validate.

Modes:
  config   (login node / local) configs/conus_rf_v3_all_nby_cls.yaml = v5.7's eras 1940 / 1980 / 2010 + plural, the
           plural block of the plc run, the class_models block fixed here, models.rf = v5.7's, models.lgbm =
           conus_lgbm_v3_n60.yaml's, every other setting = v5.7's; common.load_config passes -> CONFIG OK or exit 1.
  step1    (local, tracked files only) do the classes differ? Per year and spec (v57 = v5.7's era features; v57_plural =
           + the plc run's county plural), TRAIN counties (status in train_status, split part train = v5.7's OOF rows,
           checked): OLS of y (log density) on the slog1p features standardized over the year's TRAIN counties, per
           class and pooled (coefficient, se, 95 % CI, p, n: class_fit.ols_inference); Chow test pooled vs per class
           (F, p); in-sample R2 per class; OLS county CV RMSE (fold mean, v5.7's folds) pooled vs per class (combined
           out-of-fold predictions of the class models), and per class the RMSE of the pooled OLS / class OLS / v5.7 RF
           out-of-fold predictions on the class's rows -> step1_coefficients.csv, step1_tests.csv,
           step1_coefficients.png. The plc county features must equal v5.7's in v5.7's columns, else stop.
  compare  (tracked files only; a job after validate, also local) v5.7 / ct / ctf / cls on 1940 / 1980 / 2010:
           county: all TEST counties (v54_nby_compare.county_rows: MdAPE, MAPE, R2 of log density; CV RMSE / R2 from
             metrics.json = pooled over classes for cls, on v5.7's folds: folds.csv must equal v5.7's, else stop), the
             same by county class (test_city / test_intermediate / test_rural) and the OOF RMSE of the TRAIN counties of
             each class (cv_city / ...);
           tracts (validation only): tract_errors_<Y>.csv, flag ok, tracts evaluated in every version; sets all /
             kept / excluded t070 / no_gap / gap, the same on TEST-county tracts, the 2020-DEGURBA tract classes of
             tract_classes_2020/breaks.csv (urban / intermediate / rural by the tract's observed density) and the
             county class of the tract (test_county_<class>): MdAPE, median predicted / observed;
           cls: the chosen candidate per class and year with its features (class_candidates.csv of each era), the
             chosen models' mean |SHAP| / standardized coefficients (chosen_explain.csv), the merge (class_merge.csv);
             cls county features = v5.7's (v5.7's columns) and plc's (plural), else stop.
           v5.7 rows must equal incompleteness/incompleteness_comparison.csv (county test_all n / MdAPE / R2 / CV RMSE;
           tract sets n / MdAPE / median predicted / observed) and v5.7 / ct / ctf rows county_type/model_comparison.csv
           (CV RMSE, all-TEST n / MdAPE / R2, tract all / test / gap / no_gap n / MdAPE), else stop before writing.
           d_mdape = against v5.7 (same year / level / set). No selection here (the class models' rule is in
           class_fit.py); the user decides.
Outputs (--out-dir, results/validation/conus/class_models/): step1_*; class_comparison.csv, class_chosen.csv,
class_explain.csv, class_merge.csv (compare).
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
import incompleteness_compare as ic  # noqa: E402  (era folders, fold check)
import v54_nby_compare as vc  # noqa: E402  (county rows on all TEST counties)

log = logging.getLogger("class_models")

YEARS = [1940, 1980, 2010]
BASE = "Dasy_CONUS_RF_v3_all_nby"
PLC = f"{BASE}_plc"
CLS = f"{BASE}_cls"
VERSIONS = {"v57": BASE, "ct": f"{BASE}_ct", "ctf": f"{BASE}_ctf", "cls": CLS}
V57_CONFIG = Path("configs/conus_rf_v3_all_nby.yaml")
CLS_CONFIG = Path("configs/conus_rf_v3_all_nby_cls.yaml")
PLC_CONFIG = Path("configs/conus_rf_v3_all_nby_plc.yaml")
LGBM_CONFIG = Path("configs/conus_lgbm_v3_n60.yaml")
CLASS_BLOCK = {"classes_file": "results/validation/conus/county_type/county_type.csv", "column": "degurba_2010",
               "min_train": 60, "merge_into": "intermediate"}
CONFIG_FREE = ("version", "years", "eras", "compare_with", "feature_groups", "plural", "class_models", "models")
PLURAL = "plural"
CLASSES = ("city", "intermediate", "rural")
COLORS = {"city": "#2a78d6", "intermediate": "#eb6834", "rural": "#1baf7a", "pooled": "#8a8a85"}  # dataviz slots 1-3
MARKERS = {"city": "o", "intermediate": "s", "rural": "^", "pooled": "D"}
TOL = 1e-9
OUT = Path("results/validation/conus/class_models")


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["config", "step1", "compare"])
    p.add_argument("--years", type=int, nargs="+", default=YEARS)
    p.add_argument("--out-dir", type=Path, default=OUT)
    p.add_argument("--name", default="conus")
    p.add_argument("--results-root", type=Path, default=Path("results"))
    p.add_argument("--v57-config", type=Path, default=V57_CONFIG)
    p.add_argument("--cls-config", type=Path, default=CLS_CONFIG)
    p.add_argument("--exclusions", type=Path, default=Path("results/hisdac_uncertainty/excluded_counties_t070.csv"))
    p.add_argument("--split", type=Path, default=Path("configs/conus_split.csv"))
    p.add_argument("--breaks", type=Path, default=Path("results/validation/conus/tract_classes_2020/breaks.csv"))
    p.add_argument("--check-v57", type=Path,
                   default=Path("results/validation/conus/incompleteness/incompleteness_comparison.csv"))
    p.add_argument("--check-ct", type=Path, default=Path("results/validation/conus/county_type/model_comparison.csv"))
    p.add_argument("--mape-min", type=float, default=10)
    return p.parse_args(argv)


# ---------------------------------------------------------------- config

def config_problems(new: dict, v57: dict, plc: dict, lgbm: dict, years) -> list[str]:
    """Differences of the cls config from 'v5.7's eras of `years` + plural, plc's plural block, the fixed class block,
    rf = v5.7's, lgbm = the n60 LightGBM space' (empty list = OK)."""
    bad = []
    if new.get("version") != CLS:
        bad.append(f"version {new.get('version')} != {CLS}")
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
        want[f"Y{y}"] = {"years": [y], "features": list(be["features"]) + [PLURAL]}
    if new.get("eras") != want:
        bad.append(f"eras {new.get('eras')} != v5.7's + plural: {want}")
    fg, bg = new.get("feature_groups") or {}, v57.get("feature_groups") or {}
    if fg != {**bg, "PLURAL": [PLURAL]}:
        bad.append(f"feature_groups {fg} != v5.7's + PLURAL: [plural]")
    if new.get("plural") != plc.get("plural"):
        bad.append(f"plural {new.get('plural')} != the plc block {plc.get('plural')}")
    if new.get("class_models") != CLASS_BLOCK:
        bad.append(f"class_models {new.get('class_models')} != {CLASS_BLOCK}")
    models = new.get("models") or {}
    if set(models) != {"rf", "lgbm"} or models.get("rf") != v57["models"]["rf"] or \
            models.get("lgbm") != lgbm["models"]["lgbm"]:
        bad.append(f"models {models} != rf of v5.7 + lgbm of {LGBM_CONFIG.name}")
    for k in sorted((set(v57) | set(new)) - set(CONFIG_FREE)):
        if v57.get(k) != new.get(k):
            bad.append(f"{k}: {new.get(k)!r} != v5.7's {v57.get(k)!r}")
    return bad


def cmd_config(args) -> int:
    import yaml

    import common
    load = (lambda p: yaml.safe_load(Path(p).read_text(encoding="utf-8")))
    v57, plc, lgbm, new = load(args.v57_config), load(PLC_CONFIG), load(LGBM_CONFIG), load(args.cls_config)
    if v57.get("version") != BASE:
        print(f"ERROR: {args.v57_config} is {v57.get('version')}, not {BASE}")
        return 1
    bad = config_problems(new, v57, plc, lgbm, args.years)
    try:
        common.load_config(args.cls_config)
    except SystemExit as e:
        bad.append(f"common.load_config: {e}")
    for b in bad:
        print(f"CONFIG DIFFERS {args.cls_config}: {b}")
    if bad:
        print(f"ERROR: {len(bad)} differences")
        return 1
    print(f"CONFIG OK: {args.cls_config.name} = v5.7 eras {args.years} + plural, plc's plural block, class_models "
          f"{CLASS_BLOCK}, rf = v5.7's, lgbm = {LGBM_CONFIG.name}'s; every other setting = v5.7's")
    return 0


# ---------------------------------------------------------------- shared: classes, TRAIN rows

def era_dir(args, version: str, year: int) -> Path:
    return args.results_root / "dasymetric" / args.name / version / f"Y{year}"


def classes_of(args) -> dict:
    """GISJOIN -> class (common.county_classes on the cls config's block)."""
    import common
    cfg = common.load_config(args.cls_config)
    return common.county_classes(cfg)


def train_table(args, year: int, feats: list, cls_of: dict) -> tuple[pd.DataFrame, dict]:
    """v5.7's TRAIN rows of the year (+ the plc run's county plural, fold, class after the merge rule) and the merge."""
    import yaml

    import common
    v57 = yaml.safe_load(args.v57_config.read_text(encoding="utf-8"))
    d = era_dir(args, BASE, year)
    cf = pd.read_csv(d / "county_features.csv", float_precision="round_trip")
    pl = pd.read_csv(era_dir(args, PLC, year) / "county_features.csv", float_precision="round_trip")
    m = cf.merge(pl[["GISJOIN", *feats, PLURAL]], on="GISJOIN", how="left", suffixes=("", "_plc"))
    if m[PLURAL].isna().any():
        sys.exit(f"ERROR: {year}: {int(m[PLURAL].isna().sum())} v5.7 counties without a plc county plural")
    for f in feats:
        if not np.allclose(m[f], m[f"{f}_plc"], rtol=TOL, atol=1e-12):
            sys.exit(f"ERROR: {year}: county {f} of {PLC} differs from v5.7's")
    split = pd.read_csv(args.split)
    part = m["GISJOIN"].map(dict(zip(split["GISJOIN"], split["part"])))
    t = m[(part == "train") & m["status"].isin(v57["train_status"])].reset_index(drop=True)
    oof = pd.read_csv(d / "oof_predictions.csv")
    if set(t["GISJOIN"]) != set(oof["GISJOIN"]) or len(t) != len(oof):
        sys.exit(f"ERROR: {year}: TRAIN counties (split train, train_status) differ from v5.7's out-of-fold rows")
    folds = pd.read_csv(d / "folds.csv")
    t["fold"] = t["GISJOIN"].map(dict(zip(folds["GISJOIN"], folds["fold"])))
    t = t.merge(oof[["GISJOIN", "oof"]].rename(columns={"oof": "oof_v57"}), on="GISJOIN", how="left")
    miss = sorted(set(cf["GISJOIN"]) - set(cls_of))
    if miss:
        sys.exit(f"ERROR: {year}: {len(miss)} counties without a class: {miss}")
    t["class_2010"] = t["GISJOIN"].map(cls_of)
    counts = {c: int((t["class_2010"] == c).sum()) for c in CLASSES}
    to = common.merge_classes(counts, CLASS_BLOCK["min_train"], CLASS_BLOCK["merge_into"])
    t["cls"] = t["class_2010"].map(to)
    log.info("  %d: %d TRAIN counties %s -> classes %s", year, len(t), counts, {c: t for c, t in to.items() if c != t}
             or "no merge")
    return t, to


def splits(t: pd.DataFrame) -> list:
    f = t["fold"].to_numpy()
    return [(np.where(f != k)[0], np.where(f == k)[0]) for k in sorted(np.unique(f))]


# ---------------------------------------------------------------- step 1

def chow(rss_pooled: float, rss_parts: list, n: int, k: int) -> tuple[float, int, int, float]:
    """Chow test of one pooled regression against one per group (k parameters each, intercept included)."""
    from scipy import stats
    g = len(rss_parts)
    df1, df2 = k * (g - 1), n - g * k
    s = float(sum(rss_parts))
    F = ((rss_pooled - s) / df1) / (s / df2)
    return float(F), df1, df2, float(stats.f.sf(F, df1, df2))


def step1_year(args, year: int, cls_of: dict) -> tuple[list, list]:
    import class_fit as cf
    from models import slog1p
    feats = json.loads((era_dir(args, BASE, year) / "metrics.json").read_text())["features"]
    t, to = train_table(args, year, feats, cls_of)
    names = [c for c in CLASSES if to[c] == c]
    crow, trow = [], []
    for spec, fs in (("v57", feats), ("v57_plural", feats + [PLURAL])):
        Zr = slog1p(t[fs]).to_numpy(float)
        Z = (Zr - Zr.mean(axis=0)) / Zr.std(axis=0)  # standardized over the year's TRAIN counties (comparable)
        y = t["y"].to_numpy(float)
        k = len(fs) + 1
        pooled = cf.ols_inference(Z, y, fs)
        parts = {c: cf.ols_inference(Z[(t["cls"] == c).to_numpy()], y[(t["cls"] == c).to_numpy()], fs) for c in names}
        for unit, inf in [("pooled", pooled), *parts.items()]:
            for r in inf.itertuples():
                crow.append({"year": year, "spec": spec, "class": unit, "feature": r.term, "coef": r.coef, "se": r.se,
                             "ci_low": r.ci_low, "ci_high": r.ci_high, "p": r.p, "n": r.n})
        F, df1, df2, p = chow(float(pooled["rss"].iloc[0]), [float(v["rss"].iloc[0]) for v in parts.values()],
                              len(t), k)
        # OLS county CV on v5.7's folds: pooled vs per class (class models on their rows, combined)
        X = t[fs]
        oof_p, rm_p, _ = cf.ols_cv(X, t["y"], splits(t))
        oof_c = np.full(len(t), np.nan)
        for c in names:
            s = (t["cls"] == c).to_numpy()
            sub = t[s].reset_index(drop=True)
            oof_c[s] = cf.ols_cv(sub[fs], sub["y"], splits(sub))[0]
        comb = t[["y", "fold"]].assign(o=oof_c)
        rm_c = [float(np.sqrt(((g["y"] - g["o"]) ** 2).mean())) for _, g in comb.groupby("fold")]
        rmse = (lambda a, b: float(np.sqrt(np.mean((a - b) ** 2))))
        base = {"year": year, "spec": spec, "k": k, "merge": json.dumps({c: v for c, v in to.items() if c != v})}
        trow.append({**base, "unit": "pooled", "n": len(t), "r2": float(pooled["r2"].iloc[0]),
                     "cv_rmse": float(np.mean(rm_p)), "rmse_pooled_oof": rmse(y, oof_p), "rmse_class_oof": rmse(y, oof_c),
                     "rmse_v57_rf_oof": rmse(y, t["oof_v57"].to_numpy(float))})
        trow.append({**base, "unit": "per_class", "n": len(t), "cv_rmse": float(np.mean(rm_c)), "chow_F": F,
                     "chow_df1": df1, "chow_df2": df2, "chow_p": p})
        for c in names:
            s = (t["cls"] == c).to_numpy()
            trow.append({**base, "unit": c, "n": int(s.sum()), "r2": float(parts[c]["r2"].iloc[0]),
                         "rmse_pooled_oof": rmse(y[s], oof_p[s]), "rmse_class_oof": rmse(y[s], oof_c[s]),
                         "rmse_v57_rf_oof": rmse(y[s], t["oof_v57"].to_numpy(float)[s])})
        log.info("STEP1 %d %s: Chow F %.2f (df %d, %d) p %.3g | OLS CV RMSE pooled %.4f, per class %.4f | R2 %s", year,
                 spec, F, df1, df2, p, np.mean(rm_p), np.mean(rm_c),
                 {u: round(float(v["r2"].iloc[0]), 3) for u, v in [("pooled", pooled), *parts.items()]})
    return crow, trow


def coef_figure(co: pd.DataFrame, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    specs = list(dict.fromkeys(co["spec"]))
    years = sorted(co["year"].unique())
    feats = [f for f in dict.fromkeys(co["feature"]) if f != "intercept"]
    fig, axes = plt.subplots(len(specs), len(years), figsize=(4.2 * len(years), 0.42 * len(feats) * len(specs) + 1.6),
                             sharey=True, squeeze=False)
    units = [u for u in ("pooled", *CLASSES) if u in set(co["class"])]
    off = {u: (i - (len(units) - 1) / 2) * 0.18 for i, u in enumerate(units)}
    pos = {f: i for i, f in enumerate(feats)}
    for i, spec in enumerate(specs):
        for j, y in enumerate(years):
            ax = axes[i][j]
            d = co[(co["spec"] == spec) & (co["year"] == y) & (co["feature"] != "intercept")]
            for u in units:
                e = d[d["class"] == u]
                if not len(e):
                    continue
                yy = e["feature"].map(pos).to_numpy() + off[u]
                ax.errorbar(e["coef"], yy, xerr=[e["coef"] - e["ci_low"], e["ci_high"] - e["coef"]], fmt=MARKERS[u],
                            ms=5, lw=1.2, color=COLORS[u], label=u if (i, j) == (0, 0) else None)
            ax.axvline(0, color="#c3c2b7", lw=1)
            ax.set_title(f"{y} | {spec}", fontsize=10)
            ax.grid(axis="x", color="#e8e7e2", lw=0.6)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
            if i == len(specs) - 1:
                ax.set_xlabel("coefficient per sd of slog1p(feature), 95 % CI")
        axes[i][0].set_yticks(range(len(feats)))
        axes[i][0].set_yticklabels(feats)
        axes[i][0].invert_yaxis()
    fig.legend(loc="upper center", ncol=len(units), frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.suptitle("OLS of log county density by 2010 DEGURBA class (TRAIN counties)", y=1.03, fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def cmd_step1(args) -> int:
    cls_of = classes_of(args)
    crow, trow = [], []
    for y in args.years:
        a, b = step1_year(args, y, cls_of)
        crow += a
        trow += b
    co, te = pd.DataFrame(crow), pd.DataFrame(trow)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    co.to_csv(args.out_dir / "step1_coefficients.csv", index=False)
    te.to_csv(args.out_dir / "step1_tests.csv", index=False)
    coef_figure(co, args.out_dir / "step1_coefficients.png")
    with pd.option_context("display.width", 220, "display.max_rows", 200):
        log.info("STEP1 tests:\n%s", te.drop(columns="merge").round(4).to_string(index=False))
    log.info("wrote %s (step1_coefficients.csv / step1_tests.csv / step1_coefficients.png)", args.out_dir)
    log.info("DONE")
    return 0


# ---------------------------------------------------------------- compare

def county_class_rows(args, year: int, versions: dict, cls_of: dict) -> list[dict]:
    """All-TEST county MdAPE / R2 by county class (2010 class, before the merge) and the OOF RMSE of each class's TRAIN
    counties, per version."""
    rows = []
    for var, v in versions.items():
        d = era_dir(args, v, year)
        tp = pd.read_csv(d / "test_predictions.csv")[["GISJOIN", "y", "y_hat"]]
        cf = pd.read_csv(d / "county_features.csv")[["GISJOIN", "pop", "area_km2"]]
        p = tp.merge(cf, on="GISJOIN", how="left")
        p["c"] = p["GISJOIN"].map(cls_of)
        oof = pd.read_csv(d / "oof_predictions.csv")[["GISJOIN", "y", "oof"]]
        oof["c"] = oof["GISJOIN"].map(cls_of)
        for c in CLASSES:
            m = (p["c"] == c).to_numpy()
            obs = p["pop"].to_numpy(float)[m]
            est = np.exp(p["y_hat"].to_numpy(float)[m]) * p["area_km2"].to_numpy(float)[m]
            rows.append({"version": v, "variant": var, "year": year, "level": "county", "set": f"test_{c}",
                         "n": int(m.sum()), "counties": int(m.sum()), "mdape": vc.mdape(obs, est),
                         "mape": vc.mape(obs, est, args.mape_min),
                         "r2": vc.r2(p["y"].to_numpy(float)[m], p["y_hat"].to_numpy(float)[m]) if m.sum() > 1 else np.nan})
            o = oof[oof["c"] == c]
            rows.append({"version": v, "variant": var, "year": year, "level": "county", "set": f"cv_{c}",
                         "n": len(o), "counties": len(o),
                         "cv_rmse_pooled": float(np.sqrt(((o["y"] - o["oof"]) ** 2).mean())) if len(o) else np.nan})
    return rows


def tract_rows(args, year: int, versions: dict, excl: set, breaks: tuple, cls_of: dict) -> list[dict]:
    """incompleteness_compare.tract_rows' sets (tracts evaluated in every version) + the county class of the tract on
    TEST-county tracts (test_county_<class>)."""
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
    ids = sorted(set.intersection(*(set(t.index) for t in te.values())))
    for var, t in te.items():
        if len(t) != len(ids):
            log.warning("%d %s: %d evaluated tracts, %d in every version (only those scored)", year, versions[var],
                        len(t), len(ids))
    base = te["v57"].loc[ids]
    dens = (base["pop_obs"] / (base["n_cells"] * 0.0625)).to_numpy()
    t_u, t_r = breaks
    tcls = np.where(dens >= t_u, "urban", np.where(dens >= t_r, "intermediate", "rural"))
    inside = base["zone_gisjoin"].isin(excl).to_numpy()
    gap = (base["gap"].astype(str).str.lower() == "true").to_numpy() if "gap" in base else np.zeros(len(ids), bool)
    test = (base["part"] == "test").to_numpy()
    ccls = base["zone_gisjoin"].map(cls_of).to_numpy()
    groups = {"all": np.ones(len(ids), bool), "kept_t070": ~inside, "excluded_t070": inside, "no_gap": ~gap, "gap": gap}
    sets = dict(groups)
    sets.update({f"test_{k}" if k != "all" else "test": test & m for k, m in groups.items()})
    for k in ("urban", "intermediate", "rural"):
        sets[k] = tcls == k
        sets[f"test_{k}"] = test & (tcls == k)
    for c in CLASSES:
        sets[f"test_county_{c}"] = test & (ccls == c)
    rows = []
    for var, t in te.items():
        tt = t.loc[ids]
        obs, est = tt["pop_obs"].to_numpy(float), tt["pop_model"].to_numpy(float)
        for s, m in sets.items():
            o, e = obs[m], est[m]
            pos = o > 0
            rows.append({"version": versions[var], "variant": var, "year": year, "level": "tract", "set": s,
                         "n": int(m.sum()), "counties": int(base["zone_gisjoin"][m].nunique()), "mdape": vc.mdape(o, e),
                         "median_pred_obs": float(np.median(e[pos] / o[pos])) if pos.any() else np.nan})
    return rows


def same(x, z) -> bool:
    x, z = float(x), float(z)
    return (np.isnan(x) and np.isnan(z)) or bool(np.isclose(x, z, rtol=TOL, atol=1e-12))


def check_v57(cmp: pd.DataFrame, path: Path, years) -> int:
    """v5.7's rows = the tracked incompleteness_comparison.csv numbers (same sets)."""
    if not path.exists():
        sys.exit(f"ERROR: {path} not found (v5.7 rows cannot be checked)")
    old = pd.read_csv(path)
    old = old[(old["variant"] == "v57") & old["year"].isin(years)]
    new = cmp[cmp["variant"] == "v57"]
    checks = [("county", ["test_all", "test_kept_t070", "test_excluded_t070"], ["n", "mdape", "r2"]),
              ("county", ["test_all"], ["cv_rmse_train_all"]),
              ("tract", ["all", "kept_t070", "excluded_t070", "no_gap", "gap", "test", "test_gap", "test_no_gap",
                         "urban", "intermediate", "rural", "test_urban", "test_intermediate", "test_rural"],
               ["n", "mdape", "median_pred_obs"])]
    n = 0
    for level, sets, cols in checks:
        for y in years:
            for s in sets:
                a = new[(new["level"] == level) & (new["set"] == s) & (new["year"] == y)]
                b = old[(old["level"] == level) & (old["set"] == s) & (old["year"] == y)]
                if len(a) != 1 or len(b) != 1:
                    sys.exit(f"ERROR: v5.7 {level} {s} {y}: {len(a)} rows here, {len(b)} in {path}")
                for c in cols:
                    if not same(a[c].iloc[0], b[c].iloc[0]):
                        sys.exit(f"ERROR: v5.7 {level} {s} {y} {c}: {a[c].iloc[0]} here, {b[c].iloc[0]} in {path}")
                    n += 1
    log.info("MATCH v5.7 rows = %s (%d values)", path, n)
    return n


CT_CHECKS = [("county", "test_all", "cv_rmse_train_all", "cv_rmse_mean"), ("county", "test_all", "n", "test_all_n"),
             ("county", "test_all", "mdape", "test_all_mdape"), ("county", "test_all", "r2", "test_all_r2")] + [
    ("tract", s, c, f"tract_{s}_{c}") for s in ("all", "test", "gap", "no_gap") for c in ("n", "mdape")]


def check_ct(cmp: pd.DataFrame, path: Path, years, versions: dict) -> int:
    """v5.7 / ct / ctf rows = the tracked county_type/model_comparison.csv numbers."""
    if not path.exists():
        sys.exit(f"ERROR: {path} not found (ct / ctf rows cannot be checked)")
    old = pd.read_csv(path)
    n = 0
    for var in ("v57", "ct", "ctf"):
        if var not in versions:
            continue
        for y in years:
            b = old[(old["version"] == versions[var]) & (old["year"] == y)]
            if len(b) != 1:
                sys.exit(f"ERROR: {versions[var]} {y}: {len(b)} rows in {path}")
            for level, s, col, oc in CT_CHECKS:
                a = cmp[(cmp["variant"] == var) & (cmp["year"] == y) & (cmp["level"] == level) & (cmp["set"] == s)]
                if len(a) != 1:
                    sys.exit(f"ERROR: {var} {level} {s} {y}: {len(a)} rows here")
                if not same(a[col].iloc[0], b[oc].iloc[0]):
                    sys.exit(f"ERROR: {versions[var]} {y} {level} {s} {col}: {a[col].iloc[0]} here, {b[oc].iloc[0]} "
                             f"in {path}")
                n += 1
    log.info("MATCH v5.7 / ct / ctf rows = %s (%d values)", path, n)
    return n


def check_cls_features(args, year: int):
    """cls county features = v5.7's in v5.7's columns and plc's plural (same cells, same means)."""
    c = pd.read_csv(era_dir(args, CLS, year) / "county_features.csv", float_precision="round_trip")
    b = pd.read_csv(era_dir(args, BASE, year) / "county_features.csv", float_precision="round_trip")
    p = pd.read_csv(era_dir(args, PLC, year) / "county_features.csv", float_precision="round_trip")
    feats = json.loads((era_dir(args, BASE, year) / "metrics.json").read_text())["features"]
    for ref, cols, who in ((b, ["y", "pop", "area_km2", *feats], BASE), (p, [PLURAL], PLC)):
        m = c[["GISJOIN", *cols]].merge(ref[["GISJOIN", *cols]], on="GISJOIN", how="outer", suffixes=("", "_ref"))
        if m.isna().any().any() or len(m) != len(c):
            sys.exit(f"ERROR: {year}: counties of the {CLS} county features differ from {who}'s")
        for f in cols:
            if not np.allclose(m[f], m[f"{f}_ref"], rtol=TOL, atol=1e-12):
                sys.exit(f"ERROR: {year}: {CLS} county {f} differs from {who}'s")
    log.info("  %d: %s county features = v5.7's (%d columns) and plc's plural (%d counties)", year, CLS, len(feats) + 3,
             len(c))


def cmd_compare(args) -> int:
    versions = ic.versions_present(args, VERSIONS)
    if "v57" not in versions:
        sys.exit(f"ERROR: no v5.7 era results under {args.results_root}")
    cls_of = classes_of(args)
    b = pd.read_csv(args.breaks).set_index("name")
    breaks = (float(b.loc["t_urban", "per_km2"]), float(b.loc["t_rural", "per_km2"]))
    excl = set(pd.read_csv(args.exclusions)["GISJOIN"])
    split = pd.read_csv(args.split)
    split_test = set(split.loc[split["part"] == "test", "GISJOIN"])
    log.info("versions %s; years %s; tract classes from %s (t_urban %.3f, t_rural %.3f per km2)", versions, args.years,
             args.breaks, *breaks)
    rows, chosen, explain, merge = [], [], [], []
    for y in args.years:
        have = {k: v for k, v in versions.items() if (era_dir(args, v, y) / "metrics.json").exists()}
        ic.check_folds(args, have, y)
        cr = vc.county_rows(args, y, have, excl, split_test, rank_features=("nby", PLURAL))
        for r in cr:
            r["variant"] = next(k for k, v in have.items() if v == r["version"])
        rows += cr + county_class_rows(args, y, have, cls_of) + tract_rows(args, y, have, excl, breaks, cls_of)
        if "cls" in have:
            check_cls_features(args, y)
            d = era_dir(args, CLS, y)
            for name, lst in (("class_candidates.csv", chosen), ("chosen_explain.csv", explain),
                              ("class_merge.csv", merge)):
                if (d / name).exists():
                    lst.append(pd.read_csv(d / name))
                else:
                    log.warning("%d: %s missing", y, d / name)
    cmp = pd.DataFrame(rows)
    key = ["year", "level", "set"]
    ref = cmp[cmp["variant"] == "v57"].set_index(key)["mdape"]
    cmp["d_mdape"] = cmp["mdape"].to_numpy() - ref.reindex(pd.MultiIndex.from_frame(cmp[key])).to_numpy()
    check_v57(cmp, args.check_v57, args.years)
    check_ct(cmp, args.check_ct, args.years, versions)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    lead = ["version", "variant", "year", "level", "set"]
    cmp = cmp[lead + [c for c in cmp.columns if c not in lead]]
    cmp.to_csv(args.out_dir / "class_comparison.csv", index=False)
    written = ["class_comparison.csv"]
    for name, lst in (("class_chosen.csv", chosen), ("class_explain.csv", explain), ("class_merge.csv", merge)):
        if lst:
            pd.concat(lst, ignore_index=True).to_csv(args.out_dir / name, index=False)
            written.append(name)
    with pd.option_context("display.width", 230, "display.max_rows", 300):
        c = cmp[(cmp["level"] == "county") & (cmp["set"] == "test_all")]
        log.info("COUNTY (all TEST counties; CV RMSE on v5.7's folds, pooled over classes for cls):\n%s",
                 c[["variant", "year", "n", "mdape", "r2", "cv_rmse_train_all", "d_mdape"]].round(4).to_string(index=False))
        cc = cmp[(cmp["level"] == "county") & cmp["set"].str.startswith("cv_")]
        log.info("COUNTY OOF RMSE of each class's TRAIN counties:\n%s",
                 cc.pivot_table(index=["year", "variant"], columns="set", values="cv_rmse_pooled", sort=False)
                 .round(4).to_string())
        t = cmp[(cmp["level"] == "tract") & cmp["set"].isin(
            ["test", "test_urban", "test_intermediate", "test_rural", "test_gap", "test_no_gap",
             *[f"test_county_{k}" for k in CLASSES]])]
        log.info("TEST TRACTS MdAPE (validation only):\n%s",
                 t.pivot_table(index=["year", "variant"], columns="set", values="mdape", sort=False).round(2).to_string())
        log.info("TEST TRACTS median predicted / observed by 2020-DEGURBA tract class:\n%s",
                 t[t["set"].isin(["test_urban", "test_intermediate", "test_rural"])]
                 .pivot_table(index=["year", "variant"], columns="set", values="median_pred_obs", sort=False)
                 .round(3).to_string())
        if chosen:
            ch = pd.concat(chosen, ignore_index=True)
            log.info("CHOSEN per class and year:\n%s", ch[ch["chosen"]][["year", "class", "candidate", "cv_rmse",
                                                                         "features"]].to_string(index=False))
    log.info("wrote %s (%s)", args.out_dir, ", ".join(written))
    log.info("DONE")
    return 0


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S",
                        stream=sys.stdout, force=True)
    args = parse_args(argv)
    if args.mode == "config":
        return cmd_config(args)
    for flag, value in vars(args).items():
        log.info("arg %s = %s", flag, value)
    if args.mode == "step1":
        return cmd_step1(args)
    return cmd_compare(args)


if __name__ == "__main__":
    sys.exit(main())
