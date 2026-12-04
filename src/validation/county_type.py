"""County type models (Stefan 2026-11-25 point 5, second half: "classify whole counties and model them separately";
request docs/handoff/county_type_request.md, user decision 2026-12-05; docs/conus_plan.md "County type models (Stefan
point 5, second half)"). The fine partition was the strata runs; this is the county partition. v5.7 is not changed and
nothing earlier is overwritten.

  config    (login node, seconds) the two new versions (`county_type.new_versions`: Dasy_CONUS_RF_v3_all_nby_ct = two
            models per year, mode separate; _ctf = one model + the 0 / 1 feature ctype, mode feature) = v5.7's eras of
            1940 / 1980 / 2010 + their one change; every other setting = v5.7's; their county_type block = the one
            fixed here -> CONFIG OK, or CONFIG DIFFERS + exit 1.
  classify  (one job, before the new versions' features) the county type, fixed before any model result:
            DEGURBA level 1 class of every 2010 county from GHS-POP 2010 + GHS-SMOD 2010 (the missed_cells rule and cell
            / block handling of the 1980 run: cells = v5.7's 2010 mask, GHS-POP moved to them with to_grid, SMOD
            scheme A per 1 km block; >= 50 % of the county's GHS people on urban-centre cells -> city, >= 50 % on rural
            cells -> rural, else town_suburb; no GHS people -> no_ghs, left out), s = the share of city + town_suburb
            among the used counties of v5.7's 2010 era (no_ghs left out); t = the smallest county PLURAL value
            (column `plural` of the source version's 2010 county features = the county mean of the bilinear PLURAL grid)
            with share(county plural <= t) >= s (numpy quantile, inverted_cdf, as strata.quantile_breaks); type urban =
            plural <= t, rural otherwise, the same t for 1940 / 1980 / 2010 (the 2010 GHS classes enter only t). Guard:
            each type needs >= min_train TRAIN counties (split part train, status in train_status) in every year, else
            exit 1 with the counts (the tables are written; no silent fallback) -> county_type.csv, threshold.csv.
            `--check` = the inputs only.
  strata    (one job, after the new versions are predicted and validated) six strata = county type (urban / rural, per
            county and year) x cell group (built / undated / no_record); v5.7's people per county and stratum kept,
            inside a stratum cap x score / sum (strata.swap_cells: score = a model's cell people; a 0 score sum keeps
            v5.7). Candidates per year (`county_type.scores`; v57 always first). Selection as strata3 (fixed): single
            swaps from v57 on TRAIN-county tracts (> strata.min_gain_pp), then the coordinate search (max_passes); TEST
            tracts never enter a choice. Report on TEST-county tracts: the parts of strata3/test_metrics.csv (strata.
            test_rows: all, dens_*, kept / excluded t070, no_gap / gap, the 1980 county class, tract area type from
            PLURAL with the strata breaks) + ctype_urban / ctype_rural (the tract's county type of the year): v5.7, the
            full models, six_single / six_search; 2010 also strata3's nine-strata sets (s3_single / s3_search) and full
            models (s3_full_*), recomputed from strata3's maps and checked equal to strata3/test_metrics.csv (else stop).
            Checks as strata: v57 everywhere = v5.7 cells and tract file; county sums = census; county x stratum sums =
            v5.7. `--check` = the inputs only (the new maps may be missing: made by the same chain).

Caveat (logged once): what Siqiao's PLURAL grid `index3` is (PLURAL-1 / -2, scaled across years or per year) is
unknown; one t for every year assumes PLURAL-1 scaled across years.

Writes to --out-dir (results/validation/conus/county_type/):
  county_type.csv   GISJOIN, state, name, year, status, part, train, plural, type, degurba_2010 (+ GHS 2010 shares):
                    one row per county of the source version's county features per year
  threshold.csv     section threshold (s, t, counties), agreement (PLURAL type x 2010 DEGURBA class, counties + the
                    2 x 2 agreement), train_counts (year x type), note (the index3 caveat)
  search_path.csv   every step of the single swaps and the coordinate search per year
  chosen_by_year.csv  year x set (six_single / six_search; 2010 s3_single / s3_search) x stratum: score, cells, v5.7
                    people, county strata kept at v5.7, the set's TRAIN MdAPE
  test_metrics.csv  year x method x part (TEST-county tracts), d_* vs v5.7
  county_type_mdape.png  TEST tract MdAPE all / urban counties / rural counties / uncertain (excluded t070) counties per
                    method and year
(model_comparison.csv: compare_models.py --county-types county_type.csv, a job of the same chain.)
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window
from rasterio.windows import transform as win_transform

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "dasymetric"))
import cap_allocation as ca  # noqa: E402
import degurba_boxes as db  # noqa: E402
import external_city_density as ecd  # noqa: E402
import external_city_maps as ecm  # noqa: E402
import missed_cells as mcm  # noqa: E402
import strata as sm  # noqa: E402
from external_compare import load_config, resolve  # noqa: E402

log = logging.getLogger("county_type")
OUT = Path("results/validation/conus/county_type")
CTYPES = ("urban", "rural")                              # county types; index 2 = none (no type: kept at v5.7)
NCT = len(CTYPES) + 1
GROUPS = sm.GROUPS                                       # built / undated / no_record
NT = len(GROUPS)
NS6 = NCT * NT                                           # stratum = county type x NT + group
SIX = list(range(len(CTYPES) * NT))                      # urban built, urban undated, ..., rural no_record
URBAN_CLASSES = ("city", "town_suburb")                  # DEGURBA level 1 classes counted as urban for s
REF = sm.REF
CONFIG_FREE = ("version", "years", "eras", "compare_with", "feature_groups", "county_type")
CAVEAT = ("what Siqiao's PLURAL grid index3 is (PLURAL-1 / -2, scaled across years or per year) is unknown; one t for "
          "every year assumes PLURAL-1 scaled across years")


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["config", "classify", "strata"])
    p.add_argument("--config", type=Path, default=Path("configs/external_grids.yaml"))
    p.add_argument("--data-root", type=Path, help="$DATA_ROOT/raw/external (GHS-POP, GHS-SMOD)")
    p.add_argument("--dasym-root", type=Path, help="<root>/<name>/<version>/...")
    p.add_argument("--cutout-root", type=Path, help="<root>/<name>/{zones,layers}")
    p.add_argument("--tract-dir", type=Path, help="tracts_{YEAR}.gpkg")
    p.add_argument("--hisdac-dir", type=Path, default=None, help="HISDAC-US V2 folder: FBUY/NobuiltYear.tif")
    p.add_argument("--out-dir", type=Path, default=OUT)
    p.add_argument("--workers", type=int, default=int(os.environ.get("SLURM_CPUS_ON_NODE", "1")))
    p.add_argument("--block-rows", type=int, default=None, help="override the model config's block_rows (tests)")
    p.add_argument("--check", action="store_true", help="classify / strata: the inputs only; exit 1 if one is missing")
    return p.parse_args(argv)


def ct_config(cfg: dict) -> dict:
    c = cfg.get("county_type")
    if not c:
        sys.exit("ERROR: no county_type block in the config")
    for k in ("model_config", "base", "base_label", "source", "column", "years", "calib_year", "min_train", "out_dir",
              "new_versions", "scores", "max_passes", "strata3_scores_year", "strata3_dir"):
        if k not in c:
            sys.exit(f"ERROR: county_type.{k} missing")
    c["years"] = sorted(int(y) for y in c["years"])
    c["calib_year"], c["min_train"], c["max_passes"] = int(c["calib_year"]), int(c["min_train"]), int(c["max_passes"])
    c["strata3_scores_year"] = int(c["strata3_scores_year"])
    if c["calib_year"] not in c["years"] or c["strata3_scores_year"] not in c["years"]:
        sys.exit("ERROR: county_type.calib_year / strata3_scores_year must be among its years")
    c["scores"] = {int(y): dict(v or {}) for y, v in c["scores"].items()}
    if set(c["scores"]) != set(c["years"]):
        sys.exit(f"ERROR: county_type.scores years {sorted(c['scores'])} != years {c['years']}")
    for y, sc in c["scores"].items():
        if c["base_label"] in sc:
            sys.exit(f"ERROR: county_type.scores {y}: {c['base_label']} is the base, always a candidate, not listed")
    for k, spec in c["new_versions"].items():
        if not isinstance(spec, dict) or "config" not in spec or spec.get("mode") not in ("separate", "feature"):
            sys.exit(f"ERROR: county_type.new_versions.{k} needs config and mode separate | feature")
        spec["add"] = list(spec.get("add") or [])
        for y in c["years"]:
            if c["scores"][y].get(k) != f"{c['base']}_{k}":
                sys.exit(f"ERROR: county_type.scores {y} {k}: {c['scores'][y].get(k)} != {c['base']}_{k}")
    if c["max_passes"] < 1 or c["min_train"] < 1:
        sys.exit("ERROR: county_type.max_passes / min_train must be >= 1")
    c["out_dir"], c["strata3_dir"] = Path(c["out_dir"]), Path(c["strata3_dir"])
    return c


# ---------------------------------------------------------------- config check (new versions)

def ct_block(c: dict, mode: str) -> dict:
    """The county_type block every new config must carry (paths relative to the repo root)."""
    od = c["out_dir"].as_posix()
    return {"source": c["source"], "column": c["column"], "threshold_file": f"{od}/threshold.csv",
            "types_file": f"{od}/county_type.csv", "mode": mode, "min_train": c["min_train"]}


def check_new_configs(c: dict) -> list[str]:
    """Problems of the new versions' configs against v5.7 (empty list = CONFIG OK)."""
    import yaml

    import common

    def load(p):
        return yaml.safe_load(Path(p).read_text(encoding="utf-8"))

    base = load(c["model_config"])
    out = []
    if base.get("version") != c["base"]:
        out.append(f"{c['model_config']}: version {base.get('version')} != county_type.base {c['base']}")
    beras = base.get("eras") or {}
    for label, spec in c["new_versions"].items():
        p, add = spec["config"], spec["add"]
        m = load(p)
        want = f"{c['base']}_{label}"
        if m.get("version") != want:
            out.append(f"{p}: version {m.get('version')} != {want}")
        if m.get("years") != c["years"]:
            out.append(f"{p}: years {m.get('years')} != {c['years']}")
        era = {}
        for y in c["years"]:
            be = beras.get(f"Y{y}")
            if not be or be.get("years") != [y]:
                out.append(f"{c['model_config']}: no one-year era Y{y}")
                continue
            era[f"Y{y}"] = {"years": [y], "features": list(be["features"]) + add}
        if m.get("eras") != era:
            out.append(f"{p}: eras {m.get('eras')} != v5.7's {list(era)} + {add}: {era}")
        if m.get("compare_with") != c["base"]:
            out.append(f"{p}: compare_with {m.get('compare_with')} != {c['base']}")
        if m.get("county_type") != ct_block(c, spec["mode"]):
            out.append(f"{p}: county_type block {m.get('county_type')} != {ct_block(c, spec['mode'])}")
        fg, bg = m.get("feature_groups") or {}, base.get("feature_groups") or {}
        extra = {k: v for k, v in fg.items() if k not in bg}
        if any(fg.get(k) != v for k, v in bg.items()) or sorted(sum(extra.values(), [])) != sorted(add):
            out.append(f"{p}: feature_groups != v5.7's + groups of exactly {add}: {fg}")
        for k in sorted((set(base) | set(m)) - set(CONFIG_FREE)):
            if base.get(k) != m.get(k):
                out.append(f"{p}: {k} {m.get(k)!r} != v5.7's {base.get(k)!r}")
        try:
            common.load_config(Path(p))
        except SystemExit as e:
            out.append(f"{p}: common.load_config: {e}")
    return out


