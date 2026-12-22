"""Within-stratum scores learned on TRAIN-county tracts, feature selection per stratum (request
docs/handoff/stratum_scores_request.md; docs/conus_plan.md "Within-stratum scores (tract-trained)"). Background
("Stratum error decomposition" + its county-specific follow-up): most of v5.7's within-county tract error lies inside
the strata (which cells of a stratum get the stratum's people), not in the split between strata. The county model
cannot learn that order; the only observation of it is the tract. This step goes one past the strata precedent
(choosing among a few scores on TRAIN tracts): coefficients are learned on TRAIN-county tracts. TEST-county tracts
stay out of every fit and choice. Recorded in docs/open_items.md; Stefan to confirm before it enters the method.

  config  (login node, seconds) the `stratum_scores:` block (+ `strata:` / `stratum_decomp:`), the tracked inputs
          (strata run breaks / strata cells / TEST metrics, strata3's chosen set + TEST metrics, county classes, tract
          class breaks, v5.7 tract errors, split with folds, exclusions) and the feature lists against the model
          config's eras -> CONFIG OK, or CONFIG DIFFERS + exit 1.
  run     (one job per year: --year Y; without --year every year in turn) one strip pass (strata.strata_strip + the
          year's cell features of the same cells; cap_allocation.year_pass), strata as the strata run, fit and
          selection per stratum, report rows -> --out-dir/by_year/<Y>/. `--check` = the inputs only.
  report  (after the year jobs; seconds) gathers by_year/<Y>/ of every configured year -> the tables, the figure and
          README.txt in --out-dir.

Definitions (fixed 2026-12-23 before any result):
  cells / strata  as the strata run (strata.strata_strip, strata.prepare_year with the base only; t1 / t2 of the
                  strata run's breaks.csv, never refitted): area type x cell group = 9 strata + none (PLURAL nodata,
                  kept at v5.7). Cells and v5.7 people per stratum = the strata run's strata_cells.csv, else stop.
  score           score_i = v57_i x exp(beta_s . z_i) for cell i of stratum s; beta_s = 0 gives v5.7 (nested).
                  Cells with v57_i = 0 keep 0 (counted).
  allocation      cell_i = V[c, s] x score_i / sum of score over the cells of county c in stratum s (V = v5.7's
                  county x stratum people; score sum 0 -> v5.7's cells). none cells keep v5.7. County x stratum sums
                  and county sums (census) unchanged (rel 1e-6), else stop. Tract estimate = sum of its cells.
  features z      per year (stratum_scores.features: the era's cell features of the model config + plural = the
                  PLURAL_Y cell value as read for the strata + 2010 ntl / ntlv2), common.cell_features on the same
                  cells as the strata; slog1p (models OLS convention), then standardised per stratum on the stratum's
                  cells of the TRAIN counties (mean / sd, ddof 0; sd 0 -> dropped for that stratum, logged).
  fitting tracts  TRAIN-county tracts (configs/conus_split.csv) with pop_obs > 0 and pop_model > 0 that hold v5.7
                  people of the stratum (their estimate is the only one beta_s can change). Loss on a set of tracts =
                  RMSE of ln(est / obs).
  fit of beta_s   sum over the fitting tracts of (ln est - ln obs)^2 + ridge x n_tracts x |beta|^2, L-BFGS-B with the
                  analytic gradient, |beta_k| <= beta_bound, start 0; the other strata at their current beta (one pass
                  over the strata in the fixed order urban built, urban undated, ..., rural no_record; start all 0).
                  Cells = all cells of stratum s in the counties holding cells of the fitting tracts. More than
                  max_cells of them -> a fixed Bernoulli sample (seed, rate p = max_cells / n, the same for every fit of
                  that stratum and year), sums over sampled cells x 1 / p; a fitting tract whose sampled estimate is 0
                  is left out of that fit (counted). Every CV evaluation, the final allocation and every reported
                  number use all cells.
  CV              the folds of conus_split.csv (TRAIN counties): fit on the tracts of the other folds, ln-RMSE on the
                  tracts of the fold (all cells), mean over the folds with fitting tracts.
  selection       backward per stratum (as class_fit.backward, criterion CV ln-RMSE): all z of the stratum, each step
                  drop the feature whose removal gives the lowest CV, stop when no removal lowers it. The stratum's
                  model is kept only if its CV ln-RMSE is at least min_gain (0.5 %) below beta_s = 0 (v5.7 in that
                  stratum); else beta_s = 0. Final beta_s = refit on all fitting tracts with the kept features.
  report          TEST-county tracts (and TRAIN tracts, labelled train_in_sample): the strata run's parts + the
                  2020-DEGURBA tract classes + the 2010 county class (stratum_decomp.report_rows): v5.7, strata (the
                  strata_set year: strata3's final set, recomputed = its test_metrics.csv; other years = v5.7) and
                  scores. Known counties as stratum_decomp.

Writes to --out-dir (results/validation/conus/stratum_scores/): by_year/<Y>/ (run), then features_used.csv,
selection_path.csv, chosen.csv, test_metrics.csv, train_metrics.csv, known_counties.csv, stratum_scores.png,
README.txt (report).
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
import rasterio
from rasterio.windows import Window

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "dasymetric"))
import cap_allocation as ca  # noqa: E402
import external_city_density as ecd  # noqa: E402
import external_city_maps as ecm  # noqa: E402
import missed_cells as mcm  # noqa: E402
import strata as sm  # noqa: E402
import stratum_decomp as sdc  # noqa: E402
from external_compare import load_config  # noqa: E402

log = logging.getLogger("stratum_scores")
OUT = Path("results/validation/conus/stratum_scores")
REF = sm.REF                                             # "v5.7"
METHODS = (REF, "strata", "scores")
EXTRA_LAYERS = ("ntl", "ntlv", "ntlv2")                  # layer features that may follow the era's + plural
PLURAL = "plural"
YEAR_FILES = ("features_used", "selection_path", "chosen", "test_metrics", "train_metrics", "known_counties")
FD_TOL = 1e-4
_FIT: dict = {}                                          # one stratum's fit data, inherited by the forked workers


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["config", "run", "report"])
    p.add_argument("--config", type=Path, default=Path("configs/external_grids.yaml"))
    p.add_argument("--year", type=int, default=None, help="run: one year of stratum_scores.years (default: all)")
    p.add_argument("--dasym-root", type=Path, help="<root>/<name>/<version>/predictions/pop_{YEAR}.tif")
    p.add_argument("--cutout-root", type=Path, help="<root>/<name>/{zones,layers}")
    p.add_argument("--tract-dir", type=Path, help="tracts_{YEAR}.gpkg")
    p.add_argument("--hisdac-dir", type=Path, default=None, help="HISDAC-US V2 folder: FBUY/NobuiltYear.tif")
    p.add_argument("--out-dir", type=Path, default=OUT)
    p.add_argument("--workers", type=int, default=int(os.environ.get("SLURM_CPUS_ON_NODE", "1")))
    p.add_argument("--block-rows", type=int, default=None, help="override the model config's block_rows (tests)")
    p.add_argument("--check", action="store_true", help="run: list the inputs only; exit 1 if one is missing")
    return p.parse_args(argv)


def ss_config(cfg: dict) -> dict:
    ss = cfg.get("stratum_scores")
    if not ss:
        sys.exit("ERROR: no stratum_scores block in the config")
    for k in ("years", "strata_set", "max_cells", "ridge", "beta_bound", "min_gain", "seed", "features"):
        if k not in ss:
            sys.exit(f"ERROR: stratum_scores.{k} missing")
    for k in ("year", "chosen", "set", "test_metrics", "method", "scores"):
        if k not in (ss["strata_set"] or {}):
            sys.exit(f"ERROR: stratum_scores.strata_set.{k} missing")
    ss["years"] = sorted(int(y) for y in ss["years"])
    ss["strata_set"]["year"] = int(ss["strata_set"]["year"])
    ss["strata_set"]["scores"] = {str(k): str(v) for k, v in (ss["strata_set"]["scores"] or {}).items()}
    ss["max_cells"] = int(float(ss["max_cells"]))
    for k in ("ridge", "beta_bound", "min_gain"):
        ss[k] = float(ss[k])
    ss["seed"] = int(ss["seed"])
    ss["features"] = {int(y): [str(f) for f in v] for y, v in (ss["features"] or {}).items()}
    return ss


# ---------------------------------------------------------------- features

def era_features(model_config: Path, year: int) -> list:
    """The cell features of the model config's era holding `year`."""
    import yaml

    import common
    m = yaml.safe_load(Path(model_config).read_text(encoding="utf-8"))
    for e in (m.get("eras") or {}).values():
        if year in common.parse_years(e["years"]):
            return list(e["features"])
    if "features" in m:
        return list(m["features"])
    sys.exit(f"ERROR: {model_config}: no era holds {year}")


