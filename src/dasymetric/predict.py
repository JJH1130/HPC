"""Stage 3: cell prediction + mass-preserving reallocation (design: docs/dasymetric_v1.md; maps: v2;
eras: docs/dasymetric_v3.md).

Each year is predicted with the model of its era (<version>/<era>/model/; without eras, <version>/model/).
For each year and each used county c (status in `use_status`):
  1. cell features (the era model's features) for all cells of c
  2. y_hat per cell, weight w = exp(y_hat) (predicted density, > 0); with `water_mask: true`, w = 0 on
     cells that are all water with no building that year (water_frac == 1 and BUI == 0; docs/dasymetric_v3_1.md)
  3. pop_cell = pop_c * w_cell / sum_{cells in c} w

Writes to <out-root>/<name>/<version>/:
  predictions/pop_{YEAR}.tif   cell population, float32, NoData = -9999 (unused counties + outside)
  qa/reallocation_qa.csv       per county-year: era, census pop, sum of cell pop, difference (--years: the other
                               years' rows of an earlier run are kept)
  maps/pop_{YEAR}.png          quick-look maps for maps.years (state boundaries from --counties-gpkg)
  maps/pop_{YEAR}_<prev>_vs_<version>.png   side by side with the `compare_with` version for maps.compare_years
Map years come from `maps:` in configs/model.yaml (default 1810, 1900, 2020 and 1810); the flags override it.

nby_age (NobuiltYear feature test): the county factors are recomputed and must equal <era>/features/nby_age_factor.csv
(else the job stops before predicting).

PLURAL at county level only (docs/conus_plan.md "PLURAL at county level only"):
  plural: {cell_value: county_mean}  every cell of a county gets the county's plural of the model's
                                     <era>/features/county_features.csv (the value the model was trained on) instead of
                                     its own cell value (default cell_value: cell = as before, output unchanged)
  model_from: <version>              no training of its own: the era models, county features, plural breaks and nby_age
                                     factors are read from <out-root>/<name>/<model_from>/<era>/. Before predicting, the
                                     loaded model must give that version's TEST predictions (model/test_predictions.csv)
                                     from its county features (rtol 1e-9; same model = same county numbers), else stop;
                                     the model file's sha256, the county-feature / breaks hashes and the era's
                                     cv_summary row go to the log and to <version>/<era>/model_from.json.

County type models (`county_type:` block, docs/conus_plan.md "County type models (Stefan point 5, second half)"): the
county types of the year are recomputed (common.county_type_setup: the source version's county PLURAL and the threshold
file, = county_type.csv) and, for mode separate, must equal the types and t stored with the era models (else stop); each
county's cells get the weights of its type's model (mass preservation, water mask, NoData unchanged); mode feature
gives every cell its county's ctype. A used county without a type must have no unmasked cell (it is skipped), else stop.

County-class models (`class_models:` block, docs/conus_plan.md "County-class models"; train.py / class_fit.py): the
county classes of the year are recomputed (common.class_setup: the classes file + the merge stored with the era models)
and must equal the stored ones (else stop); each county's cells get the weights of its class's chosen model on that
model's features (OLS: slog1p + least squares, in log space as the trees). A used county without a class must have no
unmasked cell (it is skipped), else stop.

Checks (the job fails after writing everything if one fails): |sum pop_cell - pop_c| / pop_c < 1e-6
for every county-year, no negative or NaN cell values in used counties, and no people on masked cells.

CONUS (docs/conus_plan.md): with `block_rows`, features and the RF prediction run strip by strip (the RF uses
--n-jobs threads over its trees), only for cells of used counties (train and test counties alike); the weights
are kept (~1 GB per 10^8 cells) and scaled to the county totals in a second pass. Maps of windows above
MAP_MAX_CELLS show people per f x f cells. --measure N times the first N strips and writes nothing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import rasterio
from affine import Affine

import plots
from models import set_threads
from common import (COUNTY_TYPES, NODATA_OUT, add_common_args, built_local_setup, cell_features, check_factors,
                    class_setup, county_selection, county_type_setup, dist_built, era_of, load_config, log, log_args,
                    nby_age_setup, out_dir, plural_setup, read_zones, setup_logging, strips, used_mask, water_mask,
                    write_tif)

MASS_TOL = 1e-6
MODEL_RTOL = 1e-9  # model_from: TEST predictions of the loaded model = the source version's test_predictions.csv
BREAK_TOL = 1e-9  # plural class breaks: recomputed here = the ones county_features.py wrote
MAP_MAX_CELLS = 20_000_000  # larger windows (CONUS: 214 M cells -> 1 km) are drawn as sums over f x f cells
MAP_DEFAULTS = {"years": [1810, 1900, 2020], "compare_years": [1810]}


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(p)
    p.add_argument("--cutout-root", type=Path, required=True, help="cutout is <cutout-root>/<name>/")
    p.add_argument("--years", type=int, nargs="+", help="only these years (default: all config years)")
    p.add_argument("--map-years", type=int, nargs="*",
                   help="years to draw quick-look PNGs for (if predicted; default: maps.years in the config)")
    p.add_argument("--compare-years", type=int, nargs="*",
                   help="years to draw side by side with the compare_with version (default: maps.compare_years)")
    p.add_argument("--counties-gpkg", type=Path,
                   help="counties_2020.gpkg; dissolved by state as the map background (none: no background)")
    p.add_argument("--n-jobs", type=int, default=1, help="prediction threads (sbatch: SLURM_CPUS_ON_NODE)")
    p.add_argument("--measure", type=int, default=0, metavar="N",
                   help="trial: per year, predict only the first N strips with cells, log the time per cell and "
                        "the extrapolated time for the year, write nothing (needs block_rows)")
    return p.parse_args(argv)


def check_breaks(plural: dict, path: Path, year: int):
    """Classed plural: the breaks recomputed for prediction must be the ones the county features (and so the model)
    used, from <era>/features/plural_breaks.csv."""
    if not path.exists():
        sys.exit(f"ERROR: {path} not found (county_features.py writes it with a classed plural)")
    old = pd.read_csv(path)
    old = old[old["year"] == year]
    cols = [f"break_{i}" for i in range(1, len(plural["inner"]) + 1)]
    if len(old) != 1 or not np.allclose(old[cols].to_numpy(float)[0], plural["inner"], rtol=0, atol=BREAK_TOL):
        sys.exit(f"ERROR: {year}: plural breaks {plural['inner'].tolist()} differ from {path}:\n{old.to_string()}")
    log.info("  %d: plural breaks = %s", year, path)


def src_dir(cfg: dict, out_root: Path, era: str = "") -> Path:
    """The folder holding the era's model and county features: the version's own, or model_from's."""
    return out_root / cfg["name"] / (cfg.get("model_from") or cfg["version"]) / era


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def county_plural(plural: dict, path: Path, year: int, zones: np.ndarray, table: pd.DataFrame, used: pd.DataFrame):
    """cell_value county_mean: plural + {county: plural per zone id (lookup array), zones, missing: used zone ids
    without a county-feature row}. The values = the year's rows of the model's county_features.csv (zone_id and
    GISJOIN must match the zone table). A used county without a row had no unmasked cell in county_features.py: its
    cells get 0 here and the county must be skipped after pass 1 (checked in predict_year)."""
    if not path.exists():
        sys.exit(f"ERROR: plural cell_value county_mean: {path} not found (the model's county features)")
    cf = pd.read_csv(path, float_precision="round_trip")
    if not {"year", "zone_id", "GISJOIN", "plural"} <= set(cf.columns):
        sys.exit(f"ERROR: {path}: needs year, zone_id, GISJOIN, plural columns")
    cf = cf[cf["year"] == year]
    if not len(cf) or cf["zone_id"].duplicated().any():
        sys.exit(f"ERROR: {path}: {len(cf)} rows of {year}, duplicated zone ids {cf['zone_id'].duplicated().sum()}")
    gis = table.set_index("zone_id")["GISJOIN"].reindex(cf["zone_id"]).to_numpy()
    if (gis != cf["GISJOIN"].to_numpy()).any():
        sys.exit(f"ERROR: {year}: zone_id / GISJOIN of {path} differ from the cutout's zone table")
    ids = used["zone_id"].to_numpy()
    extra = sorted(set(cf["zone_id"]) - set(ids))
    if extra:
        sys.exit(f"ERROR: {year}: {len(extra)} counties of {path} are not used here: {extra[:20]}")
    nz = int(max(zones.max(), ids.max(), cf["zone_id"].max())) + 1
    lut = np.full(nz, np.nan)
    lut[cf["zone_id"].to_numpy()] = cf["plural"].to_numpy(float)
    if not np.isfinite(lut[cf["zone_id"].to_numpy()]).all():
        sys.exit(f"ERROR: {year}: non-finite county plural in {path}")
    missing = ids[np.isnan(lut[ids])]
    lut[missing] = 0.0
    v = cf["plural"].to_numpy(float)
    log.info("  %d: plural cell_value county_mean: every cell = its county's plural from %s (%d counties, min / median "
             "/ max %.4f / %.4f / %.4f); %d used counties without a row (cells 0, must be skipped: no unmasked cell)",
             year, path, len(cf), v.min(), np.median(v), v.max(), len(missing))
    return {**plural, "county": lut, "zones": zones, "missing": set(missing.tolist())}


