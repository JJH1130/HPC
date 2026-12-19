"""Synthetic test of src/validation/tract_classes_2020.py and the --ref-year / --breaks options of
src/validation/hisdac_completeness.py (request docs/handoff/tract_classes_2020_request.md):

    python tests/test_tract_classes_2020.py      (needs the hisdac env: rasterio, pyproj, geopandas, scipy, matplotlib)

  test_tract_rule      DEGURBA level 1 adapted to tracts at the 50 % bounds by hand (0.5 urban centre = urban, 0.5
                       rural = rural, both 0.5 -> urban, 0.49 / 0.49 -> intermediate, no GHS people -> no_ghs)
  test_breaks          inverted-cdf breaks with ties by hand; classes from the breaks at the bounds; the old Census
                       classes at 1,000 / 500 per sq mi; agreement tables by hand; shares without a break stop
  test_fixed_sets      fixed county sets = metrics_over_time.fixed_sets' members; accuracy rows by hand on a small table
  test_ghs_and_breaks  end to end on a synthetic world (our 250 m grid, GHS-POP 100 m and GHS-SMOD 1 km in Mollweide,
                       tracts as polygons): per tract GHS total / urban-centre / rural people = an independent loop over
                       cell centres (shapely point in polygon, SMOD by hand per cell centre); the product's people kept
                       on the move; strips of 4 rows = one strip; config OK / a 2020 product in products stops;
                       breaks / classes / counts / accuracy by hand, the evaluated set checked
  test_completeness    hisdac_completeness on a synthetic world: default (ref 2010) outputs byte for byte = the code of
                       HEAD (`git show HEAD:src/validation/hisdac_completeness.py`, gz compared decompressed);
                       --ref-year 2020 gives rel = 1 for every 2020 tract; --breaks adds the class_new column only
                       (+ summary_class_new.csv / completeness_class_new.png)
  test_real_config     the tract_classes_2020 block of configs/external_grids.yaml
"""
from __future__ import annotations

import copy
import gzip
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src" / "validation"), str(ROOT / "src" / "dasymetric"), str(ROOT / "tests")]

import geopandas as gpd  # noqa: E402
import rasterio  # noqa: E402
import yaml  # noqa: E402
from pyproj import Transformer  # noqa: E402
from rasterio.transform import from_origin  # noqa: E402
from shapely.geometry import Point, box  # noqa: E402

import metrics_over_time as mot  # noqa: E402
import missed_cells as mcm  # noqa: E402
import tract_classes_2020 as tc  # noqa: E402

OUR = "ESRI:102039"
MOLL = "ESRI:54009"
H, W = 16, 24
GT = from_origin(500_000.0, 1_800_000.0, 250.0, 250.0)


def expect_exit(fn, *a):
    try:
        fn(*a)
    except SystemExit as e:
        assert e.code not in (0, None), e.code
        return str(e.code)
    raise AssertionError("expected SystemExit")


def write_r(path: Path, a: np.ndarray, transform, crs, nodata, dtype="float32"):
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", width=a.shape[1], height=a.shape[0], count=1, dtype=dtype,
                       crs=crs, transform=transform, nodata=nodata) as d:
        d.write(a.astype(dtype), 1)


# ---------------------------------------------------------------- units

def test_tract_rule():
    rule = {"city_urban_share": 0.5, "rural_share": 0.5}
    tot = np.array([10.0, 10.0, 10.0, 10.0, 10.0, 0.0])
    urb = np.array([5.0, 4.9, 5.0, 4.9, 0.0, 0.0])
    rur = np.array([0.0, 5.0, 5.0, 4.9, 4.9, 0.0])
    us, rs, cls = tc.tract_class(tot, urb, rur, rule)
    assert list(cls) == ["urban", "rural", "urban", "intermediate", "intermediate", "no_ghs"], list(cls)
    assert np.allclose(us[:5], urb[:5] / 10) and np.isnan(us[5]) and np.isnan(rs[5])


