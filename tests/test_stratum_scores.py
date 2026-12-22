"""Synthetic test of src/validation/stratum_scores.py (within-stratum scores learned on TRAIN-county tracts;
docs/handoff/stratum_scores_request.md):

    python tests/test_stratum_scores.py      (needs the hisdac env: rasterio, geopandas, scipy, matplotlib)

  test_units   allocation by hand (V x score / county stratum sum, county x stratum sums kept, beta = 0 = v5.7, v57 = 0
               cells keep 0, a group with score sum 0 keeps v5.7); analytic gradient = finite differences (also with a
               sample weight); a planted score (true cell people = V x v57 e^(b z) / sum, tracts summed from it) is
               recovered on TRAIN tracts and the backward path drops a pure-noise feature; changing TEST observations
               leaves the fit and the path unchanged; sampled county sums x 1 / p = the full sums in expectation, the
               fit with p = 1 = the unsampled fit; the 0.5 % rule; backward path by hand; standardisation on the TRAIN
               cells only (sd 0 dropped); the feature lists of the real config + mutations
  test_run     end to end on the strata test world (1980 + 2010) after the strata run + feature layers: config / check,
               one job per year + report; features_used mean / sd by hand on the TRAIN-county cells; the cells rebuilt
               by hand from chosen.csv (beta, mean, sd) -> TEST / TRAIN MdAPE of scores by hand; CV of beta = 0 of the
               first stratum by hand; v5.7 rows = the strata run, strata rows (2010) = its combined set, 1980 = v5.7;
               known counties; a sampled fit (small max_cells) keeps every check; TEST observations changed -> the same
               chosen / path; a changed strata_cells.csv / pop_model number stops; report stops on a missing year
"""
from __future__ import annotations

import json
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

import external_city_density as ecd  # noqa: E402
import strata as sm  # noqa: E402
import stratum_decomp as sdc  # noqa: E402
import stratum_scores as ss  # noqa: E402
import tract_validate as tv  # noqa: E402
from test_cap_transfer import FEATS, GJ, H, W  # noqa: E402
from test_external_city_maps import write  # noqa: E402
from test_external_city_meeting import OUR  # noqa: E402
from test_missed_cells import expect_exit  # noqa: E402
from test_strata import args_for, tract_index  # noqa: E402
from test_stratum_decomp import world as sd_world  # noqa: E402

LU = ["A", "C", "GV", "I", "RC", "RI", "RO", "VL"]


def planted(rng, nc=40, per=60, tsize=6, b=(0.8, -0.5, 0.0), noise=0.05, tract_part=0.0):
    """One stratum: counties of `per` cells, tracts of tsize cells inside a county; true people = V x v e^(b z) /
    county sum; obs = tract sums x lognormal noise. tract_part > 0: z = tract_part x a tract value + the rest x a cell
    value (spatially structured features, as the real ones)."""
    county = np.repeat(np.arange(nc), per)
    n = len(county)
    v = rng.gamma(2.0, 5.0, n)
    trow = np.arange(n) // tsize
    nt = trow.max() + 1
    Z = rng.standard_normal((n, 3))
    if tract_part:
        Z = tract_part * rng.standard_normal((nt, 3))[trow] + np.sqrt(1 - tract_part ** 2) * Z
    V = np.bincount(county, weights=v) * rng.uniform(0.9, 1.1, nc)
    sc = v * np.exp(Z @ np.asarray(b))
    true = V[county] * sc / np.bincount(county, weights=sc)[county]
    obs = np.bincount(trow, weights=true) * np.exp(noise * rng.standard_normal(nt))
    tcounty = county[::tsize]
    return county, v, Z, V, trow, obs, tcounty