# ---------------------------------------------------------------- classify

def threshold(values: np.ndarray, s: float) -> tuple[float, float]:
    """t = the smallest value with share(values <= t) >= s (inverted_cdf) and the share reached."""
    v = np.asarray(values, np.float64)
    if not len(v) or not np.isfinite(v).all():
        sys.exit("ERROR: threshold: no values or non-finite values")
    if not 0 < s < 1:
        sys.exit(f"ERROR: threshold: urban share s = {s}: no threshold in (0, 1)")
    t = float(np.quantile(v, s, method="inverted_cdf"))
    return t, float(np.mean(v <= t))


def types_of(values: np.ndarray, t: float) -> np.ndarray:
    return np.where(np.asarray(values, np.float64) <= t, CTYPES[0], CTYPES[1])


def guard(ct: pd.DataFrame, min_train: int) -> tuple[pd.DataFrame, list]:
    """TRAIN counties per year and type (rows with train True) and the (year, type, n) below min_train."""
    rows = []
    for y in sorted(ct["year"].unique()):
        for k in CTYPES:
            n = int(ct[(ct["year"] == y) & (ct["type"] == k) & ct["train"]]["GISJOIN"].nunique())
            rows.append({"year": int(y), "type": k, "train_counties": n})
    t = pd.DataFrame(rows)
    return t, [(r.year, r.type, r.train_counties) for r in t.itertuples() if r.train_counties < min_train]