def feature_problems(ss: dict, model_config: Path) -> list[str]:
    """stratum_scores.features[Y] = the era's features + plural + layer extras (ntl / ntlv / ntlv2), no repeats."""
    out = []
    for y in ss["years"]:
        f = ss["features"].get(y)
        if f is None:
            out.append(f"stratum_scores.features has no {y}")
            continue
        era = era_features(model_config, y)
        if len(set(f)) != len(f):
            out.append(f"stratum_scores.features {y}: repeated names {f}")
        if f[:len(era)] != era:
            out.append(f"stratum_scores.features {y}: must start with the era's features {era}, got {f[:len(era)]}")
            continue
        rest = f[len(era):]
        if not rest or rest[0] != PLURAL:
            out.append(f"stratum_scores.features {y}: plural must follow the era's features, got {rest}")
            continue
        bad = [x for x in rest[1:] if x not in EXTRA_LAYERS]
        if bad:
            out.append(f"stratum_scores.features {y}: extras {bad} not in {list(EXTRA_LAYERS)}")
        if PLURAL in era:
            out.append(f"stratum_scores.features {y}: the era already has plural")
    return out


def slog1p(x: np.ndarray) -> np.ndarray:
    """sign(x) log(1 + |x|) (models.slog1p, the OLS convention)."""
    return np.sign(x) * np.log1p(np.abs(x))


def standardise(raw: dict, names: list, train: np.ndarray) -> tuple[list, dict, dict, list]:
    """Per feature slog1p, mean / sd (ddof 0) over the `train` cells; sd 0 (or no TRAIN cell) -> dropped.
    Returns (used names, mean, sd, dropped)."""
    used, mean, sd, dropped = [], {}, {}, []
    for f in names:
        x = slog1p(raw[f][train].astype(np.float64))
        if len(x) == 0:
            dropped.append(f)
            continue
        mu, s = float(x.mean()), float(x.std())
        if not np.isfinite(s) or s <= 0:
            dropped.append(f)
            continue
        used.append(f)
        mean[f], sd[f] = mu, s
    return used, mean, sd, dropped


def zmat(raw: dict, names: list, idx: np.ndarray, mean: dict, sd: dict) -> np.ndarray:
    """Standardised slog1p features (n x k, float64) of the cells idx."""
    Z = np.empty((len(idx), len(names)), np.float64)
    for j, f in enumerate(names):
        Z[:, j] = (slog1p(raw[f][idx].astype(np.float64)) - mean[f]) / sd[f]
    return Z


# ---------------------------------------------------------------- allocation, loss, gradient

def make_data(county: np.ndarray, v: np.ndarray, Z: np.ndarray | None, trow: np.ndarray, Vc: np.ndarray,
              w: float = 1.0) -> dict:
    """Cells of one stratum sorted by county (groups contiguous): county group g, v5.7 people v, features Z, tract row
    (-1 = not an evaluated tract), V = the county x stratum people of each group (full, never sampled), weight w =
    1 / sampling rate. `order` maps the sorted cells back to the given order."""
    county = np.asarray(county, np.int64)
    o = np.argsort(county, kind="stable")
    cs = county[o]
    uniq, g = np.unique(cs, return_inverse=True)
    starts = np.flatnonzero(np.r_[True, cs[1:] != cs[:-1]]) if len(cs) else np.zeros(0, np.int64)
    return {"g": g.astype(np.int64), "starts": starts, "v": np.asarray(v, np.float64)[o],
            "Z": None if Z is None else Z[o], "trow": np.asarray(trow, np.int64)[o], "V": np.asarray(Vc, float)[uniq],
            "w": float(w), "ng": len(uniq), "order": o, "county": uniq}


def alloc_lin(D: dict, lin: np.ndarray):
    """Cells of D for the linear predictor lin (sorted order): (alloc, e, S, ok). e = v x exp(lin - group max) (the
    group max cancels in the share), S = w x sum e per group, alloc = V x e / S; a group with S = 0 keeps v."""
    if len(lin):
        mx = np.maximum.reduceat(lin, D["starts"])
        e = D["v"] * np.exp(lin - mx[D["g"]])
    else:
        e = D["v"].copy()
    S = np.bincount(D["g"], weights=e, minlength=D["ng"]) * D["w"]
    ok = S > 0
    f = np.where(ok, D["V"] / np.where(ok, S, 1.0), 0.0)
    alloc = np.where(ok[D["g"]], e * f[D["g"]], D["v"])
    return alloc, e, S, ok


def tract_sums(D: dict, alloc: np.ndarray, nt: int) -> np.ndarray:
    k = D["trow"] >= 0
    return np.bincount(D["trow"][k], weights=alloc[k], minlength=nt) * D["w"]


