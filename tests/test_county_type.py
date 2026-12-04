"""County type models (docs/handoff/county_type_request.md; docs/conus_plan.md "County type models (Stefan point 5,
second half)"). Plain script, no pytest; needs the local hisdac env (see CLAUDE.md):

    python tests/test_county_type.py [test_name ...]

  test_threshold  t = inverted cdf by hand (ties, s on a step), types (<= t urban), the TRAIN-county guard by hand,
                  s outside (0, 1) stops
  test_config     common.check_county_type: keys, modes, min_train, ctype only with mode feature / never with
                  separate; the real ct / ctf configs (CONFIG OK) and mutations (a feature, the mode, min_train, the
                  source, a search setting) reported; county_type block checks (a score label != the new version)
  test_pipeline   the synthetic CONUS world of tests/test_conus_dasymetric.py (+ PLURAL), versions v57 / plc / ct / ctf:
                  - no county_type block: county_features / train / predict byte for byte = the code before this change
                    (git show REF; pop tifs, reallocation_qa, county features, folds / OOF / TEST predictions, best
                    params, metrics without times)
                  - ct: each type model trained on its type's rows only (v5.7's folds), combined OOF = the two type
                    files, combined CV RMSE / R2 by hand, TEST y_hat = the type model on the county row; every cell
                    predicted by its county's type model (rebuilt by hand), mass preserved; a changed types file
                    stops train and predict; min_train above the counts stops train with the counts
                  - ctf: county feature ctype = the type (1 urban), cell ctype constant in a county, a used county
                    without a type stops
  test_classify   classify on the strata test world (GHS-POP 2010 + an urban / rural GHS-SMOD 2010): county GHS people
                  and DEGURBA class by hand (whole window), strips = one strip, s / t / types / agreement by hand, the
                  guard fails with too few TRAIN counties (tables written, exit 1), --check writes nothing
  test_strata     six strata end to end on the strata world after strata -> strata2 -> strata3: single swaps and the
                  coordinate search replayed by hand on TRAIN tracts (cells re-ordered county x type x group by hand),
                  a county without a type kept at v5.7, combined county sums = census, TEST metrics by hand (all and
                  ctype parts), strata3's sets recomputed (s3_*) = its file; changed TEST observations leave the choice;
                  a changed strata3 number stops
"""
from __future__ import annotations

import copy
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

import joblib  # noqa: E402
import yaml  # noqa: E402

import common as dcommon  # noqa: E402
import county_features  # noqa: E402
import predict  # noqa: E402
import train  # noqa: E402

REPO = T.REPO
sys.path[:0] = [str(REPO / "src" / "validation")]
import county_type as ctm  # noqa: E402
import degurba_boxes as db  # noqa: E402
import external_city_density as ecd  # noqa: E402
import missed_cells as mcm  # noqa: E402
import strata as sm  # noqa: E402
import tract_validate as tv  # noqa: E402
from test_cap_transfer import GJ, H, W  # noqa: E402
from test_external_city_maps import write as write_r  # noqa: E402
from test_external_city_meeting import OUR  # noqa: E402
from test_missed_cells import expect_exit  # noqa: E402
from test_strata import args_for, s2_args, s2_world, s3_world, strata_world, tract_index, tract_sums  # noqa: E402

REF = "396b482"   # the commit before the county_type block (old county_features / train / predict / common)


class real_plots:
    """The real figures module for the validation scripts (test_conus_dasymetric stubs `plots` for the pipeline)."""

    def __enter__(self):
        self.stub = sys.modules.pop("plots", None)
        return self

    def __exit__(self, *exc):
        sys.modules.pop("plots", None)
        if self.stub is not None:
            sys.modules["plots"] = self.stub


def stops(fn, *args, why=""):
    try:
        fn(*args)
    except SystemExit as e:
        assert why in str(e), (why, str(e))
        return str(e)
    raise AssertionError(f"did not stop: {why}")


def by_hand_t(v, s):
    v = np.sort(np.asarray(v, float))
    for x in v:
        if np.mean(v <= x) >= s:
            return x
    raise AssertionError


# ---------------------------------------------------------------- threshold / guard

def test_threshold():
    v = np.array([0.5, 0.1, 0.2, 0.2, 0.3])
    assert ctm.threshold(v, 0.4) == (0.2, 0.6)            # ecdf 0.2 (0.1), 0.6 (0.2): 0.2 = the smallest >= 0.4
    assert ctm.threshold(v, 0.6)[0] == 0.2                # s on a step: that value
    assert ctm.threshold(v, 0.61)[0] == 0.3
    assert ctm.threshold(v, 0.2)[0] == 0.1
    rng = np.random.default_rng(5)
    for _ in range(50):
        x = np.round(rng.random(rng.integers(3, 40)), 1)  # many ties
        s = float(rng.uniform(0.01, 0.99))
        t, reached = ctm.threshold(x, s)
        assert t == by_hand_t(x, s) and reached == np.mean(x <= t) >= s
    assert list(ctm.types_of(v, 0.2)) == ["rural", "urban", "urban", "urban", "rural"]
    for bad in (0.0, 1.0, 1.2):
        assert "no threshold" in expect_exit(ctm.threshold, v, bad)
    ct = pd.DataFrame({"GISJOIN": list("ABCDEFAB"), "year": [1] * 6 + [2] * 2,
                       "type": ["urban", "urban", "rural", "rural", "rural", "urban", "urban", "rural"],
                       "train": [True, True, True, False, True, False, True, True]})
    tc, low = ctm.guard(ct, 2)
    d = {(r.year, r.type): r.train_counties for r in tc.itertuples()}
    assert d == {(1, "urban"): 2, (1, "rural"): 2, (2, "urban"): 1, (2, "rural"): 1}
    assert low == [(2, "urban", 1), (2, "rural", 1)] and ctm.guard(ct, 1)[1] == []
    print("ok threshold: inverted cdf by hand (ties, steps), types <= t urban, guard counts, s outside (0, 1) stops")


