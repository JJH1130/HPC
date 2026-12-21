"""County-class models: train.py with a `class_models:` block (request docs/handoff/class_models_request.md; design
docs/conus_plan.md "County-class models"; Stefan meeting 2026-12-18 point 3).

Per one-year era: every county has a class (common.county_classes: the fixed 2010 DEGURBA level 1 class, city /
intermediate / rural, the same in every year). Fixed merge rule (common.merge_classes, logged per year): a class with
fewer than min_train TRAIN counties is merged into merge_into. Per model class, the candidates are fitted on the class's
TRAIN counties; their CV uses the split table's folds (= v5.7's) restricted to the class:
  ols_full      OLS on the era's base features (= v5.7's: the era features without plural)
  ols_back      OLS, backward elimination from the base features by class CV RMSE: each step drops the feature whose
                removal gives the lowest CV RMSE, while that is below the current CV RMSE (ties: the first in feature
                order); at least one feature stays
  ols_back_plc  the same from base + plural (plural may be dropped)
  rf, lgbm      train.fit_rows with the config's models.rf / models.lgbm space and search.n_iter candidates, base features
  rf_plc, lgbm_plc   the same on base + plural
OLS = models.make_ols (slog1p of every feature, least squares with an intercept); its CV RMSE = the mean over the folds
of the fold RMSE, as the search scores the trees (train.fit_rows).
Selection rule (fixed 2026-12-22 before any result; RULE, logged before fitting): per class and year the lowest class CV
RMSE; every candidate within 1 % of it (cv_rmse <= lowest x 1.01) is a tie and the simplest tie wins: kind ols_back <
ols_full < rf < lgbm, then without plural < with plural (plural in the candidate's final features), then the lower CV
RMSE, then the name. Tracts are never used.

Writes to <era>/model/:
  class_<class>/<candidate>/   the candidate's files (trees: fit_rows' usual files; OLS: folds.csv, metrics.json,
                               oof_predictions.csv, test_predictions.csv, coefficients.csv, backward_path.csv for ols_back*)
  class_merge.csv              TRAIN counties per class and the model class it went to
  class_candidates.csv         class x candidate: features, CV RMSE / R2 (fold mean), pooled OOF RMSE, TEST RMSE / R2
                               (reported, not used), simplicity, within_tie, chosen
  chosen_explain.csv           per model class: the chosen model's mean |SHAP| per feature (trees) or standardized
                               coefficients with 95 % CI (OLS)
  <model>.joblib               {"model": None, "models": None, "class_models": {models: {class: {model, features,
                               candidate, kind}}, classes: {year: {GISJOIN: model class}} (every county of the era's
                               county_features.csv), merge, train_counts}, "features": the era's features, ...}
  folds.csv, oof_predictions.csv / test_predictions.csv (each row by its class's chosen model, + cls), metrics.json (CV
  RMSE / R2 per fold and pooled from the combined out-of-fold predictions = the same counties and folds as v5.7),
  best_params.json (per class: candidate + parameters), compare_<compare_with>.json (+ _test) on the combined rows

Linear screening -> ML (`screen_from: ols_back_plc` in the class_models block; request
docs/handoff/class_models_screen_request.md, docs/conus_plan.md "County-class models: linear screening -> ML"): per class
and year three fits instead of the seven candidates:
  ols_back_plc  the screening (as above: backward elimination by class CV RMSE from the base features + plural); its kept
                features are the class's screened set. With `screen_check: <results folder>` the screened set and its CV
                RMSE must equal the ols_back_plc row of <folder>/<era>/class_candidates.csv (the cls run), else stop.
  rf_screen, lgbm_screen   train.fit_rows with models.rf / models.lgbm on the screened features only (plural only if the
                screening kept it)
Selection (SCREEN_RULE, fixed 2026-12-22 before fitting, CV on TRAIN counties only): the lower class CV RMSE of
rf_screen and lgbm_screen; lgbm_screen only if rf_screen's CV RMSE > lgbm_screen's x 1.01 (within 1 %: RF, v5.7's
family). The OLS screen is never the chosen model. class_candidates.csv then names the CV columns cv_rmse_train /
cv_rmse_train_sd / cv_r2_train (cross-validated RMSE / R2 of log density on the class's TRAIN counties, v5.7's 5
folds; TEST counties are only scored, test_rmse / test_r2) + role (screen / model) and screened. Without screen_from
everything is as before (byte for byte).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import r2_score, root_mean_squared_error

import train as tr
from common import CLASS_PLURAL, CLASSES, county_classes, log, merge_classes
from models import make_ols, slog1p

CANDIDATES = ("ols_back", "ols_full", "rf", "lgbm", "ols_back_plc", "rf_plc", "lgbm_plc")
KIND = {c: c[:-4] if c.endswith("_plc") else c for c in CANDIDATES}
SIMPLICITY = {"ols_back": 0, "ols_full": 1, "rf": 2, "lgbm": 3}
TIE = 0.01
RULE = ("per class and year: lowest class CV RMSE (fold mean, v5.7's folds in the class); candidates with CV RMSE <= "
        f"lowest x {1 + TIE:g} tie and the simplest tie wins: ols_back < ols_full < rf < lgbm, then without plural < with "
        "plural (in the final features), then the lower CV RMSE, then the name (fixed 2026-12-22 before any result; "
        "tracts never used)")
# linear screening -> ML (screen_from)
SCREEN = "ols_back_plc"
SCREEN_MODELS = ("rf_screen", "lgbm_screen")
SCREEN_CANDIDATES = (SCREEN, *SCREEN_MODELS)
SCREEN_PREFER = "rf_screen"
KIND.update({"rf_screen": "rf", "lgbm_screen": "lgbm"})
SCREEN_RULE = ("per class and year: screening = ols_back_plc (backward elimination by class CV RMSE from v5.7's "
               "features + plural), its kept features = the screened set; rf_screen / lgbm_screen = RF / LightGBM on the "
               "screened set; chosen = the lower class CV RMSE of the two (fold mean, v5.7's folds in the class, TRAIN "
               f"counties only); lgbm_screen only if rf_screen's CV RMSE > lgbm_screen's x {1 + TIE:g} (within 1 %: RF, "
               "v5.7's family); the OLS screen is never chosen (fixed 2026-12-22 before fitting; tracts never used)")
CV_NOTE = ("cv_rmse_train / cv_r2_train = cross-validated RMSE / R2 of log density on the TRAIN counties of the class "
           "(v5.7's 5 folds, fold mean); TEST = held-out counties, only scored (test_rmse / test_r2), used only for the "
           "final comparison")
SCREEN_TOL = 1e-9   # screened CV RMSE = the screen_check file's (relative)
SCREEN_RENAME = {"cv_rmse": "cv_rmse_train", "cv_rmse_sd": "cv_rmse_train_sd", "cv_r2": "cv_r2_train"}


# ---------------------------------------------------------------- OLS

def ols_inference(Z: np.ndarray, y: np.ndarray, names: list) -> pd.DataFrame:
    """Closed-form OLS with an intercept on the columns of Z: coefficient, standard error, t, p, 95 % CI per term
    (intercept first) + n, residual degrees of freedom, RSS, R2 (the same on every row)."""
    A = np.column_stack([np.ones(len(Z)), Z])
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    resid = y - A @ beta
    rss = float(resid @ resid)
    dof = len(y) - A.shape[1]
    s2 = rss / dof if dof > 0 else np.nan
    se = np.sqrt(np.diag(s2 * np.linalg.pinv(A.T @ A)))
    tval = beta / se
    q = stats.t.ppf(0.975, dof) if dof > 0 else np.nan
    tss = float(((y - y.mean()) ** 2).sum())
    return pd.DataFrame({"term": ["intercept", *names], "coef": beta, "se": se, "t": tval,
                         "p": 2 * stats.t.sf(np.abs(tval), dof) if dof > 0 else np.nan,
                         "ci_low": beta - q * se, "ci_high": beta + q * se, "n": len(y), "df_resid": dof,
                         "rss": rss, "r2": 1 - rss / tss if tss > 0 else np.nan})


def ols_cv(X: pd.DataFrame, y: pd.Series, cv: list) -> tuple[np.ndarray, list, list]:
    """Out-of-fold OLS predictions + RMSE / R2 per fold."""
    oof = np.full(len(y), np.nan)
    for trn, tst in cv:
        oof[tst] = make_ols().fit(X.iloc[trn], y.iloc[trn]).predict(X.iloc[tst])
    yv = y.to_numpy(float)
    rm = [float(root_mean_squared_error(yv[t], oof[t])) for _, t in cv]
    r2 = [float(r2_score(yv[t], oof[t])) for _, t in cv]
    return oof, rm, r2


def backward(X: pd.DataFrame, y: pd.Series, cv: list, feats: list) -> tuple[list, pd.DataFrame]:
    """Backward elimination by CV RMSE (module docstring). Returns the final features and every tried step."""
    cur = list(feats)
    score = float(np.mean(ols_cv(X[cur], y, cv)[1]))
    rows = [{"step": 0, "removed": None, "features": " ".join(cur), "cv_rmse": score, "accepted": True}]
    step = 0
    while len(cur) > 1:
        step += 1
        tried = []
        for i, f in enumerate(cur):
            rest = [g for g in cur if g != f]
            tried.append((float(np.mean(ols_cv(X[rest], y, cv)[1])), i, f, rest))
        best = min(tried, key=lambda t: (t[0], t[1]))
        ok = best[0] < score
        rows += [{"step": step, "removed": f, "features": " ".join(rest), "cv_rmse": s,
                  "accepted": bool(ok and f == best[2])} for s, _, f, rest in tried]
        if not ok:
            break
        cur, score = best[3], best[0]
    return cur, pd.DataFrame(rows)


def std_coefs(model, X: pd.DataFrame, y: pd.Series) -> pd.DataFrame:
    """Coefficients of the fitted OLS pipeline on the slog1p scale + standardized ones (x sd of the slog1p feature over
    the fitting rows) with the closed-form 95 % CI."""
    Z = slog1p(X).to_numpy(float)
    inf = ols_inference(Z, y.to_numpy(float), list(X.columns))
    lr = model[-1]
    if not np.allclose(inf["coef"].to_numpy()[1:], lr.coef_, rtol=1e-6, atol=1e-9):
        log.warning("OLS coefficients: closed form differs from the fitted model (collinear features?)")
    sd = np.r_[np.nan, Z.std(axis=0)]
    inf["sd_slog1p"] = sd
    for c in ("coef", "ci_low", "ci_high"):
        inf[f"std_{c}"] = inf[c] * sd
    return inf


def fit_ols(name: str, feats0: list, era: str, df: pd.DataFrame, test, all_folds, mdir: Path, tag: str) -> dict:
    """One OLS candidate on the rows of df (+ test): CV, (backward path), refit, files -> mdir."""
    t0 = time.perf_counter()
    mdir.mkdir(parents=True, exist_ok=True)
    groups, y = df["GISJOIN"], df["y"]
    folds = all_folds[all_folds["GISJOIN"].isin(groups)].reset_index(drop=True)
    cv = tr.splits_from_folds(groups, folds, f"{tag}training rows")
    if len(cv) < 2:
        sys.exit(f"ERROR: {tag}only {len(cv)} fold among the counties")
    folds.to_csv(mdir / "folds.csv", index=False)
    feats = list(feats0)
    if KIND[name] == "ols_back":
        feats, path = backward(df[feats0], y, cv, feats0)
        path.to_csv(mdir / "backward_path.csv", index=False)
        log.info("%sbackward elimination from %s -> %s (%d steps)", tag, feats0, feats, int(path["step"].max()))
    X = df[feats]
    oof_v, rm, r2 = ols_cv(X, y, cv)
    model = make_ols().fit(X, y)
    pred = model.predict(X)
    metrics = {"model": "ols", "candidate": name, "era": era, "features": feats, "start_features": feats0,
               "n_rows": len(df), "n_counties": int(groups.nunique()), "cv": f"{len(cv)} folds, split table by GISJOIN",
               "cv_rmse_mean": float(np.mean(rm)), "cv_rmse_sd": float(np.std(rm)), "cv_rmse_folds": rm,
               "cv_r2_mean": float(np.mean(r2)), "cv_r2_sd": float(np.std(r2)), "cv_r2_folds": r2,
               "train_rmse": float(root_mean_squared_error(y, pred)), "train_r2": float(r2_score(y, pred)),
               "y_sd": float(y.std(ddof=0))}
    oof = df[["GISJOIN", "year", "y"]].copy()
    oof["fold"] = groups.map(dict(zip(folds["GISJOIN"], folds["fold"]))).to_numpy()
    oof["oof"] = oof_v
    metrics.update({f"oof_{k}": v for k, v in tr.fold_metrics(oof, "oof").items() if k.startswith("pooled")})
    oof.to_csv(mdir / "oof_predictions.csv", index=False)
    test_pred = None
    if test is not None and len(test):
        test_pred = test[["GISJOIN", "state", "name", "year", "y"]].copy()
        test_pred["y_hat"] = model.predict(test[feats])
        metrics.update({"n_test_rows": len(test), "n_test_counties": int(test["GISJOIN"].nunique()),
                        "test_rmse": float(root_mean_squared_error(test_pred["y"], test_pred["y_hat"])),
                        "test_r2": float(r2_score(test_pred["y"], test_pred["y_hat"])) if len(test) > 1 else None})
        test_pred.to_csv(mdir / "test_predictions.csv", index=False)
    std_coefs(model, X, y).to_csv(mdir / "coefficients.csv", index=False)
    metrics["train_seconds"] = round(time.perf_counter() - t0, 1)
    (mdir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    log.info("%sOLS %s: CV RMSE %.4f +/- %.4f | CV R2 %.3f | train RMSE %.4f%s", tag, feats, metrics["cv_rmse_mean"],
             metrics["cv_rmse_sd"], metrics["cv_r2_mean"], metrics["train_rmse"],
             f" | TEST RMSE {metrics['test_rmse']:.4f}" if "test_rmse" in metrics else "")
    return {"model": model, "oof": oof, "test_pred": test_pred, "metrics": metrics, "folds": folds, "best_params": {},
            "features": feats}


# ---------------------------------------------------------------- selection

def choose(cands: pd.DataFrame) -> pd.DataFrame:
    """The fixed rule (RULE) on one class's candidates (columns candidate, kind, with_plural, cv_rmse): adds
    simplicity, within_tie and chosen (exactly one True)."""
    c = cands.copy()
    if c["cv_rmse"].isna().any():
        sys.exit(f"ERROR: candidates without a CV RMSE: {c.loc[c['cv_rmse'].isna(), 'candidate'].tolist()}")
    lowest = float(c["cv_rmse"].min())
    c["simplicity"] = c["kind"].map(SIMPLICITY)
    c["within_tie"] = c["cv_rmse"] <= lowest * (1 + TIE)
    tied = c[c["within_tie"]].sort_values(["simplicity", "with_plural", "cv_rmse", "candidate"], kind="stable")
    c["chosen"] = c["candidate"] == tied["candidate"].iloc[0]
    return c


def choose_screen(cands: pd.DataFrame) -> pd.DataFrame:
    """SCREEN_RULE on one class's screening rows (columns candidate, cv_rmse; the OLS screen + rf_screen + lgbm_screen):
    adds role (screen / model), within_tie (model rows with CV RMSE <= lowest x 1.01) and chosen (exactly one True)."""
    c = cands.copy()
    m = c[c["candidate"].isin(SCREEN_MODELS)]
    if sorted(m["candidate"]) != sorted(SCREEN_MODELS) or m["cv_rmse"].isna().any():
        sys.exit(f"ERROR: screening needs one CV RMSE for each of {SCREEN_MODELS}, got "
                 f"{m[['candidate', 'cv_rmse']].to_dict('records')}")
    cv = dict(zip(m["candidate"], m["cv_rmse"].astype(float)))
    lowest = min(cv.values())
    c["role"] = np.where(c["candidate"].isin(SCREEN_MODELS), "model", "screen")
    c["within_tie"] = (c["role"] == "model") & (c["cv_rmse"] <= lowest * (1 + TIE))
    pick = SCREEN_PREFER if cv["rf_screen"] <= cv["lgbm_screen"] * (1 + TIE) else "lgbm_screen"
    c["chosen"] = c["candidate"] == pick
    return c


def check_screen(spec: dict, era: str, cls: str, feats: list, cv_rmse: float, tag: str):
    """The recomputed screening = the screen_check run's screen_from row of this era and class (features, CV RMSE)."""
    if not spec.get("screen_check"):
        return
    path = Path(spec["screen_check"]) / era / "class_candidates.csv"
    if not path.exists():
        sys.exit(f"ERROR: {tag}screen_check file {path} not found")
    old = pd.read_csv(path, float_precision="round_trip")
    r = old[(old["class"] == cls) & (old["candidate"] == spec["screen_from"])]
    if len(r) != 1:
        sys.exit(f"ERROR: {tag}{len(r)} {spec['screen_from']} rows of class {cls} in {path}")
    want, wcv = str(r["features"].iloc[0]).split(), float(r["cv_rmse"].iloc[0])
    if want != list(feats) or not np.isclose(cv_rmse, wcv, rtol=SCREEN_TOL, atol=0):
        sys.exit(f"ERROR: {tag}screened set {feats} (CV RMSE {cv_rmse!r}) differs from {path}: {want} (CV RMSE {wcv!r})")
    log.info("%sSCREEN = %s: %s (CV RMSE %.6f)", tag, path, feats, cv_rmse)