def classify_strip(task):
    try:
        return _classify_strip(*task)
    except BaseException as e:   # sys.exit in a pool worker would hang the pool
        raise RuntimeError(f"strip {task[0]}-{task[1]}: {type(e).__name__}: {e}") from None


def _classify_strip(r0: int, r1: int, ctx: dict) -> dict:
    """GHS-POP people and cells per county x scheme A class on the v5.7 mask cells (missed_cells' handling)."""
    gt, crs, W, n = ctx["grid_t"], ctx["crs"], ctx["width"], ctx["n_counties"]
    h = r1 - r0
    st = win_transform(Window(0, r0, W, h), gt)
    _, mask = mcm.read_rows(ctx["v57"], r0, r1, gt, W)
    with rasterio.open(ctx["zones"]) as src:
        zones = src.read(1, window=Window(0, r0, W, h)).astype(np.int64)
    ci = ctx["lut"][zones]
    m = mask & (ci >= 0)
    cls, found = mcm.cell_classes(ctx["smod"], st, (h, W), crs, ctx["rb"])
    ghs = mcm.product_rows(ctx["ghs_pop"], r0, r1, gt, crs, W, ctx["tile_cols"], ctx["subpixel_m"])
    idx = (ci * mcm.NC + cls)[m]
    L = n * mcm.NC
    acc = {"cells": np.bincount(idx, minlength=L).astype(np.int64), "ghs": np.bincount(idx, weights=ghs[m], minlength=L)}
    info = {"mask_cells_no_county": int((mask & (ci < 0)).sum()), "ghs_mask": float(ghs[m].sum()),
            "ghs_outside_mask": float(ghs[~m].sum())}
    return {"rows": (r0, r1), "acc": acc, "info": info, "codes": found}


def classify_inputs(args, cfg, c, model, rb) -> tuple[dict, list]:
    cut = args.cutout_root / model["name"]
    d = args.dasym_root / model["name"]
    y = c["calib_year"]
    p = {"zones": cut / "zones" / f"zones_{y}.tif", "zones_csv": cut / "zones" / f"zones_{y}.csv",
         "v57": d / c["base"] / "predictions" / f"pop_{y}.tif",
         "v57_features": d / c["base"] / f"Y{y}" / "features" / "county_features.csv"}
    for yy in c["years"]:
        p[f"source_{yy}"] = d / c["source"] / f"Y{yy}" / "features" / "county_features.csv"
    miss = [f"{k} {v}" for k, v in p.items() if not Path(v).exists()]
    for k, spec in (("ghs_pop", cfg["products"]["ghs_pop"]), ("smod", rb["smod"])):
        path, note = resolve(args.data_root, spec, y)
        p[k] = path
        if path is None:
            miss.append(f"{k} {y}: {note}")
    split = Path(cfg["strata"]["split"])
    p["split"] = split
    if not split.exists():
        miss.append(f"split {split}")
    for k, v in p.items():
        log.info("  input %-14s %s%s", k, v, "" if v is not None and Path(v).exists() else "  MISSING")
    return p, miss