def test_breaks():
    dens = np.array([1, 2, 2, 2, 3, 5, 8, 8, 10, 20], float)
    t_u, t_r = tc.quantile_breaks(dens, 0.3, 0.25)
    # 1 - u = 0.7: share(<= 5) = 0.6, share(<= 8) = 0.8 -> 8; r = 0.25: share(<= 1) = 0.1, share(<= 2) = 0.4 -> 2
    assert (t_u, t_r) == (8.0, 2.0)
    cls = tc.classes_new(dens, t_u, t_r)
    assert list(cls) == ["rural"] + ["intermediate"] * 5 + ["urban"] * 4
    # a share that ends exactly on a value: u = 0.4 -> 1 - u = 0.6 -> 5 (share(<= 5) = 0.6)
    assert tc.quantile_breaks(dens, 0.4, 0.1) == (5.0, 1.0)
    expect_exit(tc.quantile_breaks, dens, 0.0, 0.5)
    expect_exit(tc.quantile_breaks, dens, 0.5, 0.75)                      # shares above 1: no break
    assert tc.quantile_breaks(np.array([1.0, 1.0, 1.0, 9.0]), 0.5, 0.5) == (1.0, 1.0)   # ties: equal breaks
    old = tc.classes_old(np.array([1000, 999.99, 500, 499.99]) / tc.SQMI_KM2, 1000, 500)
    assert list(old) == ["urban", "peri_urban", "peri_urban", "rural"]
    a2 = np.array(["urban", "urban", "intermediate", "rural", "rural", "rural"], dtype=object)
    dn = np.array(["urban", "intermediate", "intermediate", "rural", "intermediate", "rural"])
    ag = tc.agreement(a2, dn, "new", tc.NEW_CLASSES)
    g = ag[ag["degurba_class"] != "all"].set_index(["degurba_class", "density_class"])["tracts"]
    assert g[("urban", "urban")] == 1 and g[("urban", "intermediate")] == 1 and g[("rural", "intermediate")] == 1
    assert g[("rural", "rural")] == 2 and g.sum() == 6
    assert np.isclose(ag[ag["degurba_class"] == "all"]["share"].iloc[0], 4 / 6)
    do = np.array(["urban", "peri_urban", "peri_urban", "rural", "urban", "rural"])
    ag = tc.agreement(a2, do, "old", tc.OLD_CLASSES)
    assert np.isclose(ag[ag["degurba_class"] == "all"]["share"].iloc[0], 4 / 6)
    assert set(ag["density_class"]) == {"urban", "peri_urban", "rural", "agreement"}


