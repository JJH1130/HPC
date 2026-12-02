"""Synthetic test of src/validation/strata.py (strata: PLURAL area type x cell group; v5.7's people per county stratum,
cells ordered by another model; docs/handoff/strata_request.md):

    python tests/test_strata.py      (needs the hisdac env: rasterio, geopandas, scipy, matplotlib)

  test_breaks       quantile-matched breaks by hand (cells without a SMOD class / PLURAL left out, ties), area types
                    with nodata -> none, confusion matrix
  test_swap         swap inside strata by hand: cap x score / sum, county stratum sums kept, a zero score sum keeps
                    v5.7 (counted); the selection rule: > 0.1 pp only, a tie -> the first score, no candidate -> v57
  test_configs      the four real configs = v5.7's Y2010 + one addition (CONFIG OK); mutations (a feature, a search
                    setting, the plural block, the version name, a missing layer year) are reported
  test_run          end to end on the cap-transfer test world (1980 + 2010; SMOD 2010, PLURAL 1980 / 2010, score maps
                    pq5 / ntl): breaks and strata cells by hand, score v57 everywhere = v5.7 (cells and tract file), a
                    single swap's TRAIN / TEST MdAPE by hand (people move only inside the county x type x group),
                    zero-score county strata kept, chosen = the rule on TRAIN numbers, combined by hand (county sums =
                    census), full models by hand; changing TEST tracts' observed people leaves chosen.csv unchanged;
                    a changed pop_model stops; --check writes nothing
  Strata 2 (docs/handoff/strata2_request.md):
  test_search_unit  coordinate search by hand: two passes in the fixed stratum order, stops when a pass changes
                    nothing, max passes, 0.1 pp not more than, tie -> first, the current choice is the base
  test_transfer_rules  the real 2010 -> 2000 / 2020 mapping by hand (pq5 -> v57, 2020 ntl -> ntlv), strata2 mutations
  test_path_by_year make_cutout path_by_year (NTLV 2020 from Version2), --years 2020 cuts one file; the real layer
  test_search_run   end to end on the strata world (1980 as the "other year"): start reproduced from the strata run,
                    every step of the path replayed by hand on TRAIN tracts, final / transfer (ntl -> fallback) / per
                    year sets by hand, 1980 strata from PLURAL 2010, TEST changes leave the path, a changed strata-run
                    number stops
  (kept years with --files: tests/test_v57all.py test_kept_years)
  Strata 3 (docs/handoff/strata3_ntlv2_request.md):
  test_s3_configs   NTLV2 layer = NTLV's settings (one 2020 source), ntlv2 / pq5ntlv2 = v5.7's eras + one addition
                    (CONFIG OK), config and strata3-block mutations reported / stop, the real transfer with ntlv2
  test_ntlv_pair    ntl_qa.py --pair: identical 2020, V1 vs V2 numbers by hand, a changed NTLV2 2020 cell fails after
                    writing; kept_years_check snapshot of files only
  test_twin         twin features equal after the rename (a changed value -> exit 1); same seed = SAME MODEL, another
                    seed = MODEL DIFFERS
  test_strata3_run  end to end on the strata world (+ a new 2010 score ntl2): 2010 single swaps + search from scratch by
                    hand, strata2 rows recomputed = its file, transfer (fallback) / per year by hand, a changed strata2
                    number (TEST row or set score) stops
"""
from __future__ import annotations

import math
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src" / "validation"))
sys.path.insert(0, str(REPO / "src" / "dasymetric"))
sys.path.insert(0, str(REPO / "tests"))

import yaml  # noqa: E402
from pyproj import Transformer  # noqa: E402
from rasterio.transform import from_origin  # noqa: E402

import degurba_boxes as db  # noqa: E402
import external_city_density as ecd  # noqa: E402
import strata as sm  # noqa: E402
import tract_validate as tv  # noqa: E402
from external_compare import load_config  # noqa: E402
from test_cap_transfer import GJ, H, W, make_world  # noqa: E402
from test_external_city_maps import write  # noqa: E402
from test_external_city_meeting import OUR  # noqa: E402
from test_missed_cells import expect_exit  # noqa: E402

CODES = {30: "uc", 23: "duc", 22: "sduc", 21: "sub", 13: "rc", 12: "ldr", 11: "vldr", 10: "water"}
SCHEME_A = {"urban": [30], "peri_urban": [21, 22, 23], "rural": [11, 12, 13]}


def test_breaks(tmp: Path):
    p = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 0.05, np.nan])
    s = np.array([0, 0, 0, 1, 1, 1, 2, 2, 2, 2, -1, 0])               # 11th: no SMOD class, 12th: no PLURAL
    b = sm.quantile_breaks(p, s)
    assert b["n"] == 10 and np.isclose(b["smod_urban"], 0.3) and np.isclose(b["smod_urban_peri"], 0.6)
    assert np.isclose(b["t1"], 0.3) and np.isclose(b["t2"], 0.6) and np.isclose(b["reached_t1"], 0.3)
    # ties: many 0 values -> share(<= t1) above the target, logged as reached
    b2 = sm.quantile_breaks(np.array([0, 0, 0, 0, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]), np.array([0, 0, 1, 1, 1, 2, 2, 2, 2,
                                                                                               2]))
    assert b2["t1"] == 0 and np.isclose(b2["reached_t1"], 0.4) and np.isclose(b2["t2"], 0.5)
    t = sm.area_types(p, 0.3, 0.6)
    assert list(t) == [0, 0, 0, 1, 1, 1, 2, 2, 2, 2, 0, 3]
    cm = sm.confusion(t, s)
    assert cm.sum() == 10 and np.trace(cm) == 10                    # perfect agreement here
    assert "no break" in expect_exit(sm.quantile_breaks, p, np.where(s >= 0, 2, -1))
    print("ok breaks: quantile matching by hand, ties, types (nodata -> none), confusion")


def test_swap(tmp: Path):
    k = np.array([5, 5, 5, 7, 7, 9, 9])
    v = np.array([1.0, 2.0, 3.0, 4.0, 0.0, 2.0, 2.0])
    s = np.array([0.0, 1.0, 3.0, 1.0, 1.0, 0.0, 0.0])
    new, nz = sm.swap_cells(k, v, s)
    assert np.allclose(new, [0, 1.5, 4.5, 2, 2, 2, 2]) and nz == 1   # key 9: score sum 0 -> kept
    assert np.allclose(np.bincount(k, new), np.bincount(k, v))
    assert sm.choose({"v57": 20.0, "a": 19.9, "b": 19.95}, "v57", 0.1)[0] == "v57"     # 0.1 pp: not more than
    c, best, g = sm.choose({"v57": 20.0, "a": 19.85, "b": 19.85}, "v57", 0.1)
    assert c == "a" and best == "a" and np.isclose(g, 0.15)                             # tie -> the first
    assert sm.choose({"v57": 20.0, "a": 21.0}, "v57", 0.1)[:2] == ("v57", "a")
    assert sm.choose({"v57": 20.0}, "v57", 0.1) == ("v57", "v57", 0.0)
    print("ok swap: cap x score / sum by hand, zero score sum kept, rule > 0.1 pp, tie -> first")


def real_st() -> dict:
    cfg = load_config(REPO / "configs" / "external_grids.yaml")
    st = sm.st_config(cfg)
    sm.s2_config(cfg, st)                                               # the eras of strata2.new_eras
    return st