def model_check(bundle: dict, mpath: Path, src: Path, cfg: dict, era: str, out_root: Path, out: Path) -> dict:
    """model_from: the loaded model must give its version's TEST predictions from its county features (same model =
    same county numbers); hashes + the era's cv_summary row -> <out>/<era>/model_from.json. Stops on a difference."""
    if bundle.get("version") != cfg["model_from"]:
        sys.exit(f"ERROR: {mpath} belongs to {bundle.get('version')}, model_from says {cfg['model_from']}")
    tp, cf = src / "model" / "test_predictions.csv", src / "features" / "county_features.csv"
    for f in (tp, cf):
        if not f.exists():
            sys.exit(f"ERROR: model_from {cfg['model_from']} era {era}: {f} not found")
    t = pd.read_csv(tp, float_precision="round_trip")[["GISJOIN", "year", "y_hat"]]
    x = t.merge(pd.read_csv(cf, float_precision="round_trip"), on=["GISJOIN", "year"], how="left")
    feats = bundle["features"]
    if not len(t) or x[feats].isna().any().any():
        sys.exit(f"ERROR: {era}: {len(t)} TEST rows, or some without county features in {cf}")
    y = bundle["model"].predict(x[feats])
    d = np.abs(y - x["y_hat"].to_numpy(float))
    ok = bool(np.allclose(y, x["y_hat"].to_numpy(float), rtol=MODEL_RTOL, atol=0))
    brk = src / "features" / "plural_breaks.csv"
    cv = None
    cvp = out_root / cfg["name"] / cfg["model_from"] / "cv_summary.csv"
    if cvp.exists():
        c = pd.read_csv(cvp)
        c = c[c["era"].astype(str) == era] if "era" in c else c
        cv = json.loads(c.to_json(orient="records"))
    else:
        log.warning("  model_from: %s not found; no cv_summary row", cvp)
    info = {"version": cfg["version"], "model_from": cfg["model_from"], "era": era, "model_path": str(mpath),
            "model_sha256": sha256(mpath), "county_features_path": str(cf), "county_features_sha256": sha256(cf),
            "plural_breaks_sha256": sha256(brk) if brk.exists() else None, "features": feats,
            "test_rows": len(t), "test_max_abs_diff": float(d.max()), "test_check": "OK" if ok else "DIFFERS",
            "cv_summary": cv}
    path = out / era / "model_from.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(info, indent=2))
    log.info("MODEL %s era %s: %s sha256 %s | county features sha256 %s | TEST predictions of %s on %d counties: max "
             "|diff| %.3g -> %s | cv_summary %s | -> %s", cfg["version"], era, mpath, info["model_sha256"],
             info["county_features_sha256"], cfg["model_from"], len(t), d.max(), info["test_check"], cv, path)
    if not ok:
        sys.exit(f"ERROR: {era}: the model of {mpath} does not give the TEST predictions of {tp} (max |diff| "
                 f"{d.max():.3g}); not the same model")
    return info


