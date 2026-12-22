"""Stratum error decomposition (diagnosis only; request docs/handoff/stratum_decomp_request.md; docs/conus_plan.md
"Stratum error decomposition"). How much of v5.7's tract error lies BETWEEN strata (wrong people per stratum inside a
county) and how much WITHIN strata (wrong order of the cells inside a stratum)? The strata method keeps v5.7's people
per county x stratum and can only change the within part. Nothing here becomes a model or is adopted.

  config  (login node, seconds) the `stratum_decomp:` block, the tracked inputs (strata run breaks / strata cells /
          TEST metrics, county classes, tract class breaks, v5.7 tract errors, split, exclusions, strata county class)
          and the model config -> CONFIG OK, or CONFIG DIFFERS + exit 1.
  run     (one job) one strip pass per year (strata.strata_strip without score maps; cap_allocation.year_pass), strata
          as the strata run (strata.prepare_year with the base only: its MATCH line = score v57 everywhere = v5.7
          cells and tract file), then parts A / B and the known counties -> --out-dir. `--check` = the inputs only.

Definitions (fixed 2026-12-23 before any result):
  cells / strata  as the strata run: area type from PLURAL_Y with t1 / t2 of the strata run's breaks.csv (never
                  refitted), cell group built / undated / no_record, 9 strata + none (the cells of PLURAL nodata, all
                  groups); cells and v5.7 people per stratum must equal the strata run's strata_cells.csv, else stop.
  P[t, s]         v5.7 people of tract t's cells in stratum s (bincount of the cell tract index); sum over s = the
                  tract's pop_model (rtol 1e-9, atol 1e-6), else stop.
  Q[c, s]         v5.7 people of county c's cells in s; sum over s = census pop (rel 1e-6), else stop.
  county class g  degurba_2010 of county_type.csv (city / town_suburb -> intermediate / rural).
  tract class     2020-DEGURBA tract class from the tract's observed density with t_urban / t_rural of
                  tract_classes_2020/breaks.csv (as class_screen): urban >= t_urban, intermediate >= t_rural, rural.
  Part A          e_t = ln(pop_model / pop_obs) on tracts with both > 0 (the others counted). var_total = var(e)
                  (ddof 0); var_between = tract-weighted variance of the county means; var_within = var(e - county
                  mean). Shares w[t, s] = P[t, s] / pop_model; the county-demeaned e regressed (OLS, numpy lstsq, no
                  intercept) on the county-demeaned shares, one share dropped as reference (urban built / urban /
                  built): strata9 (9 + none if it has people), area3, group3, strata9_by_class (shares x county class,
                  a reference per class; tracts without a class left out) -> r2_within = share of the within-county
                  log error a systematic stratum bias explains.
  Part B          multipliers m[s] > 0, est_t = census_c x sum_s m_s P[t, s] / sum_s m_s Q[c, s] (c = the tract's
                  county; none keeps m = 1; urban built = 1 = the reference, as the scale is free inside a county).
                  ln m fitted on TRAIN tracts (obs > 0, pop_model > 0) by scipy least_squares (bounds -5..5, start 0)
                  of sum (ln est - ln obs)^2; national (one set) and by_class (one set per county class, fitted on that
                  class's TRAIN tracts; tracts of a county without a class keep m = 1). A stratum is fitted only if
                  its people on the fitting tracts are >= min_share of their total and >= min_tracts of them have
                  w >= w_min; else m = 1 (fixed). TEST tracts never enter a fit. Reported on TEST tracts (and on TRAIN
                  tracts, labelled in-sample) by the strata run's parts + 2020-DEGURBA tract classes + the county
                  class g: MdAPE, median pred / obs, d vs v5.7.

Writes to --out-dir (results/validation/conus/stratum_decomp/): tract_strata_{YEAR}.csv.gz, variance.csv,
multipliers.csv, calib_metrics.csv, known_counties.csv, stratum_decomp.png, README.txt.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "dasymetric"))
import cap_allocation as ca  # noqa: E402
import external_city_density as ecd  # noqa: E402
import external_city_maps as ecm  # noqa: E402
import missed_cells as mcm  # noqa: E402
import strata as sm  # noqa: E402
import tract_validate as tv  # noqa: E402
from external_compare import load_config  # noqa: E402

log = logging.getLogger("stratum_decomp")
OUT = Path("results/validation/conus/stratum_decomp")
NONE10 = 9                                               # column of the none stratum
NSD = 10                                                 # 9 strata + none
SKEYS = [f"{sm.TYPE_NAMES[s // sm.NT]}_{sm.GROUPS[s % sm.NT]}" for s in range(9)] + ["none"]
REF_S = 0                                                # urban built: m = 1, dropped share
CLASS_NAMES = {"city": "city", "town_suburb": "intermediate", "intermediate": "intermediate", "rural": "rural"}
GCLASSES = ("city", "intermediate", "rural")
TCLASSES = ("urban", "intermediate", "rural")
SPECS = ("strata9", "area3", "group3", "strata9_by_class")
VARIANTS = ("national", "by_class")
REF = sm.REF                                             # "v5.7"
BOUND = 5.0


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["config", "run"])
    p.add_argument("--config", type=Path, default=Path("configs/external_grids.yaml"))
    p.add_argument("--dasym-root", type=Path, help="<root>/<name>/<version>/predictions/pop_{YEAR}.tif")
    p.add_argument("--cutout-root", type=Path, help="<root>/<name>/{zones,layers}")
    p.add_argument("--tract-dir", type=Path, help="tracts_{YEAR}.gpkg")
    p.add_argument("--hisdac-dir", type=Path, default=None, help="HISDAC-US V2 folder: FBUY/NobuiltYear.tif")
    p.add_argument("--out-dir", type=Path, default=OUT)
    p.add_argument("--workers", type=int, default=int(os.environ.get("SLURM_CPUS_ON_NODE", "1")))
    p.add_argument("--block-rows", type=int, default=None, help="override the model config's block_rows (tests)")
    p.add_argument("--check", action="store_true", help="run: list the inputs only; exit 1 if one is missing")
    return p.parse_args(argv)


def sd_config(cfg: dict) -> dict:
    sd = cfg.get("stratum_decomp")
    if not sd:
        sys.exit("ERROR: no stratum_decomp block in the config")
    for k in ("years", "strata_dir", "county_type", "class_column", "tract_class_breaks", "min_share", "min_tracts",
              "w_min", "known_counties"):
        if k not in sd:
            sys.exit(f"ERROR: stratum_decomp.{k} missing")
    sd["years"] = sorted(int(y) for y in sd["years"])
    sd["min_share"], sd["w_min"] = float(sd["min_share"]), float(sd["w_min"])
    sd["min_tracts"] = int(sd["min_tracts"])
    sd["known_counties"] = {str(k): str(v) for k, v in (sd["known_counties"] or {}).items()}
    return sd


# ---------------------------------------------------------------- tables P / Q and checks

def stratum10(stratum: np.ndarray) -> np.ndarray:
    """strata.prepare_year's stratum (type x 3 + group, 0..11) -> 0..8 the 9 strata, 9 = none (any group)."""
    return np.where(stratum < NONE10, stratum, NONE10).astype(np.int64)


