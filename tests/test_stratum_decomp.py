"""Synthetic test of src/validation/stratum_decomp.py (stratum error decomposition, diagnosis only;
docs/handoff/stratum_decomp_request.md):

    python tests/test_stratum_decomp.py      (needs the hisdac env: rasterio, geopandas, scipy, matplotlib)

  test_units     P / Q = a loop; the sums checks stop on a changed tract / census number; variance split by hand
                 (total = between + within); R2 = 1 when e is built exactly from stratum shares (+ county effects),
                 ~0 for noise; strata9_by_class recovers per-class coefficients; calibration recovers known
                 multipliers on tracts generated with them, changing TEST observations leaves the fit unchanged; the
                 identification rule fixes a stratum below the thresholds (m = 1); est with m = 1 = pop_model; the
                 calibrated cells keep the county sums = census
  test_run       end to end on the strata test world (1980 + 2010) after the strata run: P per tract and stratum by
                 hand (cell loop), variance rows by hand, multipliers from the TRAIN tracts only (TEST observations
                 changed -> same multipliers), TEST MdAPE of the national variant by hand, v5.7 TEST rows = the strata
                 run's, known-county rows by hand; a changed pop_model stops; --check writes nothing; config check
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
import stratum_decomp as sd  # noqa: E402
import tract_validate as tv  # noqa: E402
from test_cap_transfer import GJ, H, W  # noqa: E402
from test_missed_cells import expect_exit  # noqa: E402
from test_strata import args_for, strata_world, tract_index  # noqa: E402

SD = {"min_share": 0.01, "min_tracts": 5, "w_min": 0.1}


def lnm_of(d: dict) -> np.ndarray:
    z = np.zeros(sd.NSD)
    for k, v in d.items():
        z[sd.SKEYS.index(k)] = np.log(v)
    return z


def synth(rng, nt=600, nc=30, none=False):
    """Tracts nested in counties, P with random stratum mixes; Q = tract P + non-tract people; census = sum Q."""
    county = rng.integers(0, nc, nt)
    county[:nc] = np.arange(nc)
    P = rng.gamma(1.0, 100.0, (nt, sd.NSD)) * (rng.random((nt, sd.NSD)) < 0.7)
    P[:, 0] += 1.0                                       # every tract has people
    if not none:
        P[:, sd.NONE10] = 0.0
    Q = np.zeros((nc, sd.NSD))
    np.add.at(Q, county, P)
    Q += rng.gamma(1.0, 200.0, (nc, sd.NSD)) * (P.sum(axis=0) > 0)
    return county, P, Q, Q.sum(axis=1)


def test_units(tmp: Path):
    rng = np.random.default_rng(3)
    # P / Q = a loop
    ncell, nt, n = 500, 12, 4
    tid = rng.integers(0, nt, ncell)
    ci = rng.integers(0, n, ncell)
    stratum = rng.integers(0, 12, ncell)
    v = rng.random(ncell)
    s10 = sd.stratum10(stratum)
    assert (s10[stratum >= 9] == 9).all() and (s10[stratum < 9] == stratum[stratum < 9]).all()
    tpos = np.array([1, 3, 4, 7, 11])
    P, Q = sd.pq_sums(tid, ci, s10, v, nt, tpos, n)
    for i, t in enumerate(tpos):
        for s in range(sd.NSD):
            assert np.isclose(P[i, s], v[(tid == t) & (s10 == s)].sum())
    for c in range(n):
        for s in range(sd.NSD):
            assert np.isclose(Q[c, s], v[(ci == c) & (s10 == s)].sum())
    pm, cen = P.sum(axis=1), Q.sum(axis=1)
    sd.check_sums(P, Q, pm, cen, [f"t{i}" for i in tpos], [f"c{i}" for i in range(n)], 2010)
    pm2 = pm.copy()
    pm2[2] += 1.0
    assert "tract t4" in expect_exit(sd.check_sums, P, Q, pm2, cen, [f"t{i}" for i in tpos],
                                     [f"c{i}" for i in range(n)], 2010)
    cen2 = cen.copy()
    cen2[1] *= 1.001
    assert "county c1" in expect_exit(sd.check_sums, P, Q, pm, cen2, [f"t{i}" for i in tpos],
                                      [f"c{i}" for i in range(n)], 2010)
    # variance split by hand
    e = rng.normal(size=40)
    g = np.repeat(np.arange(8), 5)
    g[[0, 1]] = 7                                        # unequal county sizes
    vs = sd.variance_split(e, g)
    cmean = np.array([e[g == k].mean() for k in g])
    assert np.isclose(vs["var_total"], ((e - e.mean()) ** 2).mean())
    assert np.isclose(vs["var_between"], ((cmean - e.mean()) ** 2).mean())
    assert np.isclose(vs["var_within"], ((e - cmean) ** 2).mean())
    assert np.isclose(vs["var_total"], vs["var_between"] + vs["var_within"])
    # R2 = 1 for e built from shares + county effects; ~0 for noise
    county, P, Q, cen = synth(rng, nt=2000, nc=60)
    Wsh = P / P.sum(axis=1)[:, None]
    beta = rng.normal(size=9)
    ce = rng.normal(size=60)
    e = Wsh[:, :9] @ beta + ce[county]
    X, names = sd.design(Wsh, "strata9")
    assert names == sd.SKEYS[1:9]                        # none without people left out, urban built dropped
    r2, b = sd.r2_within(e, county, X)
    assert np.isclose(r2, 1.0) and np.allclose(b, beta[1:] - beta[0], atol=1e-8)
    r2n, _ = sd.r2_within(rng.normal(size=len(e)), county, X)
    assert 0 <= r2n < 0.02, r2n
    Xa, na = sd.design(Wsh, "area3")
    assert na == ["peri_urban", "rural"] and np.allclose(Xa[:, 0], Wsh[:, 3:6].sum(axis=1))
    Xg, ng = sd.design(Wsh, "group3")
    assert ng == ["undated", "no_record"] and np.allclose(Xg[:, 1], Wsh[:, [2, 5, 8]].sum(axis=1))
    # by class: different coefficients per class, R2 = 1 only with the interaction
    cls_c = np.array(sd.GCLASSES)[np.arange(60) % 3]
    cls = cls_c[county]
    betas = {c: rng.normal(size=9) for c in sd.GCLASSES}
    e2 = np.array([Wsh[i, :9] @ betas[cls[i]] for i in range(len(e))]) + ce[county]
    Xc, nc_ = sd.design(Wsh, "strata9_by_class", cls)
    assert len(nc_) == 24 and nc_[0] == "city:urban_undated"
    r2c, bc = sd.r2_within(e2, county, Xc)
    assert np.isclose(r2c, 1.0) and np.allclose(bc[8:16], betas["intermediate"][1:] - betas["intermediate"][0])
    assert sd.r2_within(e2, county, X)[0] < 0.999
    rows = sd.part_a(2010, "all", P.sum(axis=1) / np.exp(e), P.sum(axis=1), county, Wsh, cls)
    assert [r["spec"] for r in rows] == list(sd.SPECS) and np.isclose(rows[0]["r2_within"], 1.0)
    assert json.loads(rows[0]["coefficients"])["urban_undated"] == round(beta[1] - beta[0], 6)
    # none: a 10th share when it has people
    county, P, Q, cen = synth(rng, nt=1500, nc=40, none=True)
    assert sd.design(P / P.sum(axis=1)[:, None], "strata9")[1][-1] == "none"
    # calibration recovers known multipliers (TRAIN only)
    county, P, Q, cen = synth(rng, nt=3000, nc=80)
    Qt, cen_t = Q[county], cen[county]
    pm = P.sum(axis=1)
    assert np.allclose(sd.est_calib(np.zeros(sd.NSD), P, Qt, cen_t), pm * cen_t / Qt.sum(axis=1))
    true = lnm_of({"urban_undated": 0.5, "urban_no_record": 2.0, "peri_urban_built": 1.3, "peri_urban_undated": 0.8,
                   "peri_urban_no_record": 1.7, "rural_built": 0.6, "rural_undated": 1.1, "rural_no_record": 3.0})
    obs = sd.est_calib(true, P, Qt, cen_t)
    trn = (np.arange(80) % 4 != 0)[county]
    gcls = np.array(sd.GCLASSES)[np.arange(80) % 3][county]
    lnms, mrows = sd.calibrate(2010, P, Qt, cen_t, obs, pm, trn, gcls, SD)
    assert np.allclose(lnms["national"]["all"], true, atol=1e-6), lnms["national"]["all"] - true
    for c in sd.GCLASSES:
        assert np.allclose(lnms["by_class"][c], true, atol=1e-6)
    ests = sd.apply_calib(lnms, P, Qt, cen_t, gcls)
    assert np.allclose(ests["national"][~trn], obs[~trn], rtol=1e-6)   # TEST tracts recovered out of sample
    obs2 = obs.copy()
    obs2[~trn] = obs2[~trn] * 5 + 3
    lnms2, _ = sd.calibrate(2010, P, Qt, cen_t, obs2, pm, trn, gcls, SD)
    assert np.array_equal(lnms2["national"]["all"], lnms["national"]["all"])
    assert all(np.array_equal(lnms2["by_class"][c], lnms["by_class"][c]) for c in sd.GCLASSES)
    mr = pd.DataFrame(mrows)
    assert len(mr) == 4 * sd.NSD and set(mr["status"]) == {"reference", "fitted", "none"}
    # identification rule: a tiny stratum is fixed at m = 1
    P3 = P.copy()
    P3[:, 7] *= 1e-6                                     # rural undated: people share far below 1 %
    Q3 = Q.copy()
    Q3[:, 7] *= 1e-6
    Qt3, cen3 = Q3[county], Q3.sum(axis=1)[county]
    status, share, nw = sd.ident_rule(P3[trn], 0.01, 5, 0.1)
    assert status[7] == "fixed" and share[7] < 0.01 and status[0] == "reference" and status[9] == "none"
    assert (status[[1, 2, 3, 4, 5, 6, 8]] == "fitted").all()
    status_b, _, nw_b = sd.ident_rule(P[trn], 0.01, int(nw[3]) + 1, 0.1)   # tract-count rule alone
    assert status_b[3] == "fixed"
    obs3 = sd.est_calib(true, P3, Qt3, cen3)
    l3, _ = sd.calibrate(2010, P3, Qt3, cen3, obs3, P3.sum(axis=1), trn, gcls, SD)
    assert l3["national"]["all"][7] == 0.0 and l3["national"]["all"][0] == 0.0 and l3["national"]["all"][9] == 0.0
    # by hand: est_t = census_c x sum m P / sum m Q
    m = np.exp(true)
    i = 17
    assert np.isclose(obs[i], cen_t[i] * (P[i] * m).sum() / (Qt[i] * m).sum())
    # calibrated cells keep the county sums = census
    ncell = 4000
    ci = rng.integers(0, 6, ncell)
    s10 = rng.integers(0, 10, ncell)
    v = rng.random(ncell)
    cen6 = np.bincount(ci, weights=v, minlength=6)
    gc = np.array(["city", "rural", "", "intermediate", "city", "rural"], object)
    sd.cell_county_check(2010, {"national": {"all": true}, "by_class": {c: true * 0.5 for c in sd.GCLASSES}}, ci,
                         s10, v, cen6, gc)
    # by hand for one county (national): cells v x m[s] x census / sum m Q
    mm = np.exp(true)
    sel = ci == 3
    assert np.isclose((v[sel] * mm[s10[sel]] * cen6[3] / (v[sel] * mm[s10[sel]]).sum()).sum(), cen6[3])
    # a county with census people but no cells cannot keep its total -> stop
    assert "county sums" in expect_exit(sd.cell_county_check, 2010, {"national": {"all": true}, "by_class": {
        c: true for c in sd.GCLASSES}}, ci, s10, v, np.append(cen6, 10.0), np.append(gc, "city"))
    print("ok units: P / Q loop, sums checks stop, variance by hand, R2 = 1 / ~0 (+ by class), multipliers "
          "recovered on TRAIN, TEST changes leave the fit, identification rule, cells keep census")


def world(tmp: Path) -> dict:
    w = strata_world(tmp)
    sout = tmp / "strata_out"
    assert sm.main(args_for(w, sout)) == 0
    ctp = tmp / "county_type.csv"
    cls = (["city", "town_suburb", "rural", "rural"] * 4)
    pd.concat([pd.DataFrame({"GISJOIN": GJ, "year": y, "degurba_2010": cls}) for y in (1980, 2010)]).to_csv(
        ctp, index=False)
    tb = tmp / "tract_breaks.csv"
    pd.DataFrame({"name": ["t_urban", "t_rural"], "per_km2": [3000.0, 800.0]}).to_csv(tb, index=False)
    cfg = dict(w["cfg"])
    cfg["stratum_decomp"] = {"years": [1980, 2010], "strata_dir": str(sout), "county_type": str(ctp),
                             "class_column": "degurba_2010", "tract_class_breaks": str(tb), "min_share": 0.01,
                             "min_tracts": 5, "w_min": 0.1, "known_counties": {GJ[0]: "C1", GJ[13]: "C14"}}
    cp = tmp / "grids_sd.yaml"
    cp.write_text(yaml.safe_dump(cfg, sort_keys=False))
    w.update(cp_sd=cp, cfg_sd=cfg, sout=sout, cls={g: {"town_suburb": "intermediate"}.get(c, c) for g, c in
                                                    zip(GJ, cls)}, tbreaks=(3000.0, 800.0))
    return w


def sd_args(w, cp: Path, out: Path) -> list:
    return ["run", "--config", str(cp), "--dasym-root", str(w["dasym"]), "--cutout-root", str(w["cut"]),
            "--tract-dir", str(w["tdir"]), "--hisdac-dir", str(w["hisdac"]), "--workers", "1", "--out-dir", str(out)]


def test_run(tmp: Path):
    w = world(tmp)
    assert sd.main(["config", "--config", str(w["cp_sd"])]) == 0
    out = tmp / "out"
    assert sd.main(sd_args(w, w["cp_sd"], out) + ["--check"]) == 0 and not out.exists()
    assert sd.main(sd_args(w, w["cp_sd"], out)) == 0
    assert sorted(p.name for p in out.iterdir()) == ["README.txt", "calib_metrics.csv", "known_counties.csv",
                                                     "multipliers.csv", "stratum_decomp.png", "tract_strata_1980.csv.gz",
                                                     "tract_strata_2010.csv.gz", "variance.csv"]
    br = pd.read_csv(w["sout"] / "breaks.csv", float_precision="round_trip")
    b = br[br["section"] == "break"].set_index("name")["value"]
    t1, t2 = float(b["t1"]), float(b["t2"])
    split = pd.read_csv(w["split"])
    spart = dict(zip(split["GISJOIN"], split["part"]))
    var = pd.read_csv(out / "variance.csv")
    mult = pd.read_csv(out / "multipliers.csv")
    cm = pd.read_csv(out / "calib_metrics.csv")
    kn = pd.read_csv(out / "known_counties.csv")
    zones = w["zones"]
    for y in (1980, 2010):
        p = w["pl"][y]
        ty = np.full((H, W), 3)
        ty[np.isfinite(p) & (p <= t1)] = 0
        ty[np.isfinite(p) & (p > t1) & (p <= t2)] = 1
        ty[np.isfinite(p) & (p > t2)] = 2
        g = ecd.cell_types(w["bui"][y], w["nby"])
        s10 = np.where(ty < 3, ty * 3 + g, 9)
        m = w["mask"][y]
        v = w["v57"][y]
        te = pd.read_csv(w["vroot"] / "conus" / "V57" / f"tract_errors_{y}.csv")
        te = te[te["flag"] == "ok"].reset_index(drop=True)
        ks = tract_index(te)
        tt = pd.read_csv(out / f"tract_strata_{y}.csv.gz")
        assert list(tt["GISJOIN"]) == list(te["GISJOIN"])
        P = np.zeros((len(ks), 10))
        for i, k in enumerate(ks):                       # cell loop
            r0, c0 = (k // 16) * 6, (k % 16) * 6
            for r in range(r0, r0 + 6):
                for c in range(c0, c0 + 6):
                    if m[r, c]:
                        P[i, s10[r, c]] += v[r, c]
        Pf = tt[[f"P_{k}" for k in sd.SKEYS]].to_numpy()
        assert np.allclose(Pf, P, rtol=1e-6, atol=1e-6), np.abs(Pf - P).max()
        Q = np.array([[v[m & (zones == z) & (s10 == s)].sum() for s in range(10)] for z in range(1, 17)])
        cen = np.array(w["cen"][y])
        assert np.allclose(Q.sum(axis=1), cen, rtol=1e-6)
        obs, pm = te["pop_obs"].to_numpy(float), te["pop_model"].to_numpy(float)
        part = te["zone_gisjoin"].map(spart).to_numpy()
        trn, tst = part == "train", part == "test"
        # variance rows by hand
        for set_name, msk in (("all", np.ones(len(te), bool)), ("train", trn), ("test", tst)):
            ok = msk & (obs > 0) & (pm > 0)
            e = np.log(pm[ok] / obs[ok])
            z = te["zone_gisjoin"].to_numpy()[ok]
            cmean = pd.Series(e).groupby(z).transform("mean").to_numpy()
            r = var[(var["year"] == y) & (var["set"] == set_name) & (var["spec"] == "strata9")].iloc[0]
            assert r["n_tracts"] == ok.sum() and r["n_left_out"] == (msk & ~ok).sum()
            assert np.isclose(r["var_between"], ((cmean - e.mean()) ** 2).mean())
            assert np.isclose(r["var_within"], ((e - cmean) ** 2).mean())
            Wsh = P[ok] / pm[ok][:, None]
            cols = list(range(9)) + ([9] if (Wsh[:, 9] > 0).any() else [])
            Xd = pd.DataFrame(Wsh[:, cols[1:]]).groupby(z).transform(lambda s: s - s.mean()).to_numpy()
            ed = e - cmean
            bb = np.linalg.lstsq(Xd, ed, rcond=None)[0]
            assert np.isclose(r["r2_within"], 1 - ((ed - Xd @ bb) ** 2).sum() / (ed ** 2).sum(), atol=1e-9)
        # national multipliers: refit by hand on the TRAIN tracts with the same free strata
        mm = mult[(mult["year"] == y) & (mult["variant"] == "national")].set_index("stratum").loc[sd.SKEYS]
        fit = trn & (obs > 0) & (pm > 0)
        status, share, nw = sd.ident_rule(P[fit], 0.01, 5, 0.1)
        assert list(mm["status"]) == list(status) and np.allclose(mm["train_people_share"], share)
        tci = te["zone_gisjoin"].map({g_: i for i, g_ in enumerate(GJ)}).to_numpy()
        lnm = np.log(mm["m"].to_numpy())
        est = cen[tci] * (P @ np.exp(lnm)) / (Q[tci] @ np.exp(lnm))
        assert np.allclose(est, tt["est_national"], rtol=1e-6)
        from scipy.optimize import least_squares
        free = np.flatnonzero(status == "fitted")

        def res(x):
            z_ = np.zeros(10)
            z_[free] = x
            mm_ = np.exp(z_)
            return np.log(cen[tci][fit] * (P[fit] @ mm_) / (Q[tci][fit] @ mm_)) - np.log(obs[fit])
        rr = least_squares(res, np.zeros(len(free)), bounds=(-5, 5), xtol=1e-12, ftol=1e-12, gtol=1e-12)
        assert np.allclose(rr.x, lnm[free], atol=1e-4), (rr.x, lnm[free])
        # TEST MdAPE national by hand
        a = cm[(cm["year"] == y) & (cm["set"] == "test") & (cm["part"] == "all")].set_index("method")
        assert np.isclose(a.loc["national", "mdape"], tv.metrics(obs[tst], est[tst], np.ones(tst.sum()))["mdape"])
        assert np.isclose(a.loc["v5.7", "mdape"], tv.metrics(obs[tst], pm[tst], np.ones(tst.sum()))["mdape"])
        pos = tst & (obs > 0)
        assert np.isclose(a.loc["national", "median_pred_obs"], np.median(est[pos] / obs[pos]))
        assert np.isclose(a.loc["by_class", "d_mdape"], a.loc["by_class", "mdape"] - a.loc["v5.7", "mdape"])
        # v5.7 TEST rows = the strata run's
        old = pd.read_csv(w["sout"] / "test_metrics.csv")
        old = old[(old["year"] == y) & (old["method"] == "v5.7")].set_index("part")
        mine = cm[(cm["year"] == y) & (cm["set"] == "test") & (cm["method"] == "v5.7")].set_index("part")
        assert np.allclose(mine.loc[old.index, "mdape"], old["mdape"], equal_nan=True)
        assert {"tract_urban", "tract_rural", "class2010_city", "class2010_intermediate", "gap", "type_urban"} <= set(
            mine.index)
        dens = obs / (te["n_cells"].to_numpy() * tv.CELL_KM2)
        tcl = np.where(dens >= 3000, "urban", np.where(dens >= 800, "intermediate", "rural"))
        assert mine.loc["tract_rural", "n"] == (tst & (tcl == "rural")).sum()
        assert set(cm[cm["year"] == y]["set"]) == {"test", "train_in_sample"}
        # known counties by hand
        for gj in (GJ[0], GJ[13]):
            msk = te["zone_gisjoin"].to_numpy() == gj
            r = kn[(kn["year"] == y) & (kn["GISJOIN"] == gj) & (kn["method"] == "national")].iloc[0]
            ok = msk & (obs > 0) & (est > 0)
            assert r["n_tracts"] == msk.sum() and np.isclose(r["median_e"], np.median(np.log(est[ok] / obs[ok])))
            u = msk & (tcl == "urban")
            if u.any() and (obs[u] > 0).any():
                assert np.isclose(r["urban_median_pred_obs"], np.median(est[u & (obs > 0)] / obs[u & (obs > 0)]))
            assert r["part"] == spart[gj]
    assert set(mult["class"]) == {"all", "city", "intermediate", "rural"}
    # TEST observations changed -> same multipliers
    vroot2 = tmp / "valid2"
    shutil.copytree(w["vroot"], vroot2)
    for y in (1980, 2010):
        f = vroot2 / "conus" / "V57" / f"tract_errors_{y}.csv"
        t = pd.read_csv(f)
        tp = t["zone_gisjoin"].map(spart)
        t.loc[tp == "test", "pop_obs"] = t.loc[tp == "test", "pop_obs"] * 3 + 7
        t.to_csv(f, index=False)
    cfg2 = dict(w["cfg_sd"])
    cfg2["strata"] = {**cfg2["strata"], "tract_errors": str(vroot2 / "conus" / "V57" / "tract_errors_{YEAR}.csv")}
    # the strata run's v5.7 TEST rows change with the observations: a copy of its tables with them recomputed
    s2 = tmp / "strata_out2"
    cps = tmp / "grids_s2.yaml"
    cps.write_text(yaml.safe_dump(cfg2, sort_keys=False))
    assert sm.main([*args_for(w, s2)[:2], str(cps), *args_for(w, s2)[3:]]) == 0
    cfg2["stratum_decomp"] = {**cfg2["stratum_decomp"], "strata_dir": str(s2)}
    cp2 = tmp / "grids_sd2.yaml"
    cp2.write_text(yaml.safe_dump(cfg2, sort_keys=False))
    out2 = tmp / "out2"
    assert sd.main(sd_args(w, cp2, out2)) == 0
    m2 = pd.read_csv(out2 / "multipliers.csv")
    assert np.array_equal(m2["m"].to_numpy(), mult["m"].to_numpy())
    assert not np.allclose(pd.read_csv(out2 / "calib_metrics.csv")["mdape"], cm["mdape"], equal_nan=True)
    # the old strata TEST rows with the changed observations: not reproduced -> stop
    cfg3 = {**cfg2, "stratum_decomp": {**cfg2["stratum_decomp"], "strata_dir": str(w["sout"])}}
    cp3 = tmp / "grids_sd3.yaml"
    cp3.write_text(yaml.safe_dump(cfg3, sort_keys=False))
    assert "not reproduced" in expect_exit(sd.main, sd_args(w, cp3, tmp / "out3"))
    # a changed pop_model stops, nothing written
    f = vroot2 / "conus" / "V57" / "tract_errors_2010.csv"
    t = pd.read_csv(f)
    t.loc[t["flag"] == "ok", "pop_model"] = t.loc[t["flag"] == "ok", "pop_model"] + 50
    t.to_csv(f, index=False)
    out4 = tmp / "out4"
    assert "v5.7 file" in expect_exit(sd.main, sd_args(w, cp2, out4))
    assert not out4.exists()
    # config check: a missing input / an unknown class is reported
    bad = {**w["cfg_sd"], "stratum_decomp": {**w["cfg_sd"]["stratum_decomp"], "known_counties": {"G9999990": "x"}}}
    cpb = tmp / "grids_bad.yaml"
    cpb.write_text(yaml.safe_dump(bad, sort_keys=False))
    assert sd.main(["config", "--config", str(cpb)]) == 1
    print("ok run: P by a cell loop, variance / R2 by hand, multipliers refit by hand on TRAIN, TEST MdAPE by hand, "
          "v5.7 rows = the strata run, known counties by hand, TEST changes leave the fit, changed numbers stop")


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
