"""HISDAC incompleteness features (src/dasymetric/common.py INC_*; src/validation/incompleteness_compare.py).

  - cell values by hand on the synthetic CONUS cutout (+ NOBUILT, BUPR 1940 / 2020, BUI = 0 cells with BUPR > 0):
    nby_share / old_share with zero denominators -> 0, undated_only / bui_missing follow the year; strips = whole
  - county_features: county value = mean of the cell values over the unmasked cells by hand; block_rows 7 = whole
  - no new feature in the config: features / train / predict = the code of REF (git show) byte for byte
  - the real configs: CONFIG OK; mutations (other split, one feature too many, a group missing, wrong version) reported
  - count: counts by hand, strips = whole, the bui_missing rule (drop below 0.1 % in every year, keep otherwise),
    decide prints the inc config of the decision, a decision column differing from the rule stops
  - compare on copies of the tracked v5.7 results + two synthetic candidates: v5.7 rows = v54_nby_comparison.csv,
    d_mdape / tract classes / SHAP share / the CV rule by hand, oracle column, a changed v5.7 number or folds stop
Run: python tests/test_incompleteness.py (hisdac env).
"""
from __future__ import annotations

import io
import json
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import test_conus_dasymetric as T  # noqa: E402  (stubs shap / plots; synthetic cutout + configs)

import yaml  # noqa: E402

import common as dcommon  # noqa: E402
import county_features  # noqa: E402

REPO = T.REPO
sys.path[:0] = [str(REPO / "src" / "validation")]
import incompleteness_compare as ic  # noqa: E402
from test_county_type import no_times, run_chain  # noqa: E402
from test_missed_cells import expect_exit  # noqa: E402

REF = "476696a"   # the commit before the incompleteness features (old county_features / train / predict / common)
NEW = ["nby_share", "undated_only", "bui_missing", "old_share"]


def read(path: Path) -> np.ndarray:
    return T.read(path).astype("float64")


def make_world(tmp: Path):
    counties = T.county_table()
    cut, zones = T.make_cutout(tmp, counties)
    rng = np.random.default_rng(5)
    lay = cut / "layers"
    bupr10 = read(lay / "BUPR" / "2010_BUPR.tif")
    b2020 = (bupr10 + rng.integers(0, 3, bupr10.shape)).astype("int32")
    b2020[10:14, 10:20] = 0                               # zero denominators of old_share (and nby_share with NOBUILT 0)
    b1940 = np.minimum(b2020, rng.integers(0, 3, bupr10.shape)).astype("int32")
    nob = rng.integers(0, 4, bupr10.shape).astype("int32")
    nob[rng.random(nob.shape) < 0.4] = 0
    nob[10:12, 10:20] = 0                                 # rows 10-11: BUPR_2020 + NOBUILT = 0
    T.write_tif(lay / "BUPR" / "2020_BUPR.tif", b2020)
    T.write_tif(lay / "BUPR" / "1940_BUPR.tif", b1940)
    T.write_tif(lay / "NOBUILT" / "NOBUILT.tif", nob)
    for y in T.YEARS:  # dated records without floor area: BUI_Y = 0 where BUPR_Y > 0 on some cells
        bui = read(lay / "BUI" / f"{y}_BUI.tif").astype("int32")
        bupr = read(lay / "BUPR" / f"{y}_BUPR.tif")
        hit = (bupr > 0) & (rng.random(bui.shape) < (0.05 if y == 2010 else 0.0005))
        bui[hit] = 0
        T.write_tif(lay / "BUI" / f"{y}_BUI.tif", bui)
    split = T.make_split.make_split(counties[["GISJOIN", "fips", "state", "name"]], 0.2, 5, 42)
    split.to_csv(tmp / "split.csv", index=False)
    paths = T.write_configs(tmp, tmp / "split.csv")
    base = yaml.safe_load(paths["blocks"].read_text())
    feats = base["eras"]["Y2010"]["features"] + ["nby"]
    groups = {**base["feature_groups"], "Undated records": ["nby"]}
    cfgs = {}
    for v, add in (("v57", []), ("inc", NEW), ("inc_whole", NEW)):
        c = {**base, "version": v, "eras": {f"Y{y}": {"years": [y], "features": feats + add} for y in T.YEARS},
             "feature_groups": {**groups, **{ic.GROUPS[a]: [a] for a in add}}}
        if v == "inc_whole":
            c.pop("block_rows")
        p = tmp / "configs" / f"{v}.yaml"
        p.write_text(yaml.safe_dump(c))
        cfgs[v] = p
    return cut, zones, cfgs