def test_configs(tmp: Path):
    import os
    old = os.getcwd()
    os.chdir(REPO)
    try:
        st = real_st()
        assert sm.check_new_configs(st) == []
        assert st["years"] == [1940, 1980, 2010] and st["calib_year"] == 2010 and st["min_gain_pp"] == 0.1
        assert list(st["scores"][2010]) == ["pq5", "ntl", "ntlv", "pq5ntl", "pq5ntlv"]
        assert list(st["scores"][1940]) == ["pq5"] == list(st["scores"][1980])
        for k, f in st["new_versions"].items():
            m = yaml.safe_load(Path(f["config"]).read_text(encoding="utf-8"))
            assert m["eras"]["Y2010"]["features"][-len(f["add"]):] == f["add"]
        muts = {
            "feature": lambda m: m["eras"]["Y2010"]["features"].remove("slope"),
            "search": lambda m: m["search"].update(n_iter=30),
            "plural": lambda m: m.__setitem__("plural", {"layer": "PLURAL", "classes": 3, "breaks": "quantile"}),
            "version": lambda m: m.__setitem__("version", "X"),
            "split": lambda m: m.__setitem__("split", "configs/other.csv"),
            "years": lambda m: m.__setitem__("years", [2000, 2010]),
        }
        for name, fn in muts.items():
            st2 = real_st()
            src = Path(st2["new_versions"]["pq5ntlv"]["config"])
            m = yaml.safe_load(src.read_text(encoding="utf-8"))
            fn(m)
            dst = tmp / f"mut_{name}.yaml"
            m["study_area"] = str(REPO / m["study_area"])
            dst.write_text(yaml.safe_dump(m, sort_keys=False))
            st2["new_versions"]["pq5ntlv"]["config"] = str(dst)
            probs = sm.check_new_configs(st2)
            assert probs and all("mut_" in p or "strata.scores" in p for p in probs), (name, probs)
        st2 = real_st()
        st2["new_versions"]["ntl"]["add"] = ["ntl", "bua"]                  # an addition the file does not have
        assert any("eras" in p for p in sm.check_new_configs(st2))
        st2 = real_st()
        st2["years"] = [1930, 2010]                                         # PLURAL has no 1930 layer
        assert any("lacks years" in p for p in sm.check_new_configs(st2))
        # Strata 2: ntl + Y2000, ntlv + Y2000 / Y2020 (= v5.7's era of that year + the feature), Y2010 unchanged
        assert st["extra_eras"] == {"ntl": [2000], "ntlv": [2000, 2020]}
        base = yaml.safe_load(Path(st["model_config"]).read_text(encoding="utf-8"))
        for lab, yrs in st["extra_eras"].items():
            m = yaml.safe_load(Path(st["new_versions"][lab]["config"]).read_text(encoding="utf-8"))
            assert m["years"] == sorted(yrs + [2010])
            for y in yrs + [2010]:
                assert m["eras"][f"Y{y}"]["features"] == base["eras"][f"Y{y}"]["features"] + [lab], (lab, y)
        assert sm.check_new_configs(sm.st_config(load_config(REPO / "configs" / "external_grids.yaml")))  # no eras
        for name, fn in {"y2020 feature": lambda m: m["eras"]["Y2020"]["features"].remove("nby"),
                         "y2020 dropped": lambda m: (m["eras"].pop("Y2020"), m.__setitem__("years", [2000, 2010])),
                         "y2010 changed": lambda m: m["eras"]["Y2010"]["features"].remove("elev")}.items():
            st2 = real_st()
            m = yaml.safe_load(Path(st2["new_versions"]["ntlv"]["config"]).read_text(encoding="utf-8"))
            fn(m)
            m["study_area"] = str(REPO / m["study_area"])
            dst = tmp / f"mut2_{name.replace(' ', '_')}.yaml"
            dst.write_text(yaml.safe_dump(m, sort_keys=False))
            st2["new_versions"]["ntlv"]["config"] = str(dst)
            assert any("eras" in p or "years" in p for p in sm.check_new_configs(st2)), name
        st2 = real_st()
        st2["extra_eras"] = {"ntl": [2000, 2020]}                           # no NTL layer for 2020 (DMSP ends 2013)
        assert any("ntl" in p and "2020" in p for p in sm.check_new_configs(st2))
        assert sm.main(["config"]) == 0
    finally:
        os.chdir(old)
    print("ok configs: real = v5.7 Y2010 + one addition (ntl + Y2000, ntlv + Y2000 / Y2020); mutations reported")


# ---------------------------------------------------------------- end to end