# ---------------------------------------------------------------- configs

def test_config():
    eras = {"Y1": {"years": [1], "features": ["bui"]}, "Y2": {"years": [2], "features": ["bui"]}}
    good = {"source": "S", "column": "plural", "threshold_file": "t.csv", "types_file": "c.csv", "mode": "separate",
            "min_train": 3}
    p = Path("x.yaml")
    assert dcommon.check_county_type(None, eras, p) is None
    assert dcommon.check_county_type(good, eras, p)["mode"] == "separate"
    for mut, why in ((lambda s: s.pop("types_file"), "exactly the keys"), (lambda s: s.update(extra=1), "exactly"),
                     (lambda s: s.update(mode="pooled"), "mode must be"), (lambda s: s.update(min_train=0), ">= 1"),
                     (lambda s: s.update(min_train=2.5), ">= 1"), (lambda s: s.update(mode="feature"), "ctype in")):
        s = dict(good)
        mut(s)
        stops(dcommon.check_county_type, s, eras, p, why=why)
    e2 = copy.deepcopy(eras)
    e2["Y1"]["features"].append("ctype")
    stops(dcommon.check_county_type, good, e2, p, why="takes no feature ctype")
    stops(dcommon.check_county_type, None, e2, p, why="needs a `county_type:` block")
    e2["Y2"]["features"].append("ctype")
    assert dcommon.check_county_type({**good, "mode": "feature"}, e2, p)["mode"] == "feature"
    # the real configs
    assert ctm.main(["config"]) == 0
    real = yaml.safe_load((REPO / "configs" / "external_grids.yaml").read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp())
    made = []
    try:
        muts = {"feature": lambda m: m["eras"]["Y1980"]["features"].append("ntl"),
                "mode": lambda m: m["county_type"].update(mode="feature"),
                "min_train": lambda m: m["county_type"].update(min_train=200),
                "source": lambda m: m["county_type"].update(source="Dasy_CONUS_RF_v3_all_nby_pq5"),
                "search": lambda m: m["search"].update(n_iter=30)}
        for k, mut in muts.items():
            m = yaml.safe_load((REPO / "configs" / "conus_rf_v3_all_nby_ct.yaml").read_text(encoding="utf-8"))
            mut(m)
            mp = REPO / "configs" / f"_test_ct_{k}.yaml"     # next to the real configs (relative study_area)
            made.append(mp)
            mp.write_text(yaml.safe_dump(m), encoding="utf-8")
            cfg = copy.deepcopy(real)
            cfg["county_type"]["new_versions"]["ct"]["config"] = str(mp)
            cp = tmp / f"grids_{k}.yaml"
            cp.write_text(yaml.safe_dump(cfg), encoding="utf-8")
            c = ctm.ct_config(cfg)
            probs = ctm.check_new_configs(c)
            assert probs and all("_test_ct_" in q for q in probs), (k, probs)
            assert ctm.main(["config", "--config", str(cp)]) == 1, k
        cfg = copy.deepcopy(real)
        cfg["county_type"]["scores"][1980]["ct"] = "Dasy_CONUS_RF_v3_all_nby_pq5"
        assert "!= Dasy_CONUS_RF_v3_all_nby_ct" in expect_exit(ctm.ct_config, cfg)
        cfg = copy.deepcopy(real)
        cfg["county_type"]["scores"][2010]["v57"] = "x"
        assert "always a candidate" in expect_exit(ctm.ct_config, cfg)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        for mp in made:
            mp.unlink(missing_ok=True)
    print("ok config: check_county_type keys / modes / min_train / ctype rules; real ct / ctf = v5.7 + one change "
          "(CONFIG OK), five mutations reported (exit 1); score label mismatch stops")


# ---------------------------------------------------------------- dasymetric pipeline

def make_world(tmp: Path):
    counties = T.county_table()
    cut, zones = T.make_cutout(tmp, counties)
    rng = np.random.default_rng(11)
    centre = np.hypot(*np.meshgrid(np.arange(T.W) - 30, np.arange(T.H) - 20))
    for y in T.YEARS:
        pl = np.clip(centre / centre.max() + 0.15 * rng.random((T.H, T.W)), 0, 1).astype("float32")
        T.write_tif(cut / "layers" / "PLURAL" / f"{y}_PLURAL.tif", pl, float("nan"))
    split = T.make_split.make_split(counties[["GISJOIN", "fips", "state", "name"]], 0.2, 5, 42)
    split.to_csv(tmp / "split.csv", index=False)
    paths = T.write_configs(tmp, tmp / "split.csv")
    base = yaml.safe_load(paths["blocks"].read_text())
    feats = base["eras"]["Y2010"]["features"]
    ctd = tmp / "ctout"
    cfgs = {}

    def write(version, add=(), block=None, **extra):
        f = feats + list(add)
        c = {**base, "version": version, "eras": {f"Y{y}": {"years": [y], "features": f} for y in T.YEARS}, **extra}
        if "ctype" in add:
            c["feature_groups"] = {**base["feature_groups"], "County type": ["ctype"]}
        if block:
            c["county_type"] = {"source": "plc", "column": "plural", "threshold_file": str(ctd / "threshold.csv"),
                                "types_file": str(ctd / "county_type.csv"), "min_train": 3, **block}
        p = tmp / "configs" / f"{version}.yaml"
        p.write_text(yaml.safe_dump(c))
        cfgs[version] = p
    write("v57")
    write("plc", ["plural"], plural={"layer": "PLURAL", "classes": None},
          feature_groups={**base["feature_groups"], "PLURAL": ["plural"]})
    write("ct", block={"mode": "separate"}, compare_with="v57")
    write("ctf", ["ctype"], block={"mode": "feature"})
    write("ctlow", block={"mode": "separate", "min_train": 1000})
    return cut, zones, split, cfgs, ctd