def pq_sums(tid, ci, s10, v, nt: int, tpos, n: int) -> tuple[np.ndarray, np.ndarray]:
    """P (evaluated tracts x 10) and Q (counties x 10) of the cells' v5.7 people."""
    tid, ci = np.asarray(tid, np.int64), np.asarray(ci, np.int64)
    P = np.bincount(tid * NSD + s10, weights=v, minlength=nt * NSD).reshape(nt, NSD)[tpos]
    Q = np.bincount(ci * NSD + s10, weights=v, minlength=n * NSD).reshape(n, NSD)
    return P, Q


def check_sums(P, Q, pop_model, census, tract_ids, county_ids, y: int):
    """sum_s P = pop_model (rtol 1e-9, atol 1e-6), sum_s Q = census (rel 1e-6), else stop."""
    a = P.sum(axis=1)
    ok = np.isclose(a, pop_model, rtol=1e-9, atol=1e-6)
    if not ok.all():
        i = int(np.flatnonzero(~ok)[0])
        sys.exit(f"ERROR: {y}: tract {tract_ids[i]}: sum of P {a[i]} != pop_model {pop_model[i]} "
                 f"({int((~ok).sum())} tracts)")
    b = Q.sum(axis=1)
    d = np.abs(b - census) / np.where(census > 0, census, 1.0)
    if not (d < 1e-6).all():
        i = int(np.flatnonzero(d >= 1e-6)[0])
        sys.exit(f"ERROR: {y}: county {county_ids[i]}: sum of Q {b[i]} != census {census[i]} "
                 f"({int((d >= 1e-6).sum())} counties)")
    log.info("  SUMS %d: sum_s P = pop_model in %d tracts, sum_s Q = census in %d counties (max rel %.1e)", y, len(a),
             len(b), float(d.max()) if len(d) else 0.0)


# ---------------------------------------------------------------- part A

def demean(x: np.ndarray, g: np.ndarray) -> np.ndarray:
    """x minus its group mean (g = integer codes); x 1-d or 2-d (rows = tracts)."""
    _, inv = np.unique(g, return_inverse=True)
    cnt = np.bincount(inv).astype(float)
    if x.ndim == 1:
        return x - (np.bincount(inv, weights=x) / cnt)[inv]
    out = np.empty_like(x, dtype=float)
    for j in range(x.shape[1]):
        out[:, j] = x[:, j] - (np.bincount(inv, weights=x[:, j]) / cnt)[inv]
    return out


def variance_split(e: np.ndarray, g: np.ndarray) -> dict:
    """var_total = var(e), var_between = tract-weighted variance of the county means, var_within = var(e - county
    mean); ddof 0, so total = between + within."""
    if len(e) == 0:
        return {"var_total": np.nan, "var_between": np.nan, "var_within": np.nan}
    w = demean(e, g)
    cm = e - w
    return {"var_total": float(np.var(e)), "var_between": float(np.mean((cm - e.mean()) ** 2)),
            "var_within": float(np.mean(w ** 2))}


def design(W: np.ndarray, spec: str, cls=None) -> tuple[np.ndarray, list]:
    """Share columns of one specification, the reference dropped. W = tracts x 10 shares; cls = county class per tract
    (strata9_by_class)."""
    has_none = bool((W[:, NONE10] > 0).any())
    if spec in ("strata9", "strata9_by_class"):
        cols = list(range(9)) + ([NONE10] if has_none else [])
        X, names = W[:, cols], [SKEYS[c] for c in cols]
    elif spec == "area3":
        X = np.stack([W[:, i * 3:(i + 1) * 3].sum(axis=1) for i in range(3)], axis=1)
        names = list(sm.AREA_TYPES)
    elif spec == "group3":
        X = np.stack([W[:, [g, 3 + g, 6 + g]].sum(axis=1) for g in range(3)], axis=1)
        names = list(sm.GROUPS)
    else:
        raise ValueError(spec)
    X, names = X[:, 1:], names[1:]                       # reference: urban built / urban / built
    if spec == "strata9_by_class":
        blocks, bn = [], []
        for c in GCLASSES:
            m = (cls == c).astype(float)[:, None]
            blocks.append(X * m)
            bn += [f"{c}:{nm}" for nm in names]
        X, names = np.concatenate(blocks, axis=1), bn
    return X, names


