"""Strata: keep v5.7's people per county x area type x cell group and change only the order of the cells inside each
stratum with another model's cell people (request docs/handoff/strata_request.md; docs/conus_plan.md "Strata (PLURAL
area type x cell group)"; background "Cap transfer: result": v5.7's split between the cell groups is about right, the
remaining tract error is WHICH cells inside a group get people). No change to v5.7 itself.

  config  (login node, seconds) the four new versions (Dasy_CONUS_RF_v3_all_nby_{ntl,ntlv,pq5ntl,pq5ntlv}) = v5.7's
          era Y2010 + their additions, every other setting = v5.7's, the plural block = pq5's, the layers in the
          study area for 2010, the `strata:` block's score versions -> CONFIG OK, or CONFIG DIFFERS + exit 1. The eras
          of other years listed in `strata2.new_eras` (ntl: Y2000; ntlv: Y2000, Y2020) must be v5.7's era of that year
          + the same additions, with the layer in the study area for that year.
  run     (one job) one strip pass per year (the calibration year 2010 first): breaks, strata, allocations,
          selection, report -> --out-dir. `--check` = the inputs only (the new versions' maps may be missing: they
          are made by the same chain).
  search  (one job; Strata 2, request docs/handoff/strata2_request.md, docs/conus_plan.md "Strata 2 (search + 2000 /
          2020)") the strata run's breaks and chosen 2010 set, then
            2010: the start set's combined TEST numbers reproduced (= the run's test_metrics.csv, else stop), then a
                  coordinate search over the 9 strata on TRAIN-county tracts (fixed order urban built, urban undated,
                  urban no_record, peri_urban ..., rural ...; per stratum every candidate with the other 8 at their
                  current choice; switch to the best if it beats the current by more than min_gain_pp, the tolerance
                  of `choose`; passes until one changes nothing, at most strata2.max_passes);
            2000 / 2020 (`strata2.years`): area type from PLURAL of strata2.plural_year (2010) with the same t1 / t2
                  (no PLURAL grid for these years; logged); (a) rule transfer = the final 2010 set mapped by feature
                  (strata2.transfer; a mapped score that is not a candidate of the year -> strata2.transfer_fallback,
                  2020: ntl -> ntlv); (b) per-year selection = the strata rule (single swaps from v57) then the same
                  coordinate search with that year's candidates;
          report on TEST-county tracts (same parts as the run), no TEST tract in any choice -> --out-dir
          (results/validation/conus/strata2/). `--check` = the inputs only.
  strata3 (one job; Strata 3, request docs/handoff/strata3_ntlv2_request.md, docs/conus_plan.md "Strata 3 (NTLV
          Version2 for every year)") as search, with the `strata3:` candidates (ntlv -> ntlv2 = NTLV Version2 in
          every year): 2010 selected from scratch (single swaps from v57 = the strata rule, then the coordinate
          search); 2000 / 2020 (a) transfer of the final 2010 set by feature, (b) per-year single swaps + search. The
          strata2 sets (its chosen_by_year.csv) and full models are recomputed with strata2's score maps as s2_* rows
          and must equal strata2's test_metrics.csv, else stop (reference only, never chosen from)
          -> --out-dir (results/validation/conus/strata3/). `--check` = the inputs only.
  twin    (Strata 3; `--step features` between the features and train jobs of the ntlv2 version, `--step models`
          after its predict) strata3.twin.version's era of strata3.twin.year against strata3.twin.of's (the same
          layer values: NTLV2 2020 = NTLV 2020): features = county_features.csv equal after the column rename (exact),
          else TWIN FEATURES DIFFER + exit 1 (the chain stops); models = sha256 of both model files (they differ at
          least by the feature name), the fitted models compared apart from the feature name, test / out-of-fold
          predictions and pop_<year>.tif compared -> SAME MODEL or MODEL DIFFERS (training not deterministic), exit 0
          either way; table twin_<year>.csv in --out-dir.

Definitions (`strata:` block of configs/external_grids.yaml; rules fixed 2026-11-26 before any result):
  cells       mask = v5.7 pop_Y.tif not nodata, in a used county (cap_allocation.year_pass); cell group built (BUI_Y >
              0) / undated (BUI_Y = 0, NobuiltYear > 0) / no_record (missed_cells / cap_allocation).
  area type   from PLURAL_Y (cutout layer, bilinear; 0 urban ... 1 rural): urban PLURAL <= t1, peri_urban t1 < PLURAL
              <= t2, rural PLURAL > t2, PLURAL nodata -> none (never swapped, counted). t1 / t2 fixed ONCE from the
              calibration year and used for every year (PLURAL is computed per year from that year's places, so the
              same breaks give era-specific classes): over the calibration year's mask cells with a GHS-SMOD class
              (scheme A of rural_boxes.smod per 250 m cell = the SMOD 1 km cell its centre falls in: urban 30,
              peri_urban 21-23, rural 11-13; water 10 / nodata left out) and a PLURAL value, t1 = the smallest PLURAL
              value with share(PLURAL <= t1) >= the SMOD urban cell share, t2 the same with the urban + peri_urban
              share (numpy quantile, inverted_cdf). GHS-SMOD enters only these two numbers: no GHS cell value (and no
              GHS-POP) is used anywhere else.
  strata      3 types x 3 groups = 9 per year (+ the type none, kept at v5.7).
  allocation  cap = v5.7's own people per (county, stratum). Inside a stratum of a county: cell = cap x score_i /
              sum(score), score = a model's cell people (its pop_Y.tif; nodata on a mask cell -> 0). A county stratum
              with people and score sum 0 keeps v5.7 (counted). With score v57 everywhere the result = v5.7 (cells
              rtol 1e-9, tract sums = pop_model of v5.7's tract_errors_Y.csv), else stop; every allocation keeps the
              county x stratum sums (rtol 1e-9) and the county sums = census (rtol 1e-6, as v5.7), else stop.
  selection   per year and stratum: only that stratum's score swapped (all others v57), tract MdAPE on the tracts of
              TRAIN counties (part of configs/conus_split.csv; must equal the part column of the tract file); the
              lowest-MdAPE score is chosen if it beats v57 by more than min_gain_pp (0.1 pp), else v57 (a tie between
              scores -> the first in the config). TEST tracts never enter the choice. Then one combined allocation
              with every stratum's chosen score.
  report      on the TEST-county tracts: v5.7 (file), combined, and each single full model (its own cells on v5.7's
              mask) -> MdAPE / MAPE (tracts >= mape_min people) / R2 of log(pop + 1) / RMSE / MAE by part: all,
              dens_*, kept / excluded t070, no_gap / gap, the fixed 1980 county class, tract area type (the type of
              most of its cells; a tie -> the more urban type). No further selection.

Writes to --out-dir (results/validation/conus/strata/):
  breaks.csv          t1 / t2 with the SMOD target and the reached PLURAL shares, SMOD class shares, confusion matrix
                      PLURAL type x SMOD class (cells) + agreement, area type shares per year
  strata_cells.csv    year x area type x group: cells, counties with cells, v5.7 people and share
  stratum_scores.csv  year x stratum x score: TRAIN / TEST MdAPE of the single swap and d vs v57, county strata kept
                      at v5.7 (score sum 0), chosen flag
  chosen.csv          year x stratum: chosen score, v57 / best TRAIN MdAPE, gain
  test_metrics.csv    year x method x part (TEST-county tracts), d_* vs v5.7
  strata_mdape.png    TEST MdAPE per method and year; TEST d_mdape of each stratum's best single swap
search writes (results/validation/conus/strata2/):
  search_path.csv     every step of every coordinate search (2010 search, per-year searches): pass, stratum, current
                      -> new, TRAIN MdAPE of every candidate with the others at their current choice, gain, changed
  final_set.csv       2010 per stratum: start (strata run) and final score, TRAIN MdAPE of both sets, passes
  transfer_rules.csv  the mapping 2010 score -> score of each year (rule text) and the strata it applies to
  chosen_by_year.csv  year x set (start / search / transfer / per_year_single / per_year) x stratum: score, cells,
                      TRAIN MdAPE of the set
  test_metrics.csv    year x method x part (TEST-county tracts), d_* vs v5.7
  strata2_mdape.png   TEST MdAPE (all, gap) per method and year
strata3 writes (results/validation/conus/strata3/) the same tables (+ the s2_* reference sets in chosen_by_year.csv /
test_metrics.csv, final_set.csv with single / final / the strata2 final set) and strata3_mdape.png.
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
import external_city_meeting as ecmt  # noqa: E402
import missed_cells as mcm  # noqa: E402
import tract_validate as tv  # noqa: E402
from external_compare import load_config, resolve  # noqa: E402
from metrics_over_time import mape  # noqa: E402

log = logging.getLogger("strata")
OUT = Path("results/validation/conus/strata")
AREA_TYPES = ("urban", "peri_urban", "rural")
TYPE_NAMES = (*AREA_TYPES, "none")                       # index 3 = PLURAL nodata
NONE = 3
NTY = len(TYPE_NAMES)
GROUPS = ca.GROUPS                                       # built / undated / no_record
NT = len(GROUPS)
NS = NTY * NT                                            # stratum = type x NT + group
# scheme A class index (db.A_CLASSES: rural, peri_urban, urban, excluded) -> area type index (-1 = left out)
SMOD_TYPE = np.array([AREA_TYPES.index(c) for c in db.CLASSES] + [-1], np.int64)
REF = "v5.7"
GAIN_TOL = 1e-9                                          # float tolerance of the min_gain_pp rule
CONFIG_FREE = ("version", "years", "eras", "compare_with", "feature_groups", "plural")   # may differ from v5.7


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["config", "run", "search", "strata3", "twin"])
    p.add_argument("--config", type=Path, default=Path("configs/external_grids.yaml"))
    p.add_argument("--data-root", type=Path, help="$DATA_ROOT/raw/external (GHS-SMOD)")
    p.add_argument("--dasym-root", type=Path, help="<root>/<name>/<version>/predictions/pop_{YEAR}.tif")
    p.add_argument("--cutout-root", type=Path, help="<root>/<name>/{zones,layers}")
    p.add_argument("--census-dir", type=Path, help="(not read; kept for the common sbatch arguments)")
    p.add_argument("--tract-dir", type=Path, help="tracts_{YEAR}.gpkg")
    p.add_argument("--hisdac-dir", type=Path, default=None, help="HISDAC-US V2 folder: FBUY/NobuiltYear.tif")
    p.add_argument("--out-dir", type=Path, default=OUT)
    p.add_argument("--workers", type=int, default=int(os.environ.get("SLURM_CPUS_ON_NODE", "1")))
    p.add_argument("--block-rows", type=int, default=None, help="override the model config's block_rows (tests)")
    p.add_argument("--check", action="store_true", help="run: list the inputs only; exit 1 if one is missing")
    p.add_argument("--step", choices=["features", "models"], help="twin: which check")
    return p.parse_args(argv)


def st_config(cfg: dict) -> dict:
    st = cfg.get("strata")
    if not st:
        sys.exit("ERROR: no strata block in the config")
    for k in ("model_config", "base", "base_label", "years", "calib_year", "plural_layer", "scores", "new_versions",
              "plural_from", "tract_errors", "split", "exclusions", "county_class", "min_gain_pp", "mape_min"):
        if k not in st:
            sys.exit(f"ERROR: strata.{k} missing")
    st["years"] = sorted(int(y) for y in st["years"])
    st["calib_year"] = int(st["calib_year"])
    if st["calib_year"] not in st["years"]:
        sys.exit("ERROR: strata.calib_year must be one of its years")
    st["scores"] = {int(y): dict(v or {}) for y, v in st["scores"].items()}
    if set(st["scores"]) != set(st["years"]):
        sys.exit(f"ERROR: strata.scores years {sorted(st['scores'])} != strata.years {st['years']}")
    for y, sc in st["scores"].items():
        if st["base_label"] in sc:
            sys.exit(f"ERROR: strata.scores {y}: {st['base_label']} is the base, always a candidate, not listed")
    for k, spec in st["new_versions"].items():
        if not isinstance(spec, dict) or "config" not in spec or not spec.get("add"):
            sys.exit(f"ERROR: strata.new_versions.{k} needs config and add")
    st["min_gain_pp"] = float(st["min_gain_pp"])
    st.setdefault("extra_eras", {})
    return st


def s2_config(cfg: dict, st: dict) -> dict:
    """The `strata2:` block (search + other years); also sets st['extra_eras'] for the config check."""
    s2 = cfg.get("strata2")
    if not s2:
        sys.exit("ERROR: no strata2 block in the config")
    for k in ("search_year", "start_dir", "max_passes", "years", "scores", "plural_year", "transfer",
              "transfer_fallback", "new_eras", "layer_source"):
        if k not in s2:
            sys.exit(f"ERROR: strata2.{k} missing")
    s2["search_year"], s2["plural_year"], s2["max_passes"] = (int(s2["search_year"]), int(s2["plural_year"]),
                                                              int(s2["max_passes"]))
    s2["years"] = sorted(int(y) for y in s2["years"])
    s2["scores"] = {int(y): dict(v or {}) for y, v in s2["scores"].items()}
    s2["new_eras"] = {k: sorted(int(y) for y in v) for k, v in (s2["new_eras"] or {}).items()}
    s2["layer_source"] = {int(y): str(v) for y, v in (s2["layer_source"] or {}).items()}
    base, sy = st["base_label"], s2["search_year"]
    if sy not in st["scores"]:
        sys.exit(f"ERROR: strata2.search_year {sy} is not a strata year {st['years']}")
    if s2["max_passes"] < 1:
        sys.exit("ERROR: strata2.max_passes must be >= 1")
    if set(s2["scores"]) != set(s2["years"]) or sy in s2["years"]:
        sys.exit(f"ERROR: strata2.scores years {sorted(s2['scores'])} != strata2.years {s2['years']} (without {sy})")
    labels = {base, *st["scores"][sy]}
    if set(s2["transfer"]) != labels:
        sys.exit(f"ERROR: strata2.transfer keys {sorted(s2['transfer'])} != the {sy} scores {sorted(labels)}")
    for y, sc in s2["scores"].items():
        if base in sc:
            sys.exit(f"ERROR: strata2.scores {y}: {base} is the base, always a candidate, not listed")
        for k, v in sc.items():
            if st["scores"][sy].get(k) != v:
                sys.exit(f"ERROR: strata2.scores {y} {k}: {v} != the {sy} score {st['scores'][sy].get(k)}")
    for k, ys in s2["new_eras"].items():
        if k not in st["new_versions"]:
            sys.exit(f"ERROR: strata2.new_eras {k} is not a strata.new_versions label")
        for y in s2["years"]:
            if (k in s2["scores"][y]) != (y in ys):
                sys.exit(f"ERROR: strata2: score {k} in {y} needs its era Y{y} in new_eras (and only then)")
    st["extra_eras"] = s2["new_eras"]
    return s2


# ---------------------------------------------------------------- config check (new versions)

def check_new_configs(st: dict) -> list[str]:
    """Problems of the new versions' configs against v5.7 (empty list = CONFIG OK)."""
    import yaml

    import common

    def load(p):
        return yaml.safe_load(Path(p).read_text(encoding="utf-8"))

    base = load(st["model_config"])
    pq = load(st["plural_from"])
    out = []
    if base.get("version") != st["base"]:
        out.append(f"{st['model_config']}: version {base.get('version')} != strata.base {st['base']}")
    beras = base.get("eras") or {}
    if not beras.get("Y2010"):
        return out + [f"{st['model_config']}: no era Y2010"]
    study = load(common.resolve_repo_path(base["study_area"], Path(st["model_config"])))
    layers = {d["name"]: d for d in study.get("layers", [])}
    for label, spec in st["new_versions"].items():
        p = spec["config"]
        m = load(p)
        add = list(spec["add"])
        want = f"{st['base']}_{label}"
        if m.get("version") != want:
            out.append(f"{p}: version {m.get('version')} != {want}")
        if st["scores"].get(2010, {}).get(label) != want:
            out.append(f"strata.scores 2010 {label}: {st['scores'].get(2010, {}).get(label)} != {want}")
        eyears = sorted({2010, *st.get("extra_eras", {}).get(label, [])})
        if m.get("years") != eyears:
            out.append(f"{p}: years {m.get('years')} != {eyears}")
        era = {}
        for y in eyears:
            be = beras.get(f"Y{y}")
            if not be or be.get("years") != [y]:
                out.append(f"{st['model_config']}: no one-year era Y{y}")
                continue
            era[f"Y{y}"] = {"years": [y], "features": list(be["features"]) + add}
        if m.get("eras") != era:
            out.append(f"{p}: eras {m.get('eras')} != v5.7's {list(era)} + {add}: {era}")
        if m.get("compare_with") != st["base"]:
            out.append(f"{p}: compare_with {m.get('compare_with')} != {st['base']}")
        if "plural" in add:
            if m.get("plural") != pq.get("plural"):
                out.append(f"{p}: plural block {m.get('plural')} != {st['plural_from']}'s {pq.get('plural')}")
        elif "plural" in m:
            out.append(f"{p}: a plural block without the feature plural")
        fg, bg = m.get("feature_groups") or {}, base.get("feature_groups") or {}
        extra = {k: v for k, v in fg.items() if k not in bg}
        if any(fg.get(k) != v for k, v in bg.items()) or sorted(sum(extra.values(), [])) != sorted(add):
            out.append(f"{p}: feature_groups != v5.7's + groups of exactly {add}: {fg}")
        for k in sorted((set(base) | set(m)) - set(CONFIG_FREE)):
            if base.get(k) != m.get(k):
                out.append(f"{p}: {k} {m.get(k)!r} != v5.7's {base.get(k)!r}")
        for f in add:
            lay = st["plural_layer"] if f == "plural" else common.LAYER_FEATURES.get(f)
            if f == "plural" and m.get("plural"):
                lay = m["plural"].get("layer")
            yrs = (layers.get(lay) or {}).get("years")
            for y in eyears:
                if lay is None or lay not in layers or not (isinstance(yrs, list) and y in yrs):
                    out.append(f"{p}: feature {f}: layer {lay} with {y} not in the study area {base['study_area']}")
        try:
            common.load_config(Path(p))
        except SystemExit as e:
            out.append(f"{p}: common.load_config: {e}")
    lay = layers.get(st["plural_layer"]) or {}
    if not (isinstance(lay.get("years"), list) and set(st["years"]) <= set(lay["years"])):
        out.append(f"study area: layer {st['plural_layer']} lacks years {st['years']}")
    return out