def classify(args, cfg, c, rb) -> int:
    t_start = time.time()
    for k in ("data_root", "dasym_root", "cutout_root"):
        if getattr(args, k) is None:
            sys.exit(f"ERROR: classify needs --{k.replace('_', '-')}")
    model = mcm.model_settings(Path(c["model_config"]))
    if model["version"] != c["base"]:
        sys.exit(f"ERROR: {c['model_config']} is {model['version']}, county_type.base is {c['base']}")
    p, miss = classify_inputs(args, cfg, c, model, rb)
    block_rows = int(args.block_rows or model.get("block_rows") or 0)
    if not block_rows:
        sys.exit("ERROR: no block_rows")
    if miss:
        sys.exit(f"ERROR: {len(miss)} inputs missing: {miss}")
    rule = cfg["missed_cells"]["county_rule"]
    if args.check:
        log.info("CHECK OK: classify inputs (GHS-POP + GHS-SMOD %d, v5.7 mask, source %s %s), rule %s, block_rows %d",
                 c["calib_year"], c["source"], c["years"], rule, block_rows)
        return 0
    y = c["calib_year"]
    log.info("CAVEAT %s", CAVEAT)
    log.info("RULE county class %d (fixed before any model result): DEGURBA level 1 on GHS-POP %d over the v5.7 mask "
             "cells (scheme A block classes of GHS-SMOD %d): >= %.0f %% of the county's GHS people on urban-centre "
             "cells -> city, else >= %.0f %% on rural cells -> rural, else town_suburb; no GHS people -> no_ghs (left "
             "out of s)", y, y, y, 100 * rule["city_urban_share"], 100 * rule["rural_share"])
    log.info("RULE type: s = share of %s among the used counties of v5.7's %d era; t = smallest %s %s with share(<= t) "
             ">= s (inverted cdf); urban = %s <= t, else rural; the same t for %s", URBAN_CLASSES, y, c["source"],
             c["column"], c["column"], c["years"])
    used, lut = mcm.counties(p, model, y)
    n = len(used)
    with rasterio.open(p["v57"]) as src:
        grid_t, crs, (H, W) = src.transform, src.crs, src.shape
    with rasterio.open(p["zones"]) as src:
        if src.transform != grid_t or src.shape != (H, W):
            sys.exit(f"ERROR: {y}: zones are not on the grid of the v5.7 map")
    ctx = {"grid_t": grid_t, "crs": crs, "width": W, "n_counties": n, "lut": lut, "zones": p["zones"], "v57": p["v57"],
           "smod": p["smod"], "rb": rb, "ghs_pop": p["ghs_pop"], "tile_cols": int(cfg["missed_cells"]["tile_cols"]),
           "subpixel_m": float(cfg["city_maps"]["subpixel_m"])}
    import common
    rows = common.strips((H, W), block_rows)
    log.info("  grid %d x %d, %d strips of %d rows, %d workers, %d used counties", H, W, len(rows), block_rows,
             args.workers, n)
    acc, info, codes = None, {}, {}
    for res in ca.run_strips(ctx, rows, args.workers, classify_strip):
        acc = res["acc"] if acc is None else {k: acc[k] + v for k, v in res["acc"].items()}
        for k, v in res["info"].items():
            info[k] = info.get(k, 0) + v
        for k, v in res["codes"].items():
            codes[k] = codes.get(k, 0) + v
    log.info("  GHS-POP %d people on mask cells %.0f, outside %.0f; mask cells without a used county %d; SMOD codes %s",
             y, info["ghs_mask"], info["ghs_outside_mask"], info["mask_cells_no_county"], codes)
    g = acc["ghs"].reshape(n, mcm.NC)
    gt_ = g.sum(axis=1)
    ush, rsh = mcm.share(g[:, 2], gt_), mcm.share(g[:, 0], gt_)
    cls = mcm.county_class(ush, rsh, gt_, rule)
    dg = pd.DataFrame({"GISJOIN": used["GISJOIN"].to_numpy(), "degurba_2010": cls, "ghs_pop_2010": gt_,
                       "ghs_share_urban_centre_2010": ush, "ghs_share_rural_2010": rsh})
    log.info("  DEGURBA %d classes over the %d used counties: %s", y, n, dg["degurba_2010"].value_counts().to_dict())
    # s over the used counties of v5.7's calibration era
    v57f = pd.read_csv(p["v57_features"])
    v57f = v57f[v57f["year"] == y]
    sset = dg[dg["GISJOIN"].isin(set(v57f["GISJOIN"]))]
    if len(sset) != v57f["GISJOIN"].nunique():
        sys.exit(f"ERROR: {len(set(v57f['GISJOIN']) - set(sset['GISJOIN']))} counties of {p['v57_features']} are not "
                 "used counties of the zone table")
    no_ghs = sset[sset["degurba_2010"] == "no_ghs"]
    sset = sset[sset["degurba_2010"] != "no_ghs"]
    s = float(sset["degurba_2010"].isin(URBAN_CLASSES).mean())
    src = {}
    for yy in c["years"]:
        f = pd.read_csv(p[f"source_{yy}"], float_precision="round_trip")
        f = f[f["year"] == yy]
        if f["GISJOIN"].duplicated().any() or not np.isfinite(f[c["column"]].to_numpy(float)).all():
            sys.exit(f"ERROR: {p[f'source_{yy}']}: duplicated GISJOINs or non-finite {c['column']} in {yy}")
        src[yy] = f
    pc = src[y].set_index("GISJOIN")[c["column"]]
    lack = sorted(set(sset["GISJOIN"]) - set(pc.index))
    if lack:
        sys.exit(f"ERROR: {len(lack)} counties of the s set have no {c['column']} in {p[f'source_{y}']}: {lack[:20]}")
    vals = pc.loc[sset["GISJOIN"]].to_numpy(float)
    t, reached = threshold(vals, s)
    log.info("THRESHOLD s = %.6f (%d of %d counties city / town_suburb; %d no_ghs left out) -> t = %r (%s %d; share(<= "
             "t) = %.6f)", s, int(sset["degurba_2010"].isin(URBAN_CLASSES).sum()), len(sset), len(no_ghs), t,
             c["column"], y, reached)
    # types per year
    split = pd.read_csv(p["split"])
    spart = dict(zip(split["GISJOIN"], split["part"]))
    out_rows = []
    for yy in c["years"]:
        f = src[yy]
        r = f[["GISJOIN", "state", "name", "year", "status"]].copy()
        r["part"] = r["GISJOIN"].map(spart).fillna("none")
        r["train"] = (r["part"] == "train") & r["status"].isin(model["train_status"])
        r[c["column"]] = f[c["column"]].to_numpy(float)
        r["type"] = types_of(r[c["column"]].to_numpy(), t)
        out_rows.append(r)
        nn = r["type"].value_counts().to_dict()
        log.info("  TYPES %d: %s (t = %.6f)", yy, nn, t)
    ct = pd.concat(out_rows, ignore_index=True).merge(dg, on="GISJOIN", how="left")
    ct["degurba_2010"] = ct["degurba_2010"].fillna("none")
    # agreement of the PLURAL type with the 2010 DEGURBA class (s-set counties)
    a = ct[(ct["year"] == y) & ct["GISJOIN"].isin(set(sset["GISJOIN"]))]
    th = [{"section": "threshold", "name": "s", "year": y, "counties": len(sset), "value": s},
          {"section": "threshold", "name": "t", "year": y, "counties": len(sset), "share": reached, "value": t},
          {"section": "threshold", "name": "no_ghs_left_out", "year": y, "counties": len(no_ghs)}]
    agree = 0
    for pt in CTYPES:
        for dc in (*URBAN_CLASSES, "rural"):
            k = int(((a["type"] == pt) & (a["degurba_2010"] == dc)).sum())
            th.append({"section": "agreement", "name": "counties", "year": y, "plural_type": pt, "degurba_class": dc,
                       "counties": k})
        for b in CTYPES:
            dmask = a["degurba_2010"].isin(URBAN_CLASSES) if b == CTYPES[0] else a["degurba_2010"] == "rural"
            k = int(((a["type"] == pt) & dmask).sum())
            th.append({"section": "agreement", "name": "2x2", "year": y, "plural_type": pt,
                       "degurba_class": "city + town_suburb" if b == CTYPES[0] else "rural", "counties": k})
            if pt == b:
                agree += k
    th.append({"section": "agreement", "name": "agreement", "year": y, "counties": len(a),
               "value": agree / len(a) if len(a) else np.nan})
    tc, low = guard(ct, c["min_train"])
    for r in tc.itertuples():
        th.append({"section": "train_counts", "name": "train_counties", "year": r.year, "plural_type": r.type,
                   "counties": r.train_counties, "value": c["min_train"]})
    th.append({"section": "note", "name": "index3", "note": CAVEAT})
    tht = pd.DataFrame(th).reindex(columns=["section", "name", "year", "plural_type", "degurba_class", "counties",
                                            "share", "value", "note"])
    c2 = tht[(tht["section"] == "agreement") & (tht["name"] == "2x2")].pivot_table(
        index="plural_type", columns="degurba_class", values="counties", sort=False)
    log.info("AGREEMENT %d PLURAL type (rows) x DEGURBA class (columns), counties:\n%s\n  agreement %.4f (%d counties)",
             y, c2.to_string(), agree / len(a) if len(a) else np.nan, len(a))
    log.info("TRAIN COUNTIES per year and type (guard >= %d):\n%s", c["min_train"],
             tc.pivot_table(index="year", columns="type", values="train_counties", sort=False).to_string())
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    cols = ["GISJOIN", "state", "name", "year", "status", "part", "train", c["column"], "type", "degurba_2010",
            "ghs_pop_2010", "ghs_share_urban_centre_2010", "ghs_share_rural_2010"]
    ct[cols].to_csv(out / "county_type.csv", index=False)
    tht.to_csv(out / "threshold.csv", index=False)
    log.info("wrote %s (county_type.csv, threshold.csv), %.0f s", out, time.time() - t_start)
    if low:
        log.error("GUARD FAILED: county types with fewer than %d TRAIN counties: %s; the chain stops (no silent "
                  "fallback)", c["min_train"], low)
        return 1
    log.info("GUARD OK: every type has >= %d TRAIN counties in %s", c["min_train"], c["years"])
    log.info("DONE")
    return 0