def by_hand(cut: Path, year: int):
    lay = cut / "layers"
    nb, r20, r40 = read(lay / "NOBUILT" / "NOBUILT.tif"), read(lay / "BUPR" / "2020_BUPR.tif"), read(
        lay / "BUPR" / "1940_BUPR.tif")
    bui, bupr = read(lay / "BUI" / f"{year}_BUI.tif"), read(lay / "BUPR" / f"{year}_BUPR.tif")
    ns = np.zeros(nb.shape)
    os_ = np.zeros(nb.shape)
    for i in range(nb.shape[0]):  # an explicit loop, not the vectorised code
        for j in range(nb.shape[1]):
            d = r20[i, j] + nb[i, j]
            ns[i, j] = nb[i, j] / d if d > 0 else 0.0
            os_[i, j] = r40[i, j] / r20[i, j] if r20[i, j] > 0 else 0.0
    return {"nby_share": ns, "undated_only": ((bui == 0) & (nb > 0)).astype(float),
            "bui_missing": ((bupr > 0) & (bui == 0)).astype(float), "old_share": os_}


def test_cells(tmp: Path, cut: Path, cfgs: dict):
    cfg = dcommon.load_config(cfgs["inc"])
    for y in T.YEARS:
        zones, table, grid = dcommon.read_zones(cut, y)
        used = dcommon.county_selection(table, zones, cfg["use_status"], y, cfg["unusable"])
        ids = used["zone_id"].to_numpy()
        mask = dcommon.used_mask(zones, ids)
        X = dcommon.cell_features(cut, y, grid, mask, NEW, None, {})
        h = by_hand(cut, y)
        for f in NEW:
            assert np.array_equal(X[f].to_numpy(), h[f][mask]), (y, f)
        parts = dcommon.strips(zones.shape, 7)
        st = [dcommon.cell_features(cut, y, grid, dcommon.used_mask(zones[r], ids), NEW, r, {})
              for r in parts if dcommon.used_mask(zones[r], ids).any()]
        assert pd.concat(st, ignore_index=True).equals(X), y
        zero = np.zeros(zones.shape, bool)
        zero[10:12, 10:20] = True
        assert (zero & mask).any() and (X["nby_share"].to_numpy()[zero[mask]] == 0).all()
        assert (X["old_share"].to_numpy()[np.pad(np.ones((4, 10), bool), ((10, zones.shape[0] - 14),
                                                                         (10, zones.shape[1] - 20)))[mask]] == 0).all()
        assert X["bui_missing"].sum() > 0 and X["undated_only"].sum() > 0 and X["old_share"].max() <= 1
    assert not np.array_equal(by_hand(cut, 1960)["bui_missing"], by_hand(cut, 2010)["bui_missing"])
    assert np.array_equal(by_hand(cut, 1960)["nby_share"], by_hand(cut, 2010)["nby_share"])
    print("ok cells: nby_share / undated_only / bui_missing / old_share = an explicit loop (zero denominators -> 0); "
          "static ns / os, yearly uo / bm; strips of 7 rows = whole window")