def loss_grad(b: np.ndarray, D: dict, A: np.ndarray, lobs: np.ndarray, T: np.ndarray, lam: float):
    """sum_T (ln(A + B(b)) - ln obs)^2 + lam |b|^2 and its gradient. dalloc_i / db = alloc_i (z_i - zbar_g), zbar_g =
    w sum_g e z / S_g, so grad = Z' (c - w e C_g / S_g) with c_i = w alloc_i 2 r_t / est_t (t = the cell's tract in T)
    and C_g = sum_g c."""
    nt = len(A)
    alloc, e, S, ok = alloc_lin(D, D["Z"] @ b)
    est = A + tract_sums(D, alloc, nt)
    r = np.zeros(nt)
    r[T] = np.log(est[T]) - lobs[T]
    loss = float((r ** 2).sum() + lam * (b @ b))
    q = np.zeros(nt)
    q[T] = 2.0 * r[T] / est[T]
    k = D["trow"] >= 0
    c = np.zeros(len(alloc))
    c[k] = q[D["trow"][k]] * alloc[k] * D["w"]
    c[~ok[D["g"]]] = 0.0
    C = np.bincount(D["g"], weights=c, minlength=D["ng"])
    coef = np.where(ok, C / np.where(ok, S, 1.0), 0.0)
    grad = D["Z"].T @ (c - D["w"] * e * coef[D["g"]]) + 2.0 * lam * b
    return loss, grad


def fd_check(D: dict, A, lobs, T, lam: float, seed: int = 1, h: float = 1e-6) -> float:
    """Relative difference of the analytic gradient and a central finite difference at a random beta."""
    k = D["Z"].shape[1]
    b = 0.1 * np.random.default_rng(seed).standard_normal(k)
    g = loss_grad(b, D, A, lobs, T, lam)[1]
    fd = np.zeros(k)
    for j in range(k):
        d = np.zeros(k)
        d[j] = h
        fd[j] = (loss_grad(b + d, D, A, lobs, T, lam)[0] - loss_grad(b - d, D, A, lobs, T, lam)[0]) / (2 * h)
    return float(np.linalg.norm(g - fd) / max(np.linalg.norm(fd), 1e-12))


def fit_beta(D: dict, A, lobs, T, free, ridge: float, bound: float) -> tuple[np.ndarray, dict]:
    """beta (all columns of D["Z"]; only `free` columns fitted, the others fixed at 0) minimising the loss over the
    tracts T whose estimate at beta = 0 is > 0 (with a sample: tracts without a sampled cell and no other people are
    left out, counted)."""
    from scipy.optimize import minimize
    k = D["Z"].shape[1]
    b0 = np.zeros(k)
    free = np.asarray(free, bool)
    B0 = tract_sums(D, alloc_lin(D, np.zeros(len(D["v"])))[0], len(A))
    Tf = T & (A + B0 > 0)
    info = {"n_tracts": int(Tf.sum()), "n_left_out": int((T & ~Tf).sum()), "nit": 0, "status": "nothing fitted"}
    if not free.any() or not Tf.any():
        return b0, info
    lam = ridge * float(Tf.sum())
    bounds = [(-bound, bound) if f else (0.0, 0.0) for f in free]
    r = minimize(loss_grad, b0, args=(D, A, lobs, Tf, lam), jac=True, method="L-BFGS-B", bounds=bounds,
                 options={"maxiter": 1000, "ftol": 1e-12, "gtol": 1e-8})
    x = np.where(free, r.x, 0.0)
    info.update(nit=int(r.nit), status=str(r.message)[:60], loss=float(r.fun),
                at_bound=int((np.isclose(np.abs(x), bound) & free).sum()))
    return x, info


def ln_rmse(D: dict, b: np.ndarray, A, lobs, T) -> float:
    """RMSE of ln(est / obs) over T with est = A + the cells of D at beta b."""
    if not T.any():
        return np.nan
    est = A + tract_sums(D, alloc_lin(D, D["Z"] @ b)[0], len(A))
    return float(np.sqrt(np.mean((np.log(est[T]) - lobs[T]) ** 2)))


def keep_rule(cv0: float, cv_kept: float, min_gain: float) -> bool:
    """The stratum's model is kept only if its CV ln-RMSE is at least min_gain below beta = 0 (tolerance 1e-12)."""
    return bool(np.isfinite(cv0) and np.isfinite(cv_kept) and cv0 > 0 and (cv0 - cv_kept) / cv0 >= min_gain - 1e-12)


def backward(feats: list, cv_of) -> tuple[list, float, float, list[dict]]:
    """Backward elimination (class_fit.backward): cv_of(list of subsets) -> CV per subset. Returns (kept, CV of the
    full set, CV of the kept set, every tried step)."""
    cur = list(feats)
    score = cv_of([cur])[0]
    full = score
    rows = [{"step": 0, "removed": "", "features": " ".join(cur), "cv": score, "accepted": True}]
    step = 0
    while len(cur) > 1:
        step += 1
        rests = [[g for g in cur if g != f] for f in cur]
        cvs = cv_of(rests)
        tried = [(cvs[i], i, f, rests[i]) for i, f in enumerate(cur)]
        best = min(tried, key=lambda t: (t[0] if np.isfinite(t[0]) else np.inf, t[1]))
        ok = best[0] < score
        rows += [{"step": step, "removed": f, "features": " ".join(rest), "cv": s,
                  "accepted": bool(ok and f == best[2])} for s, _, f, rest in tried]
        if not ok:
            break
        cur, score = best[3], best[0]
    return cur, full, score, rows


def _cv_task(task):
    """(free mask, fold) -> (held-out ln-RMSE, beta): fit on the other folds' tracts (sampled cells), evaluate on the
    fold's tracts with all cells of its counties."""
    free, f = task
    F = _FIT
    b, _ = fit_beta(F["Dfit"], F["A"], F["lobs"], F["Ts"] & (F["tfold"] != f), free, F["ridge"], F["bound"])
    return ln_rmse(F["Deval"][f], b, F["A"], F["lobs"], F["Ts"] & (F["tfold"] == f)), b


def run_tasks(tasks: list, workers: int) -> list:
    if workers <= 1 or len(tasks) <= 1:
        return [_cv_task(t) for t in tasks]
    import multiprocessing as mp
    with mp.get_context("fork").Pool(min(workers, len(tasks))) as pool:
        return pool.map(_cv_task, tasks)


# ---------------------------------------------------------------- one stratum