def r2_within(e: np.ndarray, g: np.ndarray, X: np.ndarray) -> tuple[float, np.ndarray]:
    """R2 of the county-demeaned e on the county-demeaned columns X (OLS, no intercept)."""
    ed = demean(e, g)
    Xd = demean(X, g)
    sst = float((ed ** 2).sum())
    if sst <= 0 or Xd.shape[1] == 0:
        return np.nan, np.zeros(Xd.shape[1])
    b = np.linalg.lstsq(Xd, ed, rcond=None)[0]
    return float(1.0 - ((ed - Xd @ b) ** 2).sum() / sst), b


def part_a(y: int, set_name: str, obs, pm, county, W, gcls) -> list[dict]:
    ok = (obs > 0) & (pm > 0)
    e = np.log(pm[ok] / obs[ok])
    g = county[ok]
    base = {"year": y, "set": set_name, "n_tracts": int(ok.sum()), "n_left_out": int((~ok).sum()),
            "n_counties": int(pd.unique(g).size), **variance_split(e, g)}
    rows = []
    for spec in SPECS:
        if spec == "strata9_by_class":
            has = pd.notna(gcls[ok]) & np.isin(gcls[ok].astype(str), GCLASSES)
            X, names = design(W[ok][has], spec, gcls[ok][has].astype(str))
            r2, b = r2_within(e[has], g[has], X)
            n_used = int(has.sum())
        else:
            X, names = design(W[ok], spec)
            r2, b = r2_within(e, g, X)
            n_used = int(ok.sum())
        rows.append({**base, "spec": spec, "n_used": n_used, "r2_within": r2,
                     "coefficients": json.dumps({k: round(float(v), 6) for k, v in zip(names, b)})})
    return rows


# ---------------------------------------------------------------- part B

def est_calib(lnm: np.ndarray, P: np.ndarray, Qt: np.ndarray, cen_t: np.ndarray) -> np.ndarray:
    """est_t = census_c x sum_s m_s P[t, s] / sum_s m_s Q[c, s] (Qt / cen_t = the rows of the tract's county)."""
    m = np.exp(lnm)
    a, b = P @ m, Qt @ m
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(b > 0, cen_t * a / np.where(b > 0, b, 1.0), 0.0)


def ident_rule(P: np.ndarray, min_share: float, min_tracts: int, w_min: float) -> tuple[np.ndarray, np.ndarray,
                                                                                         np.ndarray]:
    """(status per stratum: reference / fitted / fixed / none, people share, tracts with w >= w_min) on the fitting
    tracts."""
    tot = P.sum()
    share = P.sum(axis=0) / tot if tot > 0 else np.zeros(NSD)
    pm = P.sum(axis=1)
    w = P / np.where(pm > 0, pm, 1.0)[:, None]
    nw = (w >= w_min).sum(axis=0)
    status = np.array(["fitted" if (share[s] >= min_share and nw[s] >= min_tracts) else "fixed" for s in range(NSD)],
                      object)
    status[REF_S], status[NONE10] = "reference", "none"
    return status, share, nw


def fit_calib(P, Qt, cen_t, obs, free: np.ndarray) -> tuple[np.ndarray, dict]:
    """ln m (10) minimising sum (ln est - ln obs)^2 over the given tracts (obs > 0, sum P > 0); only `free` strata
    fitted (bounds -5..5, start 0), the others 0."""
    from scipy.optimize import least_squares
    lnm = np.zeros(NSD)
    idx = np.flatnonzero(free)
    if not len(idx) or not len(obs):
        return lnm, {"nfev": 0, "cost": np.nan, "status": "nothing fitted"}
    lc, lo = np.log(cen_t), np.log(obs)

    def full(x):
        z = lnm.copy()
        z[idx] = x
        return z

    def res(x):
        m = np.exp(full(x))
        return np.log(P @ m) - np.log(Qt @ m) + lc - lo

    def jac(x):
        m = np.exp(full(x))
        a, b = P @ m, Qt @ m
        return (P[:, idx] * m[idx]) / a[:, None] - (Qt[:, idx] * m[idx]) / b[:, None]

    r = least_squares(res, np.zeros(len(idx)), jac=jac, bounds=(-BOUND, BOUND), method="trf", xtol=1e-12,
                      ftol=1e-12, gtol=1e-12, max_nfev=2000)
    at = np.isclose(np.abs(r.x), BOUND, atol=1e-6)
    if at.any():
        log.warning("    ln m at the bound +-%g for %s", BOUND, [SKEYS[idx[i]] for i in np.flatnonzero(at)])
    return full(r.x), {"nfev": int(r.nfev), "cost": float(r.cost), "status": str(r.message)}