# ---------------------------------------------------------------- breaks and strata

def quantile_breaks(plural: np.ndarray, smod_type: np.ndarray) -> dict:
    """t1 / t2 by quantile matching on cell counts over the cells with a SMOD type (>= 0) and a PLURAL value."""
    ok = np.isfinite(plural) & (smod_type >= 0)
    if not ok.any():
        sys.exit("ERROR: breaks: no cell with a SMOD class and a PLURAL value")
    p, s = plural[ok].astype(np.float64), smod_type[ok]
    su, sup = float(np.mean(s == 0)), float(np.mean(s <= 1))
    if su <= 0 or sup >= 1:
        sys.exit(f"ERROR: breaks: SMOD urban share {su} / urban + peri_urban share {sup}: no break in (0, 1)")
    t1 = float(np.quantile(p, su, method="inverted_cdf"))
    t2 = float(np.quantile(p, sup, method="inverted_cdf"))
    return {"t1": t1, "t2": t2, "smod_urban": su, "smod_urban_peri": sup, "n": int(ok.sum()),
            "reached_t1": float(np.mean(p <= t1)), "reached_t2": float(np.mean(p <= t2))}


def area_types(plural: np.ndarray, t1: float, t2: float) -> np.ndarray:
    t = np.full(len(plural), NONE, np.int8)
    fin = np.isfinite(plural)
    t[fin & (plural <= t1)] = 0
    t[fin & (plural > t1) & (plural <= t2)] = 1
    t[fin & (plural > t2)] = 2
    return t


def confusion(ptype: np.ndarray, smod_type: np.ndarray) -> np.ndarray:
    """(3, 3) cells: rows PLURAL type, columns SMOD type, over cells with both."""
    ok = (ptype < NONE) & (smod_type >= 0)
    return np.bincount(ptype[ok].astype(np.int64) * 3 + smod_type[ok], minlength=9).reshape(3, 3)


def swap_cells(k: np.ndarray, v: np.ndarray, s: np.ndarray) -> tuple[np.ndarray, int]:
    """New values of the cells of one or more strata: cap (v's sum per key) x s / sum(s) per key; a key with people
    and score sum 0 keeps v. Returns (values, number of such keys)."""
    L = int(k.max()) + 1 if len(k) else 0
    cap = np.bincount(k, weights=v, minlength=L)
    ssum = np.bincount(k, weights=s, minlength=L)
    zero = ssum <= 0
    new = np.where(zero[k], v, cap[k] * s / np.where(zero, 1.0, ssum)[k])
    return new, int((zero & (cap > 0)).sum())


def choose(train_mdape: dict, base: str, min_gain: float) -> tuple[str, str, float]:
    """(chosen, best, gain): the lowest TRAIN MdAPE among the non-base scores (a tie -> the first); chosen if it beats
    the base by more than min_gain (pp; float tolerance 1e-9, so 20.0 - 19.9 is not more than 0.1), else the base."""
    others = [s for s in train_mdape if s != base and np.isfinite(train_mdape[s])]
    if not others:
        return base, base, 0.0
    best = min(others, key=lambda s: train_mdape[s])               # min keeps the first of equal values
    gain = float(train_mdape[base] - train_mdape[best])
    return (best if gain > min_gain + GAIN_TOL else base), best, gain


# ---------------------------------------------------------------- one strip

def strata_strip(task):
    try:
        return _strata_strip(*task)
    except BaseException as e:   # sys.exit in a pool worker would hang the pool
        raise RuntimeError(f"strip {task[0]}-{task[1]}: {type(e).__name__}: {e}") from None


def _strata_strip(r0: int, r1: int, ctx: dict) -> dict:
    """cap_allocation._transfer_strip's cells (mask, county, group, v57, tract id, PLURAL) + the score maps' cells and,
    in the calibration year, the SMOD area type of each cell."""
    gt, crs, W, n = ctx["grid_t"], ctx["crs"], ctx["width"], ctx["n_counties"]
    h = r1 - r0
    st = win_transform(Window(0, r0, W, h), gt)
    vm, mask = mcm.read_rows(ctx["v57"], r0, r1, gt, W)
    with rasterio.open(ctx["zones"]) as src:
        zones = src.read(1, window=Window(0, r0, W, h)).astype(np.int64)
    ci = ctx["lut"][zones]
    m = mask & (ci >= 0)
    info = {"mask_cells_no_county": int((mask & (ci < 0)).sum())}
    v57 = np.where(mask, vm, 0.0)
    bui, bvalid = mcm.read_rows(ctx["bui"], r0, r1, gt, W)
    info["bui_nodata_in_mask"] = int((m & ~bvalid).sum())
    bui = np.where(bvalid, bui, -1.0)
    nb = ecmt.read_on_box(ctx["nobuilt"], st, (h, W), crs)
    ctype = ecd.cell_types(bui, nb)
    key = (ci * NT + ctype)[m]
    L = n * NT
    acc = {"cells": np.bincount(key, minlength=L).astype(np.int64), "v57": np.bincount(key, weights=v57[m], minlength=L)}
    tid = ca._SHARED["tid"][r0:r1]
    info["tract_cells_outside_mask"] = int(((tid > 0) & ~m).sum())
    pl, pvalid = mcm.read_rows(ctx["plural"], r0, r1, gt, W)
    info["plural_nodata_in_mask"] = int((m & ~pvalid).sum())
    cells = {"ci": ci[m].astype(np.int32), "grp": ctype[m].astype(np.int8), "v57": v57[m].astype(np.float32),
             "tid": tid[m].astype(np.int32), "plural": np.where(pvalid, pl, np.nan)[m].astype(np.float32)}
    for k, path in ctx["scores"].items():
        a, valid = mcm.read_rows(path, r0, r1, gt, W)
        info[f"{k}_mask_cells_without_value"] = int((m & ~valid).sum())
        info[f"{k}_people_outside_mask"] = float(a[valid & ~m].sum())
        cells[f"s_{k}"] = np.where(m & valid, a, 0.0)[m].astype(np.float32)
    if ctx.get("smod") is not None:
        codes = db.smod_on_cells(ctx["smod"], st, (h, W), crs)
        for code, cnt in db.check_codes(codes[m], ctx["smod_codes"], f"strip {r0}-{r1}").items():
            info[f"smod_code_{code}"] = cnt
        cells["smod"] = SMOD_TYPE[db.scheme_a(codes, ctx["scheme_a"])][m].astype(np.int8)
    return {"rows": (r0, r1), "acc": acc, "info": info, "cells": cells}


# ---------------------------------------------------------------- tracts

def metric_row(year, method, part, obs, est, nc, zone, mape_min) -> dict:
    r = tv.metrics(obs, est, nc * tv.CELL_KM2)
    return {"year": year, "method": method, "part": part, "n": int(len(obs)), "counties": int(pd.unique(zone).size),
            **r, "mape": mape(obs, est, mape_min), "mape_n": int((obs >= mape_min).sum())}


def mdape(obs, est) -> float:
    return tv.metrics(obs, est, np.ones(len(obs)))["mdape"]


def tract_types(tid: np.ndarray, types: np.ndarray, nt: int, tpos: np.ndarray) -> np.ndarray:
    """Area type name per evaluated tract: the type of most of its cells (tie -> the more urban); none without."""
    cnt = np.bincount(tid.astype(np.int64) * NTY + types, minlength=nt * NTY).reshape(nt, NTY)[tpos, :3]
    out = np.array(AREA_TYPES, object)[cnt.argmax(axis=1)]
    return np.where(cnt.sum(axis=1) > 0, out, "none")


# ---------------------------------------------------------------- figure