def test_county_means(tmp: Path, cut: Path, cfgs: dict):
    out = tmp / "feat"
    for v in ("inc", "inc_whole"):
        county_features.main(["--config", str(cfgs[v]), "--cutout-root", str(tmp / "cutouts"), "--out-root", str(out)])
    cfg = dcommon.load_config(cfgs["inc"])
    for y in T.YEARS:
        a = pd.read_csv(out / "conus" / "inc" / f"Y{y}" / "features" / "county_features.csv", float_precision="round_trip")
        b = pd.read_csv(out / "conus" / "inc_whole" / f"Y{y}" / "features" / "county_features.csv",
                        float_precision="round_trip")
        assert np.allclose(a[NEW], b[NEW], rtol=1e-12, atol=1e-12) and a["GISJOIN"].equals(b["GISJOIN"])
        zones, _, grid = dcommon.read_zones(cut, y)
        h = by_hand(cut, y)
        wf = read(cut / "layers" / "water_frac" / f"{y}_water_frac.tif")
        bui = read(cut / "layers" / "BUI" / f"{y}_BUI.tif")
        keep = ~((wf >= 1) & (bui == 0))
        for r in a.itertuples():
            m = (zones == r.zone_id) & keep
            for f in NEW:
                assert abs(getattr(r, f) - h[f][m].mean()) < 1e-12, (y, r.GISJOIN, f)
        assert cfg["eras"][f"Y{y}"]["features"][-4:] == NEW
    print("ok county means: each new feature = mean over the unmasked cells by hand; block_rows 7 = whole window")


def test_default(tmp: Path, cfgs: dict):
    d = tmp / "old_src"
    d.mkdir()
    import subprocess
    for f in ("county_features.py", "train.py", "predict.py", "common.py", "models.py", "plots.py"):
        r = subprocess.run(["git", "show", f"{REF}:src/dasymetric/{f}"], capture_output=True, text=True, cwd=REPO)
        assert r.returncode == 0, f"git show {REF} failed (needs the repo history)"
        (d / f).write_text(r.stdout, encoding="utf-8")
    cutr = ["--cutout-root", str(tmp / "cutouts")]
    a, b = tmp / "out_old", tmp / "out_new"
    run_chain(d, cfgs["v57"], cutr, a)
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
    print(f"ok default: a config without the new features = the code of {REF} byte for byte ({len(files)} files + "
          "metrics without times)")


def test_configs(tmp: Path):
    buf = io.StringIO()
    with redirect_stdout(buf):
        assert ic.main(["config"]) == 0
    assert "CONFIG OK" in buf.getvalue(), buf.getvalue()
    v57 = yaml.safe_load(ic.V57_CONFIG.read_text())
    good = yaml.safe_load(ic.CONFIGS["ns"][0].read_text())
    assert ic.config_problems(good, v57, ["nby_share"], ic.VERSION_OF["ns"], ic.YEARS) == []
    inc = yaml.safe_load(ic.CONFIGS["inc_nobm"][0].read_text())
    assert inc["version"] == yaml.safe_load(ic.CONFIGS["inc"][0].read_text())["version"]
    assert "bui_missing" not in str(inc["eras"]) and "BUI missing" not in inc["feature_groups"]
    muts = {
        "split": lambda c: c.update(split="configs/other.csv"),
        "feature": lambda c: c["eras"]["Y1980"]["features"].append("old_share"),
        "group": lambda c: c["feature_groups"].pop("Undated share"),
        "version": lambda c: c.update(version="Dasy_x"),
        "years": lambda c: c.update(years=[1910, 1940, 1980]),
        "search": lambda c: c["search"].update(n_iter=10),
    }
    for k, f in muts.items():
        c = yaml.safe_load(ic.CONFIGS["ns"][0].read_text())
        f(c)
        assert ic.config_problems(c, v57, ["nby_share"], ic.VERSION_OF["ns"], ic.YEARS), k
    print(f"ok configs: the six real configs CONFIG OK; inc_nobm = inc without bui_missing (same version); "
          f"{len(muts)} mutations reported")