def calibrate(y, P, Qt, cen_t, obs, pm, trn, gcls, sd) -> tuple[dict, list[dict]]:
    """ln m per variant and class ({variant: {class or 'all': lnm}}) + multiplier rows. Fit tracts = TRAIN, obs > 0,
    pop_model > 0."""
    fitok = trn & (obs > 0) & (pm > 0)
    out, rows = {}, []
    groups = {"national": {"all": fitok},
              "by_class": {c: fitok & (gcls == c) for c in GCLASSES}}
    for var, subs in groups.items():
        out[var] = {}
        for cl, f in subs.items():
            status, share, nw = ident_rule(P[f], sd["min_share"], sd["min_tracts"], sd["w_min"])
            free = status == "fitted"
            lnm, info = fit_calib(P[f], Qt[f], cen_t[f], obs[f], free)
            out[var][cl] = lnm
            log.info("  FIT %d %-8s %-12s %6d TRAIN tracts: %s (fixed %s; %s, nfev %d)", y, var, cl, int(f.sum()),
                     {SKEYS[s]: round(float(np.exp(lnm[s])), 4) for s in np.flatnonzero(free)},
                     [SKEYS[s] for s in np.flatnonzero(status == "fixed")] or "none", info["status"][:40],
                     info["nfev"])
            for s in range(NSD):
                rows.append({"year": y, "variant": var, "class": cl, "stratum": SKEYS[s], "m": float(np.exp(lnm[s])),
                             "ln_m": float(lnm[s]), "status": status[s], "train_people_share": float(share[s]),
                             "n_tracts_w01": int(nw[s]), "n_fit_tracts": int(f.sum()), "cost": info["cost"],
                             "nfev": info["nfev"]})
    return out, rows


def apply_calib(lnms: dict, P, Qt, cen_t, gcls) -> dict:
    """est per variant on every tract (by_class: the tract's county class set; no class -> m = 1)."""
    est = {"national": est_calib(lnms["national"]["all"], P, Qt, cen_t)}
    e = est_calib(np.zeros(NSD), P, Qt, cen_t)
    for c in GCLASSES:
        m = gcls == c
        if m.any():
            e[m] = est_calib(lnms["by_class"][c], P[m], Qt[m], cen_t[m])
    est["by_class"] = e
    return est


def cell_county_check(y, lnms, ci, s10, v, cen, gcl_county):
    """Calibrated cells (v x m[s] x census_c / sum_s m_s Q[c, s]) keep the county sums = census, else stop."""
    n = len(cen)
    Q = np.bincount(ci * NSD + s10, weights=v, minlength=n * NSD).reshape(n, NSD)
    for var in VARIANTS:
        M = np.zeros((n, NSD))
        for c in range(n):
            cl = "all" if var == "national" else gcl_county[c]
            M[c] = np.exp(lnms[var][cl]) if cl in lnms[var] else 1.0
        den = (Q * M).sum(axis=1)
        f = np.where(den > 0, cen / np.where(den > 0, den, 1.0), 0.0)
        cs = np.bincount(ci, weights=v * M[ci, s10] * f[ci], minlength=n)
        d = np.abs(cs - cen) / np.where(cen > 0, cen, 1.0)
        if not (d < 1e-6).all():
            sys.exit(f"ERROR: {y} {var}: calibrated cells: county sums != census in {int((d >= 1e-6).sum())} counties")
    log.info("  CELLS %d: calibrated cells (both variants) keep the county sums = census", y)


# ---------------------------------------------------------------- report

def tract_class(obs, ncell, breaks: tuple) -> np.ndarray:
    dens = obs / (ncell * tv.CELL_KM2)
    t_u, t_r = breaks
    return np.where(dens >= t_u, "urban", np.where(dens >= t_r, "intermediate", "rural"))


def median_ratio(obs, est) -> float:
    pos = obs > 0
    return float(np.median(est[pos] / obs[pos])) if pos.any() else np.nan


def report_rows(y: int, set_name: str, sel: np.ndarray, ests: dict, Y: dict, excl, cclass, tcls, gcls,
                mape_min) -> pd.DataFrame:
    """The strata run's parts (strata.test_rows) on the tracts `sel` + tract class (2020 DEGURBA) + county class g;
    median pred / obs; d_* vs v5.7."""
    tt = Y["tr"][sel].reset_index(drop=True)
    parts = {k: m for k, m in ca.tract_parts(tt, excl, cclass).items() if k not in ("train", "test")}
    ttype = sm.tract_types(Y["tid"], Y["types"], Y["nt"], Y["tpos"])[sel]
    for a in (*sm.AREA_TYPES, "none"):
        if a != "none" or (ttype == "none").any():
            parts[f"type_{a}"] = ttype == a
    for c in TCLASSES:
        parts[f"tract_{c}"] = tcls[sel] == c
    for c in GCLASSES:
        parts[f"class2010_{c}"] = gcls[sel] == c
    o, nc_, z = Y["obs"][sel], tt["n_cells"].to_numpy(float), tt["zone_gisjoin"].to_numpy()
    rows = []
    for meth, est in ests.items():
        e = est[sel]
        for part, m in parts.items():
            r = sm.metric_row(y, meth, part, o[m], e[m], nc_[m], z[m], mape_min)
            r["median_pred_obs"] = median_ratio(o[m], e[m])
            rows.append({"set": set_name, **r})
    r = pd.DataFrame(rows)
    ref = r[r["method"] == REF].set_index("part")
    for k in ("mdape", "mape", "r2_log", "median_pred_obs"):
        r[f"d_{k}"] = r[k].to_numpy() - ref.loc[r["part"], k].to_numpy()
    return r


def known_rows(y, tr, ests: dict, tcls, known: dict) -> list[dict]:
    rows = []
    obs = tr["pop_obs"].to_numpy(float)
    z = tr["zone_gisjoin"].to_numpy()
    for gj, name in known.items():
        m = z == gj
        part = tr["part"][m].iloc[0] if m.any() and "part" in tr else ""
        for meth, est in ests.items():
            ok = m & (obs > 0) & (est > 0)
            u = m & (tcls == "urban")
            rows.append({"year": y, "GISJOIN": gj, "name": name, "part": part, "method": meth,
                         "n_tracts": int(m.sum()), "n_e": int(ok.sum()),
                         "median_e": float(np.median(np.log(est[ok] / obs[ok]))) if ok.any() else np.nan,
                         "n_urban": int(u.sum()), "urban_median_pred_obs": median_ratio(obs[u], est[u])})
    return rows