def check_county_type(ctype: dict, bundle: dict, cfg: dict, year: int):
    """mode separate: the types recomputed for prediction must be the ones the type models were trained with."""
    kt = bundle.get("county_type") or {}
    if kt.get("t") != ctype["t"]:
        sys.exit(f"ERROR: {year}: county type threshold {ctype['t']!r} != {kt.get('t')!r} of the era models (rerun train)")
    tab = ctype["table"]
    got = dict(zip(tab["GISJOIN"], np.where(tab["ctype"] == 1, COUNTY_TYPES[0], COUNTY_TYPES[1])))
    want = (kt.get("types") or {}).get(year)
    if got != want:
        n = len(set(got.items()) ^ set((want or {}).items()))
        sys.exit(f"ERROR: {year}: county types differ from those of the era models ({n} differences); rerun train")
    log.info("  %d: county types = the era models' (%d counties, t = %.6f): each county's cells get its type's model",
             year, len(got), ctype["t"])


def predict_year(cutout: Path, year: int, bundle: dict, cfg: dict, out: Path, measure: int = 0,
                 src: Path | None = None, out_root: Path | None = None):
    """Predict + reallocate one year. Pass 1 predicts the weights strip by strip (`block_rows`; one strip = the
    whole window without it) for the cells of used counties only; pass 2 scales them to the county totals.
    src = the era folder of the model and its county features (src_dir; default <out>/<era>).
    measure > 0: stop after that many strips with cells, log the time per cell and the extrapolated total for
    the year, write nothing and return None."""
    src = out / (bundle.get("era") or "") if src is None else src
    out_root = out.parents[1] if out_root is None else out_root
    zones, table, grid = read_zones(cutout, year)
    used = county_selection(table, zones, bundle["use_status"], year, cfg["unusable"])
    ids = used["zone_id"].to_numpy()
    parts = strips(zones.shape, cfg.get("block_rows"))
    whole = len(parts) == 1
    full = {}  # whole-window features (dist_built), computed once for the year
    plural = plural_setup(cutout, year, grid, zones, ids, cfg["plural"] if "plural" in bundle["features"] else None,
                          cfg.get("block_rows"))
    blocal = built_local_setup(cfg, zones, ids) if "built_local" in bundle["features"] else None
    if plural and plural["inner"] is not None:
        check_breaks(plural, src / "features" / "plural_breaks.csv", year)
    if plural and cfg["plural"].get("cell_value") == "county_mean":
        plural = county_plural(plural, src / "features" / "county_features.csv", year, zones, table, used)
    nbya = nby_age_setup(cutout, year, grid, zones, used, cfg["nby_age"] if "nby_age" in bundle["features"] else None,
                         cfg.get("block_rows"))
    if nbya:  # the factors of the model's county features, else stop
        check_factors(nbya, src / "features" / "nby_age_factor.csv", year)
    ctype = None
    sep = bundle.get("models") is not None
    if cfg.get("county_type"):
        ctype = county_type_setup(cfg, out_root, era_of(cfg, year), year, zones, table, used)
        if sep:
            check_county_type(ctype, bundle, cfg, year)
    if sep != ((cfg.get("county_type") or {}).get("mode") == "separate"):
        sys.exit(f"ERROR: {year}: the era model has {'type models' if sep else 'one model'}, the config's county_type "
                 f"mode is {(cfg.get('county_type') or {}).get('mode')}")
    cm = bundle.get("class_models")
    if (cm is not None) != bool(cfg.get("class_models")):
        sys.exit(f"ERROR: {year}: the era model {'has' if cm is not None else 'has no'} class models, the config "
                 f"{'has' if cfg.get('class_models') else 'has no'} class_models block")
    cls = class_setup(cfg, cm, year, zones, table, used) if cm is not None else None
    if not whole and "dist_built" in bundle["features"]:  # timed on its own (whole-window distance transform)
        t = time.perf_counter()
        full["dist_built"] = dist_built(cutout, year, grid)
        log.info("    %d: dist_built on the whole window in %.1f s", year, time.perf_counter() - t)
    W, Z, M, MASKS = [], [], [], []  # per strip: weights, zone ids, water-masked flags, cell mask
    n_cells_all = int(used["n_cells"].sum())
    t0, done, n_pred = time.perf_counter(), 0, 0
    y_lo, y_hi = np.inf, -np.inf
    for k, rws in enumerate(parts):
        mask = used_mask(zones[rws], ids)
        MASKS.append(mask)
        if not mask.any():
            W.append(np.zeros(0)), Z.append(np.zeros(0, zones.dtype)), M.append(np.zeros(0, bool))
            continue
        t1 = time.perf_counter()
        X = cell_features(cutout, year, grid, mask, bundle["features"], None if whole else rws, full, plural, blocal,
                          nbya, ctype)
        t2 = time.perf_counter()
        if sep:  # county type models: each cell by its county's type model (no type: 0, the county is skipped below)
            tz = ctype["lut"][zones[rws][mask]]
            y_hat = np.zeros(len(X))
            for code, tk in ((1, COUNTY_TYPES[0]), (0, COUNTY_TYPES[1])):
                sel = tz == code
                if sel.any():
                    y_hat[sel] = bundle["models"][tk].predict(X[sel])
        elif cls is not None:  # county-class models: each cell by its county's class model (no class: 0, skipped below)
            tz = cls["lut"][zones[rws][mask]]
            y_hat = np.zeros(len(X))
            for code, c in enumerate(cls["names"]):
                sel = tz == code
                if sel.any():
                    m = cm["models"][c]
                    y_hat[sel] = m["model"].predict(X.loc[sel, m["features"]])
            if not np.isfinite(y_hat).all():
                sys.exit(f"ERROR: {year}: non-finite class-model predictions in strip {k + 1}")
        else:
            y_hat = bundle["model"].predict(X)
        del X
        y_lo, y_hi = min(y_lo, float(y_hat.min())), max(y_hi, float(y_hat.max()))
        w = np.exp(y_hat)
        t3 = time.perf_counter()
        # v3.1: all-water cells without a building this year get weight 0 (docs/dasymetric_v3_1.md)
        if cfg.get("water_mask"):
            masked = water_mask(cutout, year, grid, mask, cfg.get("water_mask"), None if whole else rws)[0]
        else:
            masked = np.zeros(len(w), bool)
        w[masked] = 0.0
        W.append(w), Z.append(zones[rws][mask]), M.append(masked)
        done += 1
        n_pred += len(w)
        if not whole:
            el = time.perf_counter() - t0
            log.info("    %d strip %d/%d rows %d-%d: %d cells | features %.1f s, RF %.1f s | %d/%d cells, ETA %.0f min",
                     year, k + 1, len(parts), rws.start, rws.stop, len(w), t2 - t1, t3 - t2, n_pred, n_cells_all,
                     el / n_pred * (n_cells_all - n_pred) / 60)
        if measure and done >= measure:
            el = time.perf_counter() - t0
            log.info("MEASURE %d: %d strips, %d cells in %.1f s (%.0f cells/s; dist_built timed above) -> "
                     "%d cells of used counties this year: about %.1f min for pass 1; nothing written", year, done,
                     n_pred, el, n_pred / el, n_cells_all, el / n_pred * n_cells_all / 60)
            return None
    w = np.concatenate(W)
    z = np.concatenate(Z)
    masked = np.concatenate(M)
    del W, Z, M, full
    pop = np.zeros(int(max(zones.max(), ids.max())) + 1)
    pop[ids] = used["pop"].to_numpy()
    w_sum = np.bincount(z, weights=w, minlength=len(pop))
    empty = ~(w_sum[ids] > 0)
    if plural and plural.get("missing"):  # county_mean: counties without a county-feature row must be skipped
        left = sorted(plural["missing"] - set(ids[empty].tolist()))
        if left:
            sys.exit(f"ERROR: {year}: {len(left)} counties without a county-feature row have unmasked cells (zone ids "
                     f"{left[:20]}); their plural is unknown")
    if empty.any() and cfg["unusable"] == "skip":  # no unmasked cell: as in county_features, NoData
        log.warning("  %d: %d counties with no unmasked cell skipped (NoData):\n%s", year, int(empty.sum()),
                    used[empty].to_string())
        pop[ids[empty]] = 0.0
        used, ids = used[~empty], ids[~empty]
    elif empty.any():
        sys.exit(f"ERROR: {year}: counties with no unmasked cell (weights sum to 0):\n{used[empty].to_string()}")
    if ctype and ctype["missing"]:  # counties without a type must be the skipped ones
        left = sorted(ctype["missing"] & set(ids.tolist()))
        if left:
            sys.exit(f"ERROR: {year}: {len(left)} counties without a county type have unmasked cells (zone ids "
                     f"{left[:20]})")
    if cls and cls["missing"]:  # counties without a class must be the skipped ones
        left = sorted(cls["missing"] & set(ids.tolist()))
        if left:
            sys.exit(f"ERROR: {year}: {len(left)} counties without a county class have unmasked cells (zone ids "
                     f"{left[:20]})")
    keep = w_sum[z] > 0
    cells = np.zeros(len(w))
    cells[keep] = pop[z[keep]] * w[keep] / w_sum[z[keep]]

    arr = np.full(zones.shape, NODATA_OUT, dtype="float32")
    i = 0
    for rws, mask in zip(parts, MASKS):  # pass 2: same cell order as pass 1
        n = int(mask.sum())
        view = arr[rws]
        view[mask] = np.where(keep[i:i + n], cells[i:i + n], NODATA_OUT)
        i += n
    del cells
    mask = used_mask(zones, ids)  # skipped counties stay NoData
    write_tif(out / "predictions" / f"pop_{year}.tif", arr, grid["transform"], grid["crs"], NODATA_OUT)

    z, masked = z[keep], masked[keep]
    stored = arr[mask].astype("float64")  # check what was written (float32), not the float64 values
    cell_sum = np.bincount(z, weights=stored, minlength=len(pop))[ids]
    qa = used[["zone_id", "GISJOIN", "state", "name", "status", "n_cells", "pop"]].copy()
    qa.insert(0, "era", bundle.get("era"))
    qa.insert(0, "year", year)
    qa["pop_cells"] = cell_sum
    qa["diff"] = qa["pop_cells"] - qa["pop"]
    qa["rel_diff"] = qa["diff"].abs() / qa["pop"]
    qa["n_masked"] = np.bincount(z[masked], minlength=len(pop))[used["zone_id"].to_numpy()]
    # bad: negative or NaN, or people on a masked cell
    n_bad = int((~np.isfinite(stored) | (stored < 0) | (masked & (stored != 0))).sum())
    log.info("  %d%s: %d counties, %d cells (%d masked) | y_hat %.3f..%.3f | pop %.0f -> cells %.0f | "
             "cell max %.1f | max rel diff %.2e | bad cells %d", year,
             f" ({bundle['era']})" if bundle.get("era") else "", len(used), int(mask.sum()), int(masked.sum()),
             y_lo, y_hi, qa["pop"].sum(), stored.sum(), stored.max(), qa["rel_diff"].max(), n_bad)
    log.info("  %d: %.1f min", year, (time.perf_counter() - t0) / 60)
    return qa, n_bad, (arr, mask, grid)