def test_count(tmp: Path, cut: Path, cfgs: dict):
    out = tmp / "count"
    ic.main(["count", "--v57-config", str(cfgs["v57"]), "--cutout-root", str(tmp / "cutouts"), "--years", "1960",
             "2010", "--out-dir", str(out)])
    t = pd.read_csv(out / ic.COUNTS)
    ic.main(["count", "--v57-config", str(cfgs["v57"]), "--cutout-root", str(tmp / "cutouts"), "--years", "1960",
             "2010", "--out-dir", str(tmp / "count_whole"), "--block-rows", "1000"])
    assert t.equals(pd.read_csv(tmp / "count_whole" / ic.COUNTS))
    cfg = dcommon.load_config(cfgs["v57"])
    for y in T.YEARS:
        zones, table, _ = dcommon.read_zones(cut, y)
        used = dcommon.county_selection(table, zones, cfg["use_status"], y, cfg["unusable"])
        wf = read(cut / "layers" / "water_frac" / f"{y}_water_frac.tif")
        bui = read(cut / "layers" / "BUI" / f"{y}_BUI.tif")
        bupr = read(cut / "layers" / "BUPR" / f"{y}_BUPR.tif")
        r20 = read(cut / "layers" / "BUPR" / "2020_BUPR.tif")
        nb = read(cut / "layers" / "NOBUILT" / "NOBUILT.tif")
        m = np.isin(zones, used["zone_id"]) & ~((wf >= 1) & (bui == 0))
        h = by_hand(cut, y)
        r = t[t["year"] == y].iloc[0]
        assert r["cells"] == m.sum() and r["cells_bupr_pos"] == (m & (bupr > 0)).sum()
        assert r["bui_missing"] == h["bui_missing"][m].sum() and r["undated_only"] == h["undated_only"][m].sum()
        assert r["nby_share_zero_den"] == (m & (r20 + nb == 0)).sum() and r["old_share_zero_den"] == (m & (r20 == 0)).sum()
        assert abs(r["bui_missing_share_of_bupr"] - h["bui_missing"][m].sum() / (m & (bupr > 0)).sum()) < 1e-15
        assert abs(r["mean_nby_share"] - h["nby_share"][m].mean()) < 1e-12
    assert (t["bui_missing_decision"] == "keep").all()  # 2010: 5 % of the BUPR > 0 cells
    # the rule: drop only when every year is below 0.1 %
    mk = lambda s: pd.DataFrame({"year": [1, 2], "bui_missing_share_of_bupr": s})  # noqa: E731
    assert ic.drop_bui_missing(mk([0.0, 0.00099])) and not ic.drop_bui_missing(mk([0.0, 0.001]))
    assert not ic.drop_bui_missing(mk([0.002, 0.0]))
    buf = io.StringIO()
    with redirect_stdout(buf):
        assert ic.main(["decide", "--out-dir", str(out), "--years", "1960", "2010"]) == 0
    assert "BUI_MISSING keep" in buf.getvalue() and "conus_rf_v3_all_nby_inc.yaml" in buf.getvalue()
    d = t.copy()
    d["bui_missing_share_of_bupr"] = 0.0
    d["bui_missing_decision"] = "drop"
    (tmp / "dec").mkdir()
    d.to_csv(tmp / "dec" / ic.COUNTS, index=False)
    buf = io.StringIO()
    with redirect_stdout(buf):
        assert ic.main(["decide", "--out-dir", str(tmp / "dec"), "--years", "1960", "2010"]) == 0
    assert "BUI_MISSING drop" in buf.getvalue() and "inc_nobm.yaml" in buf.getvalue()
    d["bui_missing_decision"] = "keep"
    d.to_csv(tmp / "dec" / ic.COUNTS, index=False)
    with redirect_stdout(io.StringIO()):
        assert ic.main(["decide", "--out-dir", str(tmp / "dec"), "--years", "1960", "2010"]) == 1
        assert ic.main(["decide", "--out-dir", str(tmp / "dec"), "--years", "1910", "2010"]) == 1
    print("ok count: cells / BUPR > 0 / bui_missing / undated_only / zero denominators / shares by hand; strips = "
          "whole; rule 0.1 % in every year; decide keep -> inc, drop -> inc_nobm; a wrong decision column stops")


# ---------------------------------------------------------------- compare on copies of the tracked v5.7 results

ERA_FILES = ("metrics.json", "folds.csv", "test_predictions.csv", "county_features.csv", "oof_predictions.csv",
             "shap_importance.csv", "feature_importance.csv")
CV_FACTOR = {"ns": {1910: 0.97, 1940: 0.98, 1980: 0.99, 2010: 1.005},   # mean -1.4 %, worst +0.5 % -> kept
             "uo": {1910: 0.95, 1940: 0.95, 1980: 0.95, 2010: 1.02}}    # mean -3.25 %, 2010 +2 % -> not kept