# ---------------------------------------------------------------- six strata

def coordinate_search(start: dict, cands: list, train_of, min_gain: float, max_passes: int, order: list,
                      label) -> tuple[dict, list, bool, int]:
    """strata.coordinate_search over the strata of `order` (label(s) -> columns of a row)."""
    cur = dict(start)
    rows = []
    for p in range(1, max_passes + 1):
        changed = 0
        for step, s in enumerate(order, 1):
            res = {k: train_of({**cur, s: k}) for k in cands}
            old = cur[s]
            new, best, gain = sm.choose(res, old, min_gain)
            rows.append({"pass": p, "step": step, **label(s), "current": old, "best": best, "new": new,
                         "changed": new != old, "train_mdape_current": res[old], "train_mdape_best": res[best],
                         "gain_pp": gain, **{f"train_{k}": v for k, v in res.items()}})
            if new != old:
                log.info("    pass %d %-20s %s -> %s (TRAIN %.4f -> %.4f, gain %.3f pp)", p, sname6(s), old, new,
                         res[old], res[new], gain)
                cur[s] = new
                changed += 1
        log.info("    pass %d: %d strata changed, set TRAIN MdAPE %.4f", p, changed, train_of(cur))
        if not changed:
            return cur, rows, True, p
    log.warning("    max passes %d reached with changes in the last pass: the search stopped there", max_passes)
    return cur, rows, False, max_passes


def single_swaps(cands: list, base: str, train_of, min_gain: float, order: list, label) -> tuple[dict, list]:
    """The strata rule on TRAIN tracts: per stratum only its score swapped (others base), chosen if it beats the base by
    more than min_gain."""
    single, rows = {}, []
    for step, s in enumerate(order, 1):
        res = {k: train_of({**{t: base for t in order}, s: k}) for k in cands}
        single[s], best, gain = sm.choose(res, base, min_gain)
        rows.append({"pass": 0, "step": step, **label(s), "current": base, "best": best, "new": single[s],
                     "changed": single[s] != base, "train_mdape_current": res[base], "train_mdape_best": res[best],
                     "gain_pp": gain, **{f"train_{k}": v for k, v in res.items()}})
    return single, rows


def sname6(s: int) -> str:
    return f"{(*CTYPES, 'none')[s // NT]} {GROUPS[s % NT]}"