def write_types(out_root: Path, ctd: Path, flip: str | None = None) -> dict:
    """threshold.csv (t = the median county plural of the 2010 plc features) and county_type.csv for every year."""
    rows = []
    cf = {y: pd.read_csv(out_root / "conus" / "plc" / f"Y{y}" / "features" / "county_features.csv",
                         float_precision="round_trip") for y in T.YEARS}
    t = by_hand_t(cf[2010]["plural"], 0.5)
    for y in T.YEARS:
        c = cf[y][cf[y]["year"] == y]
        typ = np.where(c["plural"] <= t, "urban", "rural")
        rows.append(pd.DataFrame({"GISJOIN": c["GISJOIN"], "year": y, "plural": c["plural"], "type": typ}))
    ct = pd.concat(rows, ignore_index=True)
    if flip:
        ct.loc[ct["GISJOIN"] == flip, "type"] = ct.loc[ct["GISJOIN"] == flip, "type"].map(
            {"urban": "rural", "rural": "urban"})
    ctd.mkdir(parents=True, exist_ok=True)
    ct.to_csv(ctd / "county_type.csv", index=False)
    pd.DataFrame([{"section": "threshold", "name": "t", "value": t}]).to_csv(ctd / "threshold.csv", index=False)
    return {(g, y): v for g, y, v in zip(ct["GISJOIN"], ct["year"], ct["type"])}


def old_code(tmp: Path) -> Path | None:
    d = tmp / "old_src"
    d.mkdir()
    for f in ("county_features.py", "train.py", "predict.py", "common.py", "models.py", "plots.py"):
        r = subprocess.run(["git", "show", f"{REF}:src/dasymetric/{f}"], capture_output=True, text=True, cwd=REPO)
        if r.returncode:
            return None
        (d / f).write_text(r.stdout, encoding="utf-8")
    return d


def run_chain(src: Path, cfg: Path, cutr: list, out_root: Path):
    for step, extra in (("county_features.py", cutr), ("train.py", ["--n-jobs", "1"]), ("predict.py", cutr)):
        r = subprocess.run([sys.executable, str(src / step), "--config", str(cfg), "--out-root", str(out_root),
                            *extra], capture_output=True, text=True, cwd=REPO)
        assert r.returncode == 0, (step, r.stdout[-3000:], r.stderr[-3000:])


def no_times(path: Path) -> dict:
    return {k: v for k, v in json.loads(path.read_text()).items() if not k.endswith("_seconds")}


def check_default(tmp: Path, cfgs: dict, cutr: list):
    old = old_code(tmp)
    assert old is not None, f"git show {REF} failed (needs the repo history)"
    a, b = tmp / "out_old", tmp / "out_new"
    run_chain(old, cfgs["v57"], cutr, a)
    run_chain(REPO / "src" / "dasymetric", cfgs["v57"], cutr, b)
    va, vb = a / "conus" / "v57", b / "conus" / "v57"
    files = ["qa/reallocation_qa.csv"] + [f"predictions/pop_{y}.tif" for y in T.YEARS]
    for y in T.YEARS:
        files += [f"Y{y}/features/county_features.csv"] + [
            f"Y{y}/model/{f}" for f in ("folds.csv", "oof_predictions.csv", "test_predictions.csv", "best_params.json",
                                        "feature_importance.csv")]
        assert no_times(va / f"Y{y}" / "model" / "metrics.json") == no_times(vb / f"Y{y}" / "model" / "metrics.json")
    for f in files:
        assert (va / f).read_bytes() == (vb / f).read_bytes(), f
    sa, sb = pd.read_csv(va / "cv_summary.csv"), pd.read_csv(vb / "cv_summary.csv")
    assert sa.drop(columns="train_seconds").equals(sb.drop(columns="train_seconds"))
    print(f"ok default: no county_type block = the code of {REF} byte for byte ({len(files)} files + metrics + "
          "cv_summary without times)")