def compare_world(tmp: Path) -> Path:
    root = tmp / "results"
    src_d = REPO / "results" / "dasymetric" / "conus" / ic.BASE
    src_v = REPO / "results" / "validation" / "conus" / ic.BASE
    for var in ("v57", "ns", "uo"):
        v = ic.BASE if var == "v57" else ic.VERSION_OF[var]
        for y in ic.YEARS:
            d = root / "dasymetric" / "conus" / v / f"Y{y}"
            d.mkdir(parents=True)
            for f in ERA_FILES:
                shutil.copy(src_d / f"Y{y}" / f, d / f)
            vd = root / "validation" / "conus" / v
            vd.mkdir(parents=True, exist_ok=True)
            te = pd.read_csv(src_v / f"tract_errors_{y}.csv")
            if var == "v57":
                shutil.copy(src_v / f"tract_errors_{y}.csv", vd / f"tract_errors_{y}.csv")
                continue
            met = json.loads((d / "metrics.json").read_text())
            met["cv_rmse_mean"] *= CV_FACTOR[var][y]
            (d / "metrics.json").write_text(json.dumps(met))
            tp = pd.read_csv(d / "test_predictions.csv")
            tp["y_hat"] = tp["y_hat"] + 0.01 * (1 if var == "ns" else -1)
            tp.to_csv(d / "test_predictions.csv", index=False)
            te["pop_model"] = te["pop_model"] * (1.02 if var == "ns" else 0.97)
            te.to_csv(vd / f"tract_errors_{y}.csv", index=False)
            sh = pd.read_csv(d / "shap_importance.csv")
            f = ic.FEATURE[var]
            sh = pd.concat([sh, pd.DataFrame({"feature": [f], "mean_abs_shap": [0.05]})], ignore_index=True)
            sh.to_csv(d / "shap_importance.csv", index=False)
    return root


def run_compare(tmp: Path, root: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"year": ic.YEARS, "bui_missing_share_of_bupr": [0.0] * 4,
                  "bui_missing_decision": ["drop"] * 4}).to_csv(out / ic.COUNTS, index=False)
    ic.main(["compare", "--results-root", str(root), "--out-dir", str(out)])


