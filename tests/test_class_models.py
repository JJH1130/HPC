"""County-class models (docs/handoff/class_models_request.md; docs/conus_plan.md "County-class models"). Plain script,
no pytest; needs the local hisdac env (see CLAUDE.md):

    python tests/test_class_models.py [test_name ...]

  test_rules     merge rule by hand (nothing merged, a small class into intermediate, intermediate itself too small
                 stops); classes file (town_suburb -> intermediate, an unknown value / two classes for a county stop);
                 selection rule: lowest CV, the 1 % tie with the simplicity order (kind, then plural, then CV), the
                 boundary at exactly 1 %
  test_ols       ols_inference = the normal equations / closed-form se, CI, p, R2 by hand and sklearn's coefficients;
                 Chow F / p by hand from separate fits; std_coefs = coef x sd(slog1p)
  test_backward  backward elimination path by hand on a small table (an own OLS CV with numpy): every tried removal's
                 CV RMSE, the accepted steps and the final features
  test_config    the real cls config: CONFIG OK; v5.7 / plc / ct / ctf configs byte for byte = git show REF; mutations
                 (a feature, min_train, the lgbm space, the search) reported; check_class_models refusals
  test_pipeline  the synthetic CONUS world (+ PLURAL), versions v57 / plc / cls: no class_models block = the code of REF
                 byte for byte; cls: candidates on their class's rows only (v5.7's folds), the chosen = choose() on
                 class_candidates.csv, combined OOF = the chosen candidates' files, CV RMSE by hand, TEST y_hat by the
                 class model, every cell by its county's class model (rebuilt by hand), mass preserved, strips = whole
                 window, county plural = plc's; a merge by min_train; a changed classes file stops predict; a county
                 without a class stops train
  test_compare   class_models.py compare on the tracked results: MATCH both checks; a changed v5.7 number
                 (incompleteness_comparison.csv) or ct number (model_comparison.csv) stops it
Linear screening -> ML (docs/handoff/class_models_screen_request.md; src/validation/class_screen.py):
  test_screen_rules     SCREEN_RULE by hand (lower CV; lgbm lower by more than 1 % -> lgbm; within 1 % and at exactly
                        1 % -> RF; the OLS screen never chosen; a missing model CV stops); screening keys of
                        check_class_models; the real clss config = CONFIG OK, mutations reported; the reuse check
  test_screen_pipeline  synthetic world with the real version names: screen_from off = the code of REF_CLS (70df50d)
                        byte for byte (features / train / predict files); reuse of the cls features (hashes); clss: the
                        screened set = cls's ols_back_plc list, only screened columns reach rf_screen / lgbm_screen
                        (n_features_in_, metrics, importance), chosen = the rule by hand, cells by the chosen model, mass
                        kept; a changed cls screening number stops train; tracts: every candidate's TRAIN-tract MdAPE by
                        hand (own cells -> tracts by geometry, OLS by numpy least squares), chosen rows = tract_errors, a
                        changed cls tract number stops
  test_screen_compare   compare on copies of the tracked results + a clss copy of cls in screening layout: MATCH; clss
                        rows = cls rows; a changed cls number in class_comparison.csv stops it
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import test_conus_dasymetric as T  # noqa: E402  (stubs shap / plots; synthetic cutout + configs)
import test_county_type as CT  # noqa: E402  (world with PLURAL, byte-for-byte default check)

import joblib  # noqa: E402
import yaml  # noqa: E402
from scipy import stats  # noqa: E402
from sklearn.linear_model import LinearRegression  # noqa: E402

import class_fit as cf  # noqa: E402
import common as dcommon  # noqa: E402
import county_features  # noqa: E402
import predict  # noqa: E402
import train  # noqa: E402
from models import slog1p  # noqa: E402

REPO = T.REPO
sys.path[:0] = [str(REPO / "src" / "validation")]
import class_models as cm  # noqa: E402
import class_screen as cs  # noqa: E402
import tract_validate  # noqa: E402

REF = "1f155fd"   # the commit before the class_models block (old common / train / predict / models; configs)
REF_CLS = "70df50d"   # the cls run's code (class_fit.py before screen_from)
stops = CT.stops


# ---------------------------------------------------------------- rules

def test_rules():
    m = dcommon.merge_classes
    assert m({"city": 86, "intermediate": 514, "rural": 1887}, 60, "intermediate") == \
        {"city": "city", "intermediate": "intermediate", "rural": "rural"}
    assert m({"city": 59, "intermediate": 514, "rural": 1887}, 60, "intermediate") == \
        {"city": "intermediate", "intermediate": "intermediate", "rural": "rural"}
    assert m({"city": 60, "intermediate": 514, "rural": 59}, 60, "intermediate")["rural"] == "intermediate"
    assert m({"city": 30, "intermediate": 30, "rural": 500}, 60, "intermediate")["city"] == "intermediate"  # 60 together
    stops(m, {"city": 10, "intermediate": 20, "rural": 500}, 60, "intermediate", why="after the merge")

    tmp = Path(tempfile.mkdtemp())
    try:
        f = tmp / "ct.csv"
        cfg = {"class_models": {"classes_file": f, "column": "degurba_2010"}}
        pd.DataFrame({"GISJOIN": ["A", "A", "B", "C"], "year": [1940, 2010, 2010, 2010],
                      "degurba_2010": ["city", "city", "town_suburb", "rural"]}).to_csv(f, index=False)
        assert dcommon.county_classes(cfg) == {"A": "city", "B": "intermediate", "C": "rural"}
        pd.DataFrame({"GISJOIN": ["A", "B"], "degurba_2010": ["city", "no_ghs"]}).to_csv(f, index=False)
        assert "B" in stops(dcommon.county_classes, cfg, why="not a class")
        pd.DataFrame({"GISJOIN": ["A", "A"], "degurba_2010": ["city", "rural"]}).to_csv(f, index=False)
        stops(dcommon.county_classes, cfg, why="more than one class")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    def pick(rows):
        c = cf.choose(pd.DataFrame(rows, columns=["candidate", "kind", "with_plural", "cv_rmse"]))
        assert c["chosen"].sum() == 1
        return c.loc[c["chosen"], "candidate"].iloc[0], c
    base = [("ols_back", "ols_back", False, 0.60), ("ols_full", "ols_full", False, 0.61), ("rf", "rf", False, 0.50),
            ("lgbm", "lgbm", False, 0.49), ("ols_back_plc", "ols_back", True, 0.59), ("rf_plc", "rf", True, 0.48),
            ("lgbm_plc", "lgbm", True, 0.47)]
    assert pick(base)[0] == "lgbm_plc"                              # lowest, nothing within 1 %
    r = [list(x) for x in base]
    r[5][3] = 0.4746                                                # rf_plc within 1 % of 0.47 (0.4747): rf simpler
    assert pick(r)[0] == "rf_plc"
    r[2][3] = 0.47 * (1 + cf.TIE)                                   # rf (no plural) exactly at 1 %: it wins
    got, c = pick(r)
    assert got == "rf" and c.set_index("candidate").loc["rf", "within_tie"]
    r[2][3] = 0.47471                                               # just above 1 %: rf_plc again
    assert pick(r)[0] == "rf_plc"
    r = [list(x) for x in base]
    r[0][3], r[1][3] = 0.4700, 0.4701                               # ols_back ties lowest: the simplest kind
    assert pick(r)[0] == "ols_back"
    r = [list(x) for x in base]
    r[0][3], r[4][3] = 0.4720, 0.4700                               # ols_back_plc lowest, ols_back within 1 %
    assert pick(r)[0] == "ols_back"
    r[4][2] = False                                                 # backward dropped plural: same simplicity, lower CV
    assert pick(r)[0] == "ols_back_plc"
    stops(cf.choose, pd.DataFrame([("a", "rf", False, np.nan)], columns=["candidate", "kind", "with_plural",
                                                                          "cv_rmse"]), why="without a CV RMSE")
    print("ok rules: merge by hand (none / city / rural / both into intermediate, too few after the merge stops); "
          "classes file mapping and refusals; selection: lowest, 1 % tie (boundary inclusive), kind, plural, CV")


# ---------------------------------------------------------------- OLS / Chow

def test_ols():
    rng = np.random.default_rng(3)
    n, k = 60, 3
    Z = rng.normal(size=(n, k))
    y = 1 + Z @ np.array([0.5, -1.0, 0.2]) + rng.normal(scale=0.3, size=n)
    inf = cf.ols_inference(Z, y, ["a", "b", "c"])
    A = np.column_stack([np.ones(n), Z])
    beta = np.linalg.solve(A.T @ A, A.T @ y)
    res = y - A @ beta
    s2 = res @ res / (n - k - 1)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(A.T @ A)))
    q = stats.t.ppf(0.975, n - k - 1)
    assert np.allclose(inf["coef"], beta) and np.allclose(inf["se"], se)
    assert np.allclose(inf["ci_low"], beta - q * se) and np.allclose(inf["ci_high"], beta + q * se)
    assert np.allclose(inf["p"], 2 * (1 - stats.t.cdf(np.abs(beta / se), n - k - 1)))
    assert np.isclose(inf["r2"].iloc[0], 1 - res @ res / ((y - y.mean()) ** 2).sum())
    lr = LinearRegression().fit(Z, y)
    assert np.allclose(inf["coef"].to_numpy()[1:], lr.coef_) and np.isclose(inf["coef"].iloc[0], lr.intercept_)
    # Chow: two groups with different slopes
    g = np.arange(n) < 25
    y2 = y + np.where(g, 2 * Z[:, 0], 0)
    rss = lambda Zs, ys: float(((ys - np.column_stack([np.ones(len(ys)), Zs]) @ np.linalg.lstsq(
        np.column_stack([np.ones(len(ys)), Zs]), ys, rcond=None)[0]) ** 2).sum())
    rp, r1, r0 = rss(Z, y2), rss(Z[g], y2[g]), rss(Z[~g], y2[~g])
    F = ((rp - r1 - r0) / (k + 1)) / ((r1 + r0) / (n - 2 * (k + 1)))
    got = cm.chow(rp, [r1, r0], n, k + 1)
    assert np.isclose(got[0], F) and got[1:3] == (k + 1, n - 2 * (k + 1))
    assert np.isclose(got[3], 1 - stats.f.cdf(F, k + 1, n - 2 * (k + 1))) and got[3] < 1e-6
    # std_coefs of a fitted OLS pipeline
    X = pd.DataFrame(np.abs(Z) * 10, columns=["a", "b", "c"])
    mod = cf.make_ols().fit(X, pd.Series(y))
    sc = cf.std_coefs(mod, X, pd.Series(y))
    sd = slog1p(X).to_numpy().std(axis=0)
    assert np.allclose(sc["coef"].to_numpy()[1:], mod[-1].coef_)
    assert np.allclose(sc["std_coef"].to_numpy()[1:], mod[-1].coef_ * sd)
    assert np.allclose(slog1p(np.array([-3.0, 0.0, 2.0])), [-math.log(4), 0, math.log(3)])
    print("ok ols: coefficients / se / CI / p / R2 = normal equations and sklearn; Chow F and p by hand; standardized "
          "coefficients; slog1p")


# ---------------------------------------------------------------- backward elimination

def test_backward():
    rng = np.random.default_rng(8)
    n = 40
    X = pd.DataFrame({"a": rng.uniform(0, 5, n), "b": rng.uniform(0, 5, n), "noise1": rng.uniform(0, 5, n),
                      "noise2": rng.uniform(0, 5, n)})
    y = pd.Series(2 * np.log1p(X["a"]) - np.log1p(X["b"]) + rng.normal(scale=0.1, size=n))
    fold = np.arange(n) % 4
    cv = [(np.where(fold != k)[0], np.where(fold == k)[0]) for k in range(4)]

    def cv_rmse(feats):
        Z = np.column_stack([np.ones(n), np.log1p(X[feats].to_numpy())])
        out = []
        for trn, tst in cv:
            b = np.linalg.lstsq(Z[trn], y.to_numpy()[trn], rcond=None)[0]
            out.append(math.sqrt(np.mean((y.to_numpy()[tst] - Z[tst] @ b) ** 2)))
        return float(np.mean(out))

    cur, score, steps = list(X.columns), cv_rmse(list(X.columns)), []
    while len(cur) > 1:
        tried = [(cv_rmse([g for g in cur if g != f]), i, f) for i, f in enumerate(cur)]
        best = min(tried)
        steps.append((tried, best))
        if best[0] >= score:
            break
        cur, score = [g for g in cur if g != best[2]], best[0]
    feats, path = cf.backward(X, y, cv, list(X.columns))
    assert feats == cur and set(cur) == {"a", "b"}, (feats, cur)
    assert np.isclose(path.loc[0, "cv_rmse"], cv_rmse(list(X.columns)))
    for s, (tried, best) in enumerate(steps, 1):
        p = path[path["step"] == s]
        assert list(p["removed"]) == [f for _, _, f in tried]
        assert np.allclose(p["cv_rmse"], [t[0] for t in tried], rtol=1e-10)
        acc = p.loc[p["accepted"], "removed"].tolist()
        assert acc == ([best[2]] if best[0] < (steps[s - 2][1][0] if s > 1 else path.loc[0, "cv_rmse"]) else [])
    assert len(steps) == path["step"].max()
    print(f"ok backward: path by hand ({len(steps)} steps, every tried removal's CV RMSE), final {feats}")


# ---------------------------------------------------------------- configs

def git_show(path: str) -> str | None:
    r = subprocess.run(["git", "show", f"{REF}:{path}"], capture_output=True, text=True, cwd=REPO)
    return None if r.returncode else r.stdout


def test_config():
    for f in ("conus_rf_v3_all_nby.yaml", "conus_rf_v3_all_nby_plc.yaml", "conus_rf_v3_all_nby_ct.yaml",
              "conus_rf_v3_all_nby_ctf.yaml", "conus_lgbm_v3_n60.yaml"):
        old = git_show(f"configs/{f}")
        assert old is not None, f"git show {REF} failed (needs the repo history)"
        assert (REPO / "configs" / f).read_text(encoding="utf-8").replace("\r\n", "\n") == old.replace("\r\n", "\n"), f
    args = cm.parse_args(["config"])
    assert cm.cmd_config(args) == 0
    load = (lambda p: yaml.safe_load((REPO / p).read_text(encoding="utf-8")))
    v57, plc, lgbm = load(cm.V57_CONFIG), load(cm.PLC_CONFIG), load(cm.LGBM_CONFIG)
    good = load(cm.CLS_CONFIG)
    assert cm.config_problems(good, v57, plc, lgbm, cm.YEARS) == []
    muts = [(lambda c: c["eras"]["Y1980"]["features"].remove("nby"), "eras"),
            (lambda c: c["class_models"].update(min_train=50), "class_models"),
            (lambda c: c["models"]["lgbm"]["space"].update(num_leaves=[7]), "models"),
            (lambda c: c["search"].update(n_iter=30), "search"),
            (lambda c: c["plural"].update(layer="PLURALC"), "plural")]
    for mut, why in muts:
        c = yaml.safe_load(yaml.safe_dump(good))
        mut(c)
        bad = cm.config_problems(c, v57, plc, lgbm, cm.YEARS)
        assert bad and any(b.startswith(why) for b in bad), (why, bad)
    cfg = {"eras": {"Y1": {"years": [1], "features": ["bui", "plural"], "params": {}}},
           "plural": {"layer": "PLURAL", "classes": None}, "models": {"rf": {}, "lgbm": {}}, "split": "s.csv"}
    spec = {"classes_file": "c.csv", "column": "degurba_2010", "min_train": 60, "merge_into": "intermediate"}
    p = Path("x.yaml")
    assert dcommon.check_class_models(None, cfg, p) is None
    assert dcommon.check_class_models(spec, cfg, p)["merge_into"] == "intermediate"
    for mspec, mcfg, why in (({**spec, "x": 1}, cfg, "exactly the keys"), ({**spec, "min_train": 0}, cfg, ">= 1"),
                             ({**spec, "merge_into": "town_suburb"}, cfg, "merge_into"),
                             (spec, {**cfg, "eras": {"Y1": {"years": [1, 2], "features": ["plural"], "params": {}}}},
                              "one-year eras"),
                             (spec, {**cfg, "eras": {"Y1": {"years": [1], "features": ["bui"], "params": {}}}},
                              "one-year eras"),
                             (spec, {**cfg, "plural": {"layer": "PLURAL", "classes": 3}}, "continuous"),
                             (spec, {**cfg, "models": {"rf": {}}}, "models.lgbm"),
                             (spec, {**cfg, "county_type": {"mode": "separate"}}, "does not go"),
                             (spec, {**cfg, "split": None}, "split table")):
        stops(dcommon.check_class_models, mspec, mcfg, p, why=why)
    print(f"ok config: CONFIG OK; v5.7 / plc / ct / ctf / lgbm n60 configs = git show {REF}; {len(muts)} mutations "
          "reported; check_class_models refusals")


# ---------------------------------------------------------------- pipeline

def write_cls(tmp: Path, cfgs: dict, block: dict, version="cls", **over) -> Path:
    base = yaml.safe_load(cfgs["plc"].read_text())
    lg_fixed, lg_space = {"random_state": 42, "subsample_freq": 1}, {
        "n_estimators": {"dist": "randint", "low": 20, "high": 40},
        "learning_rate": {"dist": "loguniform", "low": 0.05, "high": 0.2},
        "num_leaves": {"dist": "randint", "low": 4, "high": 8},
        "min_child_samples": {"dist": "randint", "low": 2, "high": 4}}
    c = {**base, "version": version, "compare_with": "v57", "class_models": block,
         "models": {**base["models"], "lgbm": {"fixed": lg_fixed, "space": lg_space}}, **over}
    p = tmp / "configs" / f"{version}.yaml"
    p.write_text(yaml.safe_dump(c))
    return p


def write_classes(path: Path, table: pd.DataFrame, drop: str | None = None, flip: str | None = None) -> dict:
    """degurba_2010 by zone id: city 1-12, town_suburb 13-24, rural 25-48 (every year the same rows)."""
    cl = np.where(table["zone_id"] <= 12, "city", np.where(table["zone_id"] <= 24, "town_suburb", "rural"))
    t = pd.DataFrame({"GISJOIN": table["GISJOIN"], "degurba_2010": cl})
    if flip:
        t.loc[t["GISJOIN"] == flip, "degurba_2010"] = "rural"
    if drop:
        t = t[t["GISJOIN"] != drop]
    rows = pd.concat([t.assign(year=y) for y in T.YEARS], ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows.to_csv(path, index=False)
    return {g: dcommon.CLASS_NAMES[c] for g, c in zip(t["GISJOIN"], t["degurba_2010"])}


def cells_by_hand(cut: Path, cfg: dict, bundle: dict, year: int, classes: dict):
    zones, table, grid = dcommon.read_zones(cut, year)
    used = dcommon.county_selection(table, zones, bundle["use_status"], year, cfg["unusable"])
    ids = used["zone_id"].to_numpy()
    mask = dcommon.used_mask(zones, ids)
    pl = dcommon.plural_setup(cut, year, grid, zones, ids, cfg["plural"])
    X = dcommon.cell_features(cut, year, grid, mask, bundle["features"], None, {}, pl)
    z = zones[mask]
    g_of = dict(zip(table["zone_id"], table["GISJOIN"]))
    tz = np.array([classes[g_of[int(v)]] for v in z], dtype=object)
    yh = np.zeros(len(z))
    for c, m in bundle["class_models"]["models"].items():
        s = tz == c
        if s.any():
            yh[s] = m["model"].predict(X.loc[s, m["features"]])
    w = np.exp(yh)
    w[dcommon.water_mask(cut, year, grid, mask, cfg["water_mask"])[0]] = 0.0
    ws = np.bincount(z, weights=w, minlength=int(zones.max()) + 1)
    pop = np.zeros(len(ws))
    pop[ids] = used["pop"].to_numpy()
    keep = ws[z] > 0
    vals = np.full(len(z), np.nan)
    vals[keep] = pop[z[keep]] * w[keep] / ws[z[keep]]
    out = np.full(zones.shape, np.nan)
    out[mask] = vals
    return out, mask & ~np.isnan(out)


def test_pipeline():
    tmp = Path(tempfile.mkdtemp())
    try:
        cut, zones, split, cfgs, _ = CT.make_world(tmp)
        out_root = tmp / "dasymetric"
        com = ["--out-root", str(out_root)]
        cutr = ["--cutout-root", str(tmp / "cutouts")]
        CT.REF = REF
        CT.check_default(tmp, cfgs, cutr)
        for v in ("v57", "plc"):
            county_features.main(["--config", str(cfgs[v])] + cutr + com)
            train.main(["--config", str(cfgs[v]), "--n-jobs", "1"] + com)
        table = pd.read_csv(cut / "zones" / "zones_2010.csv")
        cpath = tmp / "classes" / "county_type.csv"
        classes = write_classes(cpath, table)
        block = {"classes_file": str(cpath), "column": "degurba_2010", "min_train": 3, "merge_into": "intermediate"}
        cfg_p = write_cls(tmp, cfgs, block)
        county_features.main(["--config", str(cfg_p)] + cutr + com)
        train.main(["--config", str(cfg_p), "--n-jobs", "1"] + com)
        predict.main(["--config", str(cfg_p)] + cutr + com)
        cfg = dcommon.load_config(cfg_p)
        vd = out_root / "conus" / "cls"
        spart = dict(zip(split["GISJOIN"], split["part"]))
        for y in T.YEARS:
            md = vd / f"Y{y}" / "model"
            feats = pd.read_csv(vd / f"Y{y}" / "features" / "county_features.csv")
            plcf = pd.read_csv(out_root / "conus" / "plc" / f"Y{y}" / "features" / "county_features.csv")
            assert np.array_equal(feats["plural"].to_numpy(), plcf["plural"].to_numpy())
            v57f = pd.read_csv(out_root / "conus" / "v57" / f"Y{y}" / "model" / "folds.csv")
            cands = pd.read_csv(md / "class_candidates.csv")
            assert set(cands["class"]) == set(dcommon.CLASSES) and len(cands) == 3 * len(cf.CANDIDATES)
            b = joblib.load(md / "rf.joblib")
            assert b["model"] is None and b["models"] is None and set(b["class_models"]["models"]) == set(dcommon.CLASSES)
            assert b["class_models"]["classes"][y] == {g: classes[g] for g in feats["GISJOIN"]}
            parts = []
            for c in dcommon.CLASSES:
                k = cands[cands["class"] == c].reset_index(drop=True)
                again = cf.choose(k[["candidate", "kind", "with_plural", "cv_rmse"]])
                assert list(again["chosen"]) == list(k["chosen"]) and k["chosen"].sum() == 1
                pick = k.loc[k["chosen"], "candidate"].iloc[0]
                assert b["class_models"]["models"][c]["candidate"] == pick
                for name in cf.CANDIDATES:
                    o = pd.read_csv(md / f"class_{c}" / name / "oof_predictions.csv")
                    assert {classes[g] for g in o["GISJOIN"]} == {c}, (y, c, name)
                    fo = pd.read_csv(md / f"class_{c}" / name / "folds.csv")
                    assert fo.merge(v57f, on="GISJOIN", suffixes=("", "_v57")).eval("fold == fold_v57").all()
                    met = json.loads((md / f"class_{c}" / name / "metrics.json").read_text())
                    rm = [math.sqrt(((g["y"] - g["oof"]) ** 2).mean()) for _, g in o.groupby("fold")]
                    if name.startswith("ols"):  # trees: CV RMSE of the search = the refit OOF only up to seeds
                        assert np.isclose(met["cv_rmse_mean"], np.mean(rm), rtol=1e-12), (c, name)
                    assert np.isclose(k.set_index("candidate").loc[name, "cv_rmse"], met["cv_rmse_mean"], rtol=1e-12)
                    if name.endswith("_plc") and not name.startswith("ols"):
                        assert met["features"][-1] == "plural"
                parts.append(pd.read_csv(md / f"class_{c}" / pick / "oof_predictions.csv")[
                    ["GISJOIN", "year", "y", "fold", "oof"]].assign(cls=c))
            comb = pd.read_csv(md / "oof_predictions.csv")
            byh = pd.concat(parts)
            mm = comb.merge(byh, on=["GISJOIN", "year"], suffixes=("", "_h"), validate="one_to_one")
            assert len(mm) == len(comb) == len(byh) and (mm["oof"] == mm["oof_h"]).all() and (mm["cls"] == mm["cls_h"]).all()
            trn = feats[feats["GISJOIN"].map(spart).eq("train") & feats["status"].isin(cfg["train_status"])]
            assert set(comb["GISJOIN"]) == set(trn["GISJOIN"])
            met = json.loads((md / "metrics.json").read_text())
            rm = [math.sqrt(((g["y"] - g["oof"]) ** 2).mean()) for _, g in comb.groupby("fold")]
            assert np.isclose(met["cv_rmse_mean"], np.mean(rm), rtol=1e-12)
            tp = pd.read_csv(md / "test_predictions.csv")
            tst = feats.set_index("GISJOIN").loc[tp["GISJOIN"]]
            for c, m in b["class_models"]["models"].items():
                s = (tp["cls"] == c).to_numpy()
                assert s.any() and (tp.loc[s, "GISJOIN"].map(classes) == c).all()
                assert np.allclose(tp.loc[s, "y_hat"], m["model"].predict(tst.loc[s, m["features"]]), rtol=1e-12)
            ex = pd.read_csv(md / "chosen_explain.csv")
            assert set(ex["class"]) == set(dcommon.CLASSES)
            got = T.read(vd / "predictions" / f"pop_{y}.tif").astype("float64")
            ref, mk = cells_by_hand(cut, cfg, b, y, classes)
            assert np.allclose(got[mk], ref[mk], rtol=1e-5, atol=1e-6), y
            assert (T.read(vd / "predictions" / f"pop_{y}.tif") != -9999).sum() == mk.sum()
        assert (pd.read_csv(vd / "qa" / "reallocation_qa.csv")["rel_diff"] < 1e-6).all()
        cs = pd.read_csv(vd / "cv_summary.csv")
        assert {"chosen_city", "cv_rmse_rural", "v57_cv_rmse"} <= set(cs.columns)
        print("ok cls: candidates on their class's rows (v5.7's folds), chosen = the rule, combined OOF / CV by hand, "
              "TEST and every cell by its county's class model, mass preserved, plural = plc's")

        # strips = whole window (same models, block_rows dropped)
        whole_root = tmp / "whole"
        shutil.copytree(vd, whole_root / "conus" / "cls")
        shutil.rmtree(whole_root / "conus" / "cls" / "predictions")
        c = yaml.safe_load(cfg_p.read_text())
        c.pop("block_rows", None)
        wp = tmp / "configs" / "cls_whole.yaml"
        wp.write_text(yaml.safe_dump(c))
        predict.main(["--config", str(wp), "--out-root", str(whole_root)] + cutr)
        for y in T.YEARS:
            a = T.read(vd / "predictions" / f"pop_{y}.tif")
            w = T.read(whole_root / "conus" / "cls" / "predictions" / f"pop_{y}.tif")
            assert np.allclose(a, w, rtol=1e-6, atol=1e-6), y
        print("ok strips: block_rows 7 = whole window")

        # changed classes file stops predict; a county without a class stops train; the merge rule
        g0 = table["GISJOIN"].iloc[2]
        write_classes(cpath, table, flip=g0)
        stops(predict.main, ["--config", str(cfg_p)] + cutr + com, why="differ from")
        write_classes(cpath, table, drop=g0)
        stops(train.main, ["--config", str(cfg_p), "--n-jobs", "1", "--years", "2010"] + com, why="without a class")
        write_classes(cpath, table)
        n = pd.read_csv(vd / "Y2010" / "model" / "class_merge.csv").set_index("class")["train_counties"]
        hi = int(n["city"]) + 1
        assert hi <= int(n["intermediate"]) + int(n["city"])
        mp = write_cls(tmp, cfgs, {**block, "min_train": hi}, version="clsm")
        shutil.copytree(vd / "Y2010" / "features", out_root / "conus" / "clsm" / "Y2010" / "features")
        train.main(["--config", str(mp), "--n-jobs", "1", "--years", "2010"] + com)
        mg = pd.read_csv(out_root / "conus" / "clsm" / "Y2010" / "model" / "class_merge.csv").set_index("class")
        assert mg.loc["city", "model_class"] == "intermediate" and mg.loc["rural", "model_class"] == "rural"
        b = joblib.load(out_root / "conus" / "clsm" / "Y2010" / "model" / "rf.joblib")
        assert set(b["class_models"]["models"]) == {"intermediate", "rural"}
        assert {v for g, v in b["class_models"]["classes"][2010].items() if classes[g] == "city"} == {"intermediate"}
        print(f"ok checks: a changed classes file stops predict, a county without a class stops train; min_train {hi} "
              "merges city into intermediate")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- compare on the tracked results

def test_compare():
    tmp = Path(tempfile.mkdtemp())
    try:
        out = tmp / "out"
        base = ["compare", "--out-dir", str(out)]
        assert cm.main(base) == 0
        c = pd.read_csv(out / "class_comparison.csv")
        assert set(c["variant"]) >= {"v57", "ct", "ctf"}
        v = c[(c["variant"] == "v57") & (c["level"] == "tract") & c["mdape"].notna()]  # empty sets (1940 gap): NaN
        assert len(v) and (v["d_mdape"].abs() < 1e-12).all()
        a = c[(c["variant"] == "ct") & (c["year"] == 2010) & (c["level"] == "county") & (c["set"] == "test_all")]
        ref = pd.read_csv(cm.OUT.parent / "county_type" / "model_comparison.csv")
        r = ref[(ref["version"] == cm.VERSIONS["ct"]) & (ref["year"] == 2010)]
        assert np.isclose(a["mdape"].iloc[0], r["test_all_mdape"].iloc[0], rtol=1e-12)
        inc = pd.read_csv(REPO / "results/validation/conus/incompleteness/incompleteness_comparison.csv")
        k = inc.index[(inc["variant"] == "v57") & (inc["year"] == 1980) & (inc["level"] == "tract") &
                      (inc["set"] == "test_rural")][0]
        inc.loc[k, "mdape"] += 0.01
        inc.to_csv(tmp / "inc.csv", index=False)
        stops(cm.main, base + ["--check-v57", str(tmp / "inc.csv")], why="test_rural 1980 mdape")
        j = ref.index[(ref["version"] == cm.VERSIONS["ct"]) & (ref["year"] == 1980)][0]
        ref.loc[j, "cv_rmse_mean"] += 1e-6
        ref.to_csv(tmp / "mc.csv", index=False)
        stops(cm.main, base + ["--check-ct", str(tmp / "mc.csv")], why="1980 county test_all cv_rmse_train_all")
        print("ok compare: MATCH on the tracked results; a changed v5.7 tract number / ct CV RMSE stops it")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- linear screening -> ML

def test_screen_rules():
    def pick(rf, lg, ols=0.1):
        c = cf.choose_screen(pd.DataFrame({"candidate": ["ols_back_plc", "rf_screen", "lgbm_screen"],
                                           "cv_rmse": [ols, rf, lg]}))
        assert c["chosen"].sum() == 1 and not c.set_index("candidate").loc["ols_back_plc", "chosen"]
        assert list(c["role"]) == ["screen", "model", "model"]
        return c.loc[c["chosen"], "candidate"].iloc[0], c.set_index("candidate")
    assert pick(0.40, 0.45)[0] == "rf_screen"                        # RF lower
    assert pick(0.50, 0.45)[0] == "lgbm_screen"                      # LightGBM lower by > 1 %
    got, c = pick(0.4540, 0.45)                                      # within 1 % (0.4545): RF
    assert got == "rf_screen" and c.loc["rf_screen", "within_tie"] and c.loc["lgbm_screen", "within_tie"]
    assert pick(0.45 * (1 + cf.TIE), 0.45)[0] == "rf_screen"         # exactly 1 %: RF
    assert pick(0.45 * (1 + cf.TIE) + 1e-9, 0.45)[0] == "lgbm_screen"
    assert not pick(0.40, 0.45, ols=0.01)[1].loc["ols_back_plc", "within_tie"]   # the OLS screen never ties / wins
    stops(cf.choose_screen, pd.DataFrame({"candidate": ["ols_back_plc", "rf_screen"], "cv_rmse": [0.1, 0.2]}),
          why="one CV RMSE for each")
    stops(cf.choose_screen, pd.DataFrame({"candidate": ["rf_screen", "lgbm_screen"], "cv_rmse": [np.nan, 0.2]}),
          why="one CV RMSE for each")
    cfg = {"eras": {"Y1": {"years": [1], "features": ["bui", "plural"], "params": {}}},
           "plural": {"layer": "PLURAL", "classes": None}, "models": {"rf": {}, "lgbm": {}}, "split": "s.csv"}
    spec = {"classes_file": "c.csv", "column": "degurba_2010", "min_train": 60, "merge_into": "intermediate"}
    p = Path("x.yaml")
    assert "screen_from" not in dcommon.check_class_models(spec, cfg, p)            # default: no new keys
    got = dcommon.check_class_models({**spec, "screen_from": "ols_back_plc", "screen_check": "results/x"}, cfg, p)
    assert got["screen_from"] == "ols_back_plc" and Path(got["screen_check"]).is_absolute()
    assert "screen_check" not in dcommon.check_class_models({**spec, "screen_from": "ols_back_plc"}, cfg, p)
    stops(dcommon.check_class_models, {**spec, "screen_from": "ols_back"}, cfg, p, why="screen_from must be")
    stops(dcommon.check_class_models, {**spec, "screen_check": "r"}, cfg, p, why="screen_from must be")
    stops(dcommon.check_class_models, {**spec, "screen_from": "ols_back_plc", "screen_check": ""}, cfg, p,
          why="screen_check must")
    # the real config
    assert cs.cmd_config(cs.parse_args(["config"])) == 0
    new, old = cs.load_yaml(REPO / cs.CLSS_CONFIG), cs.load_yaml(REPO / cm.CLS_CONFIG)
    assert cs.config_problems(new, old) == [] and cs.features_problems(new, old) == []
    for mut, why, feat in ((lambda c: c["class_models"].update(screen_from="ols_back"), "class_models", False),
                           (lambda c: c["class_models"].update(min_train=50), "class_models", True),
                           (lambda c: c["search"].update(n_iter=30), "search", True),
                           (lambda c: c.update(block_rows=256), "block_rows", True),
                           (lambda c: c["eras"]["Y2010"]["features"].remove("nby"), "eras", True)):
        c = yaml.safe_load(yaml.safe_dump(new))
        mut(c)
        bad = cs.config_problems(c, old)
        assert bad and any(b.startswith(why) for b in bad), (why, bad)
        assert bool(cs.features_problems(c, old)) == feat, why
    print("ok screen rules: lower CV, > 1 % LightGBM, within / at 1 % RF, OLS screen never chosen; screening keys; "
          "clss CONFIG OK, mutations reported, the features check ignores only the screening keys")


def old_code_cls(tmp: Path) -> Path:
    d = tmp / "old_src_cls"
    d.mkdir()
    for f in ("county_features.py", "train.py", "predict.py", "common.py", "models.py", "plots.py", "class_fit.py"):
        r = subprocess.run(["git", "show", f"{REF_CLS}:src/dasymetric/{f}"], capture_output=True, text=True, cwd=REPO)
        assert r.returncode == 0, f"git show {REF_CLS} failed (needs the repo history)"
        (d / f).write_text(r.stdout, encoding="utf-8")
    return d


def to_results(out_root: Path, res: Path, version: str):
    """What the sbatch scripts copy to results/dasymetric/: era files of model/ and features/county_features.csv."""
    for y in T.YEARS:
        src, dst = out_root / "conus" / version / f"Y{y}", res / "dasymetric" / "conus" / version / f"Y{y}"
        dst.mkdir(parents=True, exist_ok=True)
        for f in list((src / "model").glob("*.csv")) + list((src / "model").glob("*.json")):
            shutil.copy2(f, dst / f.name)
        shutil.copy2(src / "features" / "county_features.csv", dst / "county_features.csv")


def make_tracts(tmp: Path, table: pd.DataFrame) -> Path:
    """Two tracts per county (left / right half), as test_conus_dasymetric."""
    import geopandas as gpd
    from shapely.geometry import box
    d = tmp / "tracts"
    d.mkdir(exist_ok=True)
    counties = T.county_table()
    rng = np.random.default_rng(1)
    x0, y0 = T.TRANSFORM.c, T.TRANSFORM.f
    for y in T.YEARS:
        geoms, rows = [], []
        for r in counties.itertuples():
            for half in range(2):
                c0 = r.c0 + half * T.CS // 2
                geoms.append(box(x0 + c0 * 250, y0 - (r.r0 + T.CS) * 250, x0 + (c0 + T.CS // 2) * 250, y0 - r.r0 * 250))
                rows.append({"GISJOIN": f"{r.GISJOIN}{half:04d}", "county_gisjoin": r.GISJOIN,
                             "pop": float(rng.integers(100, 5000)), "status": "ok"})
        gpd.GeoDataFrame(rows, geometry=geoms, crs=T.CRS).to_file(d / f"tracts_{y}.gpkg", driver="GPKG")
    return d


def tract_mdape_by_hand(cut: Path, cfg: dict, year: int, model, feats: list, cls: str, model_class: dict,
                        spart: dict, te: pd.DataFrame) -> float:
    """One candidate on the cells of the TRAIN counties of its class: weights, county mass, tract sums by the half-box
    geometry, MdAPE over those counties' evaluated TRAIN tracts."""
    zones, table, grid = dcommon.read_zones(cut, year)
    used = dcommon.county_selection(table, zones, cfg["use_status"], year, cfg["unusable"])
    g_of = dict(zip(table["zone_id"], table["GISJOIN"]))
    pop_of = dict(zip(used["zone_id"], used["pop"]))
    sel = [int(z) for z in used["zone_id"] if spart.get(g_of[z]) == "train" and model_class.get(g_of[z]) == cls]
    mask = np.isin(zones, sel)
    pl = dcommon.plural_setup(cut, year, grid, zones, used["zone_id"].to_numpy(), cfg["plural"])
    X = dcommon.cell_features(cut, year, grid, mask, cfg["eras"][f"Y{year}"]["features"], None, {}, pl)
    w = np.exp(model(X[feats]))
    w[dcommon.water_mask(cut, year, grid, mask, cfg["water_mask"])[0]] = 0.0
    W = np.zeros(zones.shape)
    W[mask] = w
    est, obs = [], []
    for r in T.county_table().itertuples():
        if r.zone_id not in sel:
            continue
        tot = W[r.r0:r.r0 + T.CS, r.c0:r.c0 + T.CS].sum()
        for half in range(2):
            gj = f"{r.GISJOIN}{half:04d}"
            if gj not in te.index or te.loc[gj, "part"] != "train":
                continue
            c0 = r.c0 + half * T.CS // 2
            est.append(pop_of[r.zone_id] * W[r.r0:r.r0 + T.CS, c0:c0 + T.CS // 2].sum() / tot)
            obs.append(te.loc[gj, "pop_obs"])
    est, obs = np.array(est), np.array(obs)
    return float(np.median(np.abs(est[obs > 0] - obs[obs > 0]) / obs[obs > 0]) * 100), len(est)


def test_screen_pipeline():
    tmp = Path(tempfile.mkdtemp())
    try:
        cut, zones, split, cfgs, _ = CT.make_world(tmp)
        cutr = ["--cutout-root", str(tmp / "cutouts")]
        table = pd.read_csv(cut / "zones" / "zones_2010.csv")
        cpath = tmp / "classes" / "county_type.csv"
        classes = write_classes(cpath, table)
        block = {"classes_file": str(cpath), "column": "degurba_2010", "min_train": 3, "merge_into": "intermediate"}
        cls_p = write_cls(tmp, cfgs, block, version=cs.CLS, compare_with=None)

        # 1. screen_from off: the code of REF_CLS byte for byte
        old = old_code_cls(tmp)
        a, out_root = tmp / "out_old", tmp / "out_new"
        CT.run_chain(old, cls_p, cutr, a)
        CT.run_chain(REPO / "src" / "dasymetric", cls_p, cutr, out_root)
        va, vb = a / "conus" / cs.CLS, out_root / "conus" / cs.CLS
        files = ["qa/reallocation_qa.csv"] + [f"predictions/pop_{y}.tif" for y in T.YEARS]
        for y in T.YEARS:
            md = f"Y{y}/model"
            files += [f"Y{y}/features/county_features.csv"] + [f"{md}/{f}" for f in (
                "folds.csv", "oof_predictions.csv", "test_predictions.csv", "best_params.json", "class_candidates.csv",
                "class_merge.csv", "chosen_explain.csv")]
            for c in dcommon.CLASSES:
                for name in cf.CANDIDATES:
                    files += [f"{md}/class_{c}/{name}/{f}" for f in ("oof_predictions.csv", "test_predictions.csv",
                                                                       "folds.csv")]
                    assert CT.no_times(va / md / f"class_{c}" / name / "metrics.json") == \
                        CT.no_times(vb / md / f"class_{c}" / name / "metrics.json")
            assert CT.no_times(va / md / "metrics.json") == CT.no_times(vb / md / "metrics.json")
        for f in files:
            assert (va / f).read_bytes() == (vb / f).read_bytes(), f
        sa, sb = pd.read_csv(va / "cv_summary.csv"), pd.read_csv(vb / "cv_summary.csv")
        assert sa.drop(columns="train_seconds").equals(sb.drop(columns="train_seconds"))
        print(f"ok screen default: no screen_from = the code of {REF_CLS} byte for byte ({len(files)} files + metrics)")

        # 2. v5.7 (real name), results copies, reuse of the cls features
        com = ["--out-root", str(out_root)]
        v57 = yaml.safe_load(cfgs["v57"].read_text())
        v57["version"] = cs.BASE
        v57_p = tmp / "configs" / "base.yaml"
        v57_p.write_text(yaml.safe_dump(v57))
        county_features.main(["--config", str(v57_p)] + cutr + com)
        train.main(["--config", str(v57_p), "--n-jobs", "1"] + com)
        predict.main(["--config", str(v57_p)] + cutr + com)
        res = tmp / "results"
        to_results(out_root, res, cs.CLS)
        screen = {**block, "screen_from": "ols_back_plc", "screen_check": str(res / "dasymetric" / "conus" / cs.CLS)}
        clss_p = write_cls(tmp, cfgs, screen, version=cs.CLSS, compare_with=None)
        ra = ["reuse", "--out-root", str(out_root), "--results-root", str(res), "--cls-config", str(cls_p),
              "--clss-config", str(clss_p), "--years", *map(str, T.YEARS)]
        f0 = res / "dasymetric" / "conus" / cs.CLS / "Y2010" / "county_features.csv"
        keep = f0.read_bytes()
        f0.write_bytes(keep.replace(b"\n", b"\r\n", 1))                      # a changed tracked file: recompute
        assert cs.main(ra) == 0 and not (out_root / "conus" / cs.CLSS).exists()
        f0.write_bytes(keep)
        assert cs.main(ra) == 0
        reused = json.loads((out_root / "conus" / cs.CLSS / "features_reused.json").read_text())
        for y in T.YEARS:
            p1 = out_root / "conus" / cs.CLSS / f"Y{y}" / "features" / "county_features.csv"
            assert p1.read_bytes() == (va / f"Y{y}" / "features" / "county_features.csv").read_bytes()
            assert reused["sha256"][str(p1)] == cs.sha256(p1)
        print("ok reuse: a changed tracked county_features.csv -> recompute (nothing copied); else copied, hashes kept")

        # 3. clss train / predict
        train.main(["--config", str(clss_p), "--n-jobs", "1"] + com)
        predict.main(["--config", str(clss_p)] + cutr + com)
        cfg = dcommon.load_config(clss_p)
        vd = out_root / "conus" / cs.CLSS
        for y in T.YEARS:
            md = vd / f"Y{y}" / "model"
            cand = pd.read_csv(md / "class_candidates.csv")
            old_c = pd.read_csv(vb / f"Y{y}" / "model" / "class_candidates.csv")
            assert {"cv_rmse_train", "cv_rmse_train_sd", "cv_r2_train", "role", "screened"} <= set(cand.columns)
            assert "cv_rmse" not in cand.columns and len(cand) == 3 * len(cf.SCREEN_CANDIDATES)
            b = joblib.load(md / "rf.joblib")
            for c in dcommon.CLASSES:
                k = cand[cand["class"] == c].set_index("candidate")
                o = old_c[(old_c["class"] == c) & (old_c["candidate"] == "ols_back_plc")].iloc[0]
                scr = k.loc["ols_back_plc", "features"]
                assert scr == o["features"] and np.isclose(k.loc["ols_back_plc", "cv_rmse_train"], o["cv_rmse"],
                                                           rtol=1e-12)
                sf = scr.split()
                for m, kind in (("rf_screen", "rf"), ("lgbm_screen", "lgbm")):
                    assert k.loc[m, "features"] == scr and k.loc[m, "screened"] == scr
                    mb = joblib.load(md / f"class_{c}" / m / f"{kind}.joblib")
                    assert mb["features"] == sf and mb["model"].n_features_in_ == len(sf)
                    assert json.loads((md / f"class_{c}" / m / "metrics.json").read_text())["features"] == sf
                    assert set(pd.read_csv(md / f"class_{c}" / m / "feature_importance.csv")["feature"]) == set(sf)
                rf, lg = k.loc["rf_screen", "cv_rmse_train"], k.loc["lgbm_screen", "cv_rmse_train"]
                want = "rf_screen" if rf <= lg * 1.01 else "lgbm_screen"
                assert k.index[k["chosen"]].tolist() == [want] and k.loc["ols_back_plc", "role"] == "screen"
                assert b["class_models"]["models"][c]["candidate"] == want
                assert b["class_models"]["models"][c]["features"] == sf
            ref, mk = cells_by_hand(cut, cfg, b, y, classes)
            got = T.read(vd / "predictions" / f"pop_{y}.tif").astype("float64")
            assert np.allclose(got[mk], ref[mk], rtol=1e-5, atol=1e-6), y
        assert (pd.read_csv(vd / "qa" / "reallocation_qa.csv")["rel_diff"] < 1e-6).all()
        print("ok clss: screened set = cls's ols_back_plc, only screened columns in rf_screen / lgbm_screen, chosen = "
              "the rule by hand, cells by the chosen model, mass kept")
        sc = res / "dasymetric" / "conus" / cs.CLS / "Y2010" / "class_candidates.csv"
        keep = sc.read_bytes()
        t = pd.read_csv(sc)
        t.loc[t["candidate"] == "ols_back_plc", "cv_rmse"] *= 1 + 1e-6
        t.to_csv(sc, index=False)
        stops(train.main, ["--config", str(clss_p), "--n-jobs", "1", "--years", "2010"] + com, why="screened set")
        sc.write_bytes(keep)
        train.main(["--config", str(clss_p), "--n-jobs", "1", "--years", "2010"] + com)  # restore the 2010 models
        print("ok: a changed cls screening number stops the clss train")

        # 4. tracts: validate v57 / cls / clss, then the TRAIN-tract MdAPE of every candidate
        to_results(out_root, res, cs.CLSS)
        tdir = make_tracts(tmp, table)
        for v in (cs.BASE, cs.CLS, cs.CLSS):
            tract_validate.main(["--version", v, "--name", "conus", "--dasym-root", str(out_root), "--cutout-root",
                                 str(tmp / "cutouts"), "--tract-dir", str(tdir), "--results-root",
                                 str(res / "validation"), "--years", *map(str, T.YEARS), "--map-years",
                                 "--state-prefix", "", "--split", str(tmp / "split.csv")])
        ta = ["tracts", "--out-root", str(out_root), "--cutout-root", str(tmp / "cutouts"), "--tract-dir", str(tdir),
              "--results-root", str(res), "--clss-config", str(clss_p), "--out-dir", str(tmp / "screen"), "--years",
              *map(str, T.YEARS)]
        assert cs.main(ta) == 0
        tc = pd.read_csv(tmp / "screen" / "train_tract_candidates.csv")
        spart = dict(zip(split["GISJOIN"], split["part"]))
        n = 0
        for y in T.YEARS:
            te = pd.read_csv(res / "validation" / "conus" / cs.CLS / f"tract_errors_{y}.csv")
            te = te[te["flag"] == "ok"].set_index("GISJOIN")
            mg = pd.read_csv(res / "dasymetric" / "conus" / cs.CLS / f"Y{y}" / "class_merge.csv")
            merge = dict(zip(mg["class"], mg["model_class"]))
            mclass = {g: merge[c] for g, c in classes.items()}
            feats_all = pd.read_csv(out_root / "conus" / cs.CLS / f"Y{y}" / "features" / "county_features.csv")
            trn = feats_all[feats_all["GISJOIN"].map(spart).eq("train") & feats_all["status"].isin(cfg["train_status"])]
            for run, v in cs.RUNS.items():
                cand = pd.read_csv(res / "dasymetric" / "conus" / v / f"Y{y}" / "class_candidates.csv")
                for r in cand.to_dict("records"):
                    fs = r["features"].split()
                    if r["kind"].startswith("ols"):   # numpy least squares on slog1p with an intercept
                        rows = trn[trn["GISJOIN"].map(mclass) == r["class"]]
                        A = np.column_stack([np.ones(len(rows)), slog1p(rows[fs]).to_numpy(float)])
                        beta = np.linalg.lstsq(A, rows["y"].to_numpy(float), rcond=None)[0]
                        fn = (lambda X, beta=beta: beta[0] + slog1p(X).to_numpy(float) @ beta[1:])
                    else:
                        mod = joblib.load(out_root / "conus" / v / f"Y{y}" / "model" / f"class_{r['class']}" /
                                          r["candidate"] / f"{r['kind']}.joblib")["model"]
                        fn = mod.predict
                    want, nt = tract_mdape_by_hand(cut, cfg, y, fn, fs, r["class"], mclass, spart, te)
                    row = tc[(tc["year"] == y) & (tc["run"] == run) & (tc["class"] == r["class"]) &
                             (tc["candidate"] == r["candidate"])]
                    assert len(row) == 1 and row["n_tracts"].iloc[0] == nt, (y, run, r["candidate"])
                    assert np.isclose(row["mdape_train_tracts"].iloc[0], want, rtol=1e-9), (y, run, r, want)
                    n += 1
            for run in cs.RUNS:
                m = tc[(tc["year"] == y) & (tc["run"] == run) & (tc["role"] == "model")]
                for c, g in m.groupby("class"):
                    assert g.loc[g["tract_pick_run"], "mdape_train_tracts"].iloc[0] == g["mdape_train_tracts"].min()
        print(f"ok tracts: {n} candidates' TRAIN-tract MdAPE by hand (cells -> tracts by geometry, OLS by numpy), "
              "picks = the lowest")
        te_p = res / "validation" / "conus" / cs.CLS / "tract_errors_2010.csv"
        t = pd.read_csv(te_p)
        k = t.index[(t["flag"] == "ok") & (t["part"] == "train")][0]
        t.loc[k, "pop_model"] *= 1.01
        t.to_csv(te_p, index=False)
        stops(cs.main, ta, why="tract sums differ")
        print("ok: a changed cls tract number stops the tracts job")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_screen_compare():
    tmp = Path(tempfile.mkdtemp())
    try:
        res = tmp / "results"
        src = REPO / "results"
        for v in (cs.BASE, cs.VERSIONS["ct"], cs.CLS, cs.PLC):
            for y in cs.YEARS:
                d = src / "dasymetric" / "conus" / v / f"Y{y}"
                o = res / "dasymetric" / "conus" / v / f"Y{y}"
                o.mkdir(parents=True)
                for f in d.iterdir():
                    if f.is_file():
                        shutil.copy2(f, o / f.name)
        for v in (cs.BASE, cs.VERSIONS["ct"], cs.CLS):
            (res / "validation" / "conus" / v).mkdir(parents=True)
            for y in cs.YEARS:
                shutil.copy2(src / "validation" / "conus" / v / f"tract_errors_{y}.csv",
                             res / "validation" / "conus" / v / f"tract_errors_{y}.csv")
        shutil.copytree(res / "dasymetric" / "conus" / cs.CLS, res / "dasymetric" / "conus" / cs.CLSS)
        shutil.copytree(res / "validation" / "conus" / cs.CLS, res / "validation" / "conus" / cs.CLSS)
        rows = []
        for y in cs.YEARS:   # clss candidates in the screening layout (from cls's ols_back_plc / rf_plc / lgbm_plc)
            p = res / "dasymetric" / "conus" / cs.CLSS / f"Y{y}" / "class_candidates.csv"
            c = pd.read_csv(p)
            out = []
            for k, g in c.groupby("class", sort=False):
                g = g.set_index("candidate")
                scr = g.loc["ols_back_plc", "features"]
                t = g.loc[["ols_back_plc", "rf_plc", "lgbm_plc"]].reset_index()
                t["candidate"] = ["ols_back_plc", "rf_screen", "lgbm_screen"]
                t["features"], t["screened"] = scr, scr
                ch = cf.choose_screen(t[["candidate", "cv_rmse"]])
                t["role"], t["within_tie"], t["chosen"] = ch["role"], ch["within_tie"], ch["chosen"]
                out.append(t.drop(columns=["simplicity"]))
            s = pd.concat(out, ignore_index=True).rename(columns=cf.SCREEN_RENAME)
            s.to_csv(p, index=False)
            for run in cs.RUNS:
                cc = pd.read_csv(res / "dasymetric" / "conus" / cs.RUNS[run] / f"Y{y}" / "class_candidates.csv")
                rows += [{"year": y, "run": run, "class": r["class"], "candidate": r["candidate"], "n_tracts": 10,
                          "n_counties": 3, "mdape_train_tracts": float(i), "median_pred_obs": 1.0}
                         for i, r in enumerate(cc.to_dict("records"))]
        tc = cs.add_tract_picks(pd.DataFrame(rows), {r: pd.concat([cs.candidates(argparse_ns(res), r, y)
                                                                   for y in cs.YEARS]) for r in cs.RUNS})
        out = tmp / "out"
        out.mkdir()
        tc.to_csv(out / "train_tract_candidates.csv", index=False)
        base = ["compare", "--out-dir", str(out), "--results-root", str(res)]
        assert cs.main(base) == 0
        c = pd.read_csv(out / "class_screen_comparison.csv")
        assert set(c["variant"]) == {"v57", "ct", "cls", "clss"}
        k = ["year", "level", "set"]
        a = c[c["variant"] == "cls"].set_index(k).sort_index()
        b = c[c["variant"] == "clss"].set_index(k).sort_index()
        assert np.allclose(a["mdape"], b["mdape"], equal_nan=True)
        sc = pd.read_csv(out / "screen_candidates.csv")
        assert sc["mdape_train_tracts"].notna().all() and set(sc["run"]) == {"cls", "clss"}
        assert (out / "README.txt").read_text().startswith("cv_rmse_train")
        old = pd.read_csv(cs.OUT.parent / "class_models" / "class_comparison.csv")
        j = old.index[(old["variant"] == "cls") & (old["year"] == 1980) & (old["level"] == "county") &
                      (old["set"] == "test_all")][0]
        old.loc[j, "mdape"] += 0.01
        old.to_csv(tmp / "cc.csv", index=False)
        stops(cs.main, base + ["--check-cls", str(tmp / "cc.csv")], why="cls 1980 county test_all mdape")
        print("ok screen compare: MATCH on copies of the tracked results, clss copy = cls rows, candidates with "
              "TRAIN-tract numbers, README; a changed cls number stops it")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def argparse_ns(res: Path):
    return cs.parse_args(["compare", "--results-root", str(res)])


def main():
    tests = [test_rules, test_ols, test_backward, test_config, test_pipeline, test_compare, test_screen_rules,
             test_screen_pipeline, test_screen_compare]
    only = sys.argv[1:]
    for t in tests:
        if only and t.__name__ not in only:
            continue
        t()
    print("ALL OK")


if __name__ == "__main__":
    main()