def fit_stratum(y: int, s: int, X: dict, ss: dict, workers: int, fd_state: dict) -> dict:
    """Standardise, backward selection on CV, 0.5 % rule, refit, apply to every county's cells of stratum s (X["cur"],
    X["est"] updated). Returns rows for features_used / selection_path / chosen."""
    t0 = time.time()
    key = sdc.SKEYS[s]
    ix = np.flatnonzero(X["s10"] == s)
    ci, v, trow, nt = X["ci"], X["v"], X["trow"], len(X["obs"])
    names = list(X["names"])
    train_cells = X["ctrain"][ci[ix]]
    used, mean, sd, dropped = standardise({f: X["raw"][f][ix] for f in names}, names, train_cells)
    fu = [{"year": y, "stratum": key, "feature": f, "status": "used" if f in used else "dropped_sd0",
           "mean": mean.get(f, np.nan), "sd": sd.get(f, np.nan), "n_train_cells": int(train_cells.sum())}
          for f in names]
    if dropped:
        log.info("  %d %s: features dropped (sd 0 on the TRAIN-county cells): %s", y, key, dropped)
    tin = trow[ix] >= 0
    B0 = np.bincount(trow[ix][tin], weights=X["cur"][ix][tin], minlength=nt)
    A = X["est"] - B0
    Ts = X["F"] & (B0 > 0)
    nv0 = int((v[ix] == 0).sum())
    ch = {"year": y, "stratum": key, "n_cells": len(ix), "n_cells_v0": nv0, "n_train_cells": int(train_cells.sum()),
          "n_fit_tracts": int(Ts.sum()), "candidates": " ".join(used), "dropped_sd0": " ".join(dropped)}
    path = []
    if not used or not Ts.any():
        log.info("  %d %-20s nothing to fit (%d candidate features, %d fitting tracts): beta = 0", y, key, len(used),
                 int(Ts.sum()))
        ch.update(n_fit_cells=0, sample_rate=np.nan, median_fit_cells_per_tract=np.nan, kept="", beta_std="{}",
                  mean="{}", sd="{}", cv_beta0=np.nan, selected="", cv_full=np.nan, cv_kept=np.nan, gain=np.nan,
                  kept_model="no", folds="", n_left_out_sample=0, nit=0, at_bound=0,
                  seconds=round(time.time() - t0, 1))
        return {"features_used": fu, "selection_path": path, "chosen": ch}
    # counties holding cells of the fitting tracts: all their cells of s (the county sums)
    inT = np.zeros(len(ix), bool)
    inT[tin] = Ts[trow[ix][tin]]
    K = np.zeros(X["n"], bool)
    K[np.unique(ci[ix][inT])] = True
    jx = ix[K[ci[ix]]]
    p = min(1.0, ss["max_cells"] / len(jx))
    fx = jx if p >= 1.0 else jx[np.random.default_rng(ss["seed"]).random(len(jx)) < p]
    Vs = X["V"][:, s]
    Dfit = make_data(ci[fx], v[fx], zmat(X["raw"], used, fx, mean, sd), trow[fx], Vs, 1.0 / p)
    kt = Dfit["trow"] >= 0
    per_t = np.bincount(Dfit["trow"][kt], minlength=nt)[Ts]
    med_t = float(np.median(per_t)) if len(per_t) else np.nan
    tf = X["tfold"]
    folds = [f for f in X["folds"] if (Ts & (tf == f)).any()]
    Deval = {}
    for f in folds:
        Kf = np.zeros(X["n"], bool)
        Kf[np.unique(ci[ix][inT & (tf[np.maximum(trow[ix], 0)] == f) & tin])] = True
        ex = ix[Kf[ci[ix]]]
        Deval[f] = make_data(ci[ex], v[ex], zmat(X["raw"], used, ex, mean, sd), trow[ex], Vs, 1.0)
    log.info("  %d %-20s %d cells (%d with v57 = 0), %d fitting tracts in %d counties, fit cells %d (rate %.4f), "
             "median fit cells per fitting tract %.0f, folds %s, %d candidate features", y, key, len(ix), nv0,
             int(Ts.sum()), int(K.sum()), len(fx), p, med_t, folds, len(used))
    if not fd_state.get("done"):
        rel = fd_check(Dfit, A, X["lobs"], Ts, ss["ridge"] * float(Ts.sum()))
        log.info("  GRADIENT %d %s: analytic vs central finite difference, rel %.2e (tolerance %g)", y, key, rel,
                 FD_TOL)
        if not rel < FD_TOL:
            sys.exit(f"ERROR: {y} {key}: analytic gradient != finite differences (rel {rel:.3g})")
        fd_state["done"] = True
    _FIT.clear()
    _FIT.update(Dfit=Dfit, Deval=Deval, A=A, lobs=X["lobs"], Ts=Ts, tfold=tf, ridge=ss["ridge"],
                bound=ss["beta_bound"])
    cv0 = float(np.mean([ln_rmse(Deval[f], np.zeros(len(used)), A, X["lobs"], Ts & (tf == f)) for f in folds]))

    def cv_of(subsets):
        tasks = [(np.isin(used, sub), f) for sub in subsets for f in folds]
        res = run_tasks(tasks, workers)
        nf = len(folds)
        return [float(np.mean([res[i * nf + j][0] for j in range(nf)])) for i in range(len(subsets))]

    kept, cv_full, cv_kept, path = backward(used, cv_of)
    keep = keep_rule(cv0, cv_kept, ss["min_gain"])
    free = np.isin(used, kept) if keep else np.zeros(len(used), bool)
    b, info = fit_beta(Dfit, A, X["lobs"], Ts, free, ss["ridge"], ss["beta_bound"])
    _FIT.clear()
    if info.get("at_bound"):
        log.warning("  %d %s: %d coefficients at the bound +-%g", y, key, info["at_bound"], ss["beta_bound"])
    path = [{"year": y, "stratum": key, **r} for r in path]
    # apply to every county's cells of s
    bk = {f: float(b[j]) for j, f in enumerate(used) if free[j]}
    new = apply_scores(X, ix, bk, mean, sd)
    X["cur"][ix] = new
    Bn = np.bincount(trow[ix][tin], weights=new[tin], minlength=nt)
    X["est"] = A + Bn
    gain = (cv0 - cv_kept) / cv0 if cv0 > 0 else np.nan
    log.info("  FIT %d %-20s CV ln-RMSE beta0 %.5f, full %.5f, kept %.5f (gain %.2f %%): %s; beta %s (%.0f s)", y, key,
             cv0, cv_full, cv_kept, 100 * gain, "KEPT" if keep else "beta = 0",
             {f: round(x, 4) for f, x in bk.items()}, time.time() - t0)
    ch.update(n_fit_cells=len(fx), sample_rate=p, median_fit_cells_per_tract=med_t, kept=" ".join(kept) if keep else "",
              selected=" ".join(kept), beta_std=json.dumps({f: round(x, 8) for f, x in bk.items()}),
              mean=json.dumps({f: mean[f] for f in used}), sd=json.dumps({f: sd[f] for f in used}),
              cv_beta0=cv0, cv_full=cv_full, cv_kept=cv_kept, gain=gain, kept_model="yes" if keep else "no",
              folds=" ".join(map(str, folds)), n_left_out_sample=info["n_left_out"], nit=info["nit"],
              at_bound=info.get("at_bound", 0), seconds=round(time.time() - t0, 1))
    return {"features_used": fu, "selection_path": path, "chosen": ch}