def test_fixed_sets():
    rng = np.random.default_rng(5)
    tracts = {}
    members = {1910: ["A", "B"], 1920: ["A", "B", "C"], 1940: ["A", "B", "C", "D"], 1960: ["A", "C", "D", "E"],
               2010: ["A", "B", "C", "D", "E", "F"]}
    for y, cs in members.items():
        n = 3 * len(cs)
        tracts[y] = pd.DataFrame({"GISJOIN": [f"T{y}_{i}" for i in range(n)], "zone_gisjoin": np.repeat(cs, 3),
                                  "county_gisjoin": np.repeat(cs, 3), "n_cells": rng.integers(1, 50, n),
                                  "pop_obs": rng.integers(0, 500, n).astype(float),
                                  "pop_model": rng.uniform(1, 500, n)})
    names = pd.DataFrame({"GISJOIN": list("ABCDEF"), "state": "S", "name": list("abcdef")})
    _, mem = mot.fixed_sets({y: t.assign(pop_baseline=1.0) for y, t in tracts.items()}, mot.STARTS, 10, names)
    ours = tc.fixed_sets(tracts, mot.STARTS)
    for s, g in mem.groupby("set"):
        assert ours[s] == set(g["GISJOIN"]), s
    assert set(ours) == set(mem["set"]) and ours["from_1910"] == {"A"} and ours["from_1960"] == {"A", "C", "D", "E"}
    t = tracts[1940].copy()
    t.loc[0, "pop_obs"] = 0.0
    t["class_new"] = ["urban", "rural", "intermediate"] * 4
    t["class_old"] = ["urban"] * 12
    rows = pd.DataFrame(tc.accuracy_rows("all", 1940, t))
    r = rows[(rows["scheme"] == "new") & (rows["class"] == "urban")].iloc[0]
    m = (t["class_new"] == "urban") & (t["pop_obs"] > 0)
    o, p = t.loc[m, "pop_obs"].to_numpy(), t.loc[m, "pop_model"].to_numpy()
    assert r["tracts"] == 4 and np.isclose(r["mdape"], np.median(np.abs(p - o) / o) * 100)
    assert np.isclose(r["median_pred_obs"], np.median(p / o)) and np.isclose(r["share_over"], np.mean(p > o))
    r = rows[(rows["scheme"] == "old") & (rows["class"] == "peri_urban")].iloc[0]
    assert r["tracts"] == 0 and np.isnan(r["mdape"])
    a = rows[(rows["scheme"] == "old") & (rows["class"] == "all")].iloc[0]
    u = rows[(rows["scheme"] == "old") & (rows["class"] == "urban")].iloc[0]
    assert a["mdape"] == u["mdape"] and a["counties"] == 4


# ---------------------------------------------------------------- the synthetic world

TRACTS = [  # GISJOIN, county, (col0, row0, col1, row1) in cells; T7 lies outside the window
    ("T1", "C1", (0, 0, 8, 8)), ("T2", "C1", (8, 0, 16, 8)), ("T3", "C2", (16, 0, 24, 8)),
    ("T4", "C2", (0, 8, 8, 16)), ("T5", "C3", (8, 8, 16, 16)), ("T6", "C3", (16, 8, 23, 16)),
    ("T7", "C3", (40, 40, 44, 44)),
]


def poly(c0, r0, c1, r1):
    return box(GT.c + 250 * c0, GT.f - 250 * r1, GT.c + 250 * c1, GT.f - 250 * r0)