def strata_world(tmp: Path) -> dict:
    w = make_world(tmp)
    rng = np.random.default_rng(7)
    gt, cut = w["gt"], w["cut"] / "conus"
    write(cut / "layers" / "PLURAL" / "1980_PLURAL.tif", rng.random((H, W)), gt, OUR, -1.0)
    pl10 = w["plural"].astype(np.float64).copy()
    pl10[0:3, 0:5] = -1.0                                            # PLURAL nodata on mask cells -> type none
    write(cut / "layers" / "PLURAL" / "2010_PLURAL.tif", pl10, gt, OUR, -1.0)
    # GHS-SMOD 2010, Mollweide 1 km around the window
    cx, cy = 500_000.0 + 125 * W, 1_800_000.0 - 125 * H
    mx, my = Transformer.from_crs(OUR, "ESRI:54009", always_xy=True).transform(cx, cy)
    codes = rng.choice([10, 11, 12, 13, 21, 22, 23, 30, -200], (40, 40),
                       p=[0.05, 0.15, 0.15, 0.1, 0.1, 0.1, 0.1, 0.2, 0.05]).astype(float)
    write(w["data"] / "smod" / "smod_2010.tif", codes, from_origin(mx - 20_000, my + 20_000, 1000.0, 1000.0),
          "ESRI:54009", -200.0)
    # score maps: pq5 1980 (random), ntl 2010 = the tracts' observed people spread over their cells (a good score),
    # 0 in county 1 (its strata keep v5.7)
    import geopandas as gpd
    tr = gpd.read_file(w["tdir"] / "tracts_2010.gpkg")
    good = np.zeros((H, W))
    for k, pop in enumerate(tr["pop"]):
        r0, c0 = (k // 16) * 6, (k % 16) * 6
        good[r0:r0 + 6, c0:c0 + 6] = pop / 36.0
    good = good * rng.uniform(0.8, 1.2, (H, W)) + 0.01
    good[w["zones"] == 1] = 0.0
    ntl = np.where(w["mask"][2010], good, -9999.0)
    write(w["dasym"] / "conus" / "V57NTL" / "predictions" / "pop_2010.tif", ntl, gt, OUR, -9999.0)
    pq80 = np.where(w["mask"][1980], w["v57"][1980] * rng.uniform(0.5, 1.5, (H, W)), -9999.0)
    write(w["dasym"] / "conus" / "V57PQ5" / "predictions" / "pop_1980.tif", pq80, gt, OUR, -9999.0)
    (tmp / "study.yaml").write_text(yaml.safe_dump({"name": "conus", "years": [1980, 2010], "layers": [
        {"name": "PLURAL", "years": [1980, 2010]}]}))
    cfg = dict(w["cfg"])
    cfg["rural_boxes"] = {"years": {2010: ["ghs_pop"]},
                          "smod": {"label": "s", "path": "smod/smod_{YEAR}.tif", "years": [2010], "codes": CODES,
                                   "scheme_a": SCHEME_A}}
    tc = cfg["cap_transfer"]
    cfg["strata"] = {"model_config": cfg["missed_cells"]["model_config"], "base": "V57", "base_label": "v57",
                     "years": [1980, 2010], "calib_year": 2010, "plural_layer": "PLURAL",
                     "scores": {1980: {"pq5": "V57PQ5"}, 2010: {"pq5": "V57PQ5", "ntl": "V57NTL"}},
                     "new_versions": {}, "plural_from": cfg["missed_cells"]["model_config"],
                     "tract_errors": tc["tract_errors"], "split": tc["split"], "exclusions": tc["exclusions"],
                     "county_class": tc["county_class"], "min_gain_pp": 0.1, "mape_min": 10}
    cp = tmp / "grids_strata.yaml"
    cp.write_text(yaml.safe_dump(cfg, sort_keys=False))
    w.update(cp=cp, cfg=cfg, pl={1980: None, 2010: pl10}, ntl=np.where(w["mask"][2010], good, 0.0),
             pq80=np.where(w["mask"][1980], pq80.astype(np.float32), 0.0))
    from rasterio import open as ropen
    with ropen(cut / "layers" / "PLURAL" / "1980_PLURAL.tif") as s:
        w["pl"][1980] = s.read(1).astype(np.float64)
    w["pl"][2010] = np.where(pl10 == -1.0, np.nan, pl10.astype(np.float32).astype(np.float64))
    return w


def args_for(w, out: Path) -> list:
    return ["run", "--config", str(w["cp"]), "--data-root", str(w["data"]), "--dasym-root", str(w["dasym"]),
            "--cutout-root", str(w["cut"]), "--census-dir", str(w["res"]), "--tract-dir", str(w["tdir"]),
            "--hisdac-dir", str(w["hisdac"]), "--workers", "1", "--out-dir", str(out)]


def tract_index(te: pd.DataFrame) -> np.ndarray:
    return te["GISJOIN"].str[3:].astype(int).to_numpy()


def tract_sums(cells: np.ndarray, ks: np.ndarray, mask: np.ndarray) -> np.ndarray:
    x = np.where(mask, cells, 0.0)
    return np.array([x[(k // 16) * 6:(k // 16) * 6 + 6, (k % 16) * 6:(k % 16) * 6 + 6].sum() for k in ks])


def test_run(tmp: Path):
    w = strata_world(tmp)
    out = tmp / "out"
    assert sm.main(args_for(w, out) + ["--check"]) == 0 and not out.exists()
    assert sm.main(args_for(w, out)) == 0
    assert sorted(p.name for p in out.iterdir()) == ["breaks.csv", "chosen.csv", "strata_cells.csv",
                                                     "strata_mdape.png", "stratum_scores.csv", "test_metrics.csv"]
    zones, gt = w["zones"], w["gt"]
    br = pd.read_csv(out / "breaks.csv")
    # breaks by hand (2010 mask cells, SMOD class per cell centre, PLURAL value)
    m10 = w["mask"][2010]
    sm_cls = sm.SMOD_TYPE[db.scheme_a(db.smod_on_cells(w["data"] / "smod" / "smod_2010.tif", gt, (H, W), OUR),
                                      SCHEME_A)]
    p10 = w["pl"][2010]
    ok = m10 & (sm_cls >= 0) & np.isfinite(p10)
    ps = np.sort(p10[ok])
    su, sup = (sm_cls[ok] == 0).mean(), (sm_cls[ok] <= 1).mean()
    t1, t2 = ps[math.ceil(su * ok.sum()) - 1], ps[math.ceil(sup * ok.sum()) - 1]
    b = br[br["section"] == "break"].set_index("name")
    assert np.isclose(b.loc["t1", "value"], t1) and np.isclose(b.loc["t2", "value"], t2), (b, t1, t2)
    assert np.isclose(b.loc["t1", "share"], su) and int(b.loc["t1", "cells"]) == ok.sum()
    ty = {}
    for y in (1980, 2010):
        p = w["pl"][y]
        t = np.full((H, W), 3)
        t[np.isfinite(p) & (p <= t1)] = 0
        t[np.isfinite(p) & (p > t1) & (p <= t2)] = 1
        t[np.isfinite(p) & (p > t2)] = 2
        ty[y] = t
    pt = ty[2010]
    cmh = np.array([[((pt == i) & (sm_cls == j) & m10).sum() for j in range(3)] for i in range(3)])
    conf = br[br["section"] == "confusion"]
    assert conf["cells"].sum() == cmh.sum() and int(conf[(conf["plural_class"] == "urban") &
                                                         (conf["smod_class"] == "rural")]["cells"].iloc[0]) == cmh[0, 2]
    assert np.isclose(br[br["section"] == "agreement"]["value"].iloc[0], np.trace(cmh) / cmh.sum())
    # strata cells by hand
    scl = pd.read_csv(out / "strata_cells.csv")
    for y in (1980, 2010):
        g = ecd.cell_types(w["bui"][y], w["nby"])
        m = w["mask"][y]
        for _, r in scl[scl["year"] == y].iterrows():
            ti, gi = sm.TYPE_NAMES.index(r["area_type"]), sm.GROUPS.index(r["group"])
            sel = m & (ty[y] == ti) & (g == gi)
            assert r["cells"] == sel.sum() and np.isclose(r["people_v57"], w["v57"][y][sel].sum(), rtol=1e-6)
    assert scl[(scl["year"] == 2010) & (scl["area_type"] == "none")]["cells"].sum() == (m10[0:3, 0:5]).sum()
    # a single swap by hand: 2010, urban built, score ntl
    te = pd.read_csv(w["vroot"] / "conus" / "V57" / "tract_errors_2010.csv")
    te = te[te["flag"] == "ok"].reset_index(drop=True)
    ks = tract_index(te)
    split = pd.read_csv(w["split"])
    part = te["zone_gisjoin"].map(dict(zip(split["GISJOIN"], split["part"]))).to_numpy()
    trn, tst = part == "train", part == "test"
    obs = te["pop_obs"].to_numpy(float)
    g10 = ecd.cell_types(w["bui"][2010], w["nby"])
    v = w["v57"][2010]
    base_ts = tract_sums(v, ks, m10)
    assert np.allclose(base_ts, te["pop_model"], rtol=1e-6)

    def swap(cells, score, ti, gi):
        out_ = cells.copy()
        for z in range(1, 17):
            sel = m10 & (zones == z) & (pt == ti) & (g10 == gi)
            cap, ss = v[sel].sum(), score[sel].sum()
            if ss > 0:
                out_[sel] = cap * score[sel] / ss
        return out_

    def md(o, e):
        return tv.metrics(o, e, np.ones(len(o)))["mdape"]

    one = swap(v, w["ntl"], 0, 0)
    assert np.isclose(one[zones == 1].sum(), v[zones == 1].sum())   # people stay in the county ...
    for z in range(1, 17):
        for ti in range(4):
            for gi in range(3):
                sel = m10 & (zones == z) & (pt == ti) & (g10 == gi)
                assert np.isclose(one[sel].sum(), v[sel].sum())        # ... and in each county x type x group
    assert np.allclose(one[(pt != 0) | (g10 != 0)], v[(pt != 0) | (g10 != 0)])   # other strata untouched
    ts = tract_sums(one, ks, m10)
    ss_ = pd.read_csv(out / "stratum_scores.csv")
    r = ss_[(ss_["year"] == 2010) & (ss_["area_type"] == "urban") & (ss_["group"] == "built") &
            (ss_["score"] == "ntl")].iloc[0]
    assert np.isclose(r["train_mdape"], md(obs[trn], ts[trn]), rtol=1e-6)
    assert np.isclose(r["test_d_mdape"], md(obs[tst], ts[tst]) - md(obs[tst], base_ts[tst]), rtol=1e-6, atol=1e-6)
    assert (ss_[(ss_["year"] == 2010) & (ss_["score"] == "ntl") & (ss_["cells"] > 0)]["county_strata_kept_v57"] >= 1
            ).all()                                                  # county 1: ntl = 0 -> kept
    assert set(ss_[ss_["year"] == 1980]["score"]) == {"v57", "pq5"}
    assert set(ss_[ss_["year"] == 2010]["score"]) == {"v57", "pq5", "ntl"}
    # chosen = the rule on the TRAIN numbers
    ch = pd.read_csv(out / "chosen.csv")
    assert len(ch) == 18
    for _, c in ch.iterrows():
        e = ss_[(ss_["year"] == c["year"]) & (ss_["area_type"] == c["area_type"]) & (ss_["group"] == c["group"])]
        d = dict(zip(e["score"], e["train_mdape"]))
        assert sm.choose(d, "v57", 0.1)[0] == c["chosen"] == e[e["chosen"]]["score"].iloc[0]
    assert (ch[ch["year"] == 2010]["chosen"] == "ntl").sum() >= 3      # the good score is chosen somewhere
    # combined by hand
    comb = v.copy()
    for _, c in ch[(ch["year"] == 2010) & (ch["chosen"] != "v57")].iterrows():
        ti, gi = sm.AREA_TYPES.index(c["area_type"]), sm.GROUPS.index(c["group"])
        sc = w["ntl"] if c["chosen"] == "ntl" else w["pq5"]
        comb = swap(comb, sc, ti, gi)
    assert np.allclose([comb[(zones == z) & m10].sum() for z in range(1, 17)], w["cen"][2010], rtol=1e-6)
    tm = pd.read_csv(out / "test_metrics.csv")
    a = tm[(tm["year"] == 2010) & (tm["part"] == "all")].set_index("method")
    assert set(a.index) == {"v5.7", "combined", "full_pq5", "full_ntl"}
    assert np.isclose(a.loc["combined", "mdape"], md(obs[tst], tract_sums(comb, ks, m10)[tst]), rtol=1e-6)
    assert np.isclose(a.loc["full_ntl", "mdape"], md(obs[tst], tract_sums(w["ntl"], ks, m10)[tst]), rtol=1e-6)
    assert np.isclose(a.loc["v5.7", "mdape"], md(obs[tst], obs[tst] * 0 + te["pop_model"].to_numpy()[tst]))
    assert a.loc["v5.7", "n"] == tst.sum() and np.isclose(a.loc["combined", "d_mdape"],
                                                         a.loc["combined", "mdape"] - a.loc["v5.7", "mdape"])
    assert {"all", "dens_0_50", "kept_t070", "excluded_t070", "gap", "no_gap", "city", "rural", "type_urban",
            "type_rural"} <= set(tm["part"]) and not {"train", "test"} & set(tm["part"])
    assert set(tm[tm["year"] == 1980]["method"]) == {"v5.7", "combined", "full_pq5"}
    # TEST tracts' observed people changed -> the same choice
    vroot2 = tmp / "valid2"
    shutil.copytree(w["vroot"], vroot2)
    for y in (1980, 2010):
        f = vroot2 / "conus" / "V57" / f"tract_errors_{y}.csv"
        t = pd.read_csv(f)
        tp = t["zone_gisjoin"].map(dict(zip(split["GISJOIN"], split["part"])))
        t.loc[tp == "test", "pop_obs"] = t.loc[tp == "test", "pop_obs"] * 3 + 7
        t.to_csv(f, index=False)
    cfg2 = dict(w["cfg"])
    cfg2["strata"] = {**w["cfg"]["strata"], "tract_errors": str(vroot2 / "conus" / "V57" / "tract_errors_{YEAR}.csv")}
    cp2 = tmp / "grids2.yaml"
    cp2.write_text(yaml.safe_dump(cfg2, sort_keys=False))
    out2 = tmp / "out2"
    assert sm.main([*args_for(w, out2)[:2], str(cp2), *args_for(w, out2)[3:]]) == 0
    assert pd.read_csv(out2 / "chosen.csv").equals(ch)
    assert not np.allclose(pd.read_csv(out2 / "test_metrics.csv")["mdape"], tm["mdape"], equal_nan=True)
    # a changed pop_model stops, nothing written
    f = vroot2 / "conus" / "V57" / "tract_errors_2010.csv"
    t = pd.read_csv(f)
    t.loc[t["flag"] == "ok", "pop_model"] = t.loc[t["flag"] == "ok", "pop_model"] + 50
    t.to_csv(f, index=False)
    out3 = tmp / "out3"
    assert "v5.7 file" in expect_exit(sm.main, [*args_for(w, out3)[:2], str(cp2), *args_for(w, out3)[3:]])
    assert not out3.exists()
    print("ok run: breaks / strata by hand, v57 = v5.7, a swap by hand inside its strata, chosen by the TRAIN rule, "
          "combined / full by hand, TEST changes leave the choice, a changed pop_model stops")


# ---------------------------------------------------------------- Strata 2: search + other years

def test_search_unit(tmp: Path):
    cands = ["v57", "a", "b"]
    start = {s: "v57" for s in sm.STRATA9}

    def f(ch):   # s0 "a" -1; s1 "b" -0.5; s0 "b" with s1 "b" -2.5 more (needs two passes)
        return 20.0 - (ch[0] == "a") - 0.5 * (ch[1] == "b") - 2.5 * (ch[0] == "b" and ch[1] == "b")

    fin, rows, conv, npass = sm.coordinate_search(start, cands, f, 0.1, 5)
    ch = [(r["pass"], r["step"], r["current"], r["new"]) for r in rows if r["changed"]]
    assert ch == [(1, 1, "v57", "a"), (1, 2, "v57", "b"), (2, 1, "a", "b")], ch
    assert fin == {**start, 0: "b", 1: "b"} and conv and npass == 3 and len(rows) == 27
    r0 = rows[0]                                                         # pass 1, urban built: others at v57
    assert (r0["area_type"], r0["group"]) == ("urban", "built") and r0["train_v57"] == 20 and r0["train_a"] == 19
    r9 = rows[9]                                                         # pass 2, urban built: s1 = b already
    assert r9["train_v57"] == 19.5 and r9["train_a"] == 18.5 and r9["train_b"] == 17.0 and np.isclose(r9["gain_pp"],
                                                                                                         1.5)
    assert [(r["area_type"], r["group"]) for r in rows[:9]] == [(t, g) for t in sm.AREA_TYPES for g in sm.GROUPS]
    fin2, _, conv2, n2 = sm.coordinate_search(start, cands, f, 0.1, 2)  # max passes: stopped with changes
    assert fin2 == fin and not conv2 and n2 == 2
    fin3, _, conv3, n3 = sm.coordinate_search(start, cands, f, 0.1, 1)
    assert fin3 == {**start, 0: "a", 1: "b"} and not conv3 and n3 == 1
    # exactly 0.1 pp is not more than the rule; a tie between scores -> the first
    fin4, rows4, conv4, n4 = sm.coordinate_search(start, cands, lambda ch: 20.0 - 0.1 * (ch[4] == "a"), 0.1, 5)
    assert fin4 == start and conv4 and n4 == 1 and not any(r["changed"] for r in rows4)
    fin5, _, _, _ = sm.coordinate_search(start, cands, lambda ch: 20.0 - 0.5 * (ch[4] != "v57"), 0.1, 5)
    assert fin5 == {**start, 4: "a"}
    # the current choice is the base: a candidate must beat the CURRENT score, not v57
    fin6, rows6, _, _ = sm.coordinate_search({**start, 2: "b"}, cands, lambda ch: 20.0 - 0.15 * (ch[2] == "a") -
                                             0.1 * (ch[2] == "b"), 0.1, 5)
    assert fin6[2] == "b" and rows6[2]["best"] == "a" and np.isclose(rows6[2]["gain_pp"], 0.05)
    print("ok search: two passes by hand (Gauss-Seidel order), converged / max passes, 0.1 pp not more, tie -> first, "
          "base = the current choice")


def test_transfer_rules(tmp: Path):
    cfg = load_config(REPO / "configs" / "external_grids.yaml")
    s2 = sm.s2_config(cfg, sm.st_config(cfg))
    assert s2["years"] == [2000, 2020] and s2["plural_year"] == 2010 and s2["max_passes"] == 5
    assert s2["scores"] == {2000: {"ntl": "Dasy_CONUS_RF_v3_all_nby_ntl", "ntlv": "Dasy_CONUS_RF_v3_all_nby_ntlv"},
                            2020: {"ntlv": "Dasy_CONUS_RF_v3_all_nby_ntlv"}}
    final = {s: "v57" for s in sm.STRATA9}
    final.update({1: "ntl", 2: "ntlv", 3: "pq5", 4: "pq5ntl", 5: "pq5ntlv"})
    want = {2000: ["v57", "ntl", "ntlv", "v57", "ntl", "ntlv"], 2020: ["v57", "ntlv", "ntlv", "v57", "ntlv", "ntlv"]}
    for y, w in want.items():
        tset, rules = sm.transfer_set(final, s2["transfer"], s2["transfer_fallback"], ["v57", *s2["scores"][y]])
        assert [tset[s] for s in range(6)] == w and all(tset[s] == "v57" for s in range(6, 9)), (y, tset)
        assert set(rules) == {"v57", "pq5", "ntl", "ntlv", "pq5ntl", "pq5ntlv"}
    assert "no ntl" in rules["ntl"][1] and "no PLURAL" in rules["pq5ntl"][1] and rules["ntlv"][1] == "same feature"
    assert "no fallback" in expect_exit(sm.transfer_set, final, s2["transfer"], {}, ["v57", "ntlv"])
    # config mutations stop
    for mut, msg in ((lambda c: c["strata2"]["transfer"].pop("pq5"), "transfer keys"),
                     (lambda c: c["strata2"]["scores"][2000].__setitem__("ntl", "X"), "!= the 2010 score"),
                     (lambda c: c["strata2"]["new_eras"].__setitem__("ntl", [2000, 2020]), "needs its era"),
                     (lambda c: c["strata2"]["scores"][2000].__setitem__("v57", "X"), "is the base")):
        c = load_config(REPO / "configs" / "external_grids.yaml")
        mut(c)
        assert msg in expect_exit(sm.s2_config, c, sm.st_config(c)), msg
    print("ok transfer: real mapping 2000 / 2020 by hand (pq5 -> v57, 2020 ntl -> ntlv), no fallback stops; "
          "strata2 config mutations stop")


def test_path_by_year(tmp: Path):
    sys.path.insert(0, str(REPO / "src" / "grid"))
    import make_cutout as mc
    for d, n in (("v1/2000", "a.tif"), ("v1/2010", "b.tif"), ("v2/2020", "c.tif"), ("v1/2020", "old.tif")):
        (tmp / d).mkdir(parents=True)
        (tmp / d / n).write_bytes(b"x")
    cfg = {"years": [2000, 2010, 2020], "layers": [
        {"name": "NTLV", "path": str(tmp / "v1" / "{YEAR}" / "*.tif"), "years": [2000, 2010, 2020],
         "resampling": "nearest", "dtype": "float32", "path_by_year": {2020: str(tmp / "v2" / "{YEAR}" / "*.tif")}}]}
    lay = mc.expand_layers(cfg)[0]
    assert lay["path_by_year"] == {2020: str(tmp / "v2" / "{YEAR}" / "*.tif")}
    assert [mc.resolve(lay, y, tmp).name for y in (2000, 2010, 2020)] == ["a.tif", "b.tif", "c.tif"]
    ins = mc.find_inputs([lay], tmp, [2020])                            # --years 2020: only that file is cut
    assert [(y, p.name) for _, y, p in ins] == [(2020, "c.tif")]
    bad = {**cfg, "layers": [{**cfg["layers"][0], "path_by_year": {1990: "x"}}]}
    assert "path_by_year" in expect_exit(mc.expand_layers, bad)
    real = mc.load_config(REPO / "configs" / "conus_study_area.yaml")
    nt = {x["name"]: x for x in real["layers"]}
    assert nt["NTLV"]["years"] == [2000, 2010, 2020] and set(nt["NTLV"]["path_by_year"]) == {2020}
    assert nt["NTL"]["years"] == [2000, 2010] and not nt["NTL"]["path_by_year"]
    print("ok path_by_year: 2020 from its own pattern, the other years unchanged, --years 2020 cuts one file")


def alloc_by_hand(w, y: int, types: np.ndarray, choice: dict, scores: dict) -> np.ndarray:
    """v5.7 cells with each stratum's people re-ordered by its chosen score, county by county (brute force)."""
    v, m, zones = w["v57"][y].astype(np.float64), w["mask"][y], w["zones"]
    g = ecd.cell_types(w["bui"][y], w["nby"])
    out = np.where(m, v, 0.0)
    for s, k in choice.items():
        if k == "v57":
            continue
        ti, gi = s // sm.NT, s % sm.NT
        for z in range(1, 17):
            sel = m & (zones == z) & (types == ti) & (g == gi)
            cap, ss = v[sel].sum(), scores[k][sel].astype(np.float64).sum()
            if ss > 0:
                out[sel] = cap * scores[k][sel] / ss
    return out


def types_of(pl: np.ndarray, t1: float, t2: float) -> np.ndarray:
    t = np.full(pl.shape, 3)
    f = np.isfinite(pl)
    t[f & (pl <= t1)] = 0
    t[f & (pl > t1) & (pl <= t2)] = 1
    t[f & (pl > t2)] = 2
    return t


def s2_world(tmp: Path, w: dict, start_dir: Path, vroot=None) -> Path:
    cfg = dict(w["cfg"])
    if vroot is not None:
        cfg["strata"] = {**cfg["strata"], "tract_errors": str(vroot / "conus" / "V57" / "tract_errors_{YEAR}.csv")}
    cfg["strata2"] = {"search_year": 2010, "start_dir": str(start_dir), "max_passes": 5, "years": [1980],
                      "scores": {1980: {"pq5": "V57PQ5"}}, "new_eras": {}, "plural_year": 2010,
                      "transfer": {"v57": "v57", "pq5": "pq5", "ntl": "ntl"}, "transfer_fallback": {"ntl": "pq5"},
                      "layer_source": {1980: "test"}}
    cp = tmp / f"grids_s2_{start_dir.name}.yaml"
    cp.write_text(yaml.safe_dump(cfg, sort_keys=False))
    return cp


def s2_args(w, cp: Path, out: Path) -> list:
    return ["search", "--config", str(cp), "--dasym-root", str(w["dasym"]), "--cutout-root", str(w["cut"]),
            "--tract-dir", str(w["tdir"]), "--hisdac-dir", str(w["hisdac"]), "--workers", "1", "--out-dir", str(out)]


def test_search_run(tmp: Path):
    w = strata_world(tmp)
    run1 = tmp / "strata_run"
    assert sm.main(args_for(w, run1)) == 0
    cp = s2_world(tmp, w, run1)
    out = tmp / "s2"
    assert sm.main(s2_args(w, cp, out) + ["--check"]) == 0 and not out.exists()
    assert sm.main(s2_args(w, cp, out)) == 0
    assert sorted(p.name for p in out.iterdir()) == ["chosen_by_year.csv", "final_set.csv", "search_path.csv",
                                                     "strata2_mdape.png", "test_metrics.csv", "transfer_rules.csv"]
    br = pd.read_csv(run1 / "breaks.csv", float_precision="round_trip")
    b = br[br["section"] == "break"].set_index("name")["value"]
    t1, t2 = float(b["t1"]), float(b["t2"])
    pt = types_of(w["pl"][2010], t1, t2)
    scores = {2010: {"pq5": w["pq5"], "ntl": w["ntl"]}, 1980: {"pq5": w["pq80"]}}
    split = pd.read_csv(w["split"])
    spart = dict(zip(split["GISJOIN"], split["part"]))

    def tracts(y):
        te = pd.read_csv(w["vroot"] / "conus" / "V57" / f"tract_errors_{y}.csv")
        te = te[te["flag"] == "ok"].reset_index(drop=True)
        part = te["zone_gisjoin"].map(spart).to_numpy()
        return te, tract_index(te), te["pop_obs"].to_numpy(float), part == "train", part == "test"

    def md(o, e):
        return tv.metrics(o, e, np.ones(len(o)))["mdape"]

    def train_by_hand(y, choice):
        te, ks, obs, trn, _ = tracts(y)
        return md(obs[trn], tract_sums(alloc_by_hand(w, y, pt, choice, scores[y]), ks, w["mask"][y])[trn])

    # 2010: start = the strata run's chosen set, reproduced; then the path replayed by hand
    ch = pd.read_csv(run1 / "chosen.csv")
    ch = ch[ch["year"] == 2010]
    start = {sm.TYPE_NAMES.index(r["area_type"]) * sm.NT + sm.GROUPS.index(r["group"]): r["chosen"]
             for _, r in ch.iterrows()}
    sp = pd.read_csv(out / "search_path.csv")
    p10 = sp[sp["selection"] == "search_2010"]
    cur = dict(start)
    for _, r in p10.iterrows():
        s = sm.TYPE_NAMES.index(r["area_type"]) * sm.NT + sm.GROUPS.index(r["group"])
        assert r["current"] == cur[s]
        res = {k: train_by_hand(2010, {**cur, s: k}) for k in ("v57", "pq5", "ntl")}
        for k, val in res.items():
            assert np.isclose(r[f"train_{k}"], val, rtol=1e-6), (r.to_dict(), k, val)
        assert sm.choose({k: r[f"train_{k}"] for k in res}, cur[s], 0.1)[0] == r["new"]
        cur[s] = r["new"]
    npass = int(p10["pass"].max())
    assert npass <= 5 and not p10[p10["pass"] == npass]["changed"].any() and len(p10) == 9 * npass
    fs = pd.read_csv(out / "final_set.csv")
    assert [fs.iloc[s]["final"] for s in sm.STRATA9] == [cur[s] for s in sm.STRATA9]
    assert [fs.iloc[s]["start"] for s in sm.STRATA9] == [start[s] for s in sm.STRATA9] and fs["converged"].all()
    assert np.isclose(fs["final_train_mdape"].iloc[0], train_by_hand(2010, cur), rtol=1e-6)
    assert fs["final_train_mdape"].iloc[0] <= fs["start_train_mdape"].iloc[0] + 1e-9
    tm = pd.read_csv(out / "test_metrics.csv")
    old = pd.read_csv(run1 / "test_metrics.csv")
    a = tm[(tm["year"] == 2010) & (tm["method"] == "start")].set_index("part")
    o = old[(old["year"] == 2010) & (old["method"] == "combined")].set_index("part")
    assert np.allclose(a.loc[o.index, "mdape"], o["mdape"], rtol=1e-9, equal_nan=True)
    assert set(tm[tm["year"] == 2010]["method"]) == {"v5.7", "start", "search", "full_pq5", "full_ntl"}
    te, ks, obs, trn, tst = tracts(2010)
    sr = tm[(tm["year"] == 2010) & (tm["method"] == "search") & (tm["part"] == "all")].iloc[0]
    assert np.isclose(sr["mdape"], md(obs[tst], tract_sums(alloc_by_hand(w, 2010, pt, cur, scores[2010]), ks,
                                                           w["mask"][2010])[tst]), rtol=1e-6)
    # 1980: area type = PLURAL 2010 with the same breaks; transfer = the final set mapped (ntl -> fallback pq5)
    cb = pd.read_csv(out / "chosen_by_year.csv")
    g80 = ecd.cell_types(w["bui"][1980], w["nby"])
    m80 = w["mask"][1980]
    tr80 = cb[(cb["year"] == 1980) & (cb["set"] == "transfer")]
    for s in sm.STRATA9:
        r = tr80.iloc[s]
        assert r["cells"] == (m80 & (pt == s // sm.NT) & (g80 == s % sm.NT)).sum(), r
        assert r["score"] == {"v57": "v57", "pq5": "pq5", "ntl": "pq5"}[cur[s]]
    p80 = types_of(w["pl"][1980], t1, t2)
    assert any(r["cells"] != (m80 & (p80 == s // sm.NT) & (g80 == s % sm.NT)).sum() for s, (_, r) in
               zip(sm.STRATA9, tr80.iterrows()))                         # PLURAL 1980 would give other strata
    rules = pd.read_csv(out / "transfer_rules.csv").set_index("score_2010")
    assert rules.loc["ntl", "score"] == "pq5" and "no ntl" in rules.loc["ntl", "rule"]
    # 1980 per year: single swaps by hand (TRAIN), then the search from them
    single = {}
    for s in sm.STRATA9:
        res = {k: train_by_hand(1980, {**{t: "v57" for t in sm.STRATA9}, s: k}) for k in ("v57", "pq5")}
        single[s] = sm.choose(res, "v57", 0.1)[0]
    s80 = cb[(cb["year"] == 1980) & (cb["set"] == "per_year_single")]
    assert list(s80["score"]) == [single[s] for s in sm.STRATA9]
    py = cb[(cb["year"] == 1980) & (cb["set"] == "per_year")]
    assert np.isclose(py["set_train_mdape"].iloc[0], train_by_hand(1980, dict(zip(sm.STRATA9, py["score"]))),
                      rtol=1e-6)
    assert set(tm[tm["year"] == 1980]["method"]) == {"v5.7", "transfer", "per_year", "full_pq5"}
    te8, ks8, obs8, _, tst8 = tracts(1980)
    tr_all = tm[(tm["year"] == 1980) & (tm["method"] == "transfer") & (tm["part"] == "all")].iloc[0]
    tset = dict(zip(sm.STRATA9, tr80["score"]))
    assert np.isclose(tr_all["mdape"], md(obs8[tst8], tract_sums(alloc_by_hand(w, 1980, pt, tset, scores[1980]), ks8,
                                                                 m80)[tst8]), rtol=1e-6)
    assert {"all", "gap", "kept_t070", "type_urban", "city"} <= set(tm["part"])
    d0 = tm[tm["method"] == "v5.7"]["d_mdape"]
    assert ((d0 == 0) | d0.isna()).all() and (d0 == 0).any()
    # TEST tracts' observed people changed (strata run redone on them): the same path and sets
    vroot2 = tmp / "valid2"
    shutil.copytree(w["vroot"], vroot2)
    for y in (1980, 2010):
        f = vroot2 / "conus" / "V57" / f"tract_errors_{y}.csv"
        t = pd.read_csv(f)
        t.loc[t["zone_gisjoin"].map(spart) == "test", "pop_obs"] *= 2.5
        t.to_csv(f, index=False)
    cfg2 = dict(w["cfg"])
    cfg2["strata"] = {**w["cfg"]["strata"], "tract_errors": str(vroot2 / "conus" / "V57" / "tract_errors_{YEAR}.csv")}
    cp2 = tmp / "grids2.yaml"
    cp2.write_text(yaml.safe_dump(cfg2, sort_keys=False))
    run2 = tmp / "strata_run2"
    assert sm.main([*args_for(w, run2)[:2], str(cp2), *args_for(w, run2)[3:]]) == 0
    out2 = tmp / "s2b"
    assert sm.main(s2_args(w, s2_world(tmp, w, run2, vroot2), out2)) == 0
    for k in ("search_path", "chosen_by_year", "final_set", "transfer_rules"):
        assert pd.read_csv(out2 / f"{k}.csv").equals(pd.read_csv(out / f"{k}.csv")), k
    assert not np.allclose(pd.read_csv(out2 / "test_metrics.csv")["mdape"], tm["mdape"], equal_nan=True)
    # the strata run's numbers not reproduced -> stop, nothing written
    bad = tmp / "strata_run_bad"
    shutil.copytree(run1, bad)
    t = pd.read_csv(bad / "test_metrics.csv")
    t.loc[(t["method"] == "combined") & (t["part"] == "all"), "mdape"] += 0.01
    t.to_csv(bad / "test_metrics.csv", index=False)
    out3 = tmp / "s2c"
    assert "not reproduced" in expect_exit(sm.main, s2_args(w, s2_world(tmp, w, bad), out3))
    assert not out3.exists()
    print("ok search run: start = the strata run (reproduced), path replayed by hand (TRAIN), final / transfer / per "
          "year by hand, 1980 strata from PLURAL 2010, TEST changes leave the path, a changed run number stops")


# ---------------------------------------------------------------- Strata 3: NTLV Version2 for every year

def real_s3():
    cfg = load_config(REPO / "configs" / "external_grids.yaml")
    st = sm.st_config(cfg)
    s2 = sm.s2_config(cfg, st)
    return cfg, st, s2, sm.s3_config(cfg, st, s2)


def test_s3_configs(tmp: Path):
    import os

    import common
    old = os.getcwd()
    os.chdir(REPO)
    try:
        assert common.LAYER_FEATURES["ntlv2"] == "NTLV2" and common.LAYER_FEATURES["ntlv"] == "NTLV"
        sys.path.insert(0, str(REPO / "src" / "grid"))
        import make_cutout as mc
        lay = {x["name"]: x for x in mc.load_config(REPO / "configs" / "conus_study_area.yaml")["layers"]}
        a, b = lay["NTLV"], lay["NTLV2"]
        assert b["years"] == [2000, 2010, 2020] and "/v2/{YEAR}/" in b["path"] and not b.get("path_by_year")
        assert all(a[k] == b[k] for k in ("resampling", "dtype", "nodata_to"))
        assert a["path_by_year"][2020] == b["path"]                     # NTLV 2020 = NTLV2 2020: one source file
        cfg, st, s2, s3 = real_s3()
        assert sm.s3_check_configs(st, s3) == []
        assert s3["years"] == [2000, 2020] and list(s3["scores"][2010]) == ["pq5", "ntl", "ntlv2", "pq5ntl", "pq5ntlv2"]
        assert s3["scores"][2000] == {"ntl": "Dasy_CONUS_RF_v3_all_nby_ntl", "ntlv2": "Dasy_CONUS_RF_v3_all_nby_ntlv2"}
        assert s3["scores"][2020] == {"ntlv2": "Dasy_CONUS_RF_v3_all_nby_ntlv2"} and s3["new_eras"] == {"ntlv2": [2000, 2020]}
        base = yaml.safe_load(Path(st["model_config"]).read_text(encoding="utf-8"))
        m = yaml.safe_load(Path(s3["new_versions"]["ntlv2"]["config"]).read_text(encoding="utf-8"))
        assert m["years"] == [2000, 2010, 2020]
        for y in (2000, 2010, 2020):
            assert m["eras"][f"Y{y}"]["features"] == base["eras"][f"Y{y}"]["features"] + ["ntlv2"]
        q = yaml.safe_load(Path(s3["new_versions"]["pq5ntlv2"]["config"]).read_text(encoding="utf-8"))
        assert q["eras"] == {"Y2010": {"years": [2010], "features": base["eras"]["Y2010"]["features"] + ["ntlv2",
                                                                                                         "plural"]}}
        # the old ntlv versions next to the new ones: same file apart from the feature / version names
        for new, oldc in (("ntlv2", "configs/conus_rf_v3_all_nby_ntlv.yaml"),
                          ("pq5ntlv2", "configs/conus_rf_v3_all_nby_pq5ntlv.yaml")):
            n = yaml.safe_load(Path(s3["new_versions"][new]["config"]).read_text(encoding="utf-8"))
            o = yaml.safe_load(Path(oldc).read_text(encoding="utf-8"))
            for k in set(n) | set(o):
                if k not in ("version", "eras", "feature_groups"):
                    assert n.get(k) == o.get(k), (new, k)
        muts = {
            "y2000 ntlv": (lambda c: c["eras"]["Y2000"]["features"].__setitem__(-1, "ntlv")),
            "y2020 dropped": (lambda c: (c["eras"].pop("Y2020"), c.__setitem__("years", [2000, 2010]))),
            "search": (lambda c: c["search"].update(n_iter=20)),
            "group": (lambda c: c["feature_groups"].__setitem__("Night lights", ["ntlv"])),
        }
        for name, fn in muts.items():
            _, st2, _, s32 = real_s3()
            c = yaml.safe_load(Path(s32["new_versions"]["ntlv2"]["config"]).read_text(encoding="utf-8"))
            fn(c)
            c["study_area"] = str(REPO / c["study_area"])
            dst = tmp / f"mut3_{name.replace(' ', '_')}.yaml"
            dst.write_text(yaml.safe_dump(c, sort_keys=False))
            s32["new_versions"]["ntlv2"]["config"] = str(dst)
            assert sm.s3_check_configs(st2, s32), name
        _, st2, _, s32 = real_s3()
        c = yaml.safe_load(Path(s32["new_versions"]["pq5ntlv2"]["config"]).read_text(encoding="utf-8"))
        c["plural"]["classes"] = 3
        c["study_area"] = str(REPO / c["study_area"])
        (tmp / "mut3_plural.yaml").write_text(yaml.safe_dump(c, sort_keys=False))
        s32["new_versions"]["pq5ntlv2"]["config"] = str(tmp / "mut3_plural.yaml")
        assert any("plural block" in p for p in sm.s3_check_configs(st2, s32))
        # strata3 block mutations stop
        for mut, msg in ((lambda c: c["strata3"]["scores"][2010].__setitem__("ntl", "X"), "a label names one"),
                         (lambda c: c["strata3"]["transfer"].pop("pq5ntlv2"), "transfer keys"),
                         (lambda c: c["strata3"]["new_eras"].__setitem__("ntlv2", [2000]), "needs its era"),
                         (lambda c: c["strata3"].__setitem__("years", [2000]), "strata3.scores years"),
                         (lambda c: (c["strata3"].__setitem__("years", [2000]), c["strata3"]["scores"].pop(2020)),
                          "must be strata2's"),
                         (lambda c: c["strata3"]["scores"][2000].__setitem__("ntlv2", "Y"), "!= the 2010 score"),
                         (lambda c: c["strata3"].pop("twin"), "strata3.twin missing")):
            c = load_config(REPO / "configs" / "external_grids.yaml")
            mut(c)
            st_ = sm.st_config(c)
            assert msg in expect_exit(sm.s3_config, c, st_, sm.s2_config(c, st_)), msg
        # the real transfer: pq5 -> v57, pq5ntl -> ntl (2020: ntlv2), pq5ntlv2 -> ntlv2
        final = {s: "v57" for s in sm.STRATA9}
        final.update({1: "ntl", 2: "ntlv2", 3: "pq5", 4: "pq5ntl", 5: "pq5ntlv2"})
        want = {2000: ["v57", "ntl", "ntlv2", "v57", "ntl", "ntlv2"],
                2020: ["v57", "ntlv2", "ntlv2", "v57", "ntlv2", "ntlv2"]}
        for y, wnt in want.items():
            tset, rules = sm.transfer_set(final, s3["transfer"], s3["transfer_fallback"], ["v57", *s3["scores"][y]])
            assert [tset[s] for s in range(6)] == wnt and all(tset[s] == "v57" for s in range(6, 9)), (y, tset)
        assert "no ntl" in rules["ntl"][1] and rules["ntlv2"][1] == "same feature"
        assert sm.main(["config"]) == 0
    finally:
        os.chdir(old)
    print("ok strata3 configs: NTLV2 layer = NTLV's settings, ntlv2 / pq5ntlv2 = v5.7 eras + one addition (CONFIG OK), "
          "mutations reported, strata3 block mutations stop, transfer with ntlv2 by hand")


def test_ntlv_pair(tmp: Path):
    """ntl_qa.py --pair: NTLV2 2020 = NTLV 2020 (else a failure after writing), V1 vs V2 numbers by hand; kept_years_check
    snapshot of files only."""
    sys.path.insert(0, str(REPO / "src" / "grid"))
    import ntl_qa
    from scipy.stats import spearmanr
    rng = np.random.default_rng(3)
    h, w_ = 40, 50
    gt = from_origin(1_900_000.0, 2_500_000.0, 250.0, 250.0)              # around Boston in ESRI:102039
    cut = tmp / "cut" / "box"
    zones = np.zeros((h, w_), np.int32)
    zones[2:38, 3:47] = 1 + (np.arange(36)[:, None] // 12) * 4 + (np.arange(44)[None, :] // 11)
    bui = np.where(rng.random((h, w_)) < 0.5, 0.0, rng.uniform(1, 100, (h, w_)))
    lay = {}
    for y in (2000, 2020):
        import rasterio
        zp = cut / "zones" / f"zones_{y}.tif"
        zp.parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(zp, "w", driver="GTiff", width=w_, height=h, count=1, dtype="int32", crs=OUR,
                           transform=gt) as d:
            d.write(zones, 1)
        pd.DataFrame({"zone_id": range(1, 13), "GISJOIN": [f"G{i}" for i in range(1, 13)]}).to_csv(
            cut / "zones" / f"zones_{y}.csv", index=False)
        write(cut / "layers" / "BUI" / f"{y}_BUI.tif", bui, gt, OUR, None)
        a = np.where(rng.random((h, w_)) < 0.3, 0.0, rng.gamma(2.0, 5.0, (h, w_)))
        b = a.copy() if y == 2020 else np.where(rng.random((h, w_)) < 0.2, 0.0, a * rng.uniform(0.5, 2.0, (h, w_)))
        lay[y] = (a, b)
        write(cut / "layers" / "NTLV" / f"{y}_NTLV.tif", a, gt, OUR, None)
        write(cut / "layers" / "NTLV2" / f"{y}_NTLV2.tif", b, gt, OUR, None)
    conf = tmp / "study.yaml"
    conf.write_text(yaml.safe_dump({"name": "box", "years": [2000, 2020], "states": "all", "layers": [
        {"name": "NTLV", "path": "x/{YEAR}/*.tif", "years": [2000, 2020], "resampling": "nearest", "dtype": "float32"},
        {"name": "NTLV2", "path": "y/{YEAR}/*.tif", "years": [2000, 2020], "resampling": "nearest",
         "dtype": "float32"}]}))
    out = tmp / "res" / "ntlv_v1_v2.csv"
    argv = ["--config", str(conf), "--cutout-root", str(tmp / "cut"), "--layer", "NTLV2", "--pair", "NTLV", "NTLV2",
            "--pair-equal-years", "2020", "--pair-out", str(out), "--edge-km", "1"]
    ntl_qa.main(argv)
    t = pd.read_csv(out).set_index("year")
    assert (cut / "qa" / "ntlv_ntlv2_pair.csv").exists() and (cut / "qa" / "ntlv2_qa.csv").exists()
    assert bool(t.loc[2020, "identical"]) and not bool(t.loc[2000, "identical"]) and t.loc[2020, "must_be_identical"]
    a, b = lay[2000]
    m = zones > 0
    x, z = a[m].astype(np.float32).astype(float), b[m].astype(np.float32).astype(float)
    r = t.loc[2000]
    assert np.isclose(r["pearson"], np.corrcoef(x, z)[0, 1]) and np.isclose(r["spearman"], spearmanr(x, z).statistic)
    assert np.isclose(r["total_a"], x.sum()) and np.isclose(r["total_b_over_a"], z.sum() / x.sum())
    b0 = bui[m] == 0
    assert np.isclose(r["lit_bui0_share_b"], (z[b0] > 0).mean()) and r["lit_only_b"] == ((z > 0) & (x <= 0)).sum()
    assert np.isclose(r["pearson_log1p"], np.corrcoef(np.log1p(x), np.log1p(z))[0, 1])
    assert np.isclose(t.loc[2020, "pearson"], 1.0) and t.loc[2020, "max_abs_diff"] == 0
    assert t.loc[2020, "sha256_a"] != "" and len(t.loc[2020, "sha256_b"]) == 64
    # NTLV2 2020 != NTLV 2020 -> a failure (the table still written)
    a2 = lay[2020][0].copy()
    a2[10, 10] += 1.0
    write(cut / "layers" / "NTLV2" / "2020_NTLV2.tif", a2, gt, OUR, None)
    out.unlink()
    msg = expect_exit(ntl_qa.main, argv)
    assert "NTLV2 2020 != NTLV 2020" in msg and out.exists() and not bool(pd.read_csv(out).set_index("year").loc[
        2020, "identical"])
    assert "not all in the pair's years" in expect_exit(ntl_qa.main, argv[:-4] + ["--pair-equal-years", "2010"])
    # kept_years_check: a snapshot of files only; a change -> DIFFERS
    import kept_years_check as kc
    js = tmp / "kept.json"
    f1, f2 = cut / "layers" / "NTLV" / "2000_NTLV.tif", cut / "layers" / "NTLV" / "2020_NTLV.tif"
    assert kc.main(["snapshot", "--json", str(js), "--files", str(f1), str(f2)]) == 0
    assert kc.main(["check", "--json", str(js)]) == 0
    assert "--files alone" in expect_exit(kc.main, ["snapshot", "--json", str(js), "--years", "2000", "--files",
                                                     str(f1)])
    write(f2, a2, gt, OUR, None)
    assert kc.main(["check", "--json", str(js)]) == 1
    print("ok ntlv pair: identical 2020 / V1 vs V2 numbers by hand, a changed 2020 cell fails; files-only snapshot")


def test_twin(tmp: Path):
    """strata.py twin: county features equal after the rename (else exit 1); models: same seed = SAME MODEL, another seed
    = MODEL DIFFERS."""
    import json
    import os

    import joblib
    from sklearn.ensemble import RandomForestRegressor
    rng = np.random.default_rng(5)
    root = tmp / "dasym" / "conus"
    n = 60
    base = pd.DataFrame({"year": 2020, "GISJOIN": [f"G{i:04d}" for i in range(n)], "bui": rng.random(n),
                         "ntlv": rng.random(n), "pop": rng.integers(100, 9999, n).astype(float)})
    base["y"] = np.log(base["pop"])
    mk = {"Dasy_CONUS_RF_v3_all_nby_ntlv": "ntlv", "Dasy_CONUS_RF_v3_all_nby_ntlv2": "ntlv2"}

    def build(seed2: int):
        for v, f in mk.items():
            e = root / v / "Y2020"
            (e / "features").mkdir(parents=True, exist_ok=True)
            (e / "model").mkdir(parents=True, exist_ok=True)
            cf = base.rename(columns={"ntlv": f})
            cf.to_csv(e / "features" / "county_features.csv", index=False)
            seed = seed2 if f == "ntlv2" else 42
            X = cf[["bui", f]]
            m = RandomForestRegressor(n_estimators=20, random_state=seed).fit(X, cf["y"])
            joblib.dump({"model": m, "features": ["bui", f], "version": v}, e / "model" / "rf.joblib")
            (e / "model" / "best_params.json").write_text(json.dumps({"n_estimators": 20}))
            pred = m.predict(X)
            pd.DataFrame({"GISJOIN": cf["GISJOIN"], "y": cf["y"], "y_hat": pred}).to_csv(
                e / "model" / "test_predictions.csv", index=False)
            pd.DataFrame({"GISJOIN": cf["GISJOIN"], "y": cf["y"], "oof": pred}).to_csv(
                e / "model" / "oof_predictions.csv", index=False)
            write(root / v / "predictions" / "pop_2020.tif", np.tile(pred[:50], (4, 1)), from_origin(0, 0, 250, 250),
                  OUR, -9999.0)

    out = tmp / "out"
    args = ["twin", "--dasym-root", str(tmp / "dasym"), "--out-dir", str(out)]
    old = os.getcwd()
    os.chdir(REPO)
    try:
        build(42)
        assert sm.main(args + ["--step", "features"]) == 0
        assert sm.main(args + ["--step", "models"]) == 0
        t = pd.read_csv(out / "twin_2020.csv").set_index("item")
        assert not t.loc["model file sha256", "equal"] and t.loc["fitted model", "equal"] and t.loc["verdict", "equal"]
        assert t.loc["verdict", "note"].startswith("SAME MODEL") and t.loc["pop_2020.tif", "equal"]
        build(7)                                                            # another seed: other trees
        assert sm.main(args + ["--step", "models"]) == 0
        t = pd.read_csv(out / "twin_2020.csv").set_index("item")
        assert not t.loc["fitted model", "equal"] and t.loc["verdict", "note"].startswith("MODEL DIFFERS")
        f = root / "Dasy_CONUS_RF_v3_all_nby_ntlv2" / "Y2020" / "features" / "county_features.csv"
        cf = pd.read_csv(f)
        cf.loc[3, "ntlv2"] += 1e-12
        cf.to_csv(f, index=False)
        assert sm.main(args + ["--step", "features"]) == 1
        assert "twin needs --step" in expect_exit(sm.main, args)
        # same parameters, other trees (here: other targets) -> found in the trees, field by field
        X = base[["bui", "ntlv"]]
        m1 = RandomForestRegressor(n_estimators=5, random_state=1).fit(X, base["y"])
        m2 = RandomForestRegressor(n_estimators=5, random_state=1).fit(X.rename(columns={"ntlv": "ntlv2"}),
                                                                       base["y"] + 0.5)
        same, note = sm.same_fit(m2, m1, {"ntlv": "ntlv2"})
        assert not same and "estimators_" in note, note
        assert sm.same_fit(m1, joblib.load(joblib.dump(m1, tmp / "m1.joblib")[0]), {})[0]   # pickled = same
    finally:
        os.chdir(old)
    print("ok twin: features equal after the rename / a changed value -> exit 1; same seed = SAME MODEL, another seed "
          "= MODEL DIFFERS")


def s3_world(tmp: Path, w: dict, run_dir: Path, s2_dir: Path, name: str = "s3") -> Path:
    cfg = yaml.safe_load(s2_world(tmp, w, run_dir).read_text())
    cfg["strata3"] = {"search_year": 2010, "breaks_dir": str(run_dir), "reference_dir": str(s2_dir), "max_passes": 5,
                      "years": [1980], "scores": {2010: {"pq5": "V57PQ5", "ntl2": "V57NTL2"}, 1980: {"pq5": "V57PQ5"}},
                      "new_versions": {}, "new_eras": {}, "plural_year": 2010,
                      "transfer": {"v57": "v57", "pq5": "pq5", "ntl2": "ntl2"}, "transfer_fallback": {"ntl2": "pq5"},
                      "layer_source": {1980: "t", 2010: "t"},
                      "twin": {"version": "a", "of": "b", "year": 2010, "rename": {}}}
    cp = tmp / f"grids_{name}.yaml"
    cp.write_text(yaml.safe_dump(cfg, sort_keys=False))
    return cp


def test_strata3_run(tmp: Path):
    w = strata_world(tmp)
    run1, s2o = tmp / "strata_run", tmp / "s2"
    assert sm.main(args_for(w, run1)) == 0
    assert sm.main(s2_args(w, s2_world(tmp, w, run1), s2o)) == 0
    # the new candidate: another good score (observed tract people with other noise), 0 in county 2
    rng = np.random.default_rng(11)
    ntl2 = np.where(w["mask"][2010], w["ntl"] * rng.uniform(0.6, 1.4, (H, W)), 0.0)
    ntl2[(w["zones"] == 2)] = 0.0
    write(w["dasym"] / "conus" / "V57NTL2" / "predictions" / "pop_2010.tif",
          np.where(w["mask"][2010], ntl2, -9999.0), w["gt"], OUR, -9999.0)
    ntl2 = ntl2.astype(np.float32)
    cp = s3_world(tmp, w, run1, s2o)
    out = tmp / "s3out"
    s3a = ["strata3", *s2_args(w, cp, out)[1:]]
    assert sm.main(s3a + ["--check"]) == 0 and not out.exists()
    assert sm.main(s3a) == 0
    assert sorted(p.name for p in out.iterdir()) == ["chosen_by_year.csv", "final_set.csv", "search_path.csv",
                                                     "strata3_mdape.png", "test_metrics.csv", "transfer_rules.csv"]
    br = pd.read_csv(run1 / "breaks.csv", float_precision="round_trip")
    b = br[br["section"] == "break"].set_index("name")["value"]
    pt = types_of(w["pl"][2010], float(b["t1"]), float(b["t2"]))
    scores = {2010: {"pq5": w["pq5"], "ntl": w["ntl"], "ntl2": ntl2}, 1980: {"pq5": w["pq80"]}}
    spart = dict(zip(pd.read_csv(w["split"])["GISJOIN"], pd.read_csv(w["split"])["part"]))

    def tracts(y):
        te = pd.read_csv(w["vroot"] / "conus" / "V57" / f"tract_errors_{y}.csv")
        te = te[te["flag"] == "ok"].reset_index(drop=True)
        part = te["zone_gisjoin"].map(spart).to_numpy()
        return tract_index(te), te["pop_obs"].to_numpy(float), part == "train", part == "test"

    def md(o, e):
        return tv.metrics(o, e, np.ones(len(o)))["mdape"]

    def est(y, choice):
        ks, *_ = tracts(y)
        return tract_sums(alloc_by_hand(w, y, pt, choice, scores[y]), ks, w["mask"][y])

    def train(y, choice):
        _, obs, trn, _ = tracts(y)
        return md(obs[trn], est(y, choice)[trn])

    v57 = {s: "v57" for s in sm.STRATA9}
    cb = pd.read_csv(out / "chosen_by_year.csv")
    sp = pd.read_csv(out / "search_path.csv")
    # 2010 from scratch: single swaps from v57 by hand (candidates v57, pq5, ntl2; the strata2 score ntl not offered)
    single = {}
    for s in sm.STRATA9:
        res = {k: train(2010, {**v57, s: k}) for k in ("v57", "pq5", "ntl2")}
        single[s] = sm.choose(res, "v57", 0.1)[0]
    assert list(cb[(cb["year"] == 2010) & (cb["set"] == "single")]["score"]) == [single[s] for s in sm.STRATA9]
    assert "train_ntl" not in sp.columns or sp[sp["selection"] == "single_2010"]["train_ntl"].isna().all()
    assert any(single[s] == "ntl2" for s in sm.STRATA9)
    # then the coordinate search from it, replayed by hand
    cur = dict(single)
    p10 = sp[sp["selection"] == "search_2010"]
    for _, r in p10.iterrows():
        s = sm.TYPE_NAMES.index(r["area_type"]) * sm.NT + sm.GROUPS.index(r["group"])
        assert r["current"] == cur[s]
        res = {k: train(2010, {**cur, s: k}) for k in ("v57", "pq5", "ntl2")}
        assert all(np.isclose(r[f"train_{k}"], vv, rtol=1e-6) for k, vv in res.items())
        cur[s] = sm.choose(res, r["current"], 0.1)[0]
        assert cur[s] == r["new"]
    fs = pd.read_csv(out / "final_set.csv")
    assert list(fs["final"]) == [cur[s] for s in sm.STRATA9] and list(fs["single"]) == [single[s] for s in sm.STRATA9]
    s2final = pd.read_csv(s2o / "final_set.csv")
    assert list(fs["s2_final"]) == list(s2final["final"])
    assert np.isclose(fs["s2_final_train_mdape"].iloc[0], s2final["final_train_mdape"].iloc[0], rtol=1e-9)
    # strata2 reference rows: recomputed = strata2's test_metrics.csv
    tm = pd.read_csv(out / "test_metrics.csv")
    old = pd.read_csv(s2o / "test_metrics.csv")
    for y, pairs in ((2010, {"s2_start": "start", "s2_search": "search", "s2_full_ntl": "full_ntl"}),
                     (1980, {"s2_transfer": "transfer", "s2_per_year": "per_year", "s2_full_pq5": "full_pq5"})):
        for nm, om in pairs.items():
            a = tm[(tm["year"] == y) & (tm["method"] == nm)].set_index("part")["mdape"]
            o = old[(old["year"] == y) & (old["method"] == om)].set_index("part")["mdape"]
            assert np.allclose(a.loc[o.index], o, rtol=1e-9, equal_nan=True), (y, nm)
    assert set(tm[tm["year"] == 2010]["method"]) == {"v5.7", "s2_start", "s2_search", "s2_full_pq5", "s2_full_ntl",
                                                     "single", "search", "full_pq5", "full_ntl2"}
    assert set(tm[tm["year"] == 1980]["method"]) == {"v5.7", "s2_transfer", "s2_per_year", "s2_full_pq5", "transfer",
                                                     "per_year", "full_pq5"}
    _, obs, _, tst = tracts(2010)
    r = tm[(tm["year"] == 2010) & (tm["method"] == "search") & (tm["part"] == "all")].iloc[0]
    assert np.isclose(r["mdape"], md(obs[tst], est(2010, cur)[tst]), rtol=1e-6)
    # 1980: transfer of the final set (ntl2 -> fallback pq5), per year by hand
    tr80 = cb[(cb["year"] == 1980) & (cb["set"] == "transfer")]
    tset = {s: {"v57": "v57", "pq5": "pq5", "ntl2": "pq5"}[cur[s]] for s in sm.STRATA9}
    assert list(tr80["score"]) == [tset[s] for s in sm.STRATA9]
    rules = pd.read_csv(out / "transfer_rules.csv").set_index("score_2010")
    assert rules.loc["ntl2", "score"] == "pq5" and "no ntl2" in rules.loc["ntl2", "rule"]
    s80 = {s: sm.choose({k: train(1980, {**v57, s: k}) for k in ("v57", "pq5")}, "v57", 0.1)[0] for s in sm.STRATA9}
    assert list(cb[(cb["year"] == 1980) & (cb["set"] == "per_year_single")]["score"]) == [s80[s] for s in sm.STRATA9]
    _, obs8, _, tst8 = tracts(1980)
    r = tm[(tm["year"] == 1980) & (tm["method"] == "transfer") & (tm["part"] == "all")].iloc[0]
    assert np.isclose(r["mdape"], md(obs8[tst8], est(1980, tset)[tst8]), rtol=1e-6)
    assert set(cb["set"]) == {"single", "search", "transfer", "per_year_single", "per_year", "s2_start", "s2_search",
                              "s2_transfer", "s2_per_year"}
    # a changed strata2 number stops (TEST row; a set's stratum score), nothing written
    for k, (f, mut) in enumerate((("test_metrics.csv", lambda t: t.__setitem__(
            "mdape", t["mdape"] + np.where((t["method"] == "per_year") & (t["part"] == "all"), 0.01, 0.0))),
                                  ("chosen_by_year.csv", lambda t: t.__setitem__(
            "score", np.where((t["set"] == "search") & (t["score"] == "v57"), "pq5", t["score"]))))):
        bad = tmp / f"s2_bad{k}"
        shutil.copytree(s2o, bad)
        t = pd.read_csv(bad / f)
        mut(t)
        t.to_csv(bad / f, index=False)
        o3 = tmp / f"s3bad{k}"
        assert "not reproduced" in expect_exit(sm.main, ["strata3", *s2_args(w, s3_world(tmp, w, run1, bad, f"b{k}"),
                                                                              o3)[1:]])
        assert not o3.exists()
    print("ok strata3 run: 2010 single swaps + search by hand (fresh, ntl2 candidates), strata2 rows recomputed = its "
          "file, transfer (ntl2 -> fallback) / per year by hand, a changed strata2 number stops")


def main():
    tests = [test_breaks, test_swap, test_configs, test_run, test_search_unit, test_transfer_rules, test_path_by_year,
             test_search_run, test_s3_configs, test_ntlv_pair, test_twin, test_strata3_run]
    only = sys.argv[1:]
    for t in tests:
        if only and t.__name__ not in only:
            continue
        with tempfile.TemporaryDirectory() as d:
            t(Path(d))
    print("ALL OK")


if __name__ == "__main__":
    main()