def apply_scores(X: dict, ix: np.ndarray, beta: dict, mean: dict, sd: dict) -> np.ndarray:
    """The cells ix of one stratum allocated with beta (feature -> standardised coefficient; empty = v5.7), every
    county; returned in the order of ix."""
    lin = np.zeros(len(ix))
    for f, bf in beta.items():
        lin += bf * (slog1p(X["raw"][f][ix].astype(np.float64)) - mean[f]) / sd[f]
    D = make_data(X["ci"][ix], X["v"][ix], None, X["trow"][ix], X["V"][:, X["s10"][ix[0]]] if len(ix) else [], 1.0)
    alloc = alloc_lin(D, lin[D["order"]])[0]
    out = np.empty(len(ix))
    out[D["order"]] = alloc
    return out


# ---------------------------------------------------------------- one strip: strata cells + cell features

def scores_strip(task):
    try:
        return _scores_strip(*task)
    except BaseException as e:   # sys.exit in a pool worker would hang the pool
        raise RuntimeError(f"strip {task[0]}-{task[1]}: {type(e).__name__}: {e}") from None


def _scores_strip(r0: int, r1: int, ctx: dict) -> dict:
    """strata._strata_strip's cells + the year's cell features of the same cells (same mask, row-major order)."""
    import common
    res = sm._strata_strip(r0, r1, ctx)
    gt, W = ctx["grid_t"], ctx["width"]
    _, mask = mcm.read_rows(ctx["v57"], r0, r1, gt, W)
    with rasterio.open(ctx["zones"]) as src:
        zones = src.read(1, window=Window(0, r0, W, r1 - r0)).astype(np.int64)
    m = mask & (ctx["lut"][zones] >= 0)
    if int(m.sum()) != len(res["cells"]["ci"]):
        raise RuntimeError(f"feature mask {int(m.sum())} cells != strata cells {len(res['cells']['ci'])}")
    fx = ctx["feat"]
    full = {"dist_built": ca._SHARED["dist_built"]} if "dist_built" in ca._SHARED else {}
    df = common.cell_features(fx["cutout"], fx["year"], fx["grid"], m, fx["names"], rows=slice(r0, r1), full=full)
    for f in fx["names"]:
        res["cells"][f"f_{f}"] = df[f].to_numpy(np.float32)
    return res


# ---------------------------------------------------------------- inputs

def tracked_inputs(st: dict, sd: dict, ss: dict) -> dict:
    t = sdc.tracked_inputs(st, sd)
    t.update(strata_set_chosen=Path(ss["strata_set"]["chosen"]),
             strata_set_test_metrics=Path(ss["strata_set"]["test_metrics"]))
    return t


def read_strata_set(ss: dict, base: str) -> dict:
    """The strata_set's stratum -> score of its year (9 strata)."""
    s = ss["strata_set"]
    cb = pd.read_csv(s["chosen"])
    rows = cb[(cb["year"] == s["year"]) & (cb["set"] == s["set"])]
    ch = {sm.TYPE_NAMES.index(a) * sm.NT + sm.GROUPS.index(g): str(k) for a, g, k in
          zip(rows["area_type"], rows["group"], rows["score"])}
    if len(rows) != 9 or sorted(ch) != sm.STRATA9:
        sys.exit(f"ERROR: {s['chosen']}: {s['year']} set {s['set']} has strata {sorted(ch)}, expected the 9")
    bad = sorted({k for k in ch.values() if k != base and k not in s["scores"]})
    if bad:
        sys.exit(f"ERROR: strata_set scores {bad} not in stratum_scores.strata_set.scores {sorted(s['scores'])}")
    return ch


def config_problems(st: dict, sd: dict, ss: dict) -> list[str]:
    out = []
    for k, v in tracked_inputs(st, sd, ss).items():
        if not v.exists():
            out.append(f"{k} {v} missing")
    for y in ss["years"]:
        if y not in st["years"]:
            out.append(f"stratum_scores year {y} is not a strata year {st['years']}")
        p = ca.ypath(st["tract_errors"], y)
        if not p.exists():
            out.append(f"tract errors {p} missing")
    if ss["strata_set"]["year"] not in ss["years"]:
        out.append(f"strata_set.year {ss['strata_set']['year']} not in {ss['years']}")
    if out:
        return out
    out += sdc.config_problems(st, {**sd, "years": ss["years"]})
    out += feature_problems(ss, Path(st["model_config"]))
    split = pd.read_csv(st["split"])
    if "fold" not in split:
        out.append(f"{st['split']}: no fold column")
    else:
        f = split[split["part"] == "train"]["fold"]
        if (f < 0).any() or f.nunique() < 2:
            out.append(f"{st['split']}: TRAIN folds {sorted(f.unique())} (need >= 2, none negative)")
    s = ss["strata_set"]
    cb = pd.read_csv(s["chosen"])
    rows = cb[(cb["year"] == s["year"]) & (cb["set"] == s["set"])]
    if len(rows) != 9:
        out.append(f"{s['chosen']}: {len(rows)} rows of {s['year']} set {s['set']}, expected 9")
    else:
        bad = sorted(set(rows["score"]) - {st["base_label"]} - set(s["scores"]))
        if bad:
            out.append(f"strata_set: scores {bad} of the set not in strata_set.scores")
    tm = pd.read_csv(s["test_metrics"])
    if not ((tm["year"] == s["year"]) & (tm["method"] == s["method"])).any():
        out.append(f"{s['test_metrics']}: no rows of {s['year']} method {s['method']}")
    if ss["max_cells"] < 100:
        out.append("stratum_scores.max_cells < 100")
    if not (0 < ss["ridge"] < 1 and ss["beta_bound"] > 0 and 0 <= ss["min_gain"] < 1):
        out.append(f"stratum_scores ridge / beta_bound / min_gain out of range: {ss['ridge']} / {ss['beta_bound']} / "
                   f"{ss['min_gain']}")
    return out


def year_paths(args, st, ss, model, year: int) -> tuple[dict, dict, list]:
    """Inputs of a year (stratum_decomp's) + the layers of the cell features + the strata_set's score maps."""
    import common
    p = sdc.year_paths(args, st, model, year)
    cut = args.cutout_root / model["name"]
    lay = {}
    for f in ss["features"][year]:
        if f in common.LAYER_FEATURES:
            lay[f] = [(common.LAYER_FEATURES[f], year)]
        elif f in ("bldg_size",):
            lay[f] = [("BUI", year), ("BUPL", year)]
        elif f == "mu_ratio":
            lay[f] = [("BUPL", year), ("BUPR", year)]
        elif f in ("res_share", "rent_share"):
            lay[f] = [(f"Land_Use/{c}", year) for c in common.LAND_USE]
        elif f == "dist_built":
            lay[f] = [("BUA", year)]
        elif f in ("elev", "slope"):
            lay[f] = [(common.DEM_LAYER, None)]
        elif f == "nby":
            lay[f] = [(common.NOBUILT_LAYER, None)]
        elif f == "age":
            lay[f] = [("FBUY", None)]
    miss = []
    for f, ls in lay.items():
        for name, yy in ls:
            q = cut / "layers" / name / f"{yy}_{Path(name).name}.tif" if yy is not None else cut / "layers" / name
            p[f"layer {f} {name}"] = q
    scores = {}
    if year == ss["strata_set"]["year"]:
        maps = args.dasym_root / model["name"]
        scores = {k: maps / v / "predictions" / f"pop_{year}.tif" for k, v in ss["strata_set"]["scores"].items()}
    for k, v in {**p, **{f"score {k}": v for k, v in scores.items()}}.items():
        ok = Path(v).exists()
        log.info("  input %d %-22s %s%s", year, k, v, "" if ok else "  MISSING")
        if not ok:
            miss.append(f"{year} {k} {v}")
    return p, scores, miss