def make_world(tmp: Path) -> dict:
    rng = np.random.default_rng(11)
    data, cut, trd, res = tmp / "data", tmp / "cut", tmp / "tracts", tmp / "results"
    # our grid: zones of 2020 (grid only)
    write_r(cut / "conus" / "zones" / "zones_2020.tif", np.ones((H, W)), GT, OUR, 0, "int32")
    # GHS-POP 100 m Mollweide, well inside our window (mass kept on the move)
    to_m = Transformer.from_crs(OUR, MOLL, always_xy=True)
    mx, my = to_m.transform(GT.c + 250 * W / 2, GT.f - 250 * H / 2)
    ghs = rng.uniform(0, 40, size=(20, 40))
    ghs[3, 4] = -200.0                                     # nodata: 0 people
    gt_g = from_origin(mx - 2000, my + 1000, 100.0, 100.0)
    write_r(data / "ghs_pop" / "GHS_POP_E2020_test.tif", ghs, gt_g, MOLL, -200.0)
    # GHS-SMOD 1 km Mollweide, covering the window: west urban centre, middle mixed, east rural, a water / nodata pixel
    smod = np.zeros((14, 14))
    smod[:, :7], smod[:, 7], smod[:, 8:] = 30, 21, 11     # window = pixel columns 4-9: west urban, east rural
    smod[6:, 8:] = 13
    smod[2, 6], smod[7, 7], smod[8, 6] = 30, 12, 10
    smod[5, 7] = -200
    gt_s = from_origin(mx - 7000, my + 7000, 1000.0, 1000.0)
    write_r(data / "ghs_smod" / "GHS_SMOD_E2020_test.tif", smod, gt_s, MOLL, -200.0, "int16")
    # tracts 2020
    g = gpd.GeoDataFrame({"GISJOIN": [t[0] for t in TRACTS], "county_gisjoin": [t[1] for t in TRACTS],
                          "pop": 1.0, "status": "ok"}, geometry=[poly(*t[2]) for t in TRACTS], crs=OUR)
    trd.mkdir(parents=True)
    g.to_file(trd / "tracts_2020.gpkg", driver="GPKG")
    # model config + study area
    (tmp / "configs").mkdir()
    (tmp / "configs" / "study.yaml").write_text("name: conus\n")
    mc = tmp / "configs" / "model.yaml"
    mc.write_text(yaml.safe_dump({"study_area": "configs/study.yaml", "version": "V57", "block_rows": 4,
                                  "use_status": ["ok"], "train_status": ["ok"]}))
    # v5.7 tract errors: 2020 = the six tracts (T7 not evaluated); other years synthetic tables
    vdir = res / "V57"
    vdir.mkdir(parents=True)
    cells = {t[0]: (t[2][2] - t[2][0]) * (t[2][3] - t[2][1]) for t in TRACTS}
    pop20 = {"T1": 20000.0, "T2": 3000.0, "T3": 150.0, "T4": 9000.0, "T5": 700.0, "T6": 40.0}
    rows = [{"GISJOIN": k, "county_gisjoin": dict((t[0], t[1]) for t in TRACTS)[k], "status": "ok", "flag": "ok",
             "n_cells": cells[k], "pop_obs": v, "pop_model": v * rng.uniform(0.5, 2.0)} for k, v in pop20.items()]
    rows.append({"GISJOIN": "T7", "county_gisjoin": "C3", "status": "ok", "flag": "no_cells", "n_cells": 0,
                 "pop_obs": 5.0, "pop_model": 0.0})
    te = pd.DataFrame(rows)
    te["zone_gisjoin"] = te["county_gisjoin"]
    te.to_csv(vdir / "tract_errors_2020.csv", index=False)
    for y, cs in ((1940, ["C1"]), (1980, ["C1", "C2", "C3"])):
        n = 10 * len(cs)
        t = pd.DataFrame({"GISJOIN": [f"P{y}_{i}" for i in range(n)], "county_gisjoin": np.repeat(cs, 10),
                          "status": "ok", "flag": ["ok"] * (n - 1) + ["small"], "n_cells": rng.integers(1, 40, n),
                          "pop_obs": rng.uniform(0, 6000, n).round(), "pop_model": rng.uniform(1, 6000, n)})
        t["zone_gisjoin"] = t["county_gisjoin"]
        t.to_csv(vdir / f"tract_errors_{y}.csv", index=False)
    cfg = yaml.safe_load((ROOT / "configs" / "external_grids.yaml").read_text())
    block = copy.deepcopy(cfg["tract_classes_2020"])
    block.update(model_config=str(mc), version="V57", out_dir=str(tmp / "out"),
                 sanity={"C1": {"name": "west", "expect": ["urban"], "min_share": 0.9},
                         "C3": {"name": "east", "expect": ["rural"], "min_share": 0.9}})
    block["ghs_pop"]["path"] = "ghs_pop/GHS_POP_E2020_test.tif"
    block["smod"]["path"] = "ghs_smod/GHS_SMOD_E2020_test.tif"
    cfg["tract_classes_2020"] = block
    cfg["missed_cells"]["tile_cols"] = 7
    cp = tmp / "grids.yaml"
    cp.write_text(yaml.safe_dump(cfg, sort_keys=False))
    return {"data": data, "cut": cut, "tracts": trd, "results": res, "cfg": cfg, "config": cp, "vdir": vdir,
            "smod": smod, "gt_s": gt_s, "out": tmp / "out", "pop20": pop20, "cells": cells}