def draw(path: Path, tm: pd.DataFrame, ss: pd.DataFrame, years: list):
    plots = ecm._plots()
    plt = plots.plt
    fig = plt.figure(figsize=(4.4 * len(years), 8.0), dpi=150, layout="constrained")
    axes = fig.subplots(2, len(years), squeeze=False)
    for j, y in enumerate(years):
        ax = axes[0, j]
        d = tm[(tm["year"] == y) & (tm["part"] == "all")]
        ref = d[d["method"] == REF]
        if ref.empty or not ref["n"].iloc[0]:
            ax.text(0.5, 0.5, f"{y}: no TEST tracts", transform=ax.transAxes, ha="center", fontsize=9)
            ax.set_axis_off()
        else:
            ms = list(d["method"])
            cols = [plots.MUTED if m == REF else (plots.SERIES[0] if m == "combined" else plots.SERIES[1]) for m in ms]
            ax.bar(range(len(ms)), d["mdape"], color=cols, width=0.65)
            ax.axhline(ref["mdape"].iloc[0], color=plots.MUTED, lw=1, ls="--")
            lo = float(np.nanmin(d["mdape"]))
            ax.set_ylim(max(0.0, lo - 5), float(np.nanmax(d["mdape"])) + 2)
            ax.set_xticks(range(len(ms)), [m.replace("full_", "full ") for m in ms], fontsize=7, rotation=30,
                          ha="right")
            ax.set_title(f"{y}: TEST tracts {int(ref['n'].iloc[0])} ({int(ref['counties'].iloc[0])} counties)",
                         fontsize=9, color=plots.INK)
        ax = axes[1, j]
        e = ss[(ss["year"] == y) & (ss["best"])]
        short = {"peri_urban": "peri", "no_record": "no rec", "undated": "undat"}
        lab = [f"{short.get(t, t)} {short.get(g, g)}" for t, g in zip(e["area_type"], e["group"])]
        col = [plots.SERIES[0] if c else plots.GRID for c in e["chosen"]]
        ax.bar(range(len(e)), e["test_d_mdape"], color=col, width=0.65)
        ax.axhline(0, color=plots.MUTED, lw=0.8)
        ax.set_xticks(range(len(e)), [f"{lb}\n{s}" for lb, s in zip(lab, e["score"])], fontsize=6.5, rotation=45,
                      ha="right")
        ax.set_title(f"{y}: best single-stratum swap (TRAIN), TEST d MdAPE\ncoloured = chosen (gain > rule)",
                     fontsize=8.5, color=plots.INK)
        for a in axes[:, j]:
            a.spines[["top", "right"]].set_visible(False)
            a.grid(axis="y", color=plots.GRID, lw=0.6)
            a.set_axisbelow(True)
            a.tick_params(labelsize=7.5, colors=plots.INK)
    axes[0, 0].set_ylabel("tract MdAPE, % (TEST-county tracts)", fontsize=8, color=plots.INK)
    axes[1, 0].set_ylabel("d MdAPE vs v5.7, pp (TEST)", fontsize=8, color=plots.INK)
    fig.suptitle("Strata (PLURAL area type x cell group): v5.7's people per county stratum, cells ordered by another "
                 "model\nv5.7 = dashed line; combined = every stratum's chosen score (chosen on TRAIN-county tracts)",
                 fontsize=9.5, color=plots.INK)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    log.info("  wrote %s", path)


# ---------------------------------------------------------------- run

def year_inputs(args, st, rb, model, year: int, check: bool) -> tuple[dict, dict, list]:
    import common
    cut = args.cutout_root / model["name"]
    maps = args.dasym_root / model["name"]
    p = {"zones": cut / "zones" / f"zones_{year}.tif", "zones_csv": cut / "zones" / f"zones_{year}.csv",
         "bui": common.layer_path(cut, "BUI", year), "v57": maps / st["base"] / "predictions" / f"pop_{year}.tif",
         "plural": common.layer_path(cut, st["plural_layer"], year), "tracts": args.tract_dir / f"tracts_{year}.gpkg",
         "tract_errors": ca.ypath(st["tract_errors"], year)}
    miss = [f"{year} {k} {v}" for k, v in p.items() if not Path(v).exists()]
    scores = {k: maps / v / "predictions" / f"pop_{year}.tif" for k, v in st["scores"][year].items()}
    new = {f"{st['base']}_{k}" for k in st["new_versions"]}
    for k, v in scores.items():
        made_here = st["scores"][year][k] in new
        if not v.exists():
            if check and made_here:
                log.info("  input %d score %-8s %s  (made by this chain)", year, k, v)
            else:
                miss.append(f"{year} score {k} {v}")
        else:
            log.info("  input %d score %-8s %s", year, k, v)
    if year == st["calib_year"]:
        path, note = resolve(args.data_root, rb["smod"], year)
        p["smod"] = path
        if path is None:
            miss.append(f"GHS-SMOD {year}: {note}")
    for k, v in p.items():
        log.info("  input %d %-13s %s%s", year, k, v, "" if v is not None and Path(v).exists() else "  MISSING")
    return p, scores, miss