# ---------------------------------------------------------------- one year

def run_year(args, st, sd, ss, model, y: int, ins: dict, scores: dict, nb, block_rows: int, ctxs: dict) -> dict:
    import common
    ty = time.time()
    log.info("===== %d =====", y)
    base, t1, t2 = st["base_label"], ctxs["t1"], ctxs["t2"]
    names = [f for f in ss["features"][y] if f != PLURAL]
    cut = args.cutout_root / model["name"]
    with rasterio.open(ins["v57"]) as src:
        grid = {"transform": src.transform, "crs": src.crs, "shape": src.shape}
    if "dist_built" in names:
        t0 = time.time()
        ca._SHARED["dist_built"] = common.dist_built(cut, y, grid)
        log.info("  dist_built %d: whole window (%.0f s)", y, time.time() - t0)
    extra = {"nobuilt": nb, "products": {}, "scores": scores, "smod": None,
             "feat": {"cutout": cut, "year": y, "grid": grid, "names": names}}
    yp = ca.year_pass(args, model, ins, y, extra, block_rows, scores_strip)
    ca._SHARED.clear()
    Y = sm.prepare_year(y, yp, t1, t2, [base, *scores], base, ctxs["spart"], st["split"])
    del yp
    sm.check_cells(Y, {"cells": ctxs["scells"][ctxs["scells"]["year"] == y]}, y)
    c, tr, n = Y["c"], Y["tr"], Y["n"]
    s10 = sdc.stratum10(Y["stratum"])
    ci, v = Y["ci"], Y["v"]
    obs = Y["obs"]
    pm = tr["pop_model"].to_numpy(float)
    cen = Y["ct"][f"census_pop_{y}"].to_numpy(float)
    rowof = np.full(Y["nt"], -1, np.int64)
    rowof[Y["tpos"]] = np.arange(len(tr))
    trow = rowof[Y["tid"].astype(np.int64)]
    V = np.bincount(ci * sdc.NSD + s10, weights=v, minlength=n * sdc.NSD).reshape(n, sdc.NSD)
    cgj = Y["ct"]["GISJOIN"].to_numpy()
    ctrain = np.array([ctxs["spart"].get(g) == "train" for g in cgj])
    zone = tr["zone_gisjoin"]
    tfold = np.array(zone.map(ctxs["sfold"]).fillna(-1).astype(int).to_numpy(), np.int64)
    tfold[~Y["trn"]] = -1
    folds = sorted(int(f) for f in pd.unique(tfold[tfold >= 0]))
    F = Y["trn"] & (obs > 0) & (pm > 0)
    raw = {f: c[f"f_{f}"] for f in names}
    raw[PLURAL] = c["plural"]
    X = {"ci": ci, "s10": s10, "v": v, "trow": trow, "V": V, "n": n, "ctrain": ctrain, "obs": obs,
         "lobs": np.log(np.where(obs > 0, obs, 1.0)), "F": F, "tfold": tfold, "folds": folds,
         "names": ss["features"][y], "raw": raw, "cur": v.copy()}
    inn = trow >= 0
    X["est"] = np.bincount(trow[inn], weights=v[inn], minlength=len(tr))
    # beta = 0 everywhere -> v5.7 cells and the v5.7 tract file
    zero = v.copy()
    for s in range(9):
        ix = np.flatnonzero(s10 == s)
        if len(ix):
            zero[ix] = apply_scores(X, ix, {}, {}, {})
    if not np.allclose(zero, v, rtol=1e-9, atol=1e-9):
        sys.exit(f"ERROR: {y}: beta = 0 everywhere != v5.7 cells")
    if not np.allclose(np.bincount(trow[inn], weights=zero[inn], minlength=len(tr)), pm, rtol=1e-9, atol=1e-6):
        sys.exit(f"ERROR: {y}: beta = 0 everywhere: tract sums != the v5.7 tract file")
    del zero
    log.info("  MATCH %d: beta = 0 everywhere = v5.7 cells and the %d tract sums of the v5.7 tract file", y, len(tr))
    log.info("  %d: %d fitting tracts (TRAIN, obs > 0, pop_model > 0), folds %s, features %s", y, int(F.sum()), folds,
             ss["features"][y])
    out = {k: [] for k in YEAR_FILES}
    fd_state = {}
    for s in range(9):
        r = fit_stratum(y, s, X, ss, args.workers, fd_state)
        out["features_used"] += r["features_used"]
        out["selection_path"] += r["selection_path"]
        out["chosen"].append(r["chosen"])
    cur = X["cur"]
    # final allocation: county x stratum sums = V, county sums = census
    Vn = np.bincount(ci * sdc.NSD + s10, weights=cur, minlength=n * sdc.NSD).reshape(n, sdc.NSD)
    d = np.abs(Vn - V) / np.maximum(np.abs(V), 1e-9)
    if not ((d < 1e-6) | (np.abs(Vn - V) < 1e-6)).all():
        sys.exit(f"ERROR: {y}: final allocation: county x stratum sums != v5.7's")
    cs = np.bincount(ci, weights=cur, minlength=n)
    dc = np.abs(cs - cen) / np.where(cen > 0, cen, 1.0)
    if not (dc < 1e-6).all():
        sys.exit(f"ERROR: {y}: final allocation: county sums != census in {int((dc >= 1e-6).sum())} counties")
    log.info("  CELLS %d: final allocation keeps the county x stratum sums (max rel %.1e) and the county sums = census "
             "(max rel %.1e)", y, float(np.max(np.where(np.abs(Vn - V) < 1e-6, 0, d))), float(dc.max()))
    est = np.bincount(trow[inn], weights=cur[inn], minlength=len(tr))
    if not np.allclose(est, X["est"], rtol=1e-9, atol=1e-6):
        sys.exit(f"ERROR: {y}: tract sums of the final cells != the running estimates")
    # strata method: the strata_set's set in its year, else v5.7
    ests = {REF: pm}
    if y == ss["strata_set"]["year"]:
        ch = read_strata_set(ss, base)
        comb = sm.combine(Y, ch, base, y, "strata_set")
        ests["strata"] = Y["tsum"](comb)
        del comb
        meth = ss["strata_set"]["method"]
        r = sm.test_rows(y, {REF: pm, meth: ests["strata"]}, Y, ctxs["excl"], ctxs["cclass"], ctxs["mape_min"])
        old = pd.read_csv(ss["strata_set"]["test_metrics"])
        old = old[(old["year"] == y) & (old["method"] == meth)]
        sm.check_reproduced(r[r["part"].isin(set(old["part"]))], old, {meth: meth}, y, "the strata set's")
        log.info("  STRATA %d: %s", y, {sm.sname(s): k for s, k in ch.items() if k != base} or "all v57")
    else:
        ests["strata"] = pm.copy()
    ests["scores"] = est
    gcls = zone.map(ctxs["gmap"]).to_numpy(object)
    gcls = np.where(pd.isna(gcls), "", gcls).astype(str)
    tcls = sdc.tract_class(obs, tr["n_cells"].to_numpy(float), ctxs["tbreaks"])
    rt = sdc.report_rows(y, "test", Y["tst"], ests, Y, ctxs["excl"], ctxs["cclass"], tcls, gcls, ctxs["mape_min"])
    old = ctxs["stm"][ctxs["stm"]["year"] == y]
    if len(old):
        sm.check_reproduced(rt[rt["part"].isin(set(old["part"]))], old, {REF: REF}, y)
    out["test_metrics"] = rt
    out["train_metrics"] = sdc.report_rows(y, "train_in_sample", Y["trn"], ests, Y, ctxs["excl"], ctxs["cclass"], tcls,
                                           gcls, ctxs["mape_min"])
    out["known_counties"] = sdc.known_rows(y, tr, ests, tcls, sd["known_counties"])
    log.info("  TEST MdAPE %d (all): %s", y, rt[rt["part"] == "all"].set_index("method")["mdape"].round(3).to_dict())
    log.info("  %d done (%.0f s)", y, time.time() - ty)
    return {k: pd.DataFrame(v) if isinstance(v, list) else v for k, v in out.items()}


