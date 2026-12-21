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

REF = "1f155fd"   # the commit before the class_models block (old common / train / predict / models; configs)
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


def main():
    tests = [test_rules, test_ols, test_backward, test_config, test_pipeline, test_compare]
    only = sys.argv[1:]
    for t in tests:
        if only and t.__name__ not in only:
            continue
        t()
    print("ALL OK")


if __name__ == "__main__":
    main()