def by_hand(w: dict) -> pd.DataFrame:
    """Per tract: GHS total / urban centre / rural by a loop over cell centres (point in polygon, SMOD by hand)."""
    ghs = mcm.product_rows(w["data"] / "ghs_pop" / "GHS_POP_E2020_test.tif", 0, H, GT, OUR, W, W, 25.0)
    to_m = Transformer.from_crs(OUR, MOLL, always_xy=True)
    inv = ~w["gt_s"]
    rows = {t[0]: [0.0, 0.0, 0.0, 0] for t in TRACTS}
    polys = {t[0]: poly(*t[2]) for t in TRACTS}
    for r in range(H):
        for c in range(W):
            x, y = GT.c + 250 * (c + 0.5), GT.f - 250 * (r + 0.5)
            mx, my = to_m.transform(x, y)
            sc, sr = inv * (mx, my)
            code = w["smod"][int(np.floor(sr)), int(np.floor(sc))]
            for k, p in polys.items():
                if p.contains(Point(x, y)):
                    rows[k][0] += ghs[r, c]
                    rows[k][1] += ghs[r, c] if code == 30 else 0.0
                    rows[k][2] += ghs[r, c] if code in (11, 12, 13) else 0.0
                    rows[k][3] += 1
    d = pd.DataFrame([{"GISJOIN": k, "ghs_total": v[0], "ghs_urban_centre": v[1], "ghs_rural": v[2],
                       "n_cells_grid": v[3]} for k, v in rows.items()])
    return d, ghs