def run(args, cfg, st, sd, ss) -> int:
    for k in ("dasym_root", "cutout_root", "tract_dir"):
        if getattr(args, k) is None:
            sys.exit(f"ERROR: run needs --{k.replace('_', '-')}")
    years = ss["years"] if args.year is None else [args.year]
    if args.year is not None and args.year not in ss["years"]:
        sys.exit(f"ERROR: --year {args.year} not in stratum_scores.years {ss['years']}")
    probs = config_problems(st, sd, ss)
    for p in probs:
        log.error("CONFIG DIFFERS %s", p)
    if probs:
        sys.exit(f"ERROR: {len(probs)} config problems")
    model = mcm.model_settings(Path(st["model_config"]))
    args.name = model["name"]
    ins, scs, miss = {}, {}, []
    for y in years:
        ins[y], scs[y], m = year_paths(args, st, ss, model, y)
        miss += m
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
        log.info("CHECK OK: inputs for %s, features %s, strata set %d (%s), block_rows %d", years,
                 {y: ss["features"][y] for y in years}, ss["strata_set"]["year"], ss["strata_set"]["chosen"],
                 block_rows)
        return 0
    tk = tracked_inputs(st, sd, ss)
    t1, t2 = sdc.read_breaks(tk["breaks"])
    tb = pd.read_csv(tk["tract_class_breaks"]).set_index("name")
    split = pd.read_csv(tk["split"])
    cls_t = pd.read_csv(tk["county_class"])
    ctxs = {"t1": t1, "t2": t2, "tbreaks": (float(tb.loc["t_urban", "per_km2"]), float(tb.loc["t_rural", "per_km2"])),
            "gmap": sdc.county_classes(tk["county_type"], sd["class_column"]),
            "cclass": dict(zip(cls_t["GISJOIN"], cls_t["county_class"])),
            "spart": dict(zip(split["GISJOIN"], split["part"])),
            "sfold": dict(zip(split["GISJOIN"][split["part"] == "train"], split["fold"][split["part"] == "train"])),
            "excl": set(pd.read_csv(tk["exclusions"])["GISJOIN"]), "stm": pd.read_csv(tk["strata_test_metrics"]),
            "scells": pd.read_csv(tk["strata_cells"]), "mape_min": float(st["mape_min"])}
    log.info("BREAKS t1 = %.6f, t2 = %.6f (strata run, %s), never refitted", t1, t2, tk["breaks"])
    log.info("RULE (fixed before any result): score = v57 x exp(beta . z), z = standardised slog1p features "
             "(TRAIN-county cells of the stratum); fit on TRAIN-county tracts holding the stratum (ridge %g x n, "
             "|beta| <= %g, L-BFGS-B), sample above %d cells (seed %d); backward selection on fold CV ln-RMSE; kept "
             "only if >= %.1f %% below beta = 0; one pass in the strata order; TEST tracts never enter a fit or choice",
             ss["ridge"],
             ss["beta_bound"], ss["max_cells"], ss["seed"], 100 * ss["min_gain"])
    for y in years:
        res = run_year(args, st, sd, ss, model, y, ins[y], scs[y], nb, block_rows, ctxs)
        yd = args.out_dir / "by_year" / str(y)
        yd.mkdir(parents=True, exist_ok=True)
        for k in YEAR_FILES:
            res[k].to_csv(yd / f"{k}.csv", index=False)
        with pd.option_context("display.width", 250, "display.max_rows", 200, "display.max_columns", 30):
            cols = ["stratum", "n_cells", "n_fit_tracts", "sample_rate", "median_fit_cells_per_tract", "cv_beta0",
                    "cv_full", "cv_kept", "gain", "kept_model", "kept"]
            log.info("SUMMARY chosen %d:\n%s", y, res["chosen"][cols].round(5).to_string(index=False))
            tm = res["test_metrics"]
            log.info("SUMMARY TEST MdAPE %d:\n%s", y, tm[tm["part"].isin(
                ["all", "tract_urban", "tract_intermediate", "tract_rural", "gap"])].pivot_table(
                index="method", columns="part", values="mdape", sort=False).round(2).to_string())
        log.info("wrote %s (%d tables)", yd, len(YEAR_FILES))
    log.info("DONE")
    return 0


# ---------------------------------------------------------------- report