def test_units(tmp: Path):
    rng = np.random.default_rng(5)
    # allocation by hand
    county = np.array([2, 0, 2, 0, 0, 5, 5])
    v = np.array([1.0, 2.0, 3.0, 0.0, 4.0, 0.0, 0.0])
    V = np.zeros(6)
    V[[0, 2, 5]] = [6.0, 4.0, 0.0]
    trow = np.array([0, 0, 1, -1, 1, 1, -1])
    D = ss.make_data(county, v, None, trow, V)
    lin_in = np.array([0.3, -0.2, 0.1, 1.0, 0.5, 0.0, 0.0])
    a = np.empty(7)
    a[D["order"]] = ss.alloc_lin(D, lin_in[D["order"]])[0]
    e = v * np.exp(lin_in)
    want = np.zeros(7)
    for c in (0, 2):
        m = county == c
        want[m] = V[c] * e[m] / e[m].sum()
    assert np.allclose(a, want) and a[3] == 0.0 and a[5] == 0.0             # v57 = 0 keeps 0; score sum 0 -> v
    assert np.allclose([a[county == c].sum() for c in (0, 2)], [6.0, 4.0])
    a0 = np.empty(7)
    a0[D["order"]] = ss.alloc_lin(D, np.zeros(7))[0]
    D2 = ss.make_data(county, v, None, trow, np.bincount(county, weights=v, minlength=6))
    a2 = np.empty(7)
    a2[D2["order"]] = ss.alloc_lin(D2, np.zeros(7))[0]
    assert np.allclose(a2, v, rtol=1e-12)                                      # beta = 0 with V = sum v -> v5.7
    assert np.allclose(ss.tract_sums(D2, ss.alloc_lin(D2, np.zeros(7))[0], 2), [3.0, 7.0])
    # analytic gradient = finite differences (sample weight 2 included)
    county, vv, Z, Vc, tr_, obs, tcounty = planted(rng, nc=8, per=30)
    nt = len(obs)
    A = rng.uniform(0, 50, nt)
    T = rng.random(nt) < 0.7
    for w in (1.0, 2.0):
        Dg = ss.make_data(county, vv, Z, tr_, Vc, w)
        rel = ss.fd_check(Dg, A, np.log(obs), T, 0.3)
        assert rel < 1e-6, rel
    # planted score recovered on TRAIN tracts; the noise feature dropped by the backward path
    county, vv, Z, Vc, tr_, obs, tcounty = planted(rng)
    nt = len(obs)
    lobs = np.log(obs)
    A = np.zeros(nt)
    train = tcounty < 30
    tfold = np.where(train, tcounty % 5, -1)
    Dp = ss.make_data(county, vv, Z, tr_, Vc)
    b, info = ss.fit_beta(Dp, A, lobs, train, np.ones(3, bool), 1e-4, 5.0)
    assert np.allclose(b, [0.8, -0.5, 0.0], atol=0.08), b
    assert info["n_tracts"] == train.sum()
    feats = ["z0", "z1", "z2"]

    def cv_maker(lob):
        def cv_of(subsets):
            out = []
            for sub in subsets:
                free = np.isin(feats, sub)
                r = []
                for f in range(5):
                    bb, _ = ss.fit_beta(Dp, A, lob, train & (tfold != f), free, 1e-4, 5.0)
                    r.append(ss.ln_rmse(Dp, bb, A, lob, train & (tfold == f)))
                out.append(float(np.mean(r)))
            return out
        return cv_of

    kept, cv_full, cv_kept, path = ss.backward(feats, cv_maker(lobs))
    assert kept == ["z0", "z1"], (kept, path)
    assert cv_kept < cv_full and path[0]["cv"] == cv_full
    # TEST observations changed -> the same fit and path
    lobs2 = lobs.copy()
    lobs2[~train] += rng.normal(0, 1, (~train).sum())
    b2, _ = ss.fit_beta(Dp, A, lobs2, train, np.ones(3, bool), 1e-4, 5.0)
    assert np.array_equal(b, b2)
    kept2, _, _, path2 = ss.backward(feats, cv_maker(lobs2))
    assert kept2 == kept and [r["cv"] for r in path2] == [r["cv"] for r in path]
    # sampled county sums x 1 / p = the full sums in expectation (Horvitz-Thompson); p = 1 = the unsampled fit
    p = 0.3
    full = np.bincount(county, weights=vv)
    est = np.mean([np.bincount(county, weights=vv * (np.random.default_rng(k).random(len(vv)) < p), minlength=40) / p
                   for k in range(3000)], axis=0)
    assert np.allclose(est, full, rtol=0.02), np.abs(est / full - 1).max()
    keep = np.random.default_rng(0).random(len(vv)) < 1.0
    Ds = ss.make_data(county[keep], vv[keep], Z[keep], tr_[keep], Vc, 1.0 / 1.0)
    bs, _ = ss.fit_beta(Ds, A, lobs, train, np.ones(3, bool), 1e-4, 5.0)
    assert np.array_equal(bs, b)
    # a sampled fit (rate 0.5, tracts of 60 cells, structured features) still recovers the planted score
    cL, vL, ZL, VL, tL, oL, tcL = planted(rng, nc=40, per=480, tsize=60, tract_part=0.8)
    trL = tcL < 30
    keep = np.random.default_rng(0).random(len(vL)) < 0.5
    Ds = ss.make_data(cL[keep], vL[keep], ZL[keep], tL[keep], VL, 2.0)
    bs, info = ss.fit_beta(Ds, np.zeros(len(oL)), np.log(oL), trL, np.ones(3, bool), 1e-4, 5.0)
    assert np.allclose(bs, [0.8, -0.5, 0.0], atol=0.1), bs
    # the 0.5 % rule
    assert ss.keep_rule(1.0, 0.995, 0.005) and not ss.keep_rule(1.0, 0.9951, 0.005)
    assert not ss.keep_rule(1.0, np.nan, 0.005) and not ss.keep_rule(np.nan, 0.5, 0.005)
    # backward path by hand on a lookup table
    tab = {"a b c": 1.0, "b c": 0.9, "a c": 0.95, "a b": 1.1, "c": 0.92, "b": 0.85}
    kept, full_, kcv, path = ss.backward(["a", "b", "c"], lambda subs: [tab[" ".join(s)] for s in subs])
    assert kept == ["b"] and full_ == 1.0 and kcv == 0.85
    assert [(r["step"], r["removed"], r["accepted"]) for r in path] == [
        (0, "", True), (1, "a", True), (1, "b", False), (1, "c", False), (2, "b", False), (2, "c", True)]
    tab["b"] = 0.95                                                            # no removal lowers it: stop at b c
    kept, _, kcv, _ = ss.backward(["a", "b", "c"], lambda subs: [tab[" ".join(s)] for s in subs])
    assert kept == ["b", "c"] and kcv == 0.9
    # standardisation on the TRAIN cells only; sd 0 dropped
    raw = {"x": np.array([1.0, 3.0, 100.0, -2.0], np.float32), "k": np.array([5.0, 5.0, 9.0, 1.0], np.float32)}
    trn = np.array([True, True, False, True])
    used, mean, sd, dropped = ss.standardise(raw, ["x", "k"], np.array([True, True, False, False]))
    sl = np.sign([1.0, 3.0]) * np.log1p([1.0, 3.0])
    assert used == ["x"] and dropped == ["k"] and np.isclose(mean["x"], sl.mean()) and np.isclose(sd["x"], sl.std())
    used, mean, sd, _ = ss.standardise(raw, ["x", "k"], trn)
    sl = np.sign([1.0, 3.0, -2.0]) * np.log1p([1.0, 3.0, 2.0])
    assert used == ["x", "k"] and np.isclose(mean["x"], sl.mean())
    Zs = ss.zmat(raw, used, np.array([2, 0]), mean, sd)
    assert np.isclose(Zs[0, 0], (np.log1p(100.0) - mean["x"]) / sd["x"])
    # feature lists: the real config passes, mutations are reported
    cfg = yaml.safe_load((REPO / "configs" / "external_grids.yaml").read_text(encoding="utf-8"))
    blk = ss.ss_config({"stratum_scores": json.loads(json.dumps(cfg["stratum_scores"]))})
    mc = REPO / cfg["strata"]["model_config"]
    assert ss.feature_problems(blk, mc) == []
    for y, mut in ((2010, lambda f: f[1:] + f[:1]), (1980, lambda f: [x for x in f if x != "plural"]),
                   (2010, lambda f: f + ["ghs"]), (1940, lambda f: f + ["bui"])):
        b2 = json.loads(json.dumps(blk))
        b2["features"] = {int(k): v for k, v in b2["features"].items()}
        b2["years"] = blk["years"]
        b2["features"][y] = mut(list(blk["features"][y]))
        assert ss.feature_problems(b2, mc), (y, b2["features"][y])
    print("ok units: allocation by hand, gradient = finite differences, planted score recovered + noise feature "
          "dropped, TEST changes leave the fit, sampled sums in expectation, p = 1, 0.5 % rule, backward path, "
          "TRAIN-only "
          "standardisation, feature lists")