def run(args, cfg, st, rb):
    t_start = time.time()
    for k in ("data_root", "dasym_root", "cutout_root", "tract_dir"):
        if getattr(args, k) is None:
            sys.exit(f"ERROR: run needs --{k.replace('_', '-')}")
    model = mcm.model_settings(Path(st["model_config"]))
    if model["version"] != st["base"]:
        sys.exit(f"ERROR: {st['model_config']} is {model['version']}, strata.base is {st['base']}")
    args.name = model["name"]
    cal = st["calib_year"]
    order = [cal] + [y for y in st["years"] if y != cal]
    ins, maps, miss = {}, {}, []
    for y in order:
        ins[y], maps[y], m = year_inputs(args, st, rb, model, y, args.check)
        miss += m
    tracked = {k: Path(st[k]) for k in ("split", "exclusions", "county_class")}
    for k, v in tracked.items():
        log.info("  input %-13s %s%s", k, v, "" if v.exists() else "  MISSING")
        if not v.exists():
            miss.append(f"{k} {v}")
    nb, how = ecd.nobuilt_path(args)
    log.info("  input NobuiltYear source: %s (%s)", nb, how)
    if nb is None:
        miss.append(f"NobuiltYear: {how}")
    probs = check_new_configs(st)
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
        log.info("CHECK OK: inputs for %s (breaks from %d), scores %s, block_rows %d", order, cal,
                 {y: list(v) for y, v in maps.items()}, block_rows)
        return 0
    base = st["base_label"]
    log.info("RULE area type: PLURAL <= t1 urban, t1 < PLURAL <= t2 peri_urban, PLURAL > t2 rural, nodata none (kept "
             "at v5.7); t1 / t2 once from %d: smallest PLURAL value with share(PLURAL <= t) >= the GHS-SMOD %d urban "
             "(urban + peri_urban) cell share over the mask cells with a SMOD class (scheme A per cell) and a PLURAL "
             "value; used for every year. GHS-SMOD enters only t1 / t2; no GHS cell value is used anywhere else", cal,
             cal)
    log.info("RULE allocation: v5.7's people per county x area type x cell group; inside a stratum cap x score / "
             "sum(score), score = a model's cell people; a county stratum with score sum 0 keeps v5.7")
    log.info("RULE selection: per year and stratum one swap (others %s), MdAPE on TRAIN-county tracts (%s); the best "
             "score if it beats %s by more than %.2f pp, else %s; combined = every chosen score; reported on TEST-"
             "county tracts only; TEST tracts never enter the choice", base, st["split"], base, st["min_gain_pp"],
             base)
    cls_t = pd.read_csv(tracked["county_class"])
    cclass = dict(zip(cls_t["GISJOIN"], cls_t["county_class"]))
    split = pd.read_csv(tracked["split"])
    spart = dict(zip(split["GISJOIN"], split["part"]))
    excl = set(pd.read_csv(tracked["exclusions"])["GISJOIN"])
    mape_min = float(st["mape_min"])
    br_rows, sc_rows, ss_rows, ch_rows, tm_rows = [], [], [], [], []
    brk = None
    for y in order:
        ty = time.time()
        log.info("===== %d%s =====", y, " (calibration year of the breaks)" if y == cal else "")
        p = ins[y]
        extra = {"nobuilt": nb, "products": {}, "scores": maps[y], "smod": p.get("smod"),
                 "smod_codes": rb["smod"]["codes"], "scheme_a": rb["smod"]["scheme_a"]}
        yp = ca.year_pass(args, model, p, y, extra, block_rows, strata_strip)
        ct, c, tr, n = yp["ct"], yp["c"], yp["tr"], yp["n"]
        plural = c["plural"].astype(np.float64)
        if y == cal:
            brk = quantile_breaks(plural, c["smod"].astype(np.int64))
            log.info("BREAKS t1 = %.6f, t2 = %.6f from %d cells: SMOD urban share %.4f (PLURAL <= t1: %.4f), urban + "
                     "peri_urban %.4f (PLURAL <= t2: %.4f)", brk["t1"], brk["t2"], brk["n"], brk["smod_urban"],
                     brk["reached_t1"], brk["smod_urban_peri"], brk["reached_t2"])
            if not brk["t1"] < brk["t2"]:
                log.warning("  t1 = t2: peri_urban is empty")
            for nm, tgt, rch in (("t1", "smod_urban", "reached_t1"), ("t2", "smod_urban_peri", "reached_t2")):
                br_rows.append({"section": "break", "year": y, "name": nm, "value": brk[nm], "share": brk[tgt],
                                "reached_share": brk[rch], "cells": brk["n"]})
            sm = c["smod"].astype(np.int64)
            for i, nm in enumerate(AREA_TYPES):
                k = int(((sm == i) & np.isfinite(plural)).sum())
                br_rows.append({"section": "smod_share", "year": y, "smod_class": nm, "cells": k,
                                "share": k / brk["n"]})
            br_rows.append({"section": "smod_share", "year": y, "smod_class": "left_out (water / nodata / no PLURAL)",
                            "cells": int(len(sm) - brk["n"])})
            ptype = area_types(plural, brk["t1"], brk["t2"])
            cm = confusion(ptype, sm)
            for i, a in enumerate(AREA_TYPES):
                for j, b in enumerate(AREA_TYPES):
                    br_rows.append({"section": "confusion", "year": y, "plural_class": a, "smod_class": b,
                                    "cells": int(cm[i, j]), "share": cm[i, j] / cm.sum()})
            agree = float(np.trace(cm) / cm.sum())
            br_rows.append({"section": "agreement", "year": y, "value": agree, "cells": int(cm.sum())})
            log.info("  confusion PLURAL type (rows) x SMOD class (columns), cells:\n%s\n  agreement %.4f",
                     pd.DataFrame(cm, index=AREA_TYPES, columns=AREA_TYPES).to_string(), agree)
            del c["smod"], sm
        types = area_types(plural, brk["t1"], brk["t2"])
        del plural
        stratum = types.astype(np.int64) * NT + c["grp"]
        ci = c["ci"].astype(np.int64)
        key = ci * NS + stratum
        v = c["v57"].astype(np.float64)
        tc = np.bincount(types, minlength=NTY)
        for i, nm in enumerate(TYPE_NAMES):
            br_rows.append({"section": "type_share", "year": y, "plural_class": nm, "cells": int(tc[i]),
                            "share": tc[i] / tc.sum()})
        log.info("  area type cells %d: %s", y, dict(zip(TYPE_NAMES, tc.tolist())))
        scnt = np.bincount(stratum, minlength=NS)
        sppl = np.bincount(stratum, weights=v, minlength=NS)
        kc = np.bincount(key, minlength=n * NS).reshape(n, NS)
        for s in range(NS):
            sc_rows.append({"year": y, "area_type": TYPE_NAMES[s // NT], "group": GROUPS[s % NT], "cells": int(scnt[s]),
                            "counties": int((kc[:, s] > 0).sum()), "people_v57": float(sppl[s]),
                            "people_share": float(sppl[s] / sppl.sum())})
        # tracts: TRAIN / TEST county label of the split
        tp_ = tr["zone_gisjoin"].map(spart).fillna("none").to_numpy()
        if "part" in tr:
            bad = (tr["part"].isin(["train", "test"]).to_numpy() & (tr["part"].to_numpy() != tp_))
            if bad.any():
                sys.exit(f"ERROR: {y}: {int(bad.sum())} tracts whose part differs from {st['split']}")
        trn, tst = tp_ == "train", tp_ == "test"
        obs, ncell = tr["pop_obs"].to_numpy(float), tr["n_cells"].to_numpy(float)
        log.info("  tracts %d: TRAIN counties %d tracts (%d counties), TEST counties %d tracts (%d counties), other %d",
                 y, int(trn.sum()), tr["zone_gisjoin"][trn].nunique(), int(tst.sum()), tr["zone_gisjoin"][tst].nunique(),
                 int((~trn & ~tst).sum()))
        tid, nt, tpos = c["tid"], yp["nt"], yp["tpos"]

        def tsum(x):
            return np.bincount(tid, weights=x, minlength=nt)[tpos]

        # base = score v57 everywhere
        allv, nz = swap_cells(key, v, v)
        if not np.allclose(allv, v, rtol=1e-9, atol=1e-9):
            sys.exit(f"ERROR: {y}: score v57 everywhere != v5.7 cells")
        base_ts = tsum(allv)
        want = tr["pop_model"].to_numpy(float)
        if not np.allclose(base_ts, want, rtol=1e-9, atol=1e-6):
            i = int(np.flatnonzero(~np.isclose(base_ts, want, rtol=1e-9, atol=1e-6))[0])
            sys.exit(f"ERROR: {y}: tract {tr['GISJOIN'].iloc[i]}: score v57 {base_ts[i]}, v5.7 file {want[i]}")
        log.info("  MATCH %d: score v57 everywhere = v5.7 cells and %d tract sums of %s", y, len(tr),
                 p["tract_errors"].name)
        P = ct[f"census_pop_{y}"].to_numpy(float)
        del allv
        sel = {s: np.flatnonzero(stratum == s) for s in range(NTY * NT - NT)}   # the 9 strata (type none left out)
        b_tr, b_te = mdape(obs[trn], base_ts[trn]), mdape(obs[tst], base_ts[tst])
        cands = list(maps[y])
        new_cells: dict = {}
        for s, ix in sel.items():
            at, gr = TYPE_NAMES[s // NT], GROUPS[s % NT]
            res = {base: (b_tr, b_te, 0)}
            for k in cands:
                sc = c[f"s_{k}"][ix].astype(np.float64)
                new, nz = swap_cells(key[ix], v[ix], sc)
                kk = key[ix]
                L = int(kk.max()) + 1 if len(kk) else 0
                if not np.allclose(np.bincount(kk, weights=new, minlength=L), np.bincount(kk, weights=v[ix],
                                                                                          minlength=L),
                                   rtol=1e-9, atol=1e-6):
                    sys.exit(f"ERROR: {y} {at} {gr} {k}: county stratum sums changed")
                ts = base_ts + np.bincount(tid[ix], weights=new - v[ix], minlength=nt)[tpos]
                res[k] = (mdape(obs[trn], ts[trn]), mdape(obs[tst], ts[tst]), nz)
                new_cells[(s, k)] = new
            chosen, best, gain = choose({k: r[0] for k, r in res.items()}, base, st["min_gain_pp"])
            for k, (a, b, nz) in res.items():
                ss_rows.append({"year": y, "area_type": at, "group": gr, "score": k, "cells": len(ix),
                                "train_mdape": a, "train_d_mdape": a - b_tr, "test_mdape": b, "test_d_mdape": b - b_te,
                                "county_strata_kept_v57": nz, "best": k == best, "chosen": k == chosen})
            ch_rows.append({"year": y, "area_type": at, "group": gr, "cells": len(ix), "chosen": chosen,
                            "train_mdape_v57": b_tr, "best_score": best, "best_train_mdape": res[best][0],
                            "gain_pp": gain, "min_gain_pp": st["min_gain_pp"]})
            log.info("  %-10s %-9s %9d cells: TRAIN MdAPE %s -> chosen %s (gain %.3f pp)", at, gr, len(ix),
                     {k: round(r[0], 3) for k, r in res.items()}, chosen, gain)
            for k in cands:
                if k != chosen:
                    new_cells.pop((s, k), None)
        # combined
        comb = v.copy()
        for (s, k), new in new_cells.items():
            comb[sel[s]] = new
        del new_cells
        if not np.allclose(np.bincount(key, weights=comb, minlength=n * NS), np.bincount(key, weights=v,
                                                                                         minlength=n * NS),
                           rtol=1e-9, atol=1e-6):
            sys.exit(f"ERROR: {y}: combined: county stratum sums changed")
        cs = np.bincount(ci, weights=comb, minlength=n)
        d = np.abs(cs - P) / np.where(P > 0, P, 1)
        if not (d < 1e-6).all():
            sys.exit(f"ERROR: {y}: combined: county sums != census in {int((d >= 1e-6).sum())} counties")
        log.info("  combined %d: county x stratum sums = v5.7, county sums = census (max %.1e)", y, float(d.max()))
        ests = {REF: tr["pop_model"].to_numpy(float), "combined": tsum(comb)}
        for k in cands:
            ests[f"full_{k}"] = tsum(c[f"s_{k}"].astype(np.float64))
        # TEST parts
        tt = tr[tst].reset_index(drop=True)
        parts = {k: m for k, m in ca.tract_parts(tt, excl, cclass).items() if k not in ("train", "test")}
        ttype = tract_types(tid, types, nt, tpos)[tst]
        for a in (*AREA_TYPES, "none"):
            if a != "none" or (ttype == "none").any():
                parts[f"type_{a}"] = ttype == a
        o, nc_, z = obs[tst], ncell[tst], tt["zone_gisjoin"].to_numpy()
        rows = []
        for meth, est in ests.items():
            e = est[tst]
            for part, m in parts.items():
                rows.append(metric_row(y, meth, part, o[m], e[m], nc_[m], z[m], mape_min))
        r = pd.DataFrame(rows)
        ref = r[r["method"] == REF].set_index("part")
        for k in ("mdape", "mape", "r2_log"):
            r[f"d_{k}"] = r[k].to_numpy() - ref.loc[r["part"], k].to_numpy()
        tm_rows.append(r)
        log.info("  TEST MdAPE %d (all): %s", y, r[r["part"] == "all"].set_index("method")["mdape"].round(3).to_dict())
        del c, yp, comb, key, stratum, types, v
        log.info("  %d done (%.0f s)", y, time.time() - ty)
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    cols = ["section", "year", "name", "plural_class", "smod_class", "cells", "share", "reached_share", "value"]
    brt = pd.DataFrame(br_rows).reindex(columns=cols)
    sct, sst, cht = pd.DataFrame(sc_rows), pd.DataFrame(ss_rows), pd.DataFrame(ch_rows)
    tm = pd.concat(tm_rows, ignore_index=True)
    brt.to_csv(out / "breaks.csv", index=False)
    sct.to_csv(out / "strata_cells.csv", index=False)
    sst.to_csv(out / "stratum_scores.csv", index=False)
    cht.to_csv(out / "chosen.csv", index=False)
    tm.to_csv(out / "test_metrics.csv", index=False)
    draw(out / "strata_mdape.png", tm, sst, st["years"])
    with pd.option_context("display.width", 250, "display.max_rows", 500, "display.max_columns", 40):
        log.info("SUMMARY breaks:\n%s", brt[brt["section"].isin(["break", "agreement"])].dropna(axis=1, how="all")
                 .to_string(index=False))
        log.info("SUMMARY area type shares by year:\n%s", brt[brt["section"] == "type_share"].pivot_table(
            index="plural_class", columns="year", values="share", sort=False).round(4).to_string())
        log.info("SUMMARY strata cells / v5.7 people share:\n%s", sct.pivot_table(
            index=["area_type", "group"], columns="year", values=["cells", "people_share"], sort=False).to_string())
        log.info("SUMMARY chosen:\n%s", cht.round(3).to_string(index=False))
        log.info("SUMMARY stratum scores (TRAIN / TEST d_mdape):\n%s", sst.pivot_table(
            index=["year", "area_type", "group"], columns="score", values=["train_d_mdape", "test_d_mdape"],
            sort=False).round(3).to_string())
        log.info("SUMMARY TEST MdAPE by year, method and part:\n%s", tm.pivot_table(
            index=["year", "method"], columns="part", values="mdape", sort=False).round(2).to_string())
    log.info("wrote %s (5 tables + 1 PNG), %.0f s", out, time.time() - t_start)
    log.info("DONE")
    return 0


# ================================================================ Strata 2: coordinate search + other years

STRATA9 = list(range(NS - NT))                           # urban built, urban undated, ..., rural no_record
SET_METRIC_COLS = ("n", "counties", "rmse", "mae", "mdape", "r2_log", "r2_logdens", "mape", "mape_n")


def sname(s: int) -> str:
    return f"{TYPE_NAMES[s // NT]} {GROUPS[s % NT]}"


def coordinate_search(start: dict, cands: list, train_of, min_gain: float, max_passes: int):
    """Coordinate search over the strata (STRATA9 order). start: {stratum: score}; cands: score labels in config order
    (the base first); train_of(choice) -> TRAIN MdAPE. Per stratum every candidate is scored with the other strata at
    their CURRENT choice (changes of the same pass included); `choose` with the current score as base: switch to the
    best other score if it beats the current by more than min_gain (tie -> the first in cands), else keep. Passes until
    one changes nothing, at most max_passes. Returns (final, rows, converged, passes)."""
    cur = dict(start)
    rows = []
    for p in range(1, max_passes + 1):
        changed = 0
        for step, s in enumerate(STRATA9, 1):
            res = {k: train_of({**cur, s: k}) for k in cands}
            old = cur[s]
            new, best, gain = choose(res, old, min_gain)
            rows.append({"pass": p, "step": step, "area_type": TYPE_NAMES[s // NT], "group": GROUPS[s % NT],
                         "current": old, "best": best, "new": new, "changed": new != old,
                         "train_mdape_current": res[old], "train_mdape_best": res[best], "gain_pp": gain,
                         **{f"train_{k}": v for k, v in res.items()}})
            if new != old:
                log.info("    pass %d %-21s %s -> %s (TRAIN %.4f -> %.4f, gain %.3f pp)", p, sname(s), old, new,
                         res[old], res[new], gain)
                cur[s] = new
                changed += 1
        log.info("    pass %d: %d strata changed, set TRAIN MdAPE %.4f", p, changed, train_of(cur))
        if not changed:
            return cur, rows, True, p
    log.warning("    max passes %d reached with changes in the last pass: the search stopped there", max_passes)
    return cur, rows, False, max_passes


def transfer_set(final: dict, mapping: dict, fallback: dict, cands: list) -> tuple[dict, dict]:
    """Rule transfer: each stratum's 2010 score -> mapping[score]; a mapped score that is not a candidate of the year
    -> fallback[mapped]. Returns ({stratum: score}, {2010 score: (score, rule)})."""
    rules = {}
    for k in mapping:
        m = mapping[k]
        rule = "same feature" if m == k else f"{k} -> {m} (no PLURAL grid)"
        if m not in cands:
            f = fallback.get(m)
            if f is None or f not in cands:
                sys.exit(f"ERROR: transfer: {k} -> {m}, not a candidate {cands} and no fallback")
            rule = f"{k} -> {f} (no {m} in this year{'' if m == k else '; no PLURAL grid'})"
            m = f
        rules[k] = (m, rule)
    return {s: rules[k][0] for s, k in final.items()}, rules


def s2_inputs(args, st, s2, model, year: int, check: bool) -> tuple[dict, dict, list]:
    import common
    cut = args.cutout_root / model["name"]
    maps = args.dasym_root / model["name"]
    py = year if year == s2["search_year"] else s2["plural_year"]
    p = {"zones": cut / "zones" / f"zones_{year}.tif", "zones_csv": cut / "zones" / f"zones_{year}.csv",
         "bui": common.layer_path(cut, "BUI", year), "v57": maps / st["base"] / "predictions" / f"pop_{year}.tif",
         "plural": common.layer_path(cut, st["plural_layer"], py), "tracts": args.tract_dir / f"tracts_{year}.gpkg",
         "tract_errors": ca.ypath(st["tract_errors"], year)}
    miss = [f"{year} {k} {v}" for k, v in p.items() if not Path(v).exists()]
    sc = st["scores"][year] if year == s2["search_year"] else s2["scores"][year]
    scores = {k: maps / v / "predictions" / f"pop_{year}.tif" for k, v in sc.items()}
    for k, v in scores.items():
        made_here = year != s2["search_year"]
        if not v.exists():
            if check and made_here:
                log.info("  input %d score %-8s %s  (made by this chain)", year, k, v)
            else:
                miss.append(f"{year} score {k} {v}")
        else:
            log.info("  input %d score %-8s %s", year, k, v)
    for k, v in p.items():
        log.info("  input %d %-13s %s%s", year, k, v, "" if Path(v).exists() else "  MISSING")
    if py != year:
        log.info("  AREA TYPE %d: PLURAL %d with the %d breaks (no PLURAL grid for %d)", year, py, s2["search_year"],
                 year)
    return p, scores, miss


def read_start(sd: Path, year: int) -> dict:
    """The strata run's tables: breaks, chosen set, TEST metrics, strata cells of `year`."""
    f = {k: sd / f"{k}.csv" for k in ("breaks", "chosen", "test_metrics", "strata_cells")}
    miss = [str(v) for v in f.values() if not v.exists()]
    if miss:
        sys.exit(f"ERROR: strata run tables missing: {miss}")
    br = pd.read_csv(f["breaks"], float_precision="round_trip")   # exact t1 / t2 (cells lie exactly on them)
    b = br[br["section"] == "break"].set_index("name")["value"]
    ch = pd.read_csv(f["chosen"])
    ch = ch[ch["year"] == year]
    start = {}
    for _, r in ch.iterrows():
        start[TYPE_NAMES.index(r["area_type"]) * NT + GROUPS.index(r["group"])] = r["chosen"]
    if sorted(start) != STRATA9:
        sys.exit(f"ERROR: {f['chosen']}: {year} has strata {sorted(start)}, expected the 9")
    tm = pd.read_csv(f["test_metrics"])
    sc = pd.read_csv(f["strata_cells"])
    return {"t1": float(b["t1"]), "t2": float(b["t2"]), "start": start, "tm": tm[tm["year"] == year],
            "cells": sc[sc["year"] == year]}


def prepare_year(y: int, yp: dict, t1: float, t2: float, cands: list, base: str, spart: dict, split_name) -> dict:
    """Strata, checks (score v57 everywhere = v5.7 cells and tract file; tract part = split) and, per stratum and
    score, the change of every tract sum against v5.7 (strata are disjoint, so a set's tract sums = v5.7 + the sum of
    its strata's changes)."""
    c, tr, n = yp["c"], yp["tr"], yp["n"]
    plural = c["plural"].astype(np.float64)
    types = area_types(plural, t1, t2)
    del plural
    stratum = types.astype(np.int64) * NT + c["grp"]
    ci = c["ci"].astype(np.int64)
    key = ci * NS + stratum
    v = c["v57"].astype(np.float64)
    tp_ = tr["zone_gisjoin"].map(spart).fillna("none").to_numpy()
    if "part" in tr:
        bad = (tr["part"].isin(["train", "test"]).to_numpy() & (tr["part"].to_numpy() != tp_))
        if bad.any():
            sys.exit(f"ERROR: {y}: {int(bad.sum())} tracts whose part differs from {split_name}")
    trn, tst = tp_ == "train", tp_ == "test"
    tid, nt, tpos = c["tid"], yp["nt"], yp["tpos"]

    def tsum(x):
        return np.bincount(tid, weights=x, minlength=nt)[tpos]

    allv, _ = swap_cells(key, v, v)
    if not np.allclose(allv, v, rtol=1e-9, atol=1e-9):
        sys.exit(f"ERROR: {y}: score v57 everywhere != v5.7 cells")
    del allv
    base_ts = tsum(v)
    want = tr["pop_model"].to_numpy(float)
    if not np.allclose(base_ts, want, rtol=1e-9, atol=1e-6):
        i = int(np.flatnonzero(~np.isclose(base_ts, want, rtol=1e-9, atol=1e-6))[0])
        sys.exit(f"ERROR: {y}: tract {tr['GISJOIN'].iloc[i]}: score v57 {base_ts[i]}, v5.7 file {want[i]}")
    log.info("  MATCH %d: score v57 everywhere = v5.7 cells and %d tract sums of the v5.7 tract file", y, len(tr))
    sel = {s: np.flatnonzero(stratum == s) for s in STRATA9}
    D, Z = {}, {}
    for s, ix in sel.items():
        D[(s, base)], Z[(s, base)] = np.zeros(len(tr)), 0
        kk = key[ix]
        L = int(kk.max()) + 1 if len(kk) else 0
        for k in cands:
            if k == base:
                continue
            new, nz = swap_cells(kk, v[ix], c[f"s_{k}"][ix].astype(np.float64))
            if not np.allclose(np.bincount(kk, weights=new, minlength=L), np.bincount(kk, weights=v[ix], minlength=L),
                               rtol=1e-9, atol=1e-6):
                sys.exit(f"ERROR: {y} {sname(s)} {k}: county stratum sums changed")
            D[(s, k)] = np.bincount(tid[ix], weights=new - v[ix], minlength=nt)[tpos]
            Z[(s, k)] = nz
    cnt = np.bincount(stratum, minlength=NS)
    ppl = np.bincount(stratum, weights=v, minlength=NS)
    log.info("  %d strata (cells / v5.7 people): %s", y, {sname(s): (int(cnt[s]), round(float(ppl[s]))) for s in
                                                         range(NS - NT)} | {"none": int(cnt[NS - NT:].sum())})
    return {"c": c, "types": types, "stratum": stratum, "ci": ci, "key": key, "v": v, "n": n, "tr": tr, "ct": yp["ct"],
            "trn": trn, "tst": tst, "obs": tr["pop_obs"].to_numpy(float), "tid": tid, "nt": nt, "tpos": tpos,
            "base_ts": base_ts, "sel": sel, "D": D, "Z": Z, "cnt": cnt, "ppl": ppl, "tsum": tsum}


def set_ts(Y: dict, choice: dict) -> np.ndarray:
    ts = Y["base_ts"].copy()
    for s in STRATA9:
        ts = ts + Y["D"][(s, choice[s])]
    return ts


def train_mdape(Y: dict, choice: dict) -> float:
    """TRAIN-county tracts only: the TEST tracts never enter a choice."""
    return mdape(Y["obs"][Y["trn"]], set_ts(Y, choice)[Y["trn"]])


def combine(Y: dict, choice: dict, base: str, y: int, what: str) -> np.ndarray:
    """A set's cells (as the strata run's combined) + checks: county x stratum sums = v5.7, county sums = census,
    tract sums = v5.7 + the strata's changes."""
    v, key, n = Y["v"], Y["key"], Y["n"]
    comb = v.copy()
    for s, k in choice.items():
        if k != base:
            ix = Y["sel"][s]
            comb[ix] = swap_cells(key[ix], v[ix], Y["c"][f"s_{k}"][ix].astype(np.float64))[0]
    if not np.allclose(np.bincount(key, weights=comb, minlength=n * NS), np.bincount(key, weights=v, minlength=n * NS),
                       rtol=1e-9, atol=1e-6):
        sys.exit(f"ERROR: {y} {what}: county stratum sums changed")
    P = Y["ct"][f"census_pop_{y}"].to_numpy(float)
    cs = np.bincount(Y["ci"], weights=comb, minlength=n)
    d = np.abs(cs - P) / np.where(P > 0, P, 1)
    if not (d < 1e-6).all():
        sys.exit(f"ERROR: {y} {what}: county sums != census in {int((d >= 1e-6).sum())} counties")
    ts = Y["tsum"](comb)
    if not np.allclose(ts, set_ts(Y, choice), rtol=1e-9, atol=1e-6):
        sys.exit(f"ERROR: {y} {what}: tract sums of the cells != v5.7 + the strata's changes")
    log.info("  %s %d: county x stratum sums = v5.7, county sums = census (max %.1e), tract sums = the search's", what,
             y, float(d.max()))
    return comb


def test_rows(y: int, ests: dict, Y: dict, excl: set, cclass: dict, mape_min: float) -> pd.DataFrame:
    """TEST-county tracts, the parts of the strata run (all, dens_*, kept / excluded t070, no_gap / gap, county class,
    tract area type), d_* vs v5.7."""
    tst = Y["tst"]
    tt = Y["tr"][tst].reset_index(drop=True)
    parts = {k: m for k, m in ca.tract_parts(tt, excl, cclass).items() if k not in ("train", "test")}
    ttype = tract_types(Y["tid"], Y["types"], Y["nt"], Y["tpos"])[tst]
    for a in (*AREA_TYPES, "none"):
        if a != "none" or (ttype == "none").any():
            parts[f"type_{a}"] = ttype == a
    o, nc_, z = Y["obs"][tst], tt["n_cells"].to_numpy(float), tt["zone_gisjoin"].to_numpy()
    rows = []
    for meth, est in ests.items():
        e = est[tst]
        for part, m in parts.items():
            rows.append(metric_row(y, meth, part, o[m], e[m], nc_[m], z[m], mape_min))
    r = pd.DataFrame(rows)
    ref = r[r["method"] == REF].set_index("part")
    for k in ("mdape", "mape", "r2_log"):
        r[f"d_{k}"] = r[k].to_numpy() - ref.loc[r["part"], k].to_numpy()
    return r


def check_reproduced(new: pd.DataFrame, old: pd.DataFrame, pairs: dict, y: int, src: str = "the strata run's"):
    """The rows of `new` (methods = keys of pairs) must equal the rows of `old` (methods = values), else stop."""
    bad = []
    for nm, om in pairs.items():
        a = new[new["method"] == nm].set_index("part")
        b = old[old["method"] == om].set_index("part")
        if set(a.index) != set(b.index):
            bad.append(f"{nm}: parts {sorted(a.index)} != {sorted(b.index)}")
            continue
        for col in SET_METRIC_COLS:
            x, w = a.loc[b.index, col].to_numpy(float), b[col].to_numpy(float)
            if not np.allclose(x, w, rtol=1e-9, atol=1e-9, equal_nan=True):
                i = int(np.flatnonzero(~np.isclose(x, w, rtol=1e-9, atol=1e-9, equal_nan=True))[0])
                bad.append(f"{nm} {b.index[i]} {col}: {x[i]} != {src} {w[i]}")
    if bad:
        sys.exit(f"ERROR: {y}: {src} TEST numbers not reproduced: {bad[:10]}")
    log.info("  MATCH %d: %s = %s test_metrics.csv (%d parts, %s)", y, pairs, src,
             len(new[new["method"] == next(iter(pairs))]), ", ".join(SET_METRIC_COLS))


def set_rows(y: int, method: str, choice: dict, Y: dict, extra=None) -> list[dict]:
    tm = train_mdape(Y, choice)
    return [{"year": y, "set": method, "area_type": TYPE_NAMES[s // NT], "group": GROUPS[s % NT],
             "cells": int(Y["cnt"][s]), "people_v57": float(Y["ppl"][s]), "score": choice[s],
             "county_strata_kept_v57": Y["Z"][(s, choice[s])], "set_train_mdape": tm, **(extra or {})}
            for s in STRATA9]


def draw2(path: Path, tm: pd.DataFrame, years: list, title: str | None = None, width: float = 4.4):
    """Bars of TEST MdAPE (all, gap) per method and year; strata3's s2_* reference rows light."""
    plots = ecm._plots()
    plt = plots.plt
    fig = plt.figure(figsize=(width * len(years), 7.6), dpi=150, layout="constrained")
    axes = fig.subplots(2, len(years), squeeze=False)
    hi = {"search": plots.SERIES[0], "transfer": plots.SERIES[0], "per_year": plots.SERIES[2], "start": plots.SERIES[3],
          "single": plots.SERIES[3]}

    def colour(m):
        if m == REF:
            return plots.MUTED
        if m.startswith("s2_"):
            return plots.AXIS if m.startswith("s2_full_") else plots.BLUES[1]
        return hi.get(m, plots.SERIES[1])

    for j, y in enumerate(years):
        for i, part in enumerate(("all", "gap")):
            ax = axes[i, j]
            d = tm[(tm["year"] == y) & (tm["part"] == part)]
            ref = d[d["method"] == REF]
            if ref.empty or not ref["n"].iloc[0]:
                ax.text(0.5, 0.5, f"{y} {part}: no TEST tracts", transform=ax.transAxes, ha="center", fontsize=9)
                ax.set_axis_off()
                continue
            ms = list(d["method"])
            ax.bar(range(len(ms)), d["mdape"], color=[colour(m) for m in ms], width=0.65)
            ax.axhline(ref["mdape"].iloc[0], color=plots.MUTED, lw=1, ls="--")
            ax.set_ylim(max(0.0, float(np.nanmin(d["mdape"])) - 5), float(np.nanmax(d["mdape"])) + 2)
            ax.set_xticks(range(len(ms)), [m.replace("s2_", "s2 ").replace("full_", "full ") for m in ms], fontsize=7,
                          rotation=30, ha="right")
            ax.set_title(f"{y}, {part}: TEST tracts {int(ref['n'].iloc[0])} ({int(ref['counties'].iloc[0])} counties)",
                         fontsize=9, color=plots.INK)
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="y", color=plots.GRID, lw=0.6)
            ax.set_axisbelow(True)
            ax.tick_params(labelsize=7.5, colors=plots.INK)
        axes[0, j].set_ylabel("tract MdAPE, % (TEST-county tracts)", fontsize=8, color=plots.INK)
        axes[1, j].set_ylabel("tract MdAPE, % (gap counties, TEST)", fontsize=8, color=plots.INK)
    fig.suptitle(title or ("Strata 2: 2010 coordinate search (start = strata run) and 2000 / 2020 (transfer = the final "
                           "2010 set by feature, per_year = chosen on that year's TRAIN tracts)\nv5.7 = dashed line; "
                           "every choice on TRAIN-county tracts, reported on TEST-county tracts"),
                 fontsize=9.5, color=plots.INK)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    log.info("  wrote %s", path)


def search(args, cfg, st, s2):
    t_start = time.time()
    for k in ("dasym_root", "cutout_root", "tract_dir"):
        if getattr(args, k) is None:
            sys.exit(f"ERROR: search needs --{k.replace('_', '-')}")
    model = mcm.model_settings(Path(st["model_config"]))
    if model["version"] != st["base"]:
        sys.exit(f"ERROR: {st['model_config']} is {model['version']}, strata.base is {st['base']}")
    args.name = model["name"]
    sy, base = s2["search_year"], st["base_label"]
    order = [sy] + s2["years"]
    ins, maps, miss = {}, {}, []
    for y in order:
        ins[y], maps[y], m = s2_inputs(args, st, s2, model, y, args.check)
        miss += m
    tracked = {k: Path(st[k]) for k in ("split", "exclusions", "county_class")}
    for k, v in tracked.items():
        log.info("  input %-13s %s%s", k, v, "" if v.exists() else "  MISSING")
        if not v.exists():
            miss.append(f"{k} {v}")
    sd = Path(s2["start_dir"])
    for k in ("breaks", "chosen", "test_metrics", "strata_cells"):
        if not (sd / f"{k}.csv").exists():
            miss.append(f"strata run {sd / f'{k}.csv'}")
    nb, how = ecd.nobuilt_path(args)
    log.info("  input NobuiltYear source: %s (%s)", nb, how)
    if nb is None:
        miss.append(f"NobuiltYear: {how}")
    probs = check_new_configs(st)
    for p in probs:
        log.error("CONFIG DIFFERS %s", p)
    if probs:
        miss.append(f"{len(probs)} config problems")
    block_rows = int(args.block_rows or model.get("block_rows") or 0)
    if not block_rows:
        sys.exit("ERROR: no block_rows")
    if miss:
        sys.exit(f"ERROR: {len(miss)} inputs missing: {miss}")
    for y in s2["years"]:
        log.info("  LAYER SOURCE %d: %s", y, s2["layer_source"].get(y, "-"))
    if args.check:
        log.info("CHECK OK: search inputs for %s, scores %s, start set from %s, block_rows %d", order,
                 {y: list(v) for y, v in maps.items()}, sd, block_rows)
        return 0
    S = read_start(sd, sy)
    t1, t2 = S["t1"], S["t2"]
    mg, mp = st["min_gain_pp"], s2["max_passes"]
    log.info("BREAKS t1 = %.6f, t2 = %.6f (strata run, %s), used for every year", t1, t2, sd / "breaks.csv")
    log.info("RULE search: strata in the fixed order %s; per stratum every candidate with the other 8 at their current "
             "choice; switch to the best if it beats the current by more than %.2f pp TRAIN MdAPE (float tolerance "
             "%g; a tie -> the first candidate), else keep; passes until one changes nothing, at most %d. TEST "
             "tracts never enter a choice", [sname(s) for s in STRATA9], mg, GAIN_TOL, mp)
    log.info("RULE transfer (a): 2010 score -> %s; a mapped score that is not a candidate of the year -> %s. (b) per "
             "year: single swaps from %s (> %.2f pp), then the same search", s2["transfer"], s2["transfer_fallback"],
             base, mg)
    cls_t = pd.read_csv(tracked["county_class"])
    cclass = dict(zip(cls_t["GISJOIN"], cls_t["county_class"]))
    split = pd.read_csv(tracked["split"])
    spart = dict(zip(split["GISJOIN"], split["part"]))
    excl = set(pd.read_csv(tracked["exclusions"])["GISJOIN"])
    mape_min = float(st["mape_min"])
    path_rows, final_rows, rule_rows, set_rows_, tm_rows = [], [], [], [], []
    final = None
    for y in order:
        ty = time.time()
        log.info("===== %d%s =====", y, " (search year)" if y == sy else "")
        p = ins[y]
        extra = {"nobuilt": nb, "products": {}, "scores": maps[y], "smod": None}
        yp = ca.year_pass(args, model, p, y, extra, block_rows, strata_strip)
        cands = [base, *maps[y]]
        Y = prepare_year(y, yp, t1, t2, cands, base, spart, st["split"])
        del yp
        ests = {REF: Y["tr"]["pop_model"].to_numpy(float)}
        if y == sy:
            sc = S["cells"].set_index(["area_type", "group"])
            for s in STRATA9:
                r = sc.loc[(TYPE_NAMES[s // NT], GROUPS[s % NT])]
                if int(r["cells"]) != Y["cnt"][s] or not np.isclose(r["people_v57"], Y["ppl"][s], rtol=1e-9):
                    sys.exit(f"ERROR: {y} {sname(s)}: cells / people {Y['cnt'][s]} / {Y['ppl'][s]} != strata run "
                             f"{r['cells']} / {r['people_v57']}")
            log.info("  MATCH %d: strata cells and v5.7 people = the strata run's strata_cells.csv", y)
            start = S["start"]
            log.info("  start set (strata run): %s", {sname(s): k for s, k in start.items() if k != base} or "all v57")
            comb = combine(Y, start, base, y, "start")
            ests["start"] = Y["tsum"](comb)
            del comb
            check_reproduced(test_rows(y, ests, Y, excl, cclass, mape_min), S["tm"], {REF: REF, "start": "combined"},
                             y)
            log.info("  SEARCH %d from the start set (TRAIN %.4f)", y, train_mdape(Y, start))
            final, rows, conv, npass = coordinate_search(start, cands, lambda ch: train_mdape(Y, ch), mg, mp)
            path_rows += [{"year": y, "selection": "search_2010", **r} for r in rows]
            tr0, tr1 = train_mdape(Y, start), train_mdape(Y, final)
            for s in STRATA9:
                final_rows.append({"year": y, "area_type": TYPE_NAMES[s // NT], "group": GROUPS[s % NT],
                                   "cells": int(Y["cnt"][s]), "start": start[s], "final": final[s],
                                   "changed": start[s] != final[s], "start_train_mdape": tr0,
                                   "final_train_mdape": tr1, "passes": npass, "converged": conv})
            log.info("  FINAL %d after %d passes (converged %s): %s; TRAIN MdAPE %.4f -> %.4f", y, npass, conv,
                     {sname(s): k for s, k in final.items() if k != base}, tr0, tr1)
            set_rows_ += set_rows(y, "start", start, Y) + set_rows(y, "search", final, Y,
                                                                   {"passes": npass, "converged": conv})
            comb = combine(Y, final, base, y, "search")
            ests["search"] = Y["tsum"](comb)
            del comb
        else:
            src = s2["layer_source"].get(y, "-")
            tset, rules = transfer_set(final, s2["transfer"], s2["transfer_fallback"], cands)
            for k, (m, rule) in rules.items():
                rule_rows.append({"year": y, "score_2010": k, "score": m, "rule": rule, "layer_source": src,
                                  "strata": "; ".join(sname(s) for s in STRATA9 if final[s] == k)})
            log.info("  TRANSFER %d: %s", y, {sname(s): k for s, k in tset.items() if k != base} or "all v57")
            single = {}
            for s in STRATA9:
                res = {k: train_mdape(Y, {**{t: base for t in STRATA9}, s: k}) for k in cands}
                single[s], best, gain = choose(res, base, mg)
                path_rows.append({"year": y, "selection": "per_year_single", "pass": 0, "step": s + 1,
                                  "area_type": TYPE_NAMES[s // NT], "group": GROUPS[s % NT], "current": base,
                                  "best": best, "new": single[s], "changed": single[s] != base,
                                  "train_mdape_current": res[base], "train_mdape_best": res[best], "gain_pp": gain,
                                  **{f"train_{k}": v for k, v in res.items()}})
            log.info("  PER YEAR %d single swaps: %s", y, {sname(s): k for s, k in single.items() if k != base}
                     or "all v57")
            pyset, rows, conv, npass = coordinate_search(single, cands, lambda ch: train_mdape(Y, ch), mg, mp)
            path_rows += [{"year": y, "selection": "per_year", **r} for r in rows]
            log.info("  PER YEAR %d after the search (%d passes, converged %s): %s", y, npass, conv,
                     {sname(s): k for s, k in pyset.items() if k != base} or "all v57")
            set_rows_ += (set_rows(y, "transfer", tset, Y, {"layer_source": src}) +
                          set_rows(y, "per_year_single", single, Y, {"layer_source": src}) +
                          set_rows(y, "per_year", pyset, Y, {"passes": npass, "converged": conv,
                                                             "layer_source": src}))
            for nm, ch in (("transfer", tset), ("per_year", pyset)):
                comb = combine(Y, ch, base, y, nm)
                ests[nm] = Y["tsum"](comb)
                del comb
        for k in maps[y]:
            ests[f"full_{k}"] = Y["tsum"](Y["c"][f"s_{k}"].astype(np.float64))
        r = test_rows(y, ests, Y, excl, cclass, mape_min)
        tm_rows.append(r)
        log.info("  TEST MdAPE %d (all): %s", y, r[r["part"] == "all"].set_index("method")["mdape"].round(3).to_dict())
        del Y
        log.info("  %d done (%.0f s)", y, time.time() - ty)
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    tabs = {"search_path": pd.DataFrame(path_rows), "final_set": pd.DataFrame(final_rows),
            "transfer_rules": pd.DataFrame(rule_rows), "chosen_by_year": pd.DataFrame(set_rows_),
            "test_metrics": pd.concat(tm_rows, ignore_index=True)}
    for k, d in tabs.items():
        d.to_csv(out / f"{k}.csv", index=False)
    draw2(out / "strata2_mdape.png", tabs["test_metrics"], order)
    tm = tabs["test_metrics"]
    with pd.option_context("display.width", 250, "display.max_rows", 500, "display.max_columns", 40):
        sp = tabs["search_path"]
        log.info("SUMMARY search path (changes):\n%s", sp[sp["changed"]][["year", "selection", "pass", "area_type",
                                                                          "group", "current", "new",
                                                                          "train_mdape_current", "train_mdape_best",
                                                                          "gain_pp"]].round(4).to_string(index=False))
        log.info("SUMMARY final 2010 set:\n%s", tabs["final_set"].round(4).to_string(index=False))
        log.info("SUMMARY transfer rules:\n%s", tabs["transfer_rules"].to_string(index=False))
        cb = tabs["chosen_by_year"]
        log.info("SUMMARY sets by year:\n%s", cb.pivot_table(index=["area_type", "group"], columns=["year", "set"],
                                                              values="score", aggfunc="first", sort=False).to_string())
        log.info("SUMMARY TEST MdAPE by year, method and part:\n%s", tm.pivot_table(
            index=["year", "method"], columns="part", values="mdape", sort=False).round(2).to_string())
    log.info("wrote %s (5 tables + 1 PNG), %.0f s", out, time.time() - t_start)
    log.info("DONE")
    return 0


# ================================================================ Strata 3: NTLV Version2 for every year

def s3_config(cfg: dict, st: dict, s2: dict | None) -> dict:
    """The `strata3:` block (ntlv -> ntlv2, selection and transfer again; strata2 as the reference)."""
    s3 = cfg.get("strata3")
    if not s3:
        sys.exit("ERROR: no strata3 block in the config")
    if s2 is None:
        sys.exit("ERROR: strata3 needs the strata2 block (its sets are the reference rows)")
    for k in ("search_year", "breaks_dir", "reference_dir", "max_passes", "years", "scores", "new_versions", "new_eras",
              "plural_year", "transfer", "transfer_fallback", "layer_source", "twin"):
        if k not in s3:
            sys.exit(f"ERROR: strata3.{k} missing")
    s3["search_year"], s3["plural_year"], s3["max_passes"] = (int(s3["search_year"]), int(s3["plural_year"]),
                                                              int(s3["max_passes"]))
    s3["years"] = sorted(int(y) for y in s3["years"])
    s3["scores"] = {int(y): dict(v or {}) for y, v in s3["scores"].items()}
    s3["new_eras"] = {k: sorted(int(y) for y in v) for k, v in (s3["new_eras"] or {}).items()}
    s3["layer_source"] = {int(y): str(v) for y, v in (s3["layer_source"] or {}).items()}
    base, sy = st["base_label"], s3["search_year"]
    if s3["max_passes"] < 1:
        sys.exit("ERROR: strata3.max_passes must be >= 1")
    if sy in s3["years"] or set(s3["scores"]) != {sy, *s3["years"]}:
        sys.exit(f"ERROR: strata3.scores years {sorted(s3['scores'])} != search_year {sy} + years {s3['years']}")
    if (sy, s3["years"], s3["plural_year"]) != (s2["search_year"], s2["years"], s2["plural_year"]):
        sys.exit("ERROR: strata3 search_year / years / plural_year must be strata2's (its sets are the reference rows)")
    labels = {base, *s3["scores"][sy]}
    if set(s3["transfer"]) != labels:
        sys.exit(f"ERROR: strata3.transfer keys {sorted(s3['transfer'])} != the {sy} scores {sorted(labels)}")
    for y, sc in s3["scores"].items():
        if base in sc:
            sys.exit(f"ERROR: strata3.scores {y}: {base} is the base, always a candidate, not listed")
        known = {**st["scores"].get(sy, {}), **(st["scores"].get(y, {})), **(s2["scores"].get(y, {}))}
        for k, v in sc.items():
            if y != sy and s3["scores"][sy].get(k) != v:
                sys.exit(f"ERROR: strata3.scores {y} {k}: {v} != the {sy} score {s3['scores'][sy].get(k)}")
            if k in known and known[k] != v:
                sys.exit(f"ERROR: strata3.scores {y} {k}: {v} != {known[k]} of strata / strata2 (a label names one "
                         "version)")
    for k, spec in s3["new_versions"].items():
        if not isinstance(spec, dict) or "config" not in spec or not spec.get("add"):
            sys.exit(f"ERROR: strata3.new_versions.{k} needs config and add")
        if k in st["new_versions"]:
            sys.exit(f"ERROR: strata3.new_versions {k} is a strata version already")
        if s3["scores"][sy].get(k) != f"{st['base']}_{k}":
            sys.exit(f"ERROR: strata3.scores {sy} {k}: {s3['scores'][sy].get(k)} != {st['base']}_{k}")
    for k, ys in s3["new_eras"].items():
        if k not in s3["new_versions"]:
            sys.exit(f"ERROR: strata3.new_eras {k} is not a strata3.new_versions label")
    for y in s3["years"]:
        for k in s3["new_versions"]:
            if (k in s3["scores"][y]) != (y in s3["new_eras"].get(k, [])):
                sys.exit(f"ERROR: strata3: score {k} in {y} needs its era Y{y} in new_eras (and only then)")
    tw = s3["twin"]
    for k in ("version", "of", "year", "rename"):
        if k not in (tw or {}):
            sys.exit(f"ERROR: strata3.twin.{k} missing")
    return s3


def s3_check_configs(st: dict, s3: dict) -> list[str]:
    """The strata3 versions against v5.7 (check_new_configs with the strata3 versions / eras)."""
    sy = s3["search_year"]
    st3 = {**st, "new_versions": s3["new_versions"], "scores": {**st["scores"], sy: s3["scores"][sy]},
           "extra_eras": s3["new_eras"]}
    return check_new_configs(st3)


def ref_scores(st: dict, s2: dict, y: int) -> dict:
    """strata2's score maps of a year (label -> version)."""
    return dict(st["scores"][y]) if y == s2["search_year"] else dict(s2["scores"][y])


def read_reference(rd: Path, y: int, scores_v: dict, base: str) -> dict:
    """strata2's sets of year y (methods of its test_metrics.csv that are not v5.7 / full_*: their stratum scores from
    chosen_by_year.csv), its full models, its TEST rows and the score maps they use."""
    cb = pd.read_csv(rd / "chosen_by_year.csv")
    cb = cb[cb["year"] == y]
    tm = pd.read_csv(rd / "test_metrics.csv")
    tm = tm[tm["year"] == y]
    methods = list(pd.unique(tm["method"]))
    if REF not in methods:
        sys.exit(f"ERROR: {rd / 'test_metrics.csv'}: no {REF} rows of {y}")
    sets, full = {}, []
    for m in methods:
        if m == REF:
            continue
        if m.startswith("full_"):
            if m[5:] not in scores_v:
                sys.exit(f"ERROR: strata2 {y} {m}: {m[5:]} is not a strata2 score of {y} {sorted(scores_v)}")
            full.append(m[5:])
            continue
        rows = cb[cb["set"] == m]
        ch = {TYPE_NAMES.index(a) * NT + GROUPS.index(g): sc for a, g, sc in zip(rows["area_type"], rows["group"],
                                                                                  rows["score"])}
        if len(rows) != len(STRATA9) or sorted(ch) != STRATA9:
            sys.exit(f"ERROR: {rd / 'chosen_by_year.csv'}: {y} set {m} has strata {sorted(ch)}, expected the 9")
        bad = sorted({k for k in ch.values() if k != base and k not in scores_v})
        if bad:
            sys.exit(f"ERROR: strata2 {y} set {m}: scores {bad} not in the strata2 scores {sorted(scores_v)}")
        sets[m] = ch
    used = ({k for ch in sets.values() for k in ch.values()} | set(full)) - {base}
    return {"sets": sets, "full": full, "tm": tm, "scores": {k: v for k, v in scores_v.items() if k in used}}


def s3_inputs(args, st, s3, model, year: int, scores_v: dict, check: bool) -> tuple[dict, dict, list]:
    import common
    cut = args.cutout_root / model["name"]
    maps = args.dasym_root / model["name"]
    py = year if year == s3["search_year"] else s3["plural_year"]
    p = {"zones": cut / "zones" / f"zones_{year}.tif", "zones_csv": cut / "zones" / f"zones_{year}.csv",
         "bui": common.layer_path(cut, "BUI", year), "v57": maps / st["base"] / "predictions" / f"pop_{year}.tif",
         "plural": common.layer_path(cut, st["plural_layer"], py), "tracts": args.tract_dir / f"tracts_{year}.gpkg",
         "tract_errors": ca.ypath(st["tract_errors"], year)}
    miss = [f"{year} {k} {v}" for k, v in p.items() if not Path(v).exists()]
    new = {f"{st['base']}_{k}" for k in s3["new_versions"]}
    scores = {k: maps / v / "predictions" / f"pop_{year}.tif" for k, v in scores_v.items()}
    for k, v in scores.items():
        if not v.exists():
            if check and scores_v[k] in new:
                log.info("  input %d score %-9s %s  (made by this chain)", year, k, v)
            else:
                miss.append(f"{year} score {k} {v}")
        else:
            log.info("  input %d score %-9s %s", year, k, v)
    for k, v in p.items():
        log.info("  input %d %-13s %s%s", year, k, v, "" if Path(v).exists() else "  MISSING")
    if py != year:
        log.info("  AREA TYPE %d: PLURAL %d with the %d breaks (no PLURAL grid for %d)", year, py, s3["search_year"],
                 year)
    return p, scores, miss


def single_swaps(Y: dict, cands: list, base: str, min_gain: float) -> tuple[dict, list]:
    """The strata rule on TRAIN tracts: per stratum only its score swapped (others base), chosen if it beats the base by
    more than min_gain."""
    single, rows = {}, []
    for s in STRATA9:
        res = {k: train_mdape(Y, {**{t: base for t in STRATA9}, s: k}) for k in cands}
        single[s], best, gain = choose(res, base, min_gain)
        rows.append({"pass": 0, "step": s + 1, "area_type": TYPE_NAMES[s // NT], "group": GROUPS[s % NT],
                     "current": base, "best": best, "new": single[s], "changed": single[s] != base,
                     "train_mdape_current": res[base], "train_mdape_best": res[best], "gain_pp": gain,
                     **{f"train_{k}": v for k, v in res.items()}})
    return single, rows


def check_cells(Y: dict, S: dict, y: int):
    sc = S["cells"].set_index(["area_type", "group"])
    for s in STRATA9:
        r = sc.loc[(TYPE_NAMES[s // NT], GROUPS[s % NT])]
        if int(r["cells"]) != Y["cnt"][s] or not np.isclose(r["people_v57"], Y["ppl"][s], rtol=1e-9):
            sys.exit(f"ERROR: {y} {sname(s)}: cells / people {Y['cnt'][s]} / {Y['ppl'][s]} != strata run "
                     f"{r['cells']} / {r['people_v57']}")
    log.info("  MATCH %d: strata cells and v5.7 people = the strata run's strata_cells.csv", y)


def strata3(args, cfg, st, s2, s3):
    t_start = time.time()
    for k in ("dasym_root", "cutout_root", "tract_dir"):
        if getattr(args, k) is None:
            sys.exit(f"ERROR: strata3 needs --{k.replace('_', '-')}")
    model = mcm.model_settings(Path(st["model_config"]))
    if model["version"] != st["base"]:
        sys.exit(f"ERROR: {st['model_config']} is {model['version']}, strata.base is {st['base']}")
    args.name = model["name"]
    sy, base = s3["search_year"], st["base_label"]
    order = [sy] + s3["years"]
    bd, rd = Path(s3["breaks_dir"]), Path(s3["reference_dir"])
    miss = [f"strata run {bd / f'{k}.csv'}" for k in ("breaks", "chosen", "test_metrics", "strata_cells")
            if not (bd / f"{k}.csv").exists()]
    miss += [f"strata2 {rd / f'{k}.csv'}" for k in ("chosen_by_year", "test_metrics") if not (rd / f"{k}.csv").exists()]
    refs = {} if miss else {y: read_reference(rd, y, ref_scores(st, s2, y), base) for y in order}
    ins, maps = {}, {}
    for y in order:
        sv = {**(refs[y]["scores"] if y in refs else {}), **s3["scores"][y]}
        ins[y], maps[y], m = s3_inputs(args, st, s3, model, y, sv, args.check)
        miss += m
        if y in refs:
            log.info("  REFERENCE %d (strata2): sets %s, full %s", y, list(refs[y]["sets"]), refs[y]["full"])
    tracked = {k: Path(st[k]) for k in ("split", "exclusions", "county_class")}
    for k, v in tracked.items():
        log.info("  input %-13s %s%s", k, v, "" if v.exists() else "  MISSING")
        if not v.exists():
            miss.append(f"{k} {v}")
    nb, how = ecd.nobuilt_path(args)
    log.info("  input NobuiltYear source: %s (%s)", nb, how)
    if nb is None:
        miss.append(f"NobuiltYear: {how}")
    probs = s3_check_configs(st, s3)
    for p in probs:
        log.error("CONFIG DIFFERS %s", p)
    if probs:
        miss.append(f"{len(probs)} config problems")
    block_rows = int(args.block_rows or model.get("block_rows") or 0)
    if not block_rows:
        sys.exit("ERROR: no block_rows")
    if miss:
        sys.exit(f"ERROR: {len(miss)} inputs missing: {miss}")
    for y in order:
        log.info("  LAYER SOURCE %d: %s", y, s3["layer_source"].get(y, "-"))
    if args.check:
        log.info("CHECK OK: strata3 inputs for %s, candidates %s, reference maps %s, breaks from %s, block_rows %d",
                 order, {y: list(s3["scores"][y]) for y in order}, {y: list(refs[y]["scores"]) for y in order}, bd,
                 block_rows)
        return 0
    S = read_start(bd, sy)
    t1, t2 = S["t1"], S["t2"]
    mg, mp = st["min_gain_pp"], s3["max_passes"]
    log.info("BREAKS t1 = %.6f, t2 = %.6f (strata run, %s), used for every year", t1, t2, bd / "breaks.csv")
    log.info("RULE selection (fixed before the results): per year the strata rule (single swaps from %s on TRAIN-county "
             "tracts, > %.2f pp), then the coordinate search from that set (strata in the order %s; switch to the best "
             "if it beats the current by more than %.2f pp, float tolerance %g, a tie -> the first candidate; passes "
             "until one changes nothing, at most %d). TEST tracts never enter a choice. The strata2 sets (s2_*) are "
             "reference rows only", base, mg, [sname(s) for s in STRATA9], mg, GAIN_TOL, mp)
    log.info("RULE transfer (a): the final %d set, score -> %s; a mapped score that is not a candidate of the year -> %s",
             sy, s3["transfer"], s3["transfer_fallback"])
    cls_t = pd.read_csv(tracked["county_class"])
    cclass = dict(zip(cls_t["GISJOIN"], cls_t["county_class"]))
    split = pd.read_csv(tracked["split"])
    spart = dict(zip(split["GISJOIN"], split["part"]))
    excl = set(pd.read_csv(tracked["exclusions"])["GISJOIN"])
    mape_min = float(st["mape_min"])
    path_rows, final_rows, rule_rows, set_rows_, tm_rows = [], [], [], [], []
    final = None
    for y in order:
        ty = time.time()
        log.info("===== %d%s =====", y, " (search year)" if y == sy else "")
        extra = {"nobuilt": nb, "products": {}, "scores": maps[y], "smod": None}
        yp = ca.year_pass(args, model, ins[y], y, extra, block_rows, strata_strip)
        cands = [base, *s3["scores"][y]]
        Y = prepare_year(y, yp, t1, t2, [base, *maps[y]], base, spart, st["split"])
        del yp
        if y == sy:
            check_cells(Y, S, y)
        src = s3["layer_source"].get(y, "-")
        R = refs[y]
        ests = {REF: Y["tr"]["pop_model"].to_numpy(float)}
        for m, ch in R["sets"].items():
            comb = combine(Y, ch, base, y, f"s2_{m}")
            ests[f"s2_{m}"] = Y["tsum"](comb)
            del comb
            set_rows_ += set_rows(y, f"s2_{m}", ch, Y, {"layer_source": "strata2"})
        for k in R["full"]:
            ests[f"s2_full_{k}"] = Y["tsum"](Y["c"][f"s_{k}"].astype(np.float64))
        single, rows = single_swaps(Y, cands, base, mg)
        path_rows += [{"year": y, "selection": "single_2010" if y == sy else "per_year_single", **r} for r in rows]
        log.info("  SINGLE %d (strata rule): %s", y, {sname(s): k for s, k in single.items() if k != base} or "all v57")
        fin, rows, conv, npass = coordinate_search(single, cands, lambda ch: train_mdape(Y, ch), mg, mp)
        path_rows += [{"year": y, "selection": "search_2010" if y == sy else "per_year", **r} for r in rows]
        log.info("  SEARCH %d (%d passes, converged %s): %s", y, npass, conv,
                 {sname(s): k for s, k in fin.items() if k != base} or "all v57")
        if y == sy:
            final = fin
            s2f = R["sets"].get("search")
            if s2f is None:
                sys.exit(f"ERROR: strata2 {y}: no search set (the strata2 final 2010 set)")
            tr = {"single": train_mdape(Y, single), "final": train_mdape(Y, fin), "s2_final": train_mdape(Y, s2f)}
            for s in STRATA9:
                final_rows.append({"year": y, "area_type": TYPE_NAMES[s // NT], "group": GROUPS[s % NT],
                                   "cells": int(Y["cnt"][s]), "single": single[s], "final": fin[s],
                                   "s2_final": s2f[s], "changed_vs_s2": fin[s] != s2f[s],
                                   **{f"{k}_train_mdape": v for k, v in tr.items()}, "passes": npass,
                                   "converged": conv})
            log.info("  FINAL %d: %s; TRAIN MdAPE single %.4f, final %.4f, strata2 final (s2) %.4f", y,
                     {sname(s): k for s, k in fin.items() if k != base}, tr["single"], tr["final"], tr["s2_final"])
            set_rows_ += (set_rows(y, "single", single, Y, {"layer_source": src}) +
                          set_rows(y, "search", fin, Y, {"passes": npass, "converged": conv, "layer_source": src}))
            sets = (("single", single), ("search", fin))
        else:
            tset, rules = transfer_set(final, s3["transfer"], s3["transfer_fallback"], cands)
            for k, (m, rule) in rules.items():
                rule_rows.append({"year": y, f"score_{sy}": k, "score": m, "rule": rule, "layer_source": src,
                                  "strata": "; ".join(sname(s) for s in STRATA9 if final[s] == k)})
            log.info("  TRANSFER %d: %s", y, {sname(s): k for s, k in tset.items() if k != base} or "all v57")
            set_rows_ += (set_rows(y, "transfer", tset, Y, {"layer_source": src}) +
                          set_rows(y, "per_year_single", single, Y, {"layer_source": src}) +
                          set_rows(y, "per_year", fin, Y, {"passes": npass, "converged": conv, "layer_source": src}))
            sets = (("transfer", tset), ("per_year", fin))
        for nm, ch in sets:
            comb = combine(Y, ch, base, y, nm)
            ests[nm] = Y["tsum"](comb)
            del comb
        for k in s3["scores"][y]:
            ests[f"full_{k}"] = Y["tsum"](Y["c"][f"s_{k}"].astype(np.float64))
        r = test_rows(y, ests, Y, excl, cclass, mape_min)
        pairs = {REF: REF, **{f"s2_{m}": m for m in R["sets"]}, **{f"s2_full_{k}": f"full_{k}" for k in R["full"]}}
        check_reproduced(r, R["tm"], pairs, y, "strata2's")
        tm_rows.append(r)
        log.info("  TEST MdAPE %d (all): %s", y, r[r["part"] == "all"].set_index("method")["mdape"].round(3).to_dict())
        del Y
        log.info("  %d done (%.0f s)", y, time.time() - ty)
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    tabs = {"search_path": pd.DataFrame(path_rows), "final_set": pd.DataFrame(final_rows),
            "transfer_rules": pd.DataFrame(rule_rows), "chosen_by_year": pd.DataFrame(set_rows_),
            "test_metrics": pd.concat(tm_rows, ignore_index=True)}
    for k, d in tabs.items():
        d.to_csv(out / f"{k}.csv", index=False)
    tm = tabs["test_metrics"]
    # figure: an s2 full model that is also a strata3 candidate of the year is the same map -> drawn once
    dup = pd.Series([m.startswith("s2_full_") and m[8:] in s3["scores"][y] for m, y in zip(tm["method"], tm["year"])],
                    index=tm.index)
    draw2(out / "strata3_mdape.png", tm[~dup], order, width=5.6,
          title="Strata 3: NTLV Version2 in every year (ntlv2); 2010 chosen from scratch (single = strata rule, search = "
                "+ coordinate search), 2000 / 2020 transfer (final 2010 set by feature) and per_year\nlight = strata2 "
                "(s2: NTLV Version1 in 2000 / 2010, Version2 in 2020), recomputed and checked; v5.7 = dashed line; "
                "chosen on TRAIN-county tracts, reported on TEST-county tracts")
    with pd.option_context("display.width", 250, "display.max_rows", 500, "display.max_columns", 40):
        sp = tabs["search_path"]
        log.info("SUMMARY selection path (changes):\n%s", sp[sp["changed"]][[
            "year", "selection", "pass", "area_type", "group", "current", "new", "train_mdape_current",
            "train_mdape_best", "gain_pp"]].round(4).to_string(index=False))
        log.info("SUMMARY final %d set:\n%s", sy, tabs["final_set"].round(4).to_string(index=False))
        log.info("SUMMARY transfer rules:\n%s", tabs["transfer_rules"].to_string(index=False))
        cb = tabs["chosen_by_year"]
        log.info("SUMMARY sets by year:\n%s", cb.pivot_table(index=["area_type", "group"], columns=["year", "set"],
                                                              values="score", aggfunc="first", sort=False).to_string())
        log.info("SUMMARY TEST MdAPE by year, method and part:\n%s", tm.pivot_table(
            index=["year", "method"], columns="part", values="mdape", sort=False).round(2).to_string())
    log.info("wrote %s (5 tables + 1 PNG), %.0f s", out, time.time() - t_start)
    log.info("DONE")
    return 0


# ---------------------------------------------------------------- twin check (ntlv2 vs ntlv, same layer values)

def sha256(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def frames_equal(a: pd.DataFrame, b: pd.DataFrame) -> list[str]:
    """Differences of two tables (columns, rows, values exactly; NaN = NaN). Empty = equal."""
    if list(a.columns) != list(b.columns):
        return [f"columns {list(a.columns)} != {list(b.columns)}"]
    if len(a) != len(b):
        return [f"rows {len(a)} != {len(b)}"]
    bad = []
    for c in a.columns:
        x, w = a[c], b[c]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(w):
            xa, wa = x.to_numpy(float), w.to_numpy(float)
            n = int((~((xa == wa) | (np.isnan(xa) & np.isnan(wa)))).sum())
        else:
            n = int((x.astype(str).to_numpy() != w.astype(str).to_numpy()).sum())
        if n:
            bad.append(f"{c}: {n} rows")
    return bad


def state_equal(x, y, path: str = "model") -> str | None:
    """Field-by-field comparison of two fitted states (None = equal, else where they differ). Structured arrays are
    compared per field (the tree node records have padding bytes that a byte hash would see), estimators and trees
    through __getstate__, floats with NaN = NaN."""
    if type(x) is not type(y):
        return f"{path}: type {type(x).__name__} != {type(y).__name__}"
    if isinstance(x, np.ndarray):
        if x.shape != y.shape or x.dtype != y.dtype:
            return f"{path}: shape / dtype {x.shape} {x.dtype} != {y.shape} {y.dtype}"
        if x.dtype.names:
            for f in x.dtype.names:
                d = state_equal(x[f], y[f], f"{path}.{f}")
                if d:
                    return d
            return None
        if x.dtype == object:
            for i, (a, b) in enumerate(zip(x.ravel(), y.ravel())):
                d = state_equal(a, b, f"{path}[{i}]")
                if d:
                    return d
            return None
        return None if np.array_equal(x, y, equal_nan=x.dtype.kind in "fc") else f"{path}: values differ"
    if isinstance(x, dict):
        if list(x) != list(y):
            return f"{path}: keys {list(x)} != {list(y)}"
        for k in x:
            d = state_equal(x[k], y[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(x, (list, tuple)):
        if len(x) != len(y):
            return f"{path}: length {len(x)} != {len(y)}"
        for i, (a, b) in enumerate(zip(x, y)):
            d = state_equal(a, b, f"{path}[{i}]")
            if d:
                return d
        return None
    if isinstance(x, float):
        return None if (x == y or (np.isnan(x) and np.isnan(y))) else f"{path}: {x} != {y}"
    if isinstance(x, (str, bytes, int, bool, type(None), np.generic)):
        return None if x == y else f"{path}: {x!r} != {y!r}"
    if hasattr(x, "__getstate__"):
        sx, sy_ = x.__getstate__(), y.__getstate__()
        if sx is not None and not (sx is x or sy_ is y):
            return state_equal(sx, sy_, path)
    return None if x == y else f"{path}: {x!r} != {y!r}"


def same_fit(ma, mb, rename: dict) -> tuple[bool, str]:
    """Two fitted models equal apart from the input feature names (renamed): type, parameters, and every fitted
    attribute (state_equal) without feature_names_in_."""
    if type(ma) is not type(mb):
        return False, f"type {type(ma).__name__} != {type(mb).__name__}"
    if ma.get_params() != mb.get_params():
        return False, "parameters differ"
    na, nb = getattr(ma, "feature_names_in_", None), getattr(mb, "feature_names_in_", None)
    if (na is None) != (nb is None) or (na is not None and list(na) != [rename.get(f, f) for f in nb]):
        return False, f"feature names {None if na is None else list(na)} != renamed {None if nb is None else list(nb)}"
    sa = {k: v for k, v in vars(ma).items() if k != "feature_names_in_"}
    sb = {k: v for k, v in vars(mb).items() if k != "feature_names_in_"}
    d = state_equal(sa, sb)
    return d is None, d or f"every fitted attribute equal ({len(sa)} attributes, the trees field by field)"


def rasters_equal(pa: Path, pb: Path, rows: int = 512) -> tuple[bool, str]:
    with rasterio.open(pa) as a, rasterio.open(pb) as b:
        if (a.width, a.height, a.transform, a.nodata) != (b.width, b.height, b.transform, b.nodata):
            return False, "grid / nodata differ"
        nd = 0
        for r0 in range(0, a.height, rows):
            w = Window(0, r0, a.width, min(rows, a.height - r0))
            x, z = a.read(1, window=w), b.read(1, window=w)
            nd += int((~((x == z) | (np.isnan(x) & np.isnan(z)))).sum())
        return nd == 0, f"{nd} cells differ"


def twin(args, st: dict, s3: dict) -> int:
    """strata3.twin.version's era of twin.year against twin.of's (module docstring, twin)."""
    import json

    import joblib
    if args.dasym_root is None:
        sys.exit("ERROR: twin needs --dasym-root")
    tw = s3["twin"]
    y, ren = int(tw["year"]), dict(tw["rename"])
    era = f"Y{y}"
    model = mcm.model_settings(Path(st["model_config"]))
    root = args.dasym_root / model["name"]
    a, b = root / tw["version"], root / tw["of"]
    log.info("TWIN %s %s against %s %s (columns renamed %s)", tw["version"], era, tw["of"], era, ren)
    if args.step == "features":
        fa, fb = a / era / "features" / "county_features.csv", b / era / "features" / "county_features.csv"
        for f in (fa, fb):
            if not f.exists():
                sys.exit(f"ERROR: {f} not found")
            log.info("  sha256 %s %s", sha256(f), f)
        A = pd.read_csv(fa, float_precision="round_trip")
        B = pd.read_csv(fb, float_precision="round_trip").rename(columns=ren)
        bad = frames_equal(A, B)
        if bad:
            log.error("TWIN FEATURES DIFFER %s: %s", era, bad)
            return 1
        log.info("TWIN FEATURES OK %s: %d counties x %d columns equal (exact) after %s", era, len(A), A.shape[1], ren)
        return 0
    rows, dif = [], []

    def item(name, va, vb, same, note=""):
        rows.append({"year": y, "item": name, "version": va, "of": vb, "equal": bool(same), "note": note})
        log.info("  %-22s %s  %s | %s %s", name, "EQUAL " if same else "DIFFERS", va, vb, note)
        if not same:
            dif.append(name)

    mods = [sorted((d / era / "model").glob("*.joblib")) for d in (a, b)]
    if any(len(m) != 1 for m in mods):
        sys.exit(f"ERROR: one *.joblib per model folder expected: {mods}")
    ma, mb = mods[0][0], mods[1][0]
    ha, hb = sha256(ma), sha256(mb)
    item("model file sha256", ha, hb, ha == hb, "(differs at least by the stored feature names / version)")
    A, B = joblib.load(ma), joblib.load(mb)
    fa_, fb_ = list(A["features"]), [ren.get(f, f) for f in B["features"]]
    item("features", fa_, fb_, fa_ == fb_)
    same, note = same_fit(A["model"], B["model"], ren)
    item("fitted model", type(A["model"]).__name__, type(B["model"]).__name__, same, note)
    for f in ("best_params.json",):
        ja, jb = (json.loads((d / era / "model" / f).read_text()) for d in (a, b))
        item(f, ja, jb, ja == jb)
    for f, cols in (("test_predictions.csv", ["GISJOIN", "y", "y_hat"]), ("oof_predictions.csv", ["GISJOIN", "y",
                                                                                                  "oof"])):
        ta, tb = (pd.read_csv(d / era / "model" / f, float_precision="round_trip") for d in (a, b))
        bad = frames_equal(ta[cols], tb[cols])
        item(f, len(ta), len(tb), not bad, "; ".join(bad))
    pa, pb = a / "predictions" / f"pop_{y}.tif", b / "predictions" / f"pop_{y}.tif"
    same_r, note = rasters_equal(pa, pb)
    item(f"pop_{y}.tif", sha256(pa), sha256(pb), same_r, note)
    if not dif or dif == ["model file sha256"]:
        verdict = (f"SAME MODEL {era}: fitted model (apart from the feature name), parameters, test / out-of-fold "
                   "predictions and the population map equal: training is deterministic (same seed, same data)")
    elif "fitted model" in dif:
        verdict = (f"MODEL DIFFERS {era}: the same county features gave another fitted model: training is not "
                   f"deterministic; differing: {dif}")
    else:
        verdict = f"MODEL SAME, OUTPUTS DIFFER {era}: {dif} (not a training difference; look at the step that wrote them)"
    log.info(verdict)
    rows.append({"year": y, "item": "verdict", "version": tw["version"], "of": tw["of"], "equal": not dif or
                 dif == ["model file sha256"], "note": verdict})
    args.out_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(args.out_dir / f"twin_{y}.csv", index=False)
    log.info("wrote %s", args.out_dir / f"twin_{y}.csv")
    return 0


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S",
                        stream=sys.stdout, force=True)
    args = parse_args(argv)
    for flag, value in vars(args).items():
        log.info("arg %s = %s", flag, value)
    cfg = load_config(args.config)
    st = st_config(cfg)
    s2 = s2_config(cfg, st) if cfg.get("strata2") else None
    s3 = s3_config(cfg, st, s2) if cfg.get("strata3") else None
    if args.mode in ("strata3", "twin"):
        if s3 is None:
            sys.exit(f"ERROR: {args.mode} needs a strata3 block")
        if args.mode == "twin":
            if args.step is None:
                sys.exit("ERROR: twin needs --step features|models")
            return twin(args, st, s3)
        return strata3(args, cfg, st, s2, s3)
    if args.mode == "search":
        if s2 is None:
            sys.exit("ERROR: search needs a strata2 block")
        return search(args, cfg, st, s2)
    if args.mode == "config":
        probs = check_new_configs(st) + (s3_check_configs(st, s3) if s3 else [])
        for p in probs:
            log.error("CONFIG DIFFERS %s", p)
        if probs:
            return 1
        log.info("CONFIG OK: %s = v5.7's era Y2010 (+ the eras %s) + %s; other settings = v5.7's; plural block = %s's",
                 [f"{st['base']}_{k}" for k in st["new_versions"]], st["extra_eras"] or "none",
                 {k: v["add"] for k, v in st["new_versions"].items()}, st["plural_from"])
        if s3:
            log.info("CONFIG OK strata3: %s = v5.7's era Y2010 (+ the eras %s) + %s; other settings = v5.7's",
                     [f"{st['base']}_{k}" for k in s3["new_versions"]], s3["new_eras"] or "none",
                     {k: v["add"] for k, v in s3["new_versions"].items()})
        return 0
    return run(args, cfg, st, db.rb_config(cfg))


if __name__ == "__main__":
    sys.exit(main())