def test_ghs_and_breaks():
    tmp = Path(tempfile.mkdtemp())
    try:
        w = make_world(tmp)
        base = ["--config", str(w["config"]), "--data-root", str(w["data"]), "--cutout-root", str(w["cut"]),
                "--tract-dir", str(w["tracts"]), "--results", str(w["results"]), "--workers", "1"]
        assert tc.main(["config", *base]) == 0
        # a 2020 product in the products list stops the config check
        bad = copy.deepcopy(w["cfg"])
        bad["products"]["ghs_pop"]["years"] = [1980, 2020]
        bp = tmp / "bad.yaml"
        bp.write_text(yaml.safe_dump(bad, sort_keys=False))
        assert tc.main(["config", *base[:0], "--config", str(bp), *base[2:]]) == 1
        assert tc.main(["ghs", *base]) == 0
        d = pd.read_csv(w["out"] / "tract_degurba_2020.csv")
        one = tmp / "one"
        assert tc.main(["ghs", *base, "--block-rows", str(H), "--out-dir", str(one)]) == 0
        d1 = pd.read_csv(one / "tract_degurba_2020.csv")
        pd.testing.assert_frame_equal(d, d1, check_exact=False, rtol=1e-12, atol=1e-9)
        bh, ghs = by_hand(w)
        m = d.merge(bh, on="GISJOIN", suffixes=("", "_hand"))
        assert len(m) == 7
        for k in ("ghs_total", "ghs_urban_centre", "ghs_rural"):
            assert np.allclose(m[k], m[f"{k}_hand"], rtol=1e-9, atol=1e-9), k
        assert (m["n_cells_grid"] == m["n_cells_grid_hand"]).all()
        with rasterio.open(w["data"] / "ghs_pop" / "GHS_POP_E2020_test.tif") as s:
            a = s.read(1)
        assert np.isclose(ghs.sum(), a[a > 0].sum(), rtol=1e-6)       # mass kept on the move
        for r in m.itertuples():
            if r.ghs_total <= 0:
                k = "no_ghs"
            elif r.ghs_urban_centre / r.ghs_total >= 0.5:
                k = "urban"
            elif r.ghs_rural / r.ghs_total >= 0.5:
                k = "rural"
            else:
                k = "intermediate"
            assert d.set_index("GISJOIN").loc[r.GISJOIN, "class"] == k, (r.GISJOIN, k)
        cls = d.set_index("GISJOIN")["class"]
        assert cls["T7"] == "no_ghs" and not d.set_index("GISJOIN").loc["T7", "evaluated"]
        assert set(cls[["T1", "T2", "T3", "T4", "T5", "T6"]]) >= {"urban", "rural"}, cls.to_dict()
        # breaks
        assert tc.main(["breaks", *base]) == 0
        out = w["out"]
        br = pd.read_csv(out / "breaks.csv").set_index("name")
        ev = d[d["evaluated"] & (d["class"] != "no_ghs")].copy()
        ev["dens"] = ev["GISJOIN"].map(w["pop20"]) / (ev["GISJOIN"].map(w["cells"]) * 0.0625)
        u, r = (ev["class"] == "urban").mean(), (ev["class"] == "rural").mean()
        s = np.sort(ev["dens"].to_numpy())
        n = len(s)
        t_u = s[int(np.ceil((1 - u) * n - 1e-12)) - 1]
        t_r = s[int(np.ceil(r * n - 1e-12)) - 1]
        assert np.isclose(br.loc["t_urban", "per_km2"], t_u) and np.isclose(br.loc["t_rural", "per_km2"], t_r)
        assert np.isclose(br.loc["t_urban", "per_sqmi"], t_u * tc.SQMI_KM2)
        assert br.loc["t_urban", "census_per_sqmi"] == 1000 and br.loc["t_rural", "census_per_sqmi"] == 500
        tcl = pd.read_csv(out / "tract_classes.csv.gz")
        assert set(tcl["year"]) == {1940, 1980, 2020} and len(tcl[tcl["year"] == 1980]) == 29   # flag ok only
        c20 = tcl[tcl["year"] == 2020].set_index("GISJOIN")
        for g in ev["GISJOIN"]:
            dd = ev.set_index("GISJOIN").loc[g, "dens"]
            exp = "urban" if dd >= t_u else "intermediate" if dd >= t_r else "rural"
            assert c20.loc[g, "class_new"] == exp
            exp = "urban" if dd >= 1000 / tc.SQMI_KM2 else "peri_urban" if dd >= 500 / tc.SQMI_KM2 else "rural"
            assert c20.loc[g, "class_old"] == exp
        acc = pd.read_csv(out / "accuracy_by_class.csv")
        t80 = pd.read_csv(w["vdir"] / "tract_errors_1980.csv")
        t80 = t80[t80["flag"] == "ok"]
        dn = t80["pop_obs"] / (t80["n_cells"] * 0.0625)
        sel = (dn >= t_u) & (t80["pop_obs"] > 0)
        o, p = t80.loc[sel, "pop_obs"].to_numpy(), t80.loc[sel, "pop_model"].to_numpy()
        a = acc[(acc["set"] == "all") & (acc["year"] == 1980) & (acc["scheme"] == "new") & (acc["class"] == "urban")]
        assert np.isclose(a["mdape"].iloc[0], np.median(np.abs(p - o) / o) * 100, atol=1e-4)
        assert int(a["tracts"].iloc[0]) == int((dn >= t_u).sum())
        # fixed set from 1940 = C1 (the only county tracted in 1940, 1980 and 2020)
        f = acc[(acc["set"] == "from_1940") & (acc["scheme"] == "new") & (acc["class"] == "all")]
        assert list(f["year"]) == [1940, 1980, 2020] and (f["counties"] == 1).all()
        assert not ((acc["set"] == "from_1960") & (acc["year"] < 1960)).any()
        cnt = pd.read_csv(out / "class_counts.csv")
        c = cnt[(cnt["set"] == "all") & (cnt["year"] == 2020)]
        assert c.groupby("scheme")["tracts"].sum().eq(6).all()
        ag = pd.read_csv(out / "agreement_2020.csv")
        assert ag[(ag["scheme"] == "new") & (ag["degurba_class"] != "all")]["tracts"].sum() == len(ev)
        san = pd.read_csv(out / "sanity_2020.csv")
        assert set(san["check"]) == {"county_class", "pop_share_2020", "break_vs_census"}
        assert np.isclose(san[san["check"] == "pop_share_2020"]["value"].sum(), 1.0)
        for f in ("breaks.csv", "agreement_2020.csv", "tract_classes.csv.gz", "class_counts.csv",
                  "accuracy_by_class.csv", "accuracy_by_class.png", "sanity_2020.csv", "tract_degurba_2020.csv"):
            assert (out / f).exists(), f
        # a tract_errors_2020 whose evaluated set differs stops
        te = pd.read_csv(w["vdir"] / "tract_errors_2020.csv")
        te.loc[te["GISJOIN"] == "T6", "flag"] = "small"
        te.to_csv(w["vdir"] / "tract_errors_2020.csv", index=False)
        expect_exit(tc.main, ["breaks", *base])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- hisdac_completeness