def cells_by_hand(cut: Path, cfg: dict, bundle: dict, year: int, types: dict):
    zones, table, grid = dcommon.read_zones(cut, year)
    used = dcommon.county_selection(table, zones, bundle["use_status"], year, cfg["unusable"])
    ids = used["zone_id"].to_numpy()
    mask = dcommon.used_mask(zones, ids)
    X = dcommon.cell_features(cut, year, grid, mask, bundle["features"], None, {})
    z = zones[mask]
    code = {int(r.zone_id): types.get((r.GISJOIN, year)) for r in table.itertuples()}
    tz = np.array([code[int(v)] for v in z], dtype=object)
    yh = np.zeros(len(z))
    for k in ("urban", "rural"):
        s = tz == k
        if s.any():
            yh[s] = bundle["models"][k].predict(X[s])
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
        cut, zones, split, cfgs, ctd = make_world(tmp)
        out_root = tmp / "dasymetric"
        com = ["--out-root", str(out_root)]
        cutr = ["--cutout-root", str(tmp / "cutouts")]
        check_default(tmp, cfgs, cutr)
        for v in ("v57", "plc"):
            county_features.main(["--config", str(cfgs[v])] + cutr + com)
            train.main(["--config", str(cfgs[v]), "--n-jobs", "1"] + com)
        types = write_types(out_root, ctd)
        vd = {v: out_root / "conus" / v for v in cfgs}
        spart = dict(zip(split["GISJOIN"], split["part"]))

        # ct: two models per year
        county_features.main(["--config", str(cfgs["ct"])] + cutr + com)
        train.main(["--config", str(cfgs["ct"]), "--n-jobs", "1"] + com)
        predict.main(["--config", str(cfgs["ct"])] + cutr + com)
        cfg = dcommon.load_config(cfgs["ct"])
        v57f = {y: pd.read_csv(vd["v57"] / f"Y{y}" / "model" / "folds.csv") for y in T.YEARS}
        for y in T.YEARS:
            md = vd["ct"] / f"Y{y}" / "model"
            cf = pd.read_csv(vd["ct"] / f"Y{y}" / "features" / "county_features.csv")
            parts = {}
            for k in ("urban", "rural"):
                o = pd.read_csv(md / f"type_{k}" / "oof_predictions.csv")
                assert {types[(g, y)] for g in o["GISJOIN"]} == {k}, (y, k)
                assert (md / f"type_{k}" / "rf.joblib").exists() and (md / f"type_{k}" / "metrics.json").exists()
                f = pd.read_csv(md / f"type_{k}" / "folds.csv")
                assert f.merge(v57f[y], on="GISJOIN", suffixes=("", "_v57")).eval("fold == fold_v57").all()
                parts[k] = o
            comb = pd.read_csv(md / "oof_predictions.csv")
            byh = pd.concat([parts[k][["GISJOIN", "year", "y", "fold", "oof"]].assign(ctype=k) for k in parts])
            m = comb.merge(byh, on=["GISJOIN", "year"], suffixes=("", "_h"), validate="one_to_one")
            assert len(m) == len(comb) == len(byh) and (m["oof"] == m["oof_h"]).all() and (m["ctype"] == m["ctype_h"]).all()
            trn = cf[cf["GISJOIN"].map(spart).eq("train") & cf["status"].isin(cfg["train_status"])]
            assert set(comb["GISJOIN"]) == set(trn["GISJOIN"])
            met = json.loads((md / "metrics.json").read_text())
            rm = [math.sqrt(((g["y"] - g["oof"]) ** 2).mean()) for _, g in comb.groupby("fold")]
            assert np.isclose(met["cv_rmse_mean"], np.mean(rm), rtol=1e-12)
            r2s = [1 - ((g["y"] - g["oof"]) ** 2).sum() / ((g["y"] - g["y"].mean()) ** 2).sum()
                   for _, g in comb.groupby("fold")]
            assert np.isclose(met["cv_r2_mean"], np.mean(r2s), rtol=1e-9)
            assert set(comb["fold"]) == set(v57f[y]["fold"])
            b = joblib.load(md / "rf.joblib")
            assert b["model"] is None and set(b["models"]) == {"urban", "rural"}
            assert b["county_type"]["types"][y] == {g: t for (g, yy), t in types.items() if yy == y}
            tp = pd.read_csv(md / "test_predictions.csv")
            tst = cf.set_index("GISJOIN").loc[tp["GISJOIN"]]
            for k in ("urban", "rural"):
                s = (tp["ctype"] == k).to_numpy()
                assert s.any() and (tp.loc[s, "GISJOIN"].map(lambda g: types[(g, y)]) == k).all()
                assert np.allclose(tp.loc[s, "y_hat"], b["models"][k].predict(tst.loc[s, b["features"]]), rtol=1e-12)
            got = T.read(vd["ct"] / "predictions" / f"pop_{y}.tif").astype("float64")
            ref, mk = cells_by_hand(cut, cfg, b, y, types)
            assert np.allclose(got[mk], ref[mk], rtol=1e-5, atol=1e-6), y
        qa = pd.read_csv(vd["ct"] / "qa" / "reallocation_qa.csv")
        assert (qa["rel_diff"] < 1e-6).all()
        cs = pd.read_csv(vd["ct"] / "cv_summary.csv")
        assert {"n_counties_urban", "cv_rmse_rural", "v57_cv_rmse"} <= set(cs.columns)
        print("ok ct: type models on their own rows (v5.7's folds), combined OOF = the two files, CV RMSE / R2 by hand, "
              "TEST and every cell by its county's type model, mass preserved")

        # a changed types file stops train and predict; the guard stops train with the counts
        g0 = sorted(g for (g, y) in types if y == 2010)[3]
        write_types(out_root, ctd, flip=g0)
        stops(predict.main, ["--config", str(cfgs["ct"])] + cutr + com, why="differ from")
        stops(train.main, ["--config", str(cfgs["ct"]), "--n-jobs", "1"] + com, why="differ from")
        write_types(out_root, ctd)
        shutil.copytree(vd["ct"] / "Y1960" / "features", vd["ctlow"] / "Y1960" / "features")
        msg = stops(train.main, ["--config", str(cfgs["ctlow"]), "--n-jobs", "1"] + com, why="fewer than 1000")
        assert "'urban'" in msg and "'rural'" in msg
        print("ok ct checks: a changed county_type.csv stops train / predict; min_train 1000 stops with the counts")

        # ctf: one model + the 0 / 1 feature
        county_features.main(["--config", str(cfgs["ctf"])] + cutr + com)
        train.main(["--config", str(cfgs["ctf"]), "--n-jobs", "1"] + com)
        predict.main(["--config", str(cfgs["ctf"])] + cutr + com)
        cfgf = dcommon.load_config(cfgs["ctf"])
        for y in T.YEARS:
            cf = pd.read_csv(vd["ctf"] / f"Y{y}" / "features" / "county_features.csv")
            assert (cf["ctype"] == cf["GISJOIN"].map(lambda g: 1.0 if types[(g, y)] == "urban" else 0.0)).all()
            zz, table, grid = dcommon.read_zones(cut, y)
            used = dcommon.county_selection(table, zz, cfgf["use_status"], y, cfgf["unusable"])
            mask = dcommon.used_mask(zz, used["zone_id"].to_numpy())
            st = dcommon.county_type_setup(cfgf, out_root, f"Y{y}", y, zz, table, used)
            X = dcommon.cell_features(cut, y, grid, mask, ["bui", "ctype"], None, {}, ctype=st)
            lut = dict(zip(table["zone_id"], table["GISJOIN"]))
            want = np.array([1.0 if types[(lut[int(z)], y)] == "urban" else 0.0 for z in zz[mask]])
            assert (X["ctype"].to_numpy() == want).all()
            b = joblib.load(vd["ctf"] / f"Y{y}" / "model" / "rf.joblib")
            assert b["features"][-1] == "ctype" and b.get("models") is None
        assert (pd.read_csv(vd["ctf"] / "qa" / "reallocation_qa.csv")["rel_diff"] < 1e-6).all()
        # a used county without a type stops county_features
        ct = pd.read_csv(ctd / "county_type.csv")
        src = vd["plc"] / "Y2010" / "features" / "county_features.csv"
        keep = src.read_text()
        s = pd.read_csv(src)
        g1 = s["GISJOIN"].iloc[0]
        s.iloc[1:].to_csv(src, index=False)
        ct[ct["GISJOIN"] != g1].to_csv(ctd / "county_type.csv", index=False)
        stops(county_features.main, ["--config", str(cfgs["ctf"]), "--years", "2010"] + cutr + com,
              why="without a county type")
        src.write_text(keep)
        print("ok ctf: county ctype = the type, cell ctype constant per county, mass preserved; a county without a "
              "type stops")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- classify (strata world)