def draw(path: Path, tm: pd.DataFrame, years: list):
    plots = ecm._plots()
    plt = plots.plt
    parts = ["all", "tract_urban", "tract_intermediate", "tract_rural"]
    fig = plt.figure(figsize=(4.6 * len(years), 4.4), dpi=150, layout="constrained")
    axes = fig.subplots(1, len(years), squeeze=False)[0]
    cols = {REF: plots.MUTED, "strata": plots.SERIES[1], "scores": plots.SERIES[0]}
    bw = 0.26
    for j, y in enumerate(years):
        ax = axes[j]
        d = tm[(tm["year"] == y) & (tm["set"] == "test")]
        x = np.arange(len(parts))
        for i, mth in enumerate(METHODS):
            e = d[d["method"] == mth].set_index("part").reindex(parts)
            ax.bar(x + (i - 1) * bw, e["mdape"], width=bw, color=cols[mth], label=mth)
        n = d[(d["method"] == REF)].set_index("part").reindex(parts)["n"]
        ax.set_xticks(x, [f"{p.replace('tract_', '')}\n({int(k) if np.isfinite(k) else 0})" for p, k in zip(parts, n)],
                      fontsize=7.5)
        ax.set_title(f"{y}: TEST-county tracts", fontsize=9, color=plots.INK)
        if j == 0:
            ax.set_ylabel("tract MdAPE, %", fontsize=8, color=plots.INK)
            ax.legend(fontsize=7, frameon=False)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color=plots.GRID, lw=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(labelsize=7.5, colors=plots.INK)
    fig.suptitle("Within-stratum scores (tract-trained on TRAIN-county tracts, TEST held out): TEST MdAPE by "
                 "2020-DEGURBA tract class\nv5.7 / strata (strata3's 2010 set; other years = v5.7) / scores",
                 fontsize=9.5,
                 color=plots.INK)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    log.info("  wrote %s", path)


README = """Within-stratum scores, tract-trained (src/validation/stratum_scores.py; docs/conus_plan.md "Within-stratum
scores (tract-trained)"; request docs/handoff/stratum_scores_request.md). TRACT-TRAINED, TEST HELD OUT: coefficients are
fitted on TRAIN-county tracts only; TEST-county tracts never enter a fit or a choice. Not adopted (Stefan to confirm
the principle, docs/open_items.md).

Strata = the strata run's (PLURAL_Y area type with its t1 / t2 x cell group; 9 strata + none, none kept at v5.7).
Score of cell i in stratum s: v57_i x exp(beta_s . z_i); cell = V[c, s] x score / sum of the scores of county c in s
(V = v5.7's county x stratum people), so county x stratum sums and county sums (census) are v5.7's. beta = 0 = v5.7.
z = the year's features (features_used.csv), slog1p, standardised on the TRAIN-county cells of the stratum (sd 0 ->
dropped). Fitting tracts of a stratum = TRAIN-county tracts with obs > 0, pop_model > 0 and v5.7 people in the stratum.
Fit: sum (ln est - ln obs)^2 + {ridge} x n x |beta|^2, L-BFGS-B, |beta| <= {bound}; > {max_cells} cells -> a fixed
sample (seed {seed}), sums x 1 / rate (sample_rate in chosen.csv); CV evaluations and every reported number use all
cells. One pass over the strata (urban built, ..., rural no_record), the others at their current beta.
Selection (fixed before any result): backward elimination per stratum on fold CV ln-RMSE (conus_split.csv folds of
the TRAIN counties); the stratum's model kept only if its CV is >= {min_gain_pct} % below beta = 0, then refit on all
fitting tracts.

features_used.csv   year x stratum x feature: used / dropped_sd0, mean / sd (slog1p, TRAIN-county cells).
selection_path.csv  every backward step: removed feature, remaining set, CV ln-RMSE, accepted.
chosen.csv          year x stratum: candidates, kept features, standardised beta + mean / sd, CV beta0 / full / kept,
                    gain, kept_model, sample rate, fitting tracts.
test_metrics.csv    TEST-county tracts: v5.7 / strata / scores by part (strata run parts + tract_<2020 class> +
                    class2010_<g>): MdAPE, median pred / obs, d_* vs v5.7. strata = strata3's final 2010 set (its
                    test_metrics.csv rows reproduced); 1940 / 1980 = v5.7.
train_metrics.csv   the same rows on TRAIN-county tracts (in-sample).
known_counties.csv  per year and known county: median ln(est / obs), urban-tract median pred / obs per method.
by_year/<Y>/        the year jobs' tables, gathered here by `report`.
"""


def report(args, ss) -> int:
    tabs = {k: [] for k in YEAR_FILES}
    miss = [str(args.out_dir / "by_year" / str(y) / f"{k}.csv") for y in ss["years"] for k in YEAR_FILES
            if not (args.out_dir / "by_year" / str(y) / f"{k}.csv").exists()]
    if miss:
        sys.exit(f"ERROR: year tables missing (a year job failed?): {miss}")
    for y in ss["years"]:
        for k in YEAR_FILES:
            tabs[k].append(pd.read_csv(args.out_dir / "by_year" / str(y) / f"{k}.csv"))
    out = args.out_dir
    for k in YEAR_FILES:
        d = pd.concat(tabs[k], ignore_index=True)
        tabs[k] = d
        d.to_csv(out / f"{k}.csv", index=False)
    (out / "README.txt").write_text(README.format(ridge=ss["ridge"], bound=ss["beta_bound"], max_cells=ss["max_cells"],
                                                  seed=ss["seed"], min_gain_pct=100 * ss["min_gain"]),
                                    encoding="utf-8")
    draw(out / "stratum_scores.png", tabs["test_metrics"], ss["years"])
    with pd.option_context("display.width", 250, "display.max_rows", 500, "display.max_columns", 40):
        ch = tabs["chosen"]
        log.info("SUMMARY chosen:\n%s", ch[["year", "stratum", "n_fit_tracts", "sample_rate", "cv_beta0", "cv_kept",
                                            "gain", "kept_model", "kept"]].round(5).to_string(index=False))
        tm = tabs["test_metrics"]
        log.info("SUMMARY TEST MdAPE by year and method:\n%s", tm[tm["part"].isin(
            ["all", "tract_urban", "tract_intermediate", "tract_rural", "gap"])].pivot_table(
            index=["year", "method"], columns="part", values="mdape", sort=False).round(2).to_string())
        log.info("SUMMARY known counties:\n%s", tabs["known_counties"].round(4).to_string(index=False))
    log.info("REPORT wrote %s (%d tables + PNG + README) from %s", out, len(YEAR_FILES), [str(y) for y in ss["years"]])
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
    sd = sdc.sd_config(cfg)
    ss = ss_config(cfg)
    if args.mode == "config":
        probs = config_problems(st, sd, ss)
        for p in probs:
            log.error("CONFIG DIFFERS %s", p)
        if probs:
            return 1
        log.info("CONFIG OK: stratum_scores years %s, base %s, strata set %d %s (%s), features %s, max_cells %d, ridge "
                 "%g, beta_bound %g, min_gain %.3f, seed %d", ss["years"], st["base"], ss["strata_set"]["year"],
                 ss["strata_set"]["set"], ss["strata_set"]["chosen"], ss["features"], ss["max_cells"], ss["ridge"],
                 ss["beta_bound"], ss["min_gain"], ss["seed"])
        return 0
    if args.mode == "report":
        return report(args, ss)
    return run(args, cfg, st, sd, ss)


if __name__ == "__main__":
    sys.exit(main())