def completeness_world(tmp: Path) -> dict:
    rng = np.random.default_rng(21)
    cut, trd, nh, vdir = tmp / "cut", tmp / "tracts", tmp / "nhgis", tmp / "v57"
    for p in (trd, nh, vdir):
        p.mkdir(parents=True)
    years = (1980, 2010, 2020)
    for y in years:
        b = rng.integers(0, 6, size=(H, W)).astype(float) * (1 + (y - 1980) / 40)
        b[0, 0] = -1   # nodata
        write_r(cut / "layers" / "BUPR" / f"{y}_BUPR.tif", b, GT, OUR, -1.0)
    ts = {}
    for y in years:
        tr = TRACTS[:6] if y != 2020 else [("T1a", "C1", (0, 0, 4, 8)), ("T1b", "C1", (4, 0, 8, 8)), *TRACTS[1:6]]
        g = gpd.GeoDataFrame({"GISJOIN": [f"{t[0]}_{y}" for t in tr], "county_gisjoin": [t[1] for t in tr],
                              "pop": 1.0, "status": "ok"}, geometry=[poly(*t[2]) for t in tr], crs=OUR)
        g.to_file(trd / f"tracts_{y}.gpkg", driver="GPKG")
        ts[y] = g["GISJOIN"].tolist()
        n = len(tr)
        te = pd.DataFrame({"GISJOIN": ts[y], "county_gisjoin": [t[1] for t in tr], "flag": "ok",
                           "n_cells": [(t[2][2] - t[2][0]) * (t[2][3] - t[2][1]) for t in tr],
                           "pop_obs": rng.uniform(100, 30000, n).round(), "pop_model": rng.uniform(100, 30000, n)})
        te.to_csv(vdir / f"tract_errors_{y}.csv", index=False)
    m = max(len(v) for v in ts.values())
    tsd = {"NHGISCODE": [f"N{i}" for i in range(m)]}
    for y in years:
        tsd[f"GJOIN{y}"] = ts[y] + [None] * (m - len(ts[y]))
        tsd[f"A41AA{y}"] = [str(int(v)) for v in rng.integers(50, 400, m)]
    pd.DataFrame(tsd).to_csv(nh / "nhgis0003_ts_nominal_tract.csv", index=False)
    pd.DataFrame([{"name": "t_urban", "per_km2": 900.0}, {"name": "t_rural", "per_km2": 300.0}]).to_csv(
        tmp / "breaks.csv", index=False)
    return {"cut": cut, "trd": trd, "nh": nh, "vdir": vdir}


def run_comp(script: Path, w: dict, out: Path, *extra):
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src" / "validation"), "MPLBACKEND": "Agg"}
    cmd = [sys.executable, str(script), "--cutout", str(w["cut"]), "--tract-dir", str(w["trd"]), "--nhgis-dir",
           str(w["nh"]), "--tract-errors", str(w["vdir"]), "--out", str(out), *extra]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    return r


def files_of(out: Path) -> dict:
    res = {}
    for f in sorted(out.iterdir()):
        b = f.read_bytes()
        res[f.name] = gzip.decompress(b) if f.suffix == ".gz" else b
    return res