def source_features(w, name="V57PLC", seed=4):
    rng = np.random.default_rng(seed)
    out = {}
    for y in (1980, 2010):
        pl = np.round(rng.random(16), 2)
        pl[5] = pl[3]                                                   # a tie
        d = w["dasym"] / "conus" / name / f"Y{y}" / "features"
        d.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"year": y, "zone_id": range(1, 17), "GISJOIN": GJ, "state": "Alabama",
                      "name": [f"C{i}" for i in range(1, 17)], "status": "ok", "plural": pl}).to_csv(
            d / "county_features.csv", index=False)
        out[y] = pl
    return out


def ct_block(w, out: Path, s3dir: Path | None = None, **over) -> dict:
    b = {"model_config": w["cfg"]["missed_cells"]["model_config"], "base": "V57", "base_label": "v57",
         "source": "V57PLC", "column": "plural", "years": [1980, 2010], "calib_year": 2010, "min_train": 2,
         "out_dir": str(out), "new_versions": {},
         "scores": {1980: {"ct": "V57CT", "ctf": "V57CTF"}, 2010: {"ct": "V57CT", "ctf": "V57CTF", "ntl2": "V57NTL2"}},
         "strata3_scores_year": 2010, "strata3_dir": str(s3dir or out), "max_passes": 5}
    b.update(over)
    return b