def draw(path: Path, var: pd.DataFrame, cm: pd.DataFrame, years: list):
    plots = ecm._plots()
    plt = plots.plt
    fig = plt.figure(figsize=(4.4 * len(years), 7.6), dpi=150, layout="constrained")
    axes = fig.subplots(2, len(years), squeeze=False)
    for j, y in enumerate(years):
        ax = axes[0, j]
        d = var[(var["year"] == y) & (var["spec"] == "strata9")].set_index("set").reindex(["all", "train", "test"])
        x = np.arange(len(d))
        bw = d["var_between"].to_numpy(float)
        ex = (d["var_within"] * d["r2_within"].fillna(0)).to_numpy(float)
        rest = d["var_within"].to_numpy(float) - ex
        ax.bar(x, bw, color=plots.MUTED, width=0.6, label="between counties")
        ax.bar(x, ex, bottom=bw, color=plots.SERIES[0], width=0.6, label="within, explained by strata9")
        ax.bar(x, rest, bottom=bw + ex, color=plots.GRID, width=0.6, label="within, rest")
        for i in range(len(d)):
            ax.text(x[i], bw[i] + ex[i] + rest[i], f"R2w {d['r2_within'].iloc[i]:.3f}", ha="center", va="bottom",
                    fontsize=7, color=plots.INK)
        ax.set_xticks(x, list(d.index), fontsize=8)
        ax.set_title(f"{y}: variance of ln(pred / obs), tracts", fontsize=9, color=plots.INK)
        if j == 0:
            ax.legend(fontsize=7, frameon=False)
            ax.set_ylabel("variance", fontsize=8, color=plots.INK)
        ax = axes[1, j]
        e = cm[(cm["year"] == y) & (cm["set"] == "test") & (cm["part"] == "all")].set_index("method")
        e = e.reindex([REF, *VARIANTS])
        cols = [plots.MUTED, plots.SERIES[0], plots.SERIES[1]]
        ax.bar(range(len(e)), e["mdape"], color=cols, width=0.6)
        if len(e) and np.isfinite(e["mdape"]).any():
            ax.set_ylim(max(0.0, float(np.nanmin(e["mdape"])) - 5), float(np.nanmax(e["mdape"])) + 2)
        ax.set_xticks(range(len(e)), list(e.index), fontsize=8)
        n = e["n"].iloc[0] if len(e) else 0
        ax.set_title(f"{y}: TEST tracts ({int(n) if np.isfinite(n) else 0}), stratum calibration", fontsize=9,
                     color=plots.INK)
        if j == 0:
            ax.set_ylabel("tract MdAPE, % (TEST-county tracts)", fontsize=8, color=plots.INK)
        for a in axes[:, j]:
            a.spines[["top", "right"]].set_visible(False)
            a.grid(axis="y", color=plots.GRID, lw=0.6)
            a.set_axisbelow(True)
            a.tick_params(labelsize=7.5, colors=plots.INK)
    fig.suptitle("Stratum error decomposition of v5.7 (diagnosis only): between counties / within explained by a "
                 "stratum bias / rest;\nTEST MdAPE after a TRAIN-fitted multiplier per stratum (upper bound of a "
                 "between-stratum correction)", fontsize=9.5, color=plots.INK)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    log.info("  wrote %s", path)


README = """Stratum error decomposition of v5.7 (src/validation/stratum_decomp.py; docs/conus_plan.md "Stratum error
decomposition"; request docs/handoff/stratum_decomp_request.md). DIAGNOSIS ONLY: nothing here is a model or adopted.

Strata = the strata run's (PLURAL_Y area type with its t1 / t2, never refitted, x cell group built / undated /
no_record; 9 strata + none). P[t, s] = v5.7 people of tract t in stratum s, Q[c, s] = of county c (sum_s P = pop_model,
sum_s Q = census, checked). County class g = degurba_2010 of county_type.csv (town_suburb -> intermediate). Tract class
= 2020-DEGURBA density breaks of tract_classes_2020/breaks.csv on the observed density.

variance.csv     e = ln(pop_model / pop_obs) (tracts with both > 0; n_left_out = the others); var_total = between
                 (tract-weighted variance of county means) + within; r2_within = R2 of the county-demeaned e on the
                 county-demeaned stratum shares w = P / pop_model (OLS, reference share dropped: urban built / urban /
                 built); specs strata9 (+ none if it has people), area3, group3, strata9_by_class (per county class).
                 r2_within = share of the within-county log error that a systematic stratum bias explains; the rest
                 is within-stratum order or tract-specific error.
multipliers.csv  m per stratum: est_t = census_c x sum_s m_s P[t, s] / sum_s m_s Q[c, s]; ln m fitted on TRAIN tracts
                 (least squares of ln est - ln obs, bounds -5..5); urban built = 1 (reference), none = 1; a stratum is
                 fitted only if its TRAIN people share >= {min_share} and >= {min_tracts} tracts have w >= {w_min},
                 else fixed at 1. national = one set; by_class = one set per county class (TRAIN tracts of the class).
calib_metrics.csv  set test (TEST-county tracts) and train (in-sample): v5.7 / national / by_class by part (strata
                 run parts + tract_<2020 class> + class2010_<g>): MdAPE, median pred / obs, d_* vs v5.7.
known_counties.csv  per year and known county: tracts, median e and urban-tract median pred / obs per method.
tract_strata_<YEAR>.csv.gz  per evaluated tract: county, part, county class, tract class, pop_obs, pop_model, P_<s>.
"""


# ---------------------------------------------------------------- inputs / run