# ---------------------------------------------------------------- one era

def explain_rows(cdir: Path, kind: str, cls: str, cand: str, year: int) -> list[dict]:
    if kind.startswith("ols"):
        co = pd.read_csv(cdir / "coefficients.csv")
        co = co[co["term"] != "intercept"]
        return [{"year": year, "class": cls, "candidate": cand, "feature": r.term, "measure": "std_coef",
                 "value": r.std_coef, "ci_low": r.std_ci_low, "ci_high": r.std_ci_high, "p": r.p} for r in co.itertuples()]
    s = pd.read_csv(cdir / "shap_importance.csv").sort_values("mean_abs_shap", ascending=False, kind="stable")
    return [{"year": year, "class": cls, "candidate": cand, "feature": r.feature, "measure": "mean_abs_shap",
             "value": r.mean_abs_shap, "rank": i + 1} for i, r in enumerate(s.itertuples())]


def train_classes(cfg: dict, era: str, args, all_folds, split, df: pd.DataFrame, test, out: Path, tag: str,
                  feats: list) -> dict:
    """County-class models of one era (module docstring). Returns the cv_summary row."""
    t_start = time.perf_counter()
    cm = cfg["class_models"]
    year = int(cfg["eras"][era]["years"][0])
    mdir = out / "model"
    mdir.mkdir(parents=True, exist_ok=True)
    cls_of = county_classes(cfg)
    every = pd.read_csv(out / "features" / "county_features.csv", dtype={"GISJOIN": str})
    miss = sorted(set(every["GISJOIN"]) - set(cls_of))
    if miss:
        sys.exit(f"ERROR: {tag}{len(miss)} counties of the era's county features without a class in "
                 f"{cm['classes_file']}: {miss}")
    counts = {c: int(df.loc[df["GISJOIN"].map(cls_of) == c, "GISJOIN"].nunique()) for c in CLASSES}
    to = merge_classes(counts, cm["min_train"], cm["merge_into"])
    merged = {c: t for c, t in to.items() if c != t}
    log.info("%sRULE merge: a class with < %d TRAIN counties goes into %s | TRAIN counties %s -> %s", tag,
             cm["min_train"], cm["merge_into"], counts, f"merged {merged}" if merged else "no class merged")
    pd.DataFrame([{"era": era, "year": year, "class": c, "train_counties": counts[c], "model_class": to[c],
                   "min_train": cm["min_train"]} for c in CLASSES]).to_csv(mdir / "class_merge.csv", index=False)
    screen = cm.get("screen_from")
    rule = SCREEN_RULE if screen else RULE
    log.info("%sRULE selection: %s", tag, rule)
    if screen:
        log.info("%sSCREENING: %s per class -> %s on the screened features; %s", tag, screen, SCREEN_MODELS,
                 f"screened sets checked against {cm['screen_check']}" if cm.get("screen_check") else "no screen_check")
        log.info("%sNOTE %s", tag, CV_NOTE)
    base = [f for f in feats if f != CLASS_PLURAL]
    plc = base + [CLASS_PLURAL]
    model_of = {g: to[cls_of[g]] for g in every["GISJOIN"]}
    names = [c for c in CLASSES if to[c] == c]
    chosen, cand_rows, explain = {}, [], []
    for c in names:
        def of(d):
            return None if d is None else d[d["GISJOIN"].map(model_of).eq(c).to_numpy()].reset_index(drop=True)
        dfc, testc = of(df), of(test)
        log.info("%s===== class %s: %d TRAIN rows (%d counties), %d TEST rows =====", tag, c, len(dfc),
                 dfc["GISJOIN"].nunique(), 0 if testc is None else len(testc))
        res = {}
        screened = None
        for name in (SCREEN_CANDIDATES if screen else CANDIDATES):
            kind = KIND[name]
            f0 = screened if name in SCREEN_MODELS else plc if name.endswith("_plc") else base
            cdir = mdir / f"class_{c}" / name
            ctag = f"{tag}{c} {name}: "
            if kind.startswith("ols"):
                res[name] = fit_ols(name, f0, era, dfc, testc, all_folds, cdir, ctag)
            else:
                ccfg = {**cfg, "model": kind}
                res[name] = tr.fit_rows(ccfg, era, args, all_folds, split, dfc, testc, None, cdir, ctag, f0)[1]
                res[name]["features"] = f0
            m = res[name]["metrics"]
            if screen and name == screen:  # the class's screened set (only these columns reach the ML fits)
                screened = list(res[name]["features"])
                check_screen(cm, era, c, screened, m["cv_rmse_mean"], ctag)
            row = {"era": era, "year": year, "class": c, "candidate": name, "kind": kind,
                   "with_plural": CLASS_PLURAL in res[name]["features"],
                   "n_features": len(res[name]["features"]), "features": " ".join(res[name]["features"]),
                   "n_train_counties": int(dfc["GISJOIN"].nunique()),
                   "n_test": 0 if testc is None else len(testc), "cv_rmse": m["cv_rmse_mean"],
                   "cv_rmse_sd": m["cv_rmse_sd"], "cv_r2": m["cv_r2_mean"],
                   "pooled_rmse": m.get("oof_pooled_rmse"), "test_rmse": m.get("test_rmse"),
                   "test_r2": m.get("test_r2"), "best_params": json.dumps(res[name]["best_params"])}
            if screen:
                row["screened"] = " ".join(screened)
            cand_rows.append(row)
        t = (choose_screen if screen else choose)(pd.DataFrame([r for r in cand_rows if r["class"] == c]))
        pick = t.loc[t["chosen"], "candidate"].iloc[0]
        for r in cand_rows:
            if r["class"] == c:
                k = t.index[t["candidate"] == r["candidate"]][0]
                r.update({"role": t.loc[k, "role"]} if screen else {"simplicity": int(t.loc[k, "simplicity"])})
                r.update({"within_tie": bool(t.loc[k, "within_tie"]), "chosen": bool(t.loc[k, "chosen"])})
        chosen[c] = (pick, res[pick])
        explain += explain_rows(mdir / f"class_{c}" / pick, KIND[pick], c, pick, year)
        pool = t[t["role"] == "model"] if screen else t
        log.info("%sCHOSEN %s %d: %s %s (CV RMSE %.4f; lowest %.4f by %s; tie <= %.4f: %s)", tag, c, year, pick,
                 res[pick]["features"], res[pick]["metrics"]["cv_rmse_mean"], float(pool["cv_rmse"].min()),
                 pool.loc[pool["cv_rmse"].idxmin(), "candidate"], float(pool["cv_rmse"].min()) * (1 + TIE),
                 t.loc[t["within_tie"], "candidate"].tolist())
    cands = pd.DataFrame(cand_rows)
    cands["rule"] = rule
    show = ["class", "candidate", "n_features", "cv_rmse", "cv_r2", "test_rmse", "within_tie", "chosen"]
    if screen:
        cands = cands.rename(columns=SCREEN_RENAME)
        show = [SCREEN_RENAME.get(k, k) for k in show[:2]] + ["role"] + [SCREEN_RENAME.get(k, k) for k in show[2:]]
    cands.to_csv(mdir / "class_candidates.csv", index=False)
    pd.DataFrame(explain).to_csv(mdir / "chosen_explain.csv", index=False)
    with pd.option_context("display.width", 220):
        log.info("%scandidates:\n%s", tag, cands[show].round(4).to_string(index=False))

    # combined files: each row by its class's chosen model
    key = ["GISJOIN", "year"]
    folds = pd.concat([r["folds"] for _, r in chosen.values()]).sort_values(["fold", "GISJOIN"]).reset_index(drop=True)
    folds.to_csv(mdir / "folds.csv", index=False)
    parts = [r["oof"][["GISJOIN", "year", "y", "fold", "oof"]].assign(cls=c) for c, (_, r) in chosen.items()]
    oof = df[key].reset_index(drop=True).merge(pd.concat(parts, ignore_index=True), on=key, how="left",
                                               validate="one_to_one")
    if oof["oof"].isna().any():
        sys.exit(f"ERROR: {tag}combined out-of-fold predictions miss {int(oof['oof'].isna().sum())} rows")
    fm = tr.fold_metrics(oof, "oof")
    s = cfg["search"]
    prev, prev_oof = tr.compare_previous(cfg, args.out_root, all_folds, oof.drop(columns="cls"), s, args.n_jobs, mdir,
                                         era)
    if prev_oof is not None:
        oof = oof.merge(prev_oof, on=key, how="left")
    oof.to_csv(mdir / "oof_predictions.csv", index=False)
    test_pred, prev_test = None, None
    if test is not None and len(test):
        tp = pd.concat([r["test_pred"][["GISJOIN", "year", "y_hat"]].assign(cls=c) for c, (_, r) in chosen.items()
                        if r["test_pred"] is not None], ignore_index=True)
        test_pred = test[["GISJOIN", "state", "name", "year", "y"]].merge(tp, on=key, how="left", validate="one_to_one")
        if test_pred["y_hat"].isna().any():
            sys.exit(f"ERROR: {tag}combined test predictions miss {int(test_pred['y_hat'].isna().sum())} rows")
    best = {c: {"candidate": p, "kind": KIND[p], "features": r["features"], "params": r["best_params"]}
            for c, (p, r) in chosen.items()}
    (mdir / "best_params.json").write_text(json.dumps(best, indent=2))
    joblib.dump({"model": None, "models": None, "features": feats, "name": cfg["model"], "version": cfg["version"],
                 "era": era or None, "years": cfg["eras"][era]["years"], "use_status": cfg["use_status"],
                 "water_mask": cfg.get("water_mask", False),
                 "class_models": {"models": {c: {"model": r["model"], "features": r["features"], "candidate": p,
                                                 "kind": KIND[p]} for c, (p, r) in chosen.items()},
                                  "classes": {year: model_of}, "merge": to, "train_counts": counts,
                                  "classes_file": str(cm["classes_file"]), "column": cm["column"]}},
                mdir / f"{cfg['model']}.joblib")
    metrics = {
        "model": "class_models", "version": cfg["version"], "era": era or None, "features": feats,
        "class_models": {k: str(v) for k, v in cm.items()}, "rule": rule, "merge": to, "train_counts": counts,
        "n_rows": len(df), "n_counties": int(df["GISJOIN"].nunique()), "n_years": int(df["year"].nunique()),
        "cv": "combined out-of-fold predictions of the chosen class models (split table folds = v5.7's)",
        "scoring": s["scoring"], "n_candidates": s["n_iter"], "best_params": best,
        "cv_rmse_mean": fm["cv_rmse_mean"], "cv_rmse_sd": fm["cv_rmse_sd"], "cv_rmse_folds": fm["cv_rmse_folds"],
        "cv_r2_mean": fm["cv_r2_mean"], "cv_r2_sd": fm["cv_r2_sd"], "cv_r2_folds": fm["cv_r2_folds"],
        "oof_pooled_rmse": fm["pooled_rmse"], "oof_pooled_r2": fm["pooled_r2"], "y_sd": float(df["y"].std(ddof=0)),
        "target": "log(pop / (0.0625 x unmasked cells))" if cfg.get("water_mask") else "log(pop / polygon area_km2)",
        "classes": {c: {"candidate": p, "features": r["features"], **{f: r["metrics"].get(f) for f in (
            "n_rows", "n_counties", "cv_rmse_mean", "cv_r2_mean", "oof_pooled_rmse", "n_test_rows", "test_rmse",
            "test_r2")}} for c, (p, r) in chosen.items()},
    }
    if test_pred is not None:
        metrics.update({"n_test_rows": len(test_pred), "n_test_counties": int(test_pred["GISJOIN"].nunique()),
                        "test_rmse": float(root_mean_squared_error(test_pred["y"], test_pred["y_hat"])),
                        "test_r2": float(r2_score(test_pred["y"], test_pred["y_hat"]))})
        prev_test = tr.compare_test(cfg, args.out_root, era, test_pred, mdir)
        test_pred.to_csv(mdir / "test_predictions.csv", index=False)
    metrics["train_seconds"] = round(time.perf_counter() - t_start, 1)
    (mdir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    log.info("%sclass models combined (%d rows): CV RMSE %.4f +/- %.4f | CV R2 %.3f | pooled RMSE %.4f R2 %.3f%s | "
             "chosen %s", tag, len(oof), fm["cv_rmse_mean"], fm["cv_rmse_sd"], fm["cv_r2_mean"], fm["pooled_rmse"],
             fm["pooled_r2"],
             f" | TEST RMSE {metrics['test_rmse']:.4f} R2 {metrics['test_r2']:.3f}" if "test_rmse" in metrics else "",
             {c: p for c, (p, _) in chosen.items()})
    row = {"era": era or None, "years": str(year), "n_rows": len(df), "n_counties": int(df["GISJOIN"].nunique()),
           "n_folds": len(fm["cv_rmse_folds"]), "features": " ".join(feats), "cv_rmse": fm["cv_rmse_mean"],
           "cv_r2": fm["cv_r2_mean"], "pooled_rmse": fm["pooled_rmse"], "pooled_r2": fm["pooled_r2"],
           "model": "class_models", "n_candidates": s["n_iter"], "best_params": json.dumps(best),
           "train_seconds": metrics["train_seconds"]}
    if "test_rmse" in metrics:
        row.update({"n_test_rows": metrics["n_test_rows"], "test_rmse": metrics["test_rmse"],
                    "test_r2": metrics["test_r2"]})
    if prev_test:
        row.update({f"{prev_test['version']}_test_rmse": prev_test["test_rmse"],
                    f"{prev_test['version']}_test_r2": prev_test["test_r2"]})
    for c in CLASSES:
        p = chosen.get(c)
        row.update({f"n_train_{c}": counts[c], f"model_class_{c}": to[c],
                    f"chosen_{c}": p[0] if p else None, f"cv_rmse_{c}": p[1]["metrics"]["cv_rmse_mean"] if p else None})
    if prev:
        log.info("%sCV %s vs %s (same folds and rows): RMSE %.4f vs %.4f | R2 %.3f vs %.3f | pooled RMSE %.4f vs %.4f",
                 tag, cfg["version"], prev["version"], fm["cv_rmse_mean"], prev["cv_rmse_mean"], fm["cv_r2_mean"],
                 prev["cv_r2_mean"], fm["pooled_rmse"], prev["pooled_rmse"])
        row.update({f"{prev['version']}_cv_rmse": prev["cv_rmse_mean"], f"{prev['version']}_cv_r2": prev["cv_r2_mean"],
                    f"{prev['version']}_pooled_rmse": prev["pooled_rmse"],
                    f"{prev['version']}_pooled_r2": prev["pooled_r2"]})
    log.info("wrote %s", mdir)
    return row