def coarsen(arr, mask, f: int):
    """People per f x f block of cells (sum over the valid cells) + mask of blocks with any valid cell."""
    if f == 1:
        return arr, mask
    h, w = arr.shape
    H, W = -(-h // f) * f, -(-w // f) * f
    a = np.zeros((H, W), dtype="float64")
    m = np.zeros((H, W), bool)
    a[:h, :w] = np.where(mask, arr, 0.0)
    m[:h, :w] = mask
    return (a.reshape(H // f, f, W // f, f).sum(axis=(1, 3)), m.reshape(H // f, f, W // f, f).any(axis=(1, 3)))


def draw_maps(year: int, arr, mask, grid, cfg: dict, out: Path, args, prev_dir: Path | None):
    # CONUS: draw people per f x f cells (the 250 m array is too big for matplotlib)
    f = max(1, math.ceil(math.sqrt(arr.size / MAP_MAX_CELLS)))
    arr, mask = coarsen(arr, mask, f)
    full_grid, t = grid, grid["transform"]
    grid = {**grid, "shape": arr.shape, "transform": Affine(t.a * f, 0, t.c, 0, t.e * f, t.f)}
    bounds = plots.map_bounds(mask, grid)
    states = plots.read_states(args.counties_gpkg, bounds, grid["crs"]) if args.counties_gpkg else None
    cell = f"{250 * f / 1000:g} km" if f > 1 else "250 m"  # one label for title and colour bar (fixed 2026-10-30)
    title = f"Population per {cell} cell, {year}"
    if year in args.map_years:
        plots.pop_maps(out / "maps" / f"pop_{year}.png", [(cfg["version"], arr, mask)], grid, states, bounds, title,
                       cell)
    if year in args.compare_years and prev_dir is not None:
        ppath = prev_dir / "predictions" / f"pop_{year}.tif"
        if not ppath.exists():
            log.warning("  no %s; side-by-side map for %d skipped", ppath, year)
            return
        with rasterio.open(ppath) as src:
            if (src.height, src.width) != full_grid["shape"] or src.transform != full_grid["transform"]:
                log.warning("  %s is not on this grid; side-by-side map skipped", ppath)
                return
            parr = src.read(1)
            pmask = parr != src.nodata
        parr, pmask = coarsen(parr, pmask, f)
        prev = cfg["compare_with"]
        plots.pop_maps(out / "maps" / f"pop_{year}_{prev}_vs_{cfg['version']}.png",
                       [(prev, parr, pmask), (cfg["version"], arr, mask)], grid, states, bounds, title, cell)


def main(argv=None):
    setup_logging()
    args = parse_args(argv)
    log_args(args)
    cfg = load_config(args.config)
    cutout = args.cutout_root / cfg["name"]
    out = out_dir(cfg, args.out_root)
    years = cfg["years"] if args.years is None else sorted(set(args.years))
    if not set(years) <= set(cfg["years"]):
        sys.exit(f"ERROR: --years {sorted(set(years) - set(cfg['years']))} not in the config years")
    if args.counties_gpkg and not args.counties_gpkg.exists():
        sys.exit(f"ERROR: --counties-gpkg {args.counties_gpkg} not found")
    prev_dir = args.out_root / cfg["name"] / cfg["compare_with"] if cfg.get("compare_with") else None
    maps = {**MAP_DEFAULTS, **(cfg.get("maps") or {})}
    if args.map_years is None:
        args.map_years = maps["years"]
    if args.compare_years is None:
        args.compare_years = maps["compare_years"]
    log.info("maps: %s | side by side with %s: %s", args.map_years, cfg.get("compare_with"), args.compare_years)

    if cfg.get("model_from"):
        log.info("model_from %s: models, county features, breaks and factors of %s (no training of %s)",
                 cfg["model_from"], src_dir(cfg, args.out_root), cfg["version"])
    if (cfg.get("plural") or {}).get("cell_value") == "county_mean":
        log.info("plural cell_value county_mean: each cell gets its county's plural of the model's county features")
    bundles = {}
    for era in dict.fromkeys(era_of(cfg, y) for y in years):  # load each needed era model once, up front
        mpath = src_dir(cfg, args.out_root, era) / "model" / f"{cfg['model']}.joblib"
        if not mpath.exists():
            sys.exit(f"ERROR: {mpath} not found (run stage 2, train.py, first)")
        bundle = joblib.load(mpath)
        if bundle.get("class_models") is not None:
            loaded = [m["model"] for m in bundle["class_models"]["models"].values()]
        else:
            loaded = bundle["models"].values() if bundle.get("models") is not None else [bundle["model"]]
        for m in loaded:
            set_threads(m, args.n_jobs)
        if bundle["features"] != cfg["eras"][era]["features"]:
            sys.exit(f"ERROR: {mpath} was trained on {bundle['features']}, the config says "
                     f"{cfg['eras'][era]['features']}; rerun stages 1-2")
        if str(bundle.get("water_mask", False)).lower() != str(cfg.get("water_mask", False)).lower():
            sys.exit(f"ERROR: {mpath} was trained with water_mask={bundle.get('water_mask', False)}, "
                     f"the config says {cfg.get('water_mask', False)}; rerun stages 1-2")
        bundles[era] = bundle
        log.info("model %s%s (%s) | features %s | use_status %s", bundle["name"], f" era {era}" if era else "",
                 mpath, bundle["features"], bundle["use_status"])
        if cfg.get("model_from") and not args.measure:
            model_check(bundle, mpath, src_dir(cfg, args.out_root, era), cfg, era, args.out_root, out)
    log.info("%d years -> %s", len(years), out)

    if args.measure and not cfg.get("block_rows"):
        sys.exit("ERROR: --measure needs block_rows in the config")
    parts, bad_cells = [], 0
    for year in years:
        res = predict_year(cutout, year, bundles[era_of(cfg, year)], cfg, out, args.measure,
                           src_dir(cfg, args.out_root, era_of(cfg, year)), args.out_root)
        if res is None:  # --measure
            continue
        qa, n_bad, (arr, mask, grid) = res
        parts.append(qa)
        bad_cells += n_bad
        if year in args.map_years or year in args.compare_years:
            draw_maps(year, arr, mask, grid, cfg, out, args, prev_dir)
        del arr, mask
    if args.measure:
        log.info("DONE (measure only)")
        return
    qa = pd.concat(parts, ignore_index=True)
    qpath = out / "qa" / "reallocation_qa.csv"
    qpath.parent.mkdir(parents=True, exist_ok=True)
    if args.years is not None and qpath.exists():  # --years (2020 added to v3_all): the other years' rows are kept
        old = pd.read_csv(qpath, float_precision="round_trip")  # kept rows written back unchanged
        old = old[~old["year"].isin(years)]
        log.info("--years: reallocation_qa.csv keeps %d rows of years %s", len(old), sorted(old["year"].unique()))
        qa = pd.concat([old, qa], ignore_index=True).sort_values(["year", "zone_id"], kind="stable")
    qa.to_csv(qpath, index=False)
    log.info("wrote %s", qpath)

    fail = qa[~(qa["rel_diff"] < MASS_TOL)]
    by_year = qa.assign(fail=~(qa["rel_diff"] < MASS_TOL)).groupby("year").agg(
        county_years=("GISJOIN", "size"), max_rel_diff=("rel_diff", "max"), fail=("fail", "sum"))
    log.info("mass check by year (tolerance %.0e):\n%s", MASS_TOL, by_year.to_string())
    log.info("mass check: %d county-years, max rel diff %.2e (tolerance %.0e), %d fail | bad cells %d",
             len(qa), qa["rel_diff"].max(), MASS_TOL, len(fail), bad_cells)
    if len(fail) or bad_cells:
        if len(fail):
            log.error("mass preservation failed:\n%s", fail.to_string())
        sys.exit("ERROR: reallocation checks failed (see above)")
    log.info("DONE")


if __name__ == "__main__":
    main()