def year_paths(args, st, model, year: int) -> dict:
    import common
    cut = args.cutout_root / model["name"]
    maps = args.dasym_root / model["name"]
    return {"zones": cut / "zones" / f"zones_{year}.tif", "zones_csv": cut / "zones" / f"zones_{year}.csv",
            "bui": common.layer_path(cut, "BUI", year), "v57": maps / st["base"] / "predictions" / f"pop_{year}.tif",
            "plural": common.layer_path(cut, st["plural_layer"], year),
            "tracts": args.tract_dir / f"tracts_{year}.gpkg", "tract_errors": ca.ypath(st["tract_errors"], year)}


def tracked_inputs(st: dict, sd: dict) -> dict:
    sdir = Path(sd["strata_dir"])
    return {"breaks": sdir / "breaks.csv", "strata_cells": sdir / "strata_cells.csv",
            "strata_test_metrics": sdir / "test_metrics.csv", "county_type": Path(sd["county_type"]),
            "tract_class_breaks": Path(sd["tract_class_breaks"]), "split": Path(st["split"]),
            "exclusions": Path(st["exclusions"]), "county_class": Path(st["county_class"]),
            "model_config": Path(st["model_config"])}


def config_problems(st: dict, sd: dict) -> list[str]:
    out = []
    tk = tracked_inputs(st, sd)
    for k, v in tk.items():
        if not v.exists():
            out.append(f"{k} {v} missing")
    for y in sd["years"]:
        if y not in st["years"]:
            out.append(f"stratum_decomp year {y} is not a strata year {st['years']}")
        p = ca.ypath(st["tract_errors"], y)
        if not p.exists():
            out.append(f"tract errors {p} missing")
    if out:
        return out
    model = mcm.model_settings(tk["model_config"])
    if model["version"] != st["base"]:
        out.append(f"{tk['model_config']} is {model['version']}, strata.base is {st['base']}")
    sc = pd.read_csv(tk["strata_cells"])
    for y in sd["years"]:
        if not (sc["year"] == y).any():
            out.append(f"{tk['strata_cells']} has no {y}")
    br = pd.read_csv(tk["breaks"])
    if set(br[br["section"] == "break"]["name"]) != {"t1", "t2"}:
        out.append(f"{tk['breaks']}: no t1 / t2")
    tb = pd.read_csv(tk["tract_class_breaks"])
    if not {"t_urban", "t_rural"} <= set(tb["name"]):
        out.append(f"{tk['tract_class_breaks']}: no t_urban / t_rural")
    ct = pd.read_csv(tk["county_type"])
    if sd["class_column"] not in ct:
        out.append(f"{tk['county_type']}: no column {sd['class_column']}")
    else:
        bad = set(ct[sd["class_column"]].dropna()) - set(CLASS_NAMES)
        if bad:
            out.append(f"{tk['county_type']}: unknown classes {sorted(bad)}")
        miss = [g for g in sd["known_counties"] if g not in set(ct["GISJOIN"])]
        if miss:
            out.append(f"known counties not in {tk['county_type']}: {miss}")
    for k in ("min_share", "w_min"):
        if not 0 < sd[k] < 1:
            out.append(f"stratum_decomp.{k} {sd[k]} not in (0, 1)")
    if sd["min_tracts"] < 1:
        out.append("stratum_decomp.min_tracts < 1")
    return out


def county_classes(path: Path, column: str) -> dict:
    """GISJOIN -> city / intermediate / rural (one value per county over the years, else stop)."""
    ct = pd.read_csv(path)
    g = ct[["GISJOIN", column]].dropna().drop_duplicates()
    dup = g[g["GISJOIN"].duplicated(keep=False)]
    if len(dup):
        sys.exit(f"ERROR: {path}: {dup['GISJOIN'].nunique()} counties with more than one {column}")
    return {k: CLASS_NAMES[v] for k, v in zip(g["GISJOIN"], g[column])}


def read_breaks(path: Path) -> tuple[float, float]:
    br = pd.read_csv(path, float_precision="round_trip")   # exact t1 / t2 (cells lie exactly on them)
    b = br[br["section"] == "break"].set_index("name")["value"]
    return float(b["t1"]), float(b["t2"])