# ---------------------------------------------------------------- end to end

def world(tmp: Path) -> dict:
    w = sd_world(tmp)                                     # strata world + strata run + the stratum_decomp block
    rng = np.random.default_rng(11)
    gt, cut = w["gt"], w["cut"] / "conus"
    lay = {}
    for y in (1980, 2010):
        bupl = np.where(rng.random((H, W)) < 0.6, rng.integers(1, 20, (H, W)), 0).astype(float)
        bupr = bupl * rng.integers(1, 4, (H, W))
        write(cut / "layers" / "BUPL" / f"{y}_BUPL.tif", bupl, gt, OUR, -1.0)
        write(cut / "layers" / "BUPR" / f"{y}_BUPR.tif", bupr, gt, OUR, -1.0)
        lay[("BUPL", y)], lay[("BUPR", y)] = bupl, bupr
    for c in LU:
        a = rng.random((H, W)) * (rng.random((H, W)) < 0.7)
        write(cut / "layers" / "Land_Use" / c / f"2010_{c}.tif", a, gt, OUR, -1.0)
        lay[(c, 2010)] = a
    write(cut / "layers" / "NOBUILT" / "NOBUILT.tif", w["nby"], gt, OUR, -1.0)
    ntl = rng.gamma(1.0, 10.0, (H, W))
    write(cut / "layers" / "NTL" / "2010_NTL.tif", ntl, gt, OUR, -1.0)
    lay[("NTL", 2010)] = ntl
    # strata set = the strata run's combined 2010 set (its chosen.csv) and its TEST rows
    sout = w["sout"]
    chn = pd.read_csv(sout / "chosen.csv")
    chn = chn[chn["year"] == 2010]
    cbp = tmp / "strata_set_chosen.csv"
    pd.DataFrame({"year": 2010, "set": "combined", "area_type": chn["area_type"], "group": chn["group"],
                  "score": chn["chosen"]}).to_csv(cbp, index=False)
    cfg = dict(w["cfg_sd"])
    cfg["stratum_scores"] = {"years": [1980, 2010],
                             "strata_set": {"year": 2010, "chosen": str(cbp), "set": "combined",
                                            "test_metrics": str(sout / "test_metrics.csv"), "method": "combined",
                                            "scores": {"pq5": "V57PQ5", "ntl": "V57NTL"}},
                             "max_cells": 5000000, "ridge": 1e-4, "beta_bound": 5, "min_gain": 0.005, "seed": 0,
                             "features": {1980: FEATS[1980] + ["plural"], 2010: FEATS[2010] + ["plural", "ntl"]}}
    cp = tmp / "grids_ss.yaml"
    cp.write_text(yaml.safe_dump(cfg, sort_keys=False))
    w.update(cp_ss=cp, cfg_ss=cfg, lay=lay, cbp=cbp)
    return w