def test_classify():
    tmp = Path(tempfile.mkdtemp())
    try:
        w = strata_world(tmp)
        pl = source_features(w)
        from pyproj import Transformer
        from rasterio.transform import from_origin
        tr = Transformer.from_crs(OUR, "ESRI:54009", always_xy=True)
        bx = tr.transform(512_000.0, 1_800_000.0 - 125 * H)[0]             # the county column boundary (x = 512 km)
        cx, cy = tr.transform(512_000.0, 1_800_000.0 - 125 * H)
        xs = cx - 20_000 + 500 + 1000 * np.arange(40)
        codes = np.where(xs[None, :] < bx, 30.0, 11.0) * np.ones((40, 1))
        smod = w["data"] / "smod_ct" / "smod_2010.tif"
        write_r(smod, codes, from_origin(cx - 20_000, cy + 20_000, 1000.0, 1000.0), "ESRI:54009", -200.0)
        cfg = copy.deepcopy(w["cfg"])
        cfg["rural_boxes"]["smod"]["path"] = "smod_ct/smod_{YEAR}.tif"
        out = tmp / "ctout"
        cfg["county_type"] = ct_block(w, out)
        cp = tmp / "grids_ct.yaml"
        cp.write_text(yaml.safe_dump(cfg, sort_keys=False))
        base = ["classify", "--config", str(cp), "--data-root", str(w["data"]), "--dasym-root", str(w["dasym"]),
                "--cutout-root", str(w["cut"]), "--workers", "1"]
        assert ctm.main(base + ["--out-dir", str(out), "--check"]) == 0 and not out.exists()
        assert ctm.main(base + ["--out-dir", str(out)]) == 0
        out1 = tmp / "ctout_one"
        assert ctm.main(base + ["--out-dir", str(out1), "--block-rows", str(H)]) == 0
        ct = pd.read_csv(out / "county_type.csv")
        assert ct.equals(pd.read_csv(out1 / "county_type.csv"))
        th = pd.read_csv(out / "threshold.csv")
        # GHS people and classes by hand (whole window, v5.7 mask cells)
        gt, m = w["gt"], w["mask"][2010]
        rb = db.rb_config(copy.deepcopy(cfg))
        ghs = mcm.product_rows(w["data"] / "ghs" / "ghs_2010.tif", 0, H, gt, OUR, W, 40, 25.0)
        cls = mcm.cell_classes(smod, gt, (H, W), OUR, rb)[0]
        c10 = ct[ct["year"] == 2010].set_index("GISJOIN")
        dg = []
        for z in range(1, 17):
            s = m & (w["zones"] == z)
            tot, urb, rur = ghs[s].sum(), ghs[s & (cls == 2)].sum(), ghs[s & (cls == 0)].sum()
            assert np.isclose(c10.loc[GJ[z - 1], "ghs_pop_2010"], tot, rtol=1e-9)
            k = "city" if urb / tot >= 0.5 else "rural" if rur / tot >= 0.5 else "town_suburb"
            assert c10.loc[GJ[z - 1], "degurba_2010"] == k
            dg.append(k)
        dg = np.array(dg)
        assert set(dg) == {"city", "rural"} and 0 < (dg == "city").sum() < 16   # west urban centre, east rural
        s = np.isin(dg, ["city", "town_suburb"]).mean()
        t = by_hand_t(pl[2010], s)
        tv_ = th[(th["section"] == "threshold")].set_index("name")["value"]
        assert np.isclose(tv_["s"], s) and tv_["t"] == t
        for y in (1980, 2010):
            r = ct[ct["year"] == y]
            assert list(r["type"]) == ["urban" if v <= t else "rural" for v in pl[y]]
        a2 = th[(th["section"] == "agreement") & (th["name"] == "2x2")]
        typ = np.where(pl[2010] <= t, "urban", "rural")
        uu = int(((typ == "urban") & np.isin(dg, ["city", "town_suburb"])).sum())
        assert int(a2[(a2["plural_type"] == "urban") & (a2["degurba_class"] == "city + town_suburb")]["counties"]
                   .iloc[0]) == uu
        agree = th[(th["section"] == "agreement") & (th["name"] == "agreement")]["value"].iloc[0]
        assert np.isclose(agree, (uu + ((typ == "rural") & (dg == "rural")).sum()) / 16)
        assert (th["section"] == "note").sum() == 1
        # the guard: 12 TRAIN counties cannot give >= 7 per type
        cfg["county_type"] = ct_block(w, out, min_train=7)
        cp.write_text(yaml.safe_dump(cfg, sort_keys=False))
        out2 = tmp / "ctout_guard"
        assert ctm.main(base + ["--out-dir", str(out2)]) == 1
        assert (out2 / "county_type.csv").exists()
        tc = pd.read_csv(out2 / "threshold.csv")
        tc = tc[tc["section"] == "train_counts"]
        assert len(tc) == 4 and tc[tc["year"] == 2010]["counties"].sum() == 12
        print("ok classify: GHS people / DEGURBA class by hand, strips = one strip, s / t / types / agreement by hand, "
              "the guard fails with too few TRAIN counties (tables written), --check writes nothing")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- six strata (strata world)

def alloc6(w, y, code_of_zone: dict, choice: dict, scores: dict) -> np.ndarray:
    v, m, zones = w["v57"][y].astype(np.float64), w["mask"][y], w["zones"]
    g = ecd.cell_types(w["bui"][y], w["nby"])
    out = np.where(m, v, 0.0)
    for s, k in choice.items():
        if k == "v57":
            continue
        ti, gi = s // 3, s % 3
        for z in range(1, 17):
            if code_of_zone[z] != ti:
                continue
            sel = m & (zones == z) & (g == gi)
            cap, ss = v[sel].sum(), scores[k][sel].astype(np.float64).sum()
            if ss > 0:
                out[sel] = cap * scores[k][sel] / ss
    return out