def run(args, cfg, st, sd) -> int:
    t_start = time.time()
    for k in ("dasym_root", "cutout_root", "tract_dir"):
        if getattr(args, k) is None:
            sys.exit(f"ERROR: run needs --{k.replace('_', '-')}")
    probs = config_problems(st, sd)
    for p in probs:
        log.error("CONFIG DIFFERS %s", p)
    if probs:
        sys.exit(f"ERROR: {len(probs)} config problems")
    model = mcm.model_settings(Path(st["model_config"]))
    args.name = model["name"]
    ins, miss = {}, []
    for y in sd["years"]:
        ins[y] = year_paths(args, st, model, y)
        for k, v in ins[y].items():
            ok = Path(v).exists()
            log.info("  input %d %-13s %s%s", y, k, v, "" if ok else "  MISSING")
            if not ok:
                miss.append(f"{y} {k} {v}")
    nb, how = ecd.nobuilt_path(args)
    log.info("  input NobuiltYear source: %s (%s)", nb, how)
    if nb is None:
        miss.append(f"NobuiltYear: {how}")
    block_rows = int(args.block_rows or model.get("block_rows") or 0)
    if not block_rows:
        sys.exit("ERROR: no block_rows")
    if miss:
        sys.exit(f"ERROR: {len(miss)} inputs missing: {miss}")
    if args.check:
        log.info("CHECK OK: inputs for %s, block_rows %d", sd["years"], block_rows)
        return 0
    tk = tracked_inputs(st, sd)
    t1, t2 = read_breaks(tk["breaks"])
    tb = pd.read_csv(tk["tract_class_breaks"]).set_index("name")
    tbreaks = (float(tb.loc["t_urban", "per_km2"]), float(tb.loc["t_rural", "per_km2"]))
    gmap = county_classes(tk["county_type"], sd["class_column"])
    cls_t = pd.read_csv(tk["county_class"])
    cclass = dict(zip(cls_t["GISJOIN"], cls_t["county_class"]))
    split = pd.read_csv(tk["split"])
    spart = dict(zip(split["GISJOIN"], split["part"]))
    excl = set(pd.read_csv(tk["exclusions"])["GISJOIN"])
    stm = pd.read_csv(tk["strata_test_metrics"])
    scells = pd.read_csv(tk["strata_cells"])
    mape_min = float(st["mape_min"])
    base = st["base_label"]
    log.info("BREAKS t1 = %.6f, t2 = %.6f (strata run, %s), never refitted; tract classes t_urban %.3f / t_rural "
             "%.3f per km2 (%s)", t1, t2, tk["breaks"], *tbreaks, tk["tract_class_breaks"])
    log.info("RULE part A: e = ln(pop_model / pop_obs), tracts with both > 0; var_total = between (county means) + "
             "within; r2_within of the county-demeaned e on county-demeaned stratum shares (OLS, reference dropped)")
    log.info("RULE part B: est = census_c x sum m_s P / sum m_s Q; ln m on TRAIN tracts (least squares, bounds -%g..%g, "
             "start 0); urban built = 1, none = 1; a stratum fitted only with TRAIN people share >= %.3f and >= %d "
             "tracts with w >= %.2f, else m = 1; TEST tracts never enter a fit", BOUND, BOUND, sd["min_share"],
             sd["min_tracts"], sd["w_min"])
    var_rows, mult_rows, cm_rows, known, tract_tabs = [], [], [], [], {}
    for y in sd["years"]:
        ty = time.time()
        log.info("===== %d =====", y)
        extra = {"nobuilt": nb, "products": {}, "scores": {}, "smod": None}
        yp = ca.year_pass(args, model, ins[y], y, extra, block_rows, sm.strata_strip)
        Y = sm.prepare_year(y, yp, t1, t2, [base], base, spart, st["split"])
        del yp
        # strata cells / people = the strata run's
        sc = scells[scells["year"] == y].set_index(["area_type", "group"])
        for s in range(sm.NS):
            r = sc.loc[(sm.TYPE_NAMES[s // sm.NT], sm.GROUPS[s % sm.NT])]
            if int(r["cells"]) != Y["cnt"][s] or not np.isclose(r["people_v57"], Y["ppl"][s], rtol=1e-9):
                sys.exit(f"ERROR: {y} {sm.sname(s)}: cells / people {Y['cnt'][s]} / {Y['ppl'][s]} != strata run "
                         f"{r['cells']} / {r['people_v57']}")
        log.info("  MATCH %d: strata cells and v5.7 people = the strata run's strata_cells.csv", y)
        tr, n = Y["tr"], Y["n"]
        s10 = stratum10(Y["stratum"])
        P, Q = pq_sums(Y["tid"], Y["ci"], s10, Y["v"], Y["nt"], Y["tpos"], n)
        pm = tr["pop_model"].to_numpy(float)
        obs = Y["obs"]
        cen = Y["ct"][f"census_pop_{y}"].to_numpy(float)
        cgj = Y["ct"]["GISJOIN"].to_numpy()
        check_sums(P, Q, pm, cen, tr["GISJOIN"].to_numpy(), cgj, y)
        cpos = pd.Series(np.arange(n), index=cgj)
        zone = tr["zone_gisjoin"]
        if not zone.isin(cpos.index).all():
            sys.exit(f"ERROR: {y}: {int((~zone.isin(cpos.index)).sum())} tracts whose county is not a used county")
        tci = cpos.loc[zone].to_numpy()
        # tract cells in another county (the est formula uses the tract's county): logged
        rowof = np.full(Y["nt"], -1, np.int64)
        rowof[Y["tpos"]] = np.arange(len(tr))
        r_ = rowof[Y["tid"]]
        inn = r_ >= 0
        other = Y["ci"][inn] != tci[r_[inn]]
        log.info("  tract cells in another county than the tract's (est uses the tract's county): %d of %d (%.4f %% "
                 "of the tracts' v5.7 people)", int(other.sum()), int(inn.sum()),
                 100 * float(Y["v"][inn][other].sum() / max(Y["v"][inn].sum(), 1e-12)))
        Qt, cen_t = Q[tci], cen[tci]
        gcls = zone.map(gmap).to_numpy(object)
        gcls = np.where(pd.isna(gcls), "", gcls).astype(str)
        log.info("  county classes of the tracts: %s (no class: %d)",
                 {str(k): int(c) for k, c in zip(*np.unique(gcls, return_counts=True))}, int((gcls == "").sum()))
        tcls = tract_class(obs, tr["n_cells"].to_numpy(float), tbreaks)
        W = P / np.where(pm > 0, pm, 1.0)[:, None]
        trn, tst = Y["trn"], Y["tst"]
        z = zone.to_numpy()
        for set_name, msk in (("all", np.ones(len(tr), bool)), ("train", trn), ("test", tst)):
            rows = part_a(y, set_name, obs[msk], pm[msk], z[msk], W[msk], gcls[msk])
            var_rows += rows
            r0 = rows[0]
            log.info("  VAR %d %-5s %6d tracts (%d left out) %5d counties: total %.4f between %.4f within %.4f; "
                     "r2_within %s", y, set_name, r0["n_tracts"], r0["n_left_out"], r0["n_counties"], r0["var_total"],
                     r0["var_between"], r0["var_within"], {r["spec"]: round(r["r2_within"], 4) for r in rows})
        lnms, mrows = calibrate(y, P, Qt, cen_t, obs, pm, trn, gcls, sd)
        mult_rows += mrows
        cell_county_check(y, lnms, Y["ci"], s10, Y["v"], cen, np.array([gmap.get(g, "") for g in cgj], object))
        ests = {REF: pm}
        v0 = est_calib(np.zeros(NSD), P, Qt, cen_t)
        # est with m = 1 = pop_model x census / sum_s Q, and sum_s Q = census only to rel 1e-6 (check_sums): same
        # tolerance here (job 38198366 stopped at rtol 1e-9 on a 1.2e-8 county difference)
        if not np.allclose(v0, pm, rtol=1e-6, atol=1e-6):
            sys.exit(f"ERROR: {y}: est with m = 1 != pop_model")
        log.info("  est with m = 1 = pop_model (max rel %.1e)", float(np.max(np.abs(v0 - pm) / np.maximum(pm, 1.0))))
        ests.update(apply_calib(lnms, P, Qt, cen_t, gcls))
        rt = report_rows(y, "test", tst, ests, Y, excl, cclass, tcls, gcls, mape_min)
        old = stm[stm["year"] == y]
        if len(old):
            sm.check_reproduced(rt[rt["part"].isin(set(old["part"]))], old, {REF: REF}, y)
        cm_rows += [rt, report_rows(y, "train_in_sample", trn, ests, Y, excl, cclass, tcls, gcls, mape_min)]
        log.info("  TEST MdAPE %d (all): %s", y, rt[rt["part"] == "all"].set_index("method")["mdape"].round(3).to_dict())
        known += known_rows(y, tr, ests, tcls, sd["known_counties"])
        tt = pd.DataFrame({"GISJOIN": tr["GISJOIN"], "county": z, "part": np.where(trn, "train",
                                                                                    np.where(tst, "test", "none")),
                           "county_class": gcls, "tract_class": tcls, "pop_obs": obs, "pop_model": pm,
                           **{f"P_{k}": P[:, i] for i, k in enumerate(SKEYS)},
                           **{f"est_{k}": ests[k] for k in VARIANTS}})
        tract_tabs[y] = tt
        del Y, P, Q
        log.info("  %d done (%.0f s)", y, time.time() - ty)
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    for y, tt in tract_tabs.items():
        tt.to_csv(out / f"tract_strata_{y}.csv.gz", index=False)
    var, mult = pd.DataFrame(var_rows), pd.DataFrame(mult_rows)
    cm, kn = pd.concat(cm_rows, ignore_index=True), pd.DataFrame(known)
    var.to_csv(out / "variance.csv", index=False)
    mult.to_csv(out / "multipliers.csv", index=False)
    cm.to_csv(out / "calib_metrics.csv", index=False)
    kn.to_csv(out / "known_counties.csv", index=False)
    (out / "README.txt").write_text(README.format(min_share=sd["min_share"], min_tracts=sd["min_tracts"],
                                                  w_min=sd["w_min"]), encoding="utf-8")
    draw(out / "stratum_decomp.png", var, cm, sd["years"])
    with pd.option_context("display.width", 250, "display.max_rows", 500, "display.max_columns", 40):
        log.info("SUMMARY variance (r2_within by spec):\n%s", var.pivot_table(
            index=["year", "set", "n_tracts", "var_total", "var_between", "var_within"], columns="spec",
            values="r2_within", sort=False).round(4).to_string())
        log.info("SUMMARY multipliers:\n%s", mult.pivot_table(index=["variant", "class", "stratum"], columns="year",
                                                              values="m", sort=False).round(4).to_string())
        log.info("SUMMARY fixed strata:\n%s", mult[mult["status"] == "fixed"][
            ["year", "variant", "class", "stratum", "train_people_share", "n_tracts_w01"]].to_string(index=False))
        log.info("SUMMARY MdAPE by set, year and method (parts all / tract classes):\n%s", cm[cm["part"].isin(
            ["all", "tract_urban", "tract_intermediate", "tract_rural", "gap"])].pivot_table(
            index=["set", "year", "method"], columns="part", values="mdape", sort=False).round(2).to_string())
        log.info("SUMMARY known counties:\n%s", kn.round(4).to_string(index=False))
    log.info("wrote %s (%d tract tables + 4 tables + PNG + README), %.0f s", out, len(tract_tabs),
             time.time() - t_start)
    log.info("DONE")
    return 0


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S",
                        stream=sys.stdout, force=True)
    args = parse_args(argv)
    for flag, value in vars(args).items():
        log.info("arg %s = %s", flag, value)
    cfg = load_config(args.config)
    st = sm.st_config(cfg)
    sd = sd_config(cfg)
    if args.mode == "config":
        probs = config_problems(st, sd)
        for p in probs:
            log.error("CONFIG DIFFERS %s", p)
        if probs:
            return 1
        log.info("CONFIG OK: stratum_decomp years %s, strata run %s, base %s, classes %s (%s), tract class breaks %s, "
                 "min_share %.3f, min_tracts %d, w_min %.2f, known counties %s", sd["years"], sd["strata_dir"],
                 st["base"], sd["county_type"], sd["class_column"], sd["tract_class_breaks"], sd["min_share"],
                 sd["min_tracts"], sd["w_min"], list(sd["known_counties"].values()))
        return 0
    return run(args, cfg, st, sd)


if __name__ == "__main__":
    sys.exit(main())