def ss_args(w, cp: Path, out: Path, *extra) -> list:
    return ["run", "--config", str(cp), "--dasym-root", str(w["dasym"]), "--cutout-root", str(w["cut"]),
            "--tract-dir", str(w["tdir"]), "--hisdac-dir", str(w["hisdac"]), "--workers", "1", "--out-dir", str(out),
            *extra]


def run_all(w, cp: Path, out: Path):
    for y in (1980, 2010):
        assert ss.main(ss_args(w, cp, out, "--year", str(y))) == 0
    assert ss.main(["report", "--config", str(cp), "--out-dir", str(out)]) == 0


def f32(a):
    return np.asarray(a, np.float32).astype(np.float64)


def raw_features(w, y) -> dict:
    L = w["lay"]
    bui = f32(w["bui"][y])
    bupl, bupr = f32(L[("BUPL", y)]), f32(L[("BUPR", y)])
    out = {"bui": bui, "bldg_size": np.divide(bui, bupl, out=np.zeros_like(bui), where=bupl > 0),
           "mu_ratio": np.divide(bupr, bupl, out=np.zeros_like(bui), where=bupl > 0), "nby": f32(w["nby"])}
    if y == 2010:
        tot = sum(f32(L[(c, 2010)]) for c in LU)
        out["res_share"] = np.divide(f32(L[("RO", 2010)]) + f32(L[("RI", 2010)]), tot, out=np.zeros_like(tot),
                                     where=tot > 0)
        out["ntl"] = f32(L[("NTL", 2010)])
    out["plural"] = np.nan_to_num(f32(w["pl"][y]))
    return {k: f32(v) for k, v in out.items()}                   # stored as float32 per cell