def label6(s: int) -> dict:
    return {"county_type": (*CTYPES, "none")[s // NT], "group": GROUPS[s % NT]}


def county_codes(ct_year: pd.DataFrame, gis: pd.Series) -> np.ndarray:
    """County type code per county index (0 urban, 1 rural, 2 none) from county_type.csv rows of the year."""
    m = dict(zip(ct_year["GISJOIN"], ct_year["type"]))
    return np.array([CTYPES.index(m[g]) if g in m else len(CTYPES) for g in gis], np.int64)


def prepare6(y: int, Y: dict, ctc: np.ndarray, cands: list, base: str) -> dict:
    """The six strata of the year on the cells of strata.prepare_year (Y): stratum6 = county type x group, per stratum
    and score the change of every tract sum against v5.7."""
    ci, grp, v = Y["ci"], Y["c"]["grp"].astype(np.int64), Y["v"]
    stratum = ctc[ci] * NT + grp
    key = ci * NS6 + stratum
    tid, nt, tpos = Y["tid"], Y["nt"], Y["tpos"]
    sel = {s: np.flatnonzero(stratum == s) for s in SIX}
    D, Z = {}, {}
    for s, ix in sel.items():
        D[(s, base)], Z[(s, base)] = np.zeros(len(Y["tr"])), 0
        kk = key[ix]
        L = int(kk.max()) + 1 if len(kk) else 0
        for k in cands:
            if k == base:
                continue
            new, nz = sm.swap_cells(kk, v[ix], Y["c"][f"s_{k}"][ix].astype(np.float64))
            if not np.allclose(np.bincount(kk, weights=new, minlength=L), np.bincount(kk, weights=v[ix], minlength=L),
                               rtol=1e-9, atol=1e-6):
                sys.exit(f"ERROR: {y} {sname6(s)} {k}: county stratum sums changed")
            D[(s, k)] = np.bincount(tid[ix], weights=new - v[ix], minlength=nt)[tpos]
            Z[(s, k)] = nz
    cnt = np.bincount(stratum, minlength=NS6)
    ppl = np.bincount(stratum, weights=v, minlength=NS6)
    log.info("  %d six strata (cells / v5.7 people): %s | no type: %d cells, %.0f people (kept at v5.7)", y,
             {sname6(s): (int(cnt[s]), round(float(ppl[s]))) for s in SIX}, int(cnt[len(SIX):].sum()),
             float(ppl[len(SIX):].sum()))
    return {"stratum": stratum, "key": key, "sel": sel, "D": D, "Z": Z, "cnt": cnt, "ppl": ppl}


def set_ts6(Y: dict, Q: dict, choice: dict) -> np.ndarray:
    ts = Y["base_ts"].copy()
    for s in SIX:
        ts = ts + Q["D"][(s, choice[s])]
    return ts


def train6(Y: dict, Q: dict, choice: dict) -> float:
    """TRAIN-county tracts only: the TEST tracts never enter a choice."""
    return sm.mdape(Y["obs"][Y["trn"]], set_ts6(Y, Q, choice)[Y["trn"]])


def combine6(Y: dict, Q: dict, choice: dict, base: str, y: int, what: str) -> np.ndarray:
    """A six-strata set's cells + checks: county x stratum sums = v5.7, county sums = census, tract sums = v5.7 + the
    strata's changes."""
    v, key, n = Y["v"], Q["key"], Y["n"]
    comb = v.copy()
    for s, k in choice.items():
        if k != base:
            ix = Q["sel"][s]
            comb[ix] = sm.swap_cells(key[ix], v[ix], Y["c"][f"s_{k}"][ix].astype(np.float64))[0]
    if not np.allclose(np.bincount(key, weights=comb, minlength=n * NS6),
                       np.bincount(key, weights=v, minlength=n * NS6), rtol=1e-9, atol=1e-6):
        sys.exit(f"ERROR: {y} {what}: county stratum sums changed")
    P = Y["ct"][f"census_pop_{y}"].to_numpy(float)
    cs = np.bincount(Y["ci"], weights=comb, minlength=n)
    d = np.abs(cs - P) / np.where(P > 0, P, 1)
    if not (d < 1e-6).all():
        sys.exit(f"ERROR: {y} {what}: county sums != census in {int((d >= 1e-6).sum())} counties")
    ts = Y["tsum"](comb)
    if not np.allclose(ts, set_ts6(Y, Q, choice), rtol=1e-9, atol=1e-6):
        sys.exit(f"ERROR: {y} {what}: tract sums of the cells != v5.7 + the strata's changes")
    log.info("  %s %d: county x stratum sums = v5.7, county sums = census (max %.1e), tract sums = the selection's",
             what, y, float(d.max()))
    return comb


def set_rows6(y: int, method: str, choice: dict, Y: dict, Q: dict) -> list[dict]:
    tm = train6(Y, Q, choice)
    return [{"year": y, "set": method, **label6(s), "cells": int(Q["cnt"][s]), "people_v57": float(Q["ppl"][s]),
             "score": choice[s], "county_strata_kept_v57": Q["Z"][(s, choice[s])], "set_train_mdape": tm}
            for s in SIX]


def ctype_rows(y: int, ests: dict, Y: dict, ctc: np.ndarray, mape_min: float) -> pd.DataFrame:
    """TEST-county tracts by the county type of their county (ctype_urban / ctype_rural), d_* vs v5.7."""
    tst = Y["tst"]
    tt = Y["tr"][tst].reset_index(drop=True)
    cidx = pd.Series(np.arange(Y["n"]), index=Y["ct"]["GISJOIN"].to_numpy())
    code = ctc[cidx.reindex(tt["zone_gisjoin"]).fillna(-1).astype(int).to_numpy()]
    code = np.where(tt["zone_gisjoin"].isin(cidx.index).to_numpy(), code, len(CTYPES))
    o, nc_, z = Y["obs"][tst], tt["n_cells"].to_numpy(float), tt["zone_gisjoin"].to_numpy()
    rows = []
    for meth, est in ests.items():
        e = est[tst]
        for i, k in enumerate(CTYPES):
            m = code == i
            rows.append(sm.metric_row(y, meth, f"ctype_{k}", o[m], e[m], nc_[m], z[m], mape_min))
    r = pd.DataFrame(rows)
    ref = r[r["method"] == REF].set_index("part")
    for k in ("mdape", "mape", "r2_log"):
        r[f"d_{k}"] = r[k].to_numpy() - ref.loc[r["part"], k].to_numpy()
    return r


def s3_reference(rd: Path, y: int, base: str, labels: list) -> dict:
    """strata3's 2010 sets single / search (stratum -> score) and its TEST rows of the year."""
    cb = pd.read_csv(rd / "chosen_by_year.csv")
    cb = cb[cb["year"] == y]
    sets = {}
    for m in ("single", "search"):
        rows = cb[cb["set"] == m]
        ch = {sm.TYPE_NAMES.index(a) * sm.NT + sm.GROUPS.index(g): sc for a, g, sc in zip(rows["area_type"],
                                                                                         rows["group"], rows["score"])}
        if len(rows) != len(sm.STRATA9) or sorted(ch) != sm.STRATA9:
            sys.exit(f"ERROR: {rd / 'chosen_by_year.csv'}: {y} set {m} has strata {sorted(ch)}, expected the 9")
        bad = sorted({k for k in ch.values() if k != base and k not in labels})
        if bad:
            sys.exit(f"ERROR: strata3 {y} set {m}: scores {bad} not in the strata3 scores {labels}")
        sets[m] = ch
    tm = pd.read_csv(rd / "test_metrics.csv")
    return {"sets": sets, "tm": tm[tm["year"] == y]}


def draw(path: Path, tm: pd.DataFrame, years: list):
    plots = ecm._plots()
    plt = plots.plt
    parts = (("all", "all TEST tracts"), ("ctype_urban", "urban counties"), ("ctype_rural", "rural counties"),
             ("excluded_t070", "uncertain counties (excluded t070)"))
    fig = plt.figure(figsize=(4.8 * len(years), 3.0 * len(parts) + 1.0), dpi=150, layout="constrained")
    axes = fig.subplots(len(parts), len(years), squeeze=False)

    def colour(m):
        if m == REF:
            return plots.MUTED
        if m.startswith("s3_"):
            return plots.BLUES[1]
        if m.startswith("six_"):
            return plots.SERIES[0]
        return plots.SERIES[1] if m in ("full_ct", "full_ctf") else plots.AXIS

    for j, y in enumerate(years):
        for i, (part, title) in enumerate(parts):
            ax = axes[i, j]
            d = tm[(tm["year"] == y) & (tm["part"] == part) & ~tm["method"].str.startswith("s3_full_")]
            ref = d[d["method"] == REF]
            if ref.empty or not ref["n"].iloc[0]:
                ax.text(0.5, 0.5, f"{y} {title}: no TEST tracts", transform=ax.transAxes, ha="center", fontsize=8)
                ax.set_axis_off()
                continue
            ms = list(d["method"])
            ax.bar(range(len(ms)), d["mdape"], color=[colour(m) for m in ms], width=0.65)
            ax.axhline(ref["mdape"].iloc[0], color=plots.MUTED, lw=1, ls="--")
            ax.set_ylim(max(0.0, float(np.nanmin(d["mdape"])) - 5), float(np.nanmax(d["mdape"])) + 2)
            ax.set_xticks(range(len(ms)), [m.replace("full_", "full ").replace("_", " ") for m in ms], fontsize=6.5,
                          rotation=30, ha="right")
            ax.set_title(f"{y}, {title}: {int(ref['n'].iloc[0])} tracts ({int(ref['counties'].iloc[0])} counties)",
                         fontsize=8, color=plots.INK)
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="y", color=plots.GRID, lw=0.6)
            ax.set_axisbelow(True)
            ax.tick_params(labelsize=7, colors=plots.INK)
        for i in range(len(parts)):
            axes[i, 0].set_ylabel("tract MdAPE, %", fontsize=8, color=plots.INK)
    fig.suptitle("County type models: v5.7 (dashed), two type models (full ct), one model + county type feature (full "
                 "ctf), six strata (county type x cell group; six single = strata rule, six search = + coordinate "
                 "search)\n2010 also the strata3 nine-strata sets (s3); every choice on TRAIN-county tracts, reported on "
                 "TEST-county tracts", fontsize=9, color=plots.INK)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    log.info("  wrote %s", path)


def strata_inputs(args, c, st, s3, model, year: int, check: bool) -> tuple[dict, dict, list]:
    import common
    cut = args.cutout_root / model["name"]
    maps = args.dasym_root / model["name"]
    p = {"zones": cut / "zones" / f"zones_{year}.tif", "zones_csv": cut / "zones" / f"zones_{year}.csv",
         "bui": common.layer_path(cut, "BUI", year), "v57": maps / st["base"] / "predictions" / f"pop_{year}.tif",
         "plural": common.layer_path(cut, st["plural_layer"], year), "tracts": args.tract_dir / f"tracts_{year}.gpkg",
         "tract_errors": ca.ypath(st["tract_errors"], year)}
    miss = [f"{year} {k} {v}" for k, v in p.items() if not Path(v).exists()]
    sv = dict(c["scores"][year])
    if year == c["strata3_scores_year"]:
        for k, v in s3["scores"][year].items():
            if sv.get(k, v) != v:
                sys.exit(f"ERROR: score label {k}: {sv[k]} here, {v} in strata3 (a label names one version)")
            sv[k] = v
    new = {f"{c['base']}_{k}" for k in c["new_versions"]}
    scores = {k: maps / v / "predictions" / f"pop_{year}.tif" for k, v in sv.items()}
    for k, v in scores.items():
        if not v.exists():
            if check and sv[k] in new:
                log.info("  input %d score %-9s %s  (made by this chain)", year, k, v)
            else:
                miss.append(f"{year} score {k} {v}")
        else:
            log.info("  input %d score %-9s %s", year, k, v)
    for k, v in p.items():
        log.info("  input %d %-13s %s%s", year, k, v, "" if Path(v).exists() else "  MISSING")
    return p, scores, miss


def strata_run(args, cfg, c) -> int:
    t_start = time.time()
    for k in ("dasym_root", "cutout_root", "tract_dir"):
        if getattr(args, k) is None:
            sys.exit(f"ERROR: strata needs --{k.replace('_', '-')}")
    st = sm.st_config(cfg)
    s2 = sm.s2_config(cfg, st) if cfg.get("strata2") else None
    s3 = sm.s3_config(cfg, st, s2)
    model = mcm.model_settings(Path(c["model_config"]))
    if model["version"] != c["base"] or st["base"] != c["base"] or st["base_label"] != c["base_label"]:
        sys.exit(f"ERROR: {c['model_config']} is {model['version']}; county_type.base {c['base']} / {c['base_label']} "
                 f"must be strata.base {st['base']} / {st['base_label']}")
    args.name = model["name"]
    base, y3 = c["base_label"], c["strata3_scores_year"]
    if y3 != s3["search_year"]:
        sys.exit(f"ERROR: county_type.strata3_scores_year {y3} != strata3.search_year {s3['search_year']}")
    ins, maps, miss = {}, {}, []
    for y in c["years"]:
        ins[y], maps[y], m = strata_inputs(args, c, st, s3, model, y, args.check)
        miss += m
    bd, rd = Path(s3["breaks_dir"]), c["strata3_dir"]
    tab = {"county_type": c["out_dir"] / "county_type.csv", "threshold": c["out_dir"] / "threshold.csv",
           "breaks": bd / "breaks.csv", "s3_chosen": rd / "chosen_by_year.csv", "s3_test": rd / "test_metrics.csv"}
    tab.update({k: Path(st[k]) for k in ("split", "exclusions", "county_class")})
    for k, v in tab.items():
        made = k in ("county_type", "threshold") and args.check
        log.info("  input %-13s %s%s", k, v, "" if v.exists() else ("  (made by this chain)" if made else "  MISSING"))
        if not v.exists() and not made:
            miss.append(f"{k} {v}")
    nb, how = ecd.nobuilt_path(args)
    log.info("  input NobuiltYear source: %s (%s)", nb, how)
    if nb is None:
        miss.append(f"NobuiltYear: {how}")
    probs = check_new_configs(c)
    for p in probs:
        log.error("CONFIG DIFFERS %s", p)
    if probs:
        miss.append(f"{len(probs)} config problems")
    block_rows = int(args.block_rows or model.get("block_rows") or 0)
    if not block_rows:
        sys.exit("ERROR: no block_rows")
    if miss:
        sys.exit(f"ERROR: {len(miss)} inputs missing: {miss}")
    if args.check:
        log.info("CHECK OK: county type strata inputs for %s, candidates %s, strata3 maps %s (%d), block_rows %d",
                 c["years"], {y: list(c["scores"][y]) for y in c["years"]}, list(s3["scores"][y3]), y3, block_rows)
        return 0
    br = pd.read_csv(tab["breaks"], float_precision="round_trip")
    b = br[br["section"] == "break"].set_index("name")["value"]
    t1, t2 = float(b["t1"]), float(b["t2"])
    mg, mp = st["min_gain_pp"], c["max_passes"]
    ctab = pd.read_csv(tab["county_type"], float_precision="round_trip")
    log.info("CAVEAT %s", CAVEAT)
    log.info("BREAKS t1 = %.6f, t2 = %.6f (strata run, %s): tract area type parts (type_*) and strata3's nine strata",
             t1, t2, tab["breaks"])
    log.info("RULE six strata: county type (%s, county_type.csv per year) x cell group %s; v5.7's people per county "
             "stratum, inside a stratum cap x score / sum (0 score sum keeps v5.7); counties without a type kept at "
             "v5.7", CTYPES, GROUPS)
    log.info("RULE selection (fixed, as strata3): single swaps from %s on TRAIN-county tracts (> %.2f pp, float "
             "tolerance %g, a tie -> the first candidate), then the coordinate search from that set (strata in the order "
             "%s, at most %d passes). TEST tracts never enter a choice. strata3's sets (s3_*) are reference rows only",
             base, mg, sm.GAIN_TOL, [sname6(s) for s in SIX], mp)
    cls_t = pd.read_csv(tab["county_class"])
    cclass = dict(zip(cls_t["GISJOIN"], cls_t["county_class"]))
    split = pd.read_csv(tab["split"])
    spart = dict(zip(split["GISJOIN"], split["part"]))
    excl = set(pd.read_csv(tab["exclusions"])["GISJOIN"])
    mape_min = float(st["mape_min"])
    path_rows, set_rows_, tm_rows = [], [], []
    for y in c["years"]:
        ty = time.time()
        log.info("===== %d =====", y)
        extra = {"nobuilt": nb, "products": {}, "scores": maps[y], "smod": None}
        yp = ca.year_pass(args, model, ins[y], y, extra, block_rows, sm.strata_strip)
        s3labels = list(s3["scores"][y3]) if y == y3 else []
        Y = sm.prepare_year(y, yp, t1, t2, [base, *s3labels], base, spart, st["split"])
        del yp
        cty = ctab[ctab["year"] == y]
        ctc = county_codes(cty, Y["ct"]["GISJOIN"])
        cands = [base, *c["scores"][y]]
        Q = prepare6(y, Y, ctc, cands, base)
        n_none = int((ctc == len(CTYPES)).sum())
        trn_t = {k: int(Y["tr"][Y["trn"]]["zone_gisjoin"].map(dict(zip(cty["GISJOIN"], cty["type"]))).eq(k).sum())
                 for k in CTYPES}
        log.info("  %d county types of the used counties: %s, none %d | TRAIN tracts by county type %s", y,
                 {k: int((ctc == i).sum()) for i, k in enumerate(CTYPES)}, n_none, trn_t)
        ests = {REF: Y["tr"]["pop_model"].to_numpy(float)}
        if y == y3:
            R = s3_reference(rd, y, base, s3labels)
            for m, ch in R["sets"].items():
                comb = sm.combine(Y, ch, base, y, f"s3_{m}")
                ests[f"s3_{m}"] = Y["tsum"](comb)
                del comb
                set_rows_ += sm.set_rows(y, f"s3_{m}", ch, Y)
            for k in s3labels:
                ests[f"s3_full_{k}"] = Y["tsum"](Y["c"][f"s_{k}"].astype(np.float64))
        for k in c["scores"][y]:
            ests[f"full_{k}"] = Y["tsum"](Y["c"][f"s_{k}"].astype(np.float64))

        def tr_of(ch):
            return train6(Y, Q, ch)

        single, rows = single_swaps(cands, base, tr_of, mg, SIX, label6)
        path_rows += [{"year": y, "selection": "single", **r} for r in rows]
        log.info("  SINGLE %d (strata rule): %s", y, {sname6(s): k for s, k in single.items() if k != base} or "all v57")
        fin, rows, conv, npass = coordinate_search(single, cands, tr_of, mg, mp, SIX, label6)
        path_rows += [{"year": y, "selection": "search", **r} for r in rows]
        log.info("  SEARCH %d (%d passes, converged %s): %s; TRAIN MdAPE v57 %.4f, single %.4f, search %.4f", y, npass,
                 conv, {sname6(s): k for s, k in fin.items() if k != base} or "all v57",
                 tr_of({s: base for s in SIX}), tr_of(single), tr_of(fin))
        set_rows_ += set_rows6(y, "six_single", single, Y, Q) + [
            {**r, "passes": npass, "converged": conv} for r in set_rows6(y, "six_search", fin, Y, Q)]
        for nm, ch in (("six_single", single), ("six_search", fin)):
            comb = combine6(Y, Q, ch, base, y, nm)
            ests[nm] = Y["tsum"](comb)
            del comb
        r = sm.test_rows(y, ests, Y, excl, cclass, mape_min)
        if y == y3:
            pairs = {REF: REF, "s3_single": "single", "s3_search": "search",
                     **{f"s3_full_{k}": f"full_{k}" for k in s3labels}}
            sm.check_reproduced(r, R["tm"], pairs, y, "strata3's")
        r = pd.concat([r, ctype_rows(y, ests, Y, ctc, mape_min)], ignore_index=True)
        tm_rows.append(r)
        log.info("  TEST MdAPE %d (all): %s", y, r[r["part"] == "all"].set_index("method")["mdape"].round(3).to_dict())
        del Y, Q
        log.info("  %d done (%.0f s)", y, time.time() - ty)
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    tabs = {"search_path": pd.DataFrame(path_rows), "chosen_by_year": pd.DataFrame(set_rows_),
            "test_metrics": pd.concat(tm_rows, ignore_index=True)}
    for k, d in tabs.items():
        d.to_csv(out / f"{k}.csv", index=False)
    tm = tabs["test_metrics"]
    draw(out / "county_type_mdape.png", tm, c["years"])
    with pd.option_context("display.width", 250, "display.max_rows", 500, "display.max_columns", 40):
        sp = tabs["search_path"]
        log.info("SUMMARY selection path (changes):\n%s", sp[sp["changed"]][[
            "year", "selection", "pass", "county_type", "group", "current", "new", "train_mdape_current",
            "train_mdape_best", "gain_pp"]].round(4).to_string(index=False))
        cb = tabs["chosen_by_year"]
        six = cb[cb["set"].str.startswith("six_")]
        log.info("SUMMARY six-strata sets by year:\n%s", six.pivot_table(
            index=["county_type", "group"], columns=["year", "set"], values="score", aggfunc="first",
            sort=False).to_string())
        log.info("SUMMARY TEST MdAPE by year, method and part:\n%s", tm.pivot_table(
            index=["year", "method"], columns="part", values="mdape", sort=False).round(2).to_string())
    log.info("wrote %s (3 tables + 1 PNG), %.0f s", out, time.time() - t_start)
    log.info("DONE")
    return 0


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S",
                        stream=sys.stdout, force=True)
    args = parse_args(argv)
    for flag, value in vars(args).items():
        log.info("arg %s = %s", flag, value)
    cfg = load_config(args.config)
    c = ct_config(cfg)
    if args.mode == "config":
        probs = check_new_configs(c)
        for p in probs:
            log.error("CONFIG DIFFERS %s", p)
        if probs:
            return 1
        log.info("CONFIG OK: %s = v5.7's eras %s + %s; other settings = v5.7's; county_type blocks = source %s %s, %s",
                 [f"{c['base']}_{k}" for k in c["new_versions"]], [f"Y{y}" for y in c["years"]],
                 {k: v["add"] or f"mode {v['mode']}" for k, v in c["new_versions"].items()}, c["source"], c["column"],
                 c["out_dir"])
        return 0
    if args.mode == "classify":
        return classify(args, cfg, c, db.rb_config(cfg))
    return strata_run(args, cfg, c)


if __name__ == "__main__":
    sys.exit(main())