def test_compare(tmp: Path):
    root = compare_world(tmp)
    out = tmp / "cmp"
    run_compare(tmp, root, out)
    cmp = pd.read_csv(out / "incompleteness_comparison.csv")
    assert set(cmp["variant"]) == {"v57", "ns", "uo"} and not cmp["oracle"].any()
    br = pd.read_csv(REPO / "results" / "validation" / "conus" / "tract_classes_2020" / "breaks.csv").set_index("name")
    tu, tr = float(br.loc["t_urban", "per_km2"]), float(br.loc["t_rural", "per_km2"])
    excl = set(pd.read_csv(REPO / "results" / "hisdac_uncertainty" / "excluded_counties_t070.csv")["GISJOIN"])
    for y in (1910, 2010):
        te = pd.read_csv(root / "validation" / "conus" / ic.VERSION_OF["ns"] / f"tract_errors_{y}.csv")
        te = te[te["flag"] == "ok"]
        dens = te["pop_obs"] / (te["n_cells"] * 0.0625)
        for s, m in (("test_urban", (te["part"] == "test") & (dens >= tu)),
                     ("test_rural", (te["part"] == "test") & (dens < tr)),
                     ("excluded_t070", te["zone_gisjoin"].isin(excl))):
            o, e = te.loc[m, "pop_obs"].to_numpy(), te.loc[m, "pop_model"].to_numpy()
            p = o > 0
            want = float(np.median(np.abs(e[p] - o[p]) / o[p]) * 100) if p.any() else np.nan
            got = cmp[(cmp["variant"] == "ns") & (cmp["year"] == y) & (cmp["level"] == "tract") & (cmp["set"] == s)]
            assert len(got) == 1 and int(got["n"].iloc[0]) == int(m.sum()), (y, s)
            assert (np.isnan(want) and np.isnan(got["mdape"].iloc[0])) or abs(got["mdape"].iloc[0] - want) < 1e-9
            if p.any():
                assert abs(got["median_pred_obs"].iloc[0] - np.median(e[p] / o[p])) < 1e-12
            base = cmp[(cmp["variant"] == "v57") & (cmp["year"] == y) & (cmp["level"] == "tract") & (cmp["set"] == s)]
            assert (np.isnan(want) or abs(got["d_mdape"].iloc[0] - (want - base["mdape"].iloc[0])) < 1e-9)
    # county MdAPE of ns by hand on 2010 (y_hat + 0.01)
    d = root / "dasymetric" / "conus" / ic.VERSION_OF["ns"] / "Y2010"
    tp = pd.read_csv(d / "test_predictions.csv").merge(pd.read_csv(d / "county_features.csv")[["GISJOIN", "pop", "area_km2"]],
                                                        on="GISJOIN")
    est = np.exp(tp["y_hat"]) * tp["area_km2"]
    want = float(np.median(np.abs(est - tp["pop"]) / tp["pop"]) * 100)
    got = cmp[(cmp["variant"] == "ns") & (cmp["year"] == 2010) & (cmp["level"] == "county") & (cmp["set"] == "test_all")]
    assert abs(got["mdape"].iloc[0] - want) < 1e-9
    # SHAP share
    sh = pd.read_csv(out / "incompleteness_shap.csv")
    r = sh[(sh["variant"] == "ns") & (sh["year"] == 1980) & (sh["feature"] == "nby_share")].iloc[0]
    s = pd.read_csv(d.parent / "Y1980" / "shap_importance.csv")
    assert abs(r["shap_share"] - 0.05 / s["mean_abs_shap"].sum()) < 1e-12
    assert r["shap_rank"] == int((s["mean_abs_shap"] > 0.05).sum()) + 1
    # the CV rule by hand
    rule = pd.read_csv(out / "incompleteness_cv_rule.csv")
    al = rule[rule["year"] == "all"].set_index("variant")
    for var, fac in CV_FACTOR.items():
        rel = np.array([fac[y] - 1 for y in ic.YEARS])
        assert abs(al.loc[var, "mean_rel_change"] - rel.mean()) < 1e-12
        assert abs(al.loc[var, "max_rel_change"] - rel.max()) < 1e-12
    assert al.loc["ns", "status"] == "kept_on_county_cv" and al.loc["uo", "status"] == "not kept"
    assert al.loc["bm", "status"] == "dropped by the count rule" and al.loc["os", "status"] == "not run"
    # a changed v5.7 number stops (tract MdAPE of 1980 all)
    te = root / "validation" / "conus" / ic.BASE / "tract_errors_1980.csv"
    keep = te.read_bytes()
    t = pd.read_csv(te)
    t["pop_model"] = t["pop_model"] * 1.001
    t.to_csv(te, index=False)
    assert "v5.7 tract" in expect_exit(lambda: run_compare(tmp, root, tmp / "cmp2"))
    te.write_bytes(keep)
    # other folds stop
    fp = root / "dasymetric" / "conus" / ic.VERSION_OF["uo"] / "Y1940" / "folds.csv"
    f = pd.read_csv(fp)
    f.loc[0, "fold"] = (f.loc[0, "fold"] + 1) % 5
    f.to_csv(fp, index=False)
    assert "folds" in expect_exit(lambda: run_compare(tmp, root, tmp / "cmp3"))
    print("ok compare: v5.7 rows = v54_nby_comparison.csv; tract classes / sets / d_mdape / county MdAPE / SHAP share "
          "/ CV rule (kept, not kept, dropped, not run) by hand; a changed v5.7 number or other folds stop")


def main():
    tmp = Path(tempfile.mkdtemp())
    try:
        test_configs(tmp)
        cut, _, cfgs = make_world(tmp)
        test_cells(tmp, cut, cfgs)
        test_county_means(tmp, cut, cfgs)
        test_count(tmp, cut, cfgs)
        test_default(tmp, cfgs)
        test_compare(tmp)
        print("ALL OK")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