def test_strata():
    tmp = Path(tempfile.mkdtemp())
    try:
        w = strata_world(tmp)
        run1, s2o, s3o = tmp / "strata_run", tmp / "s2", tmp / "s3"
        assert sm.main(args_for(w, run1)) == 0
        assert sm.main(s2_args(w, s2_world(tmp, w, run1), s2o)) == 0
        rng = np.random.default_rng(11)
        ntl2 = np.where(w["mask"][2010], w["ntl"] * rng.uniform(0.6, 1.4, (H, W)), 0.0)
        ntl2[(w["zones"] == 2)] = 0.0
        write_r(w["dasym"] / "conus" / "V57NTL2" / "predictions" / "pop_2010.tif",
                np.where(w["mask"][2010], ntl2, -9999.0), w["gt"], OUR, -9999.0)
        cp3 = s3_world(tmp, w, run1, s2o)
        assert sm.main(["strata3", *s2_args(w, cp3, s3o)[1:]]) == 0
        # the new score maps (ct good in 2010 / noisy in 1980, ctf = 0 in county 3)
        import geopandas as gpd
        scores = {2010: {"ntl2": ntl2.astype(np.float32).astype(np.float64)}, 1980: {}}
        tr80 = gpd.read_file(w["tdir"] / "tracts_1980.gpkg")
        good80 = np.zeros((H, W))
        for k, pop in enumerate(tr80["pop"]):
            r0, c0 = (k // 16) * 6, (k % 16) * 6
            good80[r0:r0 + 6, c0:c0 + 6] = pop / 36.0
        good80 = good80 * rng.uniform(0.8, 1.2, (H, W)) + 0.01
        for y, good in ((1980, good80), (2010, w["ntl"] + 0.01)):
            m = w["mask"][y]
            ct_ = good * rng.uniform(0.7, 1.3, (H, W))
            ctf = w["v57"][y] * rng.uniform(0.5, 1.5, (H, W))
            ctf[w["zones"] == 3] = 0.0
            for name, a in (("V57CT", ct_), ("V57CTF", ctf)):
                write_r(w["dasym"] / "conus" / name / "predictions" / f"pop_{y}.tif", np.where(m, a, -9999.0),
                        w["gt"], OUR, -9999.0)
            scores[y]["ct"] = np.where(m, ct_.astype(np.float32), 0.0).astype(np.float64)
            scores[y]["ctf"] = np.where(m, ctf.astype(np.float32), 0.0).astype(np.float64)
        # county types: counties 1-6, 13, 14 urban (13-16 = the TEST counties), the rest rural; 1980: county 16
        # without a type, county 2 rural
        out = tmp / "ctout"
        out.mkdir()
        urb = {1, 2, 3, 4, 5, 6, 13, 14}
        code = {y: {z: (0 if z in urb else 1) for z in range(1, 17)} for y in (1980, 2010)}
        code[1980][2], code[1980][16] = 1, 2
        rows = [{"GISJOIN": GJ[z - 1], "year": y, "type": ("urban", "rural")[c]} for y in (1980, 2010)
                for z, c in code[y].items() if c < 2]
        pd.DataFrame(rows).to_csv(out / "county_type.csv", index=False)
        pd.DataFrame([{"section": "threshold", "name": "t", "value": 0.5}]).to_csv(out / "threshold.csv", index=False)
        cfg = yaml.safe_load(cp3.read_text())
        cfg["county_type"] = ct_block(w, out, s3o)
        cp = tmp / "grids_ct6.yaml"
        cp.write_text(yaml.safe_dump(cfg, sort_keys=False))

        def sargs(c, o):
            return ["strata", "--config", str(c), "--dasym-root", str(w["dasym"]), "--cutout-root", str(w["cut"]),
                    "--tract-dir", str(w["tdir"]), "--hisdac-dir", str(w["hisdac"]), "--workers", "1",
                    "--out-dir", str(o)]
        o1 = tmp / "six"
        assert ctm.main(sargs(cp, o1) + ["--check"]) == 0 and not o1.exists()
        assert ctm.main(sargs(cp, o1)) == 0
        assert sorted(p.name for p in o1.iterdir()) == ["chosen_by_year.csv", "county_type_mdape.png",
                                                        "search_path.csv", "test_metrics.csv"]
        spart = dict(zip(pd.read_csv(w["split"])["GISJOIN"], pd.read_csv(w["split"])["part"]))

        def tracts(y):
            te = pd.read_csv(w["vroot"] / "conus" / "V57" / f"tract_errors_{y}.csv")
            te = te[te["flag"] == "ok"].reset_index(drop=True)
            part = te["zone_gisjoin"].map(spart).to_numpy()
            return te, tract_index(te), te["pop_obs"].to_numpy(float), part == "train", part == "test"

        def md(o, e):
            return tv.metrics(o, e, np.ones(len(o)))["mdape"]

        def est(y, choice):
            _, ks, *_ = tracts(y)
            return tract_sums(alloc6(w, y, code[y], choice, scores[y]), ks, w["mask"][y])

        def train(y, choice):
            _, _, obs, trn, _ = tracts(y)
            return md(obs[trn], est(y, choice)[trn])

        cb = pd.read_csv(o1 / "chosen_by_year.csv")
        sp = pd.read_csv(o1 / "search_path.csv")
        tm = pd.read_csv(o1 / "test_metrics.csv")
        six = list(range(6))
        for y in (1980, 2010):
            cands = ["v57", *scores[y]]
            base = {s: "v57" for s in six}
            single = {s: sm.choose({k: train(y, {**base, s: k}) for k in cands}, "v57", 0.1)[0] for s in six}
            got = cb[(cb["year"] == y) & (cb["set"] == "six_single")]
            assert list(got["score"]) == [single[s] for s in six], (y, list(got["score"]), single)
            cur = dict(single)
            for _, r in sp[(sp["year"] == y) & (sp["selection"] == "search")].iterrows():
                s = ("urban", "rural").index(r["county_type"]) * 3 + sm.GROUPS.index(r["group"])
                assert r["current"] == cur[s]
                res = {k: train(y, {**cur, s: k}) for k in cands}
                assert all(np.isclose(r[f"train_{k}"], v, rtol=1e-6) for k, v in res.items())
                cur[s] = sm.choose(res, r["current"], 0.1)[0]
                assert cur[s] == r["new"]
            assert list(cb[(cb["year"] == y) & (cb["set"] == "six_search")]["score"]) == [cur[s] for s in six]
            comb = alloc6(w, y, code[y], cur, scores[y])
            assert np.allclose([comb[(w["zones"] == z) & w["mask"][y]].sum() for z in range(1, 17)], w["cen"][y],
                               rtol=1e-6)
            if y == 1980:     # county 16 (no type) kept at v5.7
                s16 = (w["zones"] == 16) & w["mask"][y]
                assert np.allclose(comb[s16], w["v57"][y][s16])
            te, ks, obs, trn, tst = tracts(y)
            a = tm[(tm["year"] == y) & (tm["part"] == "all")].set_index("method")
            assert np.isclose(a.loc["six_search", "mdape"], md(obs[tst], est(y, cur)[tst]), rtol=1e-6)
            assert np.isclose(a.loc["full_ct", "mdape"],
                              md(obs[tst], tract_sums(scores[y]["ct"], ks, w["mask"][y])[tst]), rtol=1e-6)
            cty = te["zone_gisjoin"].map({GJ[z - 1]: c for z, c in code[y].items()}).to_numpy()
            for i, k in enumerate(("urban", "rural")):
                r = tm[(tm["year"] == y) & (tm["part"] == f"ctype_{k}") & (tm["method"] == "six_search")].iloc[0]
                sel = tst & (cty == i)
                assert sel.sum() > 0 and r["n"] == sel.sum()
                assert np.isclose(r["mdape"], md(obs[sel], est(y, cur)[sel]), rtol=1e-6)
            if y == 2010:
                assert {"s3_single", "s3_search", "s3_full_pq5", "s3_full_ntl2", "v5.7", "full_ct", "full_ctf",
                        "full_ntl2", "six_single", "six_search"} == set(a.index)
                s3 = pd.read_csv(s3o / "test_metrics.csv")
                for nm, om in (("s3_single", "single"), ("s3_search", "search")):
                    x = tm[(tm["year"] == y) & (tm["method"] == nm)].set_index("part")["mdape"]
                    o = s3[(s3["year"] == y) & (s3["method"] == om)].set_index("part")["mdape"]
                    assert np.allclose(x.loc[o.index], o, rtol=1e-9, equal_nan=True)
            else:
                assert set(a.index) == {"v5.7", "full_ct", "full_ctf", "six_single", "six_search"}
        assert (sp["changed"]).any()
        print("ok strata: six-strata single swaps and search replayed by hand on TRAIN tracts, a county without a type "
              "kept, county sums = census, TEST all / ctype parts by hand, strata3's sets recomputed = its file")

        # TEST tracts' observed people changed -> the same choice (the strata3 check switched off for this run only)
        vroot2 = tmp / "valid2"
        shutil.copytree(w["vroot"], vroot2)
        for y in (1980, 2010):
            f = vroot2 / "conus" / "V57" / f"tract_errors_{y}.csv"
            t = pd.read_csv(f)
            tp = t["zone_gisjoin"].map(spart)
            t.loc[tp == "test", "pop_obs"] = t.loc[tp == "test", "pop_obs"] * 3 + 7
            t.to_csv(f, index=False)
        cfg2 = copy.deepcopy(cfg)
        cfg2["strata"]["tract_errors"] = str(vroot2 / "conus" / "V57" / "tract_errors_{YEAR}.csv")
        cp2 = tmp / "grids_ct6b.yaml"
        cp2.write_text(yaml.safe_dump(cfg2, sort_keys=False))
        keep = ctm.sm.check_reproduced
        ctm.sm.check_reproduced = lambda *a, **k: None
        try:
            o2 = tmp / "six2"
            assert ctm.main(sargs(cp2, o2)) == 0
        finally:
            ctm.sm.check_reproduced = keep
        cb2 = pd.read_csv(o2 / "chosen_by_year.csv")
        assert cb2.equals(cb) and pd.read_csv(o2 / "search_path.csv").equals(sp)
        assert not np.allclose(pd.read_csv(o2 / "test_metrics.csv")["mdape"], tm["mdape"], equal_nan=True)
        # a changed strata3 number stops, nothing written
        bad = tmp / "s3bad"
        shutil.copytree(s3o, bad)
        t = pd.read_csv(bad / "test_metrics.csv")
        t.loc[(t["method"] == "single") & (t["part"] == "all"), "mdape"] += 0.01
        t.to_csv(bad / "test_metrics.csv", index=False)
        cfg3 = copy.deepcopy(cfg)
        cfg3["county_type"]["strata3_dir"] = str(bad)
        cp3b = tmp / "grids_ct6c.yaml"
        cp3b.write_text(yaml.safe_dump(cfg3, sort_keys=False))
        o3 = tmp / "six3"
        assert "not reproduced" in expect_exit(ctm.main, sargs(cp3b, o3))
        assert not o3.exists()
        print("ok strata checks: TEST changes leave the choice and the path; a changed strata3 number stops")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    tests = [test_threshold, test_config, test_pipeline, test_classify, test_strata]
    only = sys.argv[1:]
    for t in tests:
        if only and t.__name__ not in only:
            continue
        if t in (test_classify, test_strata):
            with real_plots():
                t()
        else:
            t()
    print("ALL OK")


if __name__ == "__main__":
    main()