def by_hand(w, y, t1, t2):
    p = w["pl"][y]
    ty = np.full((H, W), 3)
    ty[np.isfinite(p) & (p <= t1)] = 0
    ty[np.isfinite(p) & (p > t1) & (p <= t2)] = 1
    ty[np.isfinite(p) & (p > t2)] = 2
    g = ecd.cell_types(w["bui"][y], w["nby"])
    return np.where(ty < 3, ty * 3 + g, 9)


def test_run(tmp: Path):
    w = world(tmp)
    cp = w["cp_ss"]
    assert ss.main(["config", "--config", str(cp)]) == 0
    out = tmp / "out"
    assert ss.main(ss_args(w, cp, out, "--check")) == 0 and not out.exists()
    run_all(w, cp, out)
    names = sorted(p.name for p in out.iterdir())
    assert names == sorted(["by_year", "README.txt", "stratum_scores.png", *[f"{k}.csv" for k in ss.YEAR_FILES]]), names
    br = pd.read_csv(w["sout"] / "breaks.csv", float_precision="round_trip")
    b = br[br["section"] == "break"].set_index("name")["value"]
    t1, t2 = float(b["t1"]), float(b["t2"])
    split = pd.read_csv(w["split"])
    spart = dict(zip(split["GISJOIN"], split["part"]))
    sfold = dict(zip(split["GISJOIN"], split["fold"]))
    fu = pd.read_csv(out / "features_used.csv")
    ch = pd.read_csv(out / "chosen.csv")
    tm = pd.read_csv(out / "test_metrics.csv")
    trm = pd.read_csv(out / "train_metrics.csv")
    kn = pd.read_csv(out / "known_counties.csv")
    zones = w["zones"]
    czone = np.array([spart[GJ[z - 1]] for z in range(1, 17)])
    for y in (1980, 2010):
        s10 = by_hand(w, y, t1, t2)
        m = w["mask"][y]
        v = w["v57"][y]
        raw = raw_features(w, y)
        trainc = czone[zones - 1] == "train"
        te = pd.read_csv(w["vroot"] / "conus" / "V57" / f"tract_errors_{y}.csv")
        te = te[te["flag"] == "ok"].reset_index(drop=True)
        ks = tract_index(te)
        obs, pm = te["pop_obs"].to_numpy(float), te["pop_model"].to_numpy(float)
        part = te["zone_gisjoin"].map(spart).to_numpy()
        trn, tst = part == "train", part == "test"
        # features_used: mean / sd of slog1p on the TRAIN-county cells of each stratum
        for s in range(9):
            sel = m & (s10 == s) & trainc
            for f in w["cfg_ss"]["stratum_scores"]["features"][y]:
                r = fu[(fu["year"] == y) & (fu["stratum"] == sdc.SKEYS[s]) & (fu["feature"] == f)].iloc[0]
                x = ss.slog1p(raw[f][sel])
                assert r["n_train_cells"] == sel.sum()
                if r["status"] == "used":
                    assert np.isclose(r["mean"], x.mean(), rtol=1e-9) and np.isclose(r["sd"], x.std(), rtol=1e-9)
                else:
                    assert len(x) == 0 or x.std() == 0
        # the cells rebuilt by hand from chosen.csv
        cur = np.where(m, v, 0.0).copy()
        for s in range(9):
            r = ch[(ch["year"] == y) & (ch["stratum"] == sdc.SKEYS[s])].iloc[0]
            beta = json.loads(r["beta_std"]) if isinstance(r["beta_std"], str) else {}
            assert (r["kept_model"] == "yes") == bool(beta) or not beta
            if not beta:
                continue
            mean, sd = json.loads(r["mean"]), json.loads(r["sd"])
            lin = sum(bf * (ss.slog1p(raw[f]) - mean[f]) / sd[f] for f, bf in beta.items())
            for z in range(1, 17):
                cs = m & (s10 == s) & (zones == z)
                if not cs.any():
                    continue
                sc = v[cs] * np.exp(lin[cs])
                if sc.sum() > 0:
                    cur[cs] = v[cs].sum() * sc / sc.sum()
        assert np.allclose([cur[zones == z].sum() for z in range(1, 17)], w["cen"][y], rtol=1e-6)
        est = np.array([cur[(k // 16) * 6:(k // 16) * 6 + 6, (k % 16) * 6:(k % 16) * 6 + 6].sum() for k in ks])
        a = tm[(tm["year"] == y) & (tm["part"] == "all")].set_index("method")
        assert np.isclose(a.loc["scores", "mdape"], tv.metrics(obs[tst], est[tst], np.ones(tst.sum()))["mdape"],
                          rtol=1e-6), (a.loc["scores", "mdape"], tv.metrics(obs[tst], est[tst], np.ones(tst.sum())))
        a2 = trm[(trm["year"] == y) & (trm["part"] == "all")].set_index("method")
        assert np.isclose(a2.loc["scores", "mdape"], tv.metrics(obs[trn], est[trn], np.ones(trn.sum()))["mdape"],
                          rtol=1e-6)
        assert set(trm["set"]) == {"train_in_sample"} and set(tm["set"]) == {"test"}
        # CV of beta = 0 of the first stratum by hand (fold ln-RMSE of v5.7 on its fitting tracts)
        P0 = np.array([np.where(m & (s10 == 0), v, 0)[(k // 16) * 6:(k // 16) * 6 + 6,
                                                       (k % 16) * 6:(k % 16) * 6 + 6].sum() for k in ks])
        fit = trn & (obs > 0) & (pm > 0) & (P0 > 0)
        tf = te["zone_gisjoin"].map(sfold).to_numpy()
        r0 = ch[(ch["year"] == y) & (ch["stratum"] == sdc.SKEYS[0])].iloc[0]
        if fit.any() and isinstance(r0["candidates"], str):
            cv = np.mean([np.sqrt(np.mean(np.log(pm[fit & (tf == f)] / obs[fit & (tf == f)]) ** 2))
                          for f in sorted(set(tf[fit]))])
            assert np.isclose(r0["cv_beta0"], cv, rtol=1e-9), (r0["cv_beta0"], cv)
            assert r0["n_fit_tracts"] == fit.sum()
        # v5.7 rows = the strata run's; strata rows = its combined set (2010) / v5.7 (1980)
        old = pd.read_csv(w["sout"] / "test_metrics.csv")
        old = old[old["year"] == y]
        mine = tm[tm["year"] == y]
        for meth, om in ((ss.REF, ss.REF), ("strata", "combined" if y == 2010 else ss.REF)):
            o = old[old["method"] == om].set_index("part")
            mm = mine[mine["method"] == meth].set_index("part")
            assert np.allclose(mm.loc[o.index, "mdape"], o["mdape"], equal_nan=True), (y, meth)
        assert {"tract_urban", "tract_rural", "class2010_city", "type_urban"} <= set(mine["part"])
        assert set(kn[kn["year"] == y]["method"]) == set(ss.METHODS)
        assert np.isclose(a.loc["scores", "d_mdape"], a.loc["scores", "mdape"] - a.loc[ss.REF, "mdape"])
    # the 0.5 % rule on every fitted stratum; a kept model has its kept features' betas, the others none
    fitted = ch[ch["cv_beta0"].notna()]
    rule = (fitted["cv_beta0"] - fitted["cv_kept"]) / fitted["cv_beta0"] >= 0.005 - 1e-12
    assert list(fitted["kept_model"] == "yes") == list(rule) and (fitted["kept_model"] == "yes").any()
    sp = pd.read_csv(out / "selection_path.csv")
    assert set(sp["stratum"]) <= set(sdc.SKEYS) and (sp["step"] == 0).any()
    # a sampled fit (small max_cells): every check holds, rates < 1 logged
    cfgs = json.loads(json.dumps(w["cfg_ss"]))
    cfgs["stratum_scores"]["max_cells"] = 150
    cps = tmp / "grids_ss_sample.yaml"
    cps.write_text(yaml.safe_dump(cfgs, sort_keys=False))
    outs = tmp / "out_sample"
    assert ss.main(ss_args(w, cps, outs, "--year", "2010")) == 0
    chs = pd.read_csv(outs / "by_year" / "2010" / "chosen.csv")
    assert (chs["sample_rate"] < 1).any(), chs["sample_rate"]
    # TEST observations changed -> the same chosen sets and path (strata run redone with them for its checks)
    vroot2 = tmp / "valid2"
    shutil.copytree(w["vroot"], vroot2)
    for y in (1980, 2010):
        f = vroot2 / "conus" / "V57" / f"tract_errors_{y}.csv"
        t = pd.read_csv(f)
        tp = t["zone_gisjoin"].map(spart)
        t.loc[tp == "test", "pop_obs"] = t.loc[tp == "test", "pop_obs"] * 3 + 7
        t.to_csv(f, index=False)
    cfg2 = json.loads(json.dumps(w["cfg_ss"]))
    cfg2["strata"]["tract_errors"] = str(vroot2 / "conus" / "V57" / "tract_errors_{YEAR}.csv")
    s2 = tmp / "strata_out2"
    cps2 = tmp / "grids_s2.yaml"
    cps2.write_text(yaml.safe_dump(cfg2, sort_keys=False))
    assert sm.main([*args_for(w, s2)[:2], str(cps2), *args_for(w, s2)[3:]]) == 0
    cfg2["stratum_decomp"]["strata_dir"] = str(s2)
    cfg2["stratum_scores"]["strata_set"]["test_metrics"] = str(s2 / "test_metrics.csv")
    cp2 = tmp / "grids_ss2.yaml"
    cp2.write_text(yaml.safe_dump(cfg2, sort_keys=False))
    out2 = tmp / "out2"
    run_all(w, cp2, out2)
    c2 = pd.read_csv(out2 / "chosen.csv")
    cols = ["year", "stratum", "candidates", "kept", "beta_std", "mean", "sd", "cv_beta0", "cv_full", "cv_kept",
            "kept_model"]
    pd.testing.assert_frame_equal(c2[cols], ch[cols])
    pd.testing.assert_frame_equal(pd.read_csv(out2 / "selection_path.csv"), sp)
    assert not np.allclose(pd.read_csv(out2 / "test_metrics.csv")["mdape"], tm["mdape"], equal_nan=True)
    # a changed strata_cells.csv number stops
    s3 = tmp / "strata_out3"
    shutil.copytree(w["sout"], s3)
    sc = pd.read_csv(s3 / "strata_cells.csv")
    sc.loc[sc.index[0], "cells"] += 1
    sc.to_csv(s3 / "strata_cells.csv", index=False)
    cfg3 = json.loads(json.dumps(w["cfg_ss"]))
    cfg3["stratum_decomp"]["strata_dir"] = str(s3)
    cp3 = tmp / "grids_ss3.yaml"
    cp3.write_text(yaml.safe_dump(cfg3, sort_keys=False))
    assert "strata run" in expect_exit(ss.main, ss_args(w, cp3, tmp / "out3", "--year", str(int(sc["year"].iloc[0]))))
    # a changed pop_model stops, nothing written
    f = vroot2 / "conus" / "V57" / "tract_errors_2010.csv"
    t = pd.read_csv(f)
    t.loc[t["flag"] == "ok", "pop_model"] = t.loc[t["flag"] == "ok", "pop_model"] + 50
    t.to_csv(f, index=False)
    out4 = tmp / "out4"
    assert "v5.7 file" in expect_exit(ss.main, ss_args(w, cp2, out4, "--year", "2010"))
    assert not out4.exists()
    # report stops on a missing year; config check reports a wrong feature list
    shutil.rmtree(out2 / "by_year" / "1980")
    assert "year tables missing" in expect_exit(ss.main, ["report", "--config", str(cp2), "--out-dir", str(out2)])
    bad = json.loads(json.dumps(w["cfg_ss"]))
    bad["stratum_scores"]["features"][2010] = FEATS[2010] + ["ntl", "plural"]
    cpb = tmp / "grids_bad.yaml"
    cpb.write_text(yaml.safe_dump(bad, sort_keys=False))
    assert ss.main(["config", "--config", str(cpb)]) == 1
    print("ok run: features standardised on TRAIN-county cells by hand, cells rebuilt from chosen.csv -> TEST / TRAIN "
          "MdAPE by hand, CV beta0 by hand, v5.7 / strata rows = the strata run, sampled fit, TEST changes leave every "
          "fit and choice, changed strata / v5.7 numbers stop, report stops on a missing year")


def main():
    tests = [test_units, test_run]
    only = sys.argv[1:]
    for t in tests:
        if only and t.__name__ not in only:
            continue
        with tempfile.TemporaryDirectory() as d:
            t(Path(d))
    print("ALL OK")


if __name__ == "__main__":
    main()