def test_completeness():
    tmp = Path(tempfile.mkdtemp())
    try:
        w = completeness_world(tmp)
        old = tmp / "old_code" / "hisdac_completeness.py"
        old.parent.mkdir()
        src = subprocess.run(["git", "show", "HEAD:src/validation/hisdac_completeness.py"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        old.write_text(src, encoding="utf-8")
        new = ROOT / "src" / "validation" / "hisdac_completeness.py"
        yrs = ["--years", "1980", "2010"]
        r0, r1 = run_comp(old, w, tmp / "o_old", *yrs), run_comp(new, w, tmp / "o_new", *yrs)
        assert r0.returncode == 0, r0.stderr[-2000:]
        assert r1.returncode == 0, r1.stderr[-2000:]
        a, b = files_of(tmp / "o_old"), files_of(tmp / "o_new")
        assert list(a) == list(b) and a == b, [k for k in a if a.get(k) != b.get(k)]
        if "--ref-year" in src:
            print("  note: HEAD already has --ref-year (the comparison is against that version)")
        # explicit --ref-year 2010 = the default
        r = run_comp(new, w, tmp / "o_2010", *yrs, "--ref-year", "2010")
        assert r.returncode == 0 and files_of(tmp / "o_2010") == b
        # reference 2020: rel = 1 for every kept 2020 tract
        out = tmp / "o_2020"
        r = run_comp(new, w, out, "--years", "1980", "2010", "2020", "--ref-year", "2020")
        assert r.returncode == 0, r.stderr[-2000:]
        t = pd.read_csv(out / "completeness_tracts.csv.gz")
        t20 = t[t["year"] == 2020]
        assert len(t20) > 0 and np.allclose(t20["rel"], 1.0) and set(t["year"]) == {1980, 2010, 2020}
        assert not np.allclose(t[t["year"] == 2010]["rel"], 1.0)            # 2010 is no longer the reference
        assert (out / "completeness.png").exists() and not (out / "summary_class_new.csv").exists()
        # --breaks: the class_new column only
        out_b = tmp / "o_2020b"
        r = run_comp(new, w, out_b, "--years", "1980", "2010", "2020", "--ref-year", "2020", "--breaks",
                     str(tmp / "breaks.csv"))
        assert r.returncode == 0, r.stderr[-2000:]
        tb = pd.read_csv(out_b / "completeness_tracts.csv.gz")
        assert list(tb.columns) == [*t.columns[:4], "class_new", *t.columns[4:]]
        pd.testing.assert_frame_equal(tb.drop(columns="class_new"), t)
        exp = np.where(tb["dens"] >= 900, "urban", np.where(tb["dens"] >= 300, "intermediate", "rural"))
        assert (tb["class_new"] == exp).all()
        assert (out_b / "summary.csv").read_bytes() == (out / "summary.csv").read_bytes()
        sn = pd.read_csv(out_b / "summary_class_new.csv")
        assert set(sn["class"]) <= {"urban", "intermediate", "rural", "all"}
        assert (out_b / "completeness_class_new.png").exists()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_real_config():
    cfg = yaml.safe_load((ROOT / "configs" / "external_grids.yaml").read_text())
    c = tc.tc_config(copy.deepcopy(cfg))
    assert c["year"] == 2020 and c["version"] == "Dasy_CONUS_RF_v3_all_nby"
    assert "2020" in c["ghs_pop"]["path"] and "2020" in c["smod"]["path"]
    assert 2020 not in cfg["products"]["ghs_pop"]["years"] and 2020 not in cfg["rural_boxes"]["smod"]["years"]
    assert c["tract_rule"] == {"urban_centre_share": 0.5, "rural_share": 0.5}
    assert c["fixed_starts"] == mot.STARTS
    assert set(c["sanity"]) == {"G3600610", "G1700430", "G3100310"}


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
    print("all passed")
