"""Stage 1: county features + target from the study-area cutout (design: docs/dasymetric_v1.md;
v2 features: docs/dasymetric_v2.md; eras: docs/dasymetric_v3.md; water mask: docs/dasymetric_v3_1.md).

Writes <out-root>/<name>/<version>/[<era>/]features/county_features.csv, one row per county-year of
the era (all years without eras):
  year, zone_id, GISJOIN, state, name, status, n_cells, [n_masked, area_km2_polygon,] <era features>, pop,
  area_km2, y
and, with `water_mask: true`, <version>/qa/water_mask_by_year.csv (masked cells per year; --years keeps the other
years' rows).

Only counties whose status is in `use_status` (configs/model.yaml) are kept. County feature =
mean of the cell feature over all cells of the county (zone == county, including 0 cells).
Target y = log(pop / area_km2), area from the census polygons.

With `water_mask: true` (v3.1), cells that are all water with no building that year (water_frac == 1 and
BUI == 0) are removed first: county feature = mean over the unmasked cells, area_km2 = 0.0625 x unmasked
cells (the polygon area is kept as area_km2_polygon), y = log(pop / area_km2). Stops if a county has no
unmasked cell. Features are raw values; nothing is rescaled by water.

CONUS (docs/conus_plan.md): the window is read in strips of `block_rows` rows; `unusable: skip` drops counties
with no unmasked cell instead of stopping; the rows hold train AND test counties (train.py splits them).

`aggregation:` (built-cell aggregation test, docs/conus_plan.md "Built-cell aggregation test"): a feature with
built_mean is the mean over the county's unmasked cells with BUI > 0 instead (0 for a county without one, counted in
the log); built_local is a cell feature (common.built_local_rows) averaged like every other. Without the block the
output is the same as before.

NobuiltYear feature test (docs/conus_plan.md "NobuiltYear feature test"): nby = the cutout layer NOBUILT (HISDAC
NobuiltYear, records without a built year), nby_age = nby x the county factor f_c(year) (common.nby_age_setup), both
averaged over the unmasked cells like every other cell feature; the factors go to <era>/features/nby_age_factor.csv.

County type models (docs/conus_plan.md "County type models (Stefan point 5, second half)"): with `county_type:` mode
feature, ctype = the county's type (1 urban / 0 rural from the source version's county PLURAL and the threshold file,
common.county_type_setup), the same in every cell, so its county mean is the type; a kept county without a type stops.
Mode separate adds nothing here (train.py splits the rows by type).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from common import (CELL_KM, add_common_args, built_local_setup, cell_features, county_selection,
                    county_type_setup, era_of, load_config, log, log_args, nby_age_setup, no_model_from, out_dir,
                    plural_setup, read_layer, read_zones, setup_logging, strips, used_mask, water_mask, year_filter)


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(p)
    p.add_argument("--cutout-root", type=Path, required=True, help="cutout is <cutout-root>/<name>/")
    p.add_argument("--years", type=int, nargs="+",
                   help="only the eras holding these years (CONUS: one era per year); default all")
    return p.parse_args(argv)


def year_rows(cutout: Path, year: int, features, cfg: dict, out_root: Path | None = None):
    """County rows of one year + water-mask QA (None without water_mask) + the table size + the plural breaks row
    (None unless plural is classed) + the nby_age factor table (None without nby_age). The window is read in strips of `block_rows` rows (whole window without it);
    per-county sums are added up over the strips. out_root (feature ctype only): where the county_type source version
    lives."""
    zones, table, grid = read_zones(cutout, year)
    used = county_selection(table, zones, cfg["use_status"], year, cfg["unusable"])
    ids = used["zone_id"].to_numpy()
    nz = int(max(zones.max(), ids.max())) + 1
    n = np.zeros(nz, dtype=np.int64)  # unmasked cells per zone
    n_masked = np.zeros(nz, dtype=np.int64)
    sums = {f: np.zeros(nz) for f in features}
    bmean = [f for f in features if cfg.get("aggregation", {}).get(f) == "built_mean"]
    n_built = np.zeros(nz, dtype=np.int64)  # unmasked cells with BUI > 0 (built_mean features only)
    n_study = n_water_built = 0
    full = {}  # whole-window features (dist_built), computed once for the year
    plural = plural_setup(cutout, year, grid, zones, ids, cfg["plural"] if "plural" in features else None,
                          cfg.get("block_rows"))
    blocal = built_local_setup(cfg, zones, ids) if "built_local" in features else None
    nbya = nby_age_setup(cutout, year, grid, zones, used, cfg["nby_age"] if "nby_age" in features else None,
                         cfg.get("block_rows"))
    ctype = None
    if "ctype" in features:
        if out_root is None:
            sys.exit("ERROR: feature ctype needs out_root (the county_type source version)")
        ctype = county_type_setup(cfg, out_root, era_of(cfg, year), year, zones, table, used)
    parts = strips(zones.shape, cfg.get("block_rows"))
    for k, rws in enumerate(parts):
        mask = used_mask(zones[rws], ids)
        if not mask.any():
            continue
        feats = cell_features(cutout, year, grid, mask, features, None if len(parts) == 1 else rws, full, plural,
                              blocal, nbya, ctype)
        z = zones[rws][mask]
        keep = np.ones(len(z), bool)
        if cfg.get("water_mask"):
            masked, nwb = water_mask(cutout, year, grid, mask, cfg.get("water_mask"),
                                     None if len(parts) == 1 else rws)
            keep = ~masked
            n_masked += np.bincount(z[masked], minlength=nz)
            n_water_built += nwb
        n_study += len(z)
        n += np.bincount(z[keep], minlength=nz)
        sel = keep
        if bmean:  # built_mean features are summed over the built cells only
            sel = keep & (read_layer(cutout, "BUI", year, grid, mask, None if len(parts) == 1 else rws) > 0)
            n_built += np.bincount(z[sel], minlength=nz)
        for f in features:
            w = sel if f in bmean else keep
            sums[f] += np.bincount(z[w], weights=feats[f].to_numpy()[w], minlength=nz)
        if len(parts) > 1 and ((k + 1) % 5 == 0 or k + 1 == len(parts)):
            log.info("    %d: strip %d/%d (rows %d-%d)", year, k + 1, len(parts), rws.start, rws.stop)
    rows = used[["zone_id", "GISJOIN", "state", "name", "status", "n_cells"]].copy()
    rows.insert(0, "year", year)
    zid = ids
    qa = None
    if cfg.get("water_mask"):
        rows["n_masked"] = n_masked[zid]
        n_mask_all = int(n_masked.sum())
        qa = {"year": year, "era": era_of(cfg, year), "study_cells": n_study, "masked_cells": n_mask_all,
              "masked_share": n_mask_all / n_study if n_study else float("nan"), "water_with_bui_kept": n_water_built}
        log.info("  %d: water mask %d of %d cells (%.4f) | all-water cells with BUI > 0 kept: %d", year,
                 qa["masked_cells"], n_study, qa["masked_share"], n_water_built)
    empty = n[zid] == 0
    if empty.any() and cfg["unusable"] == "skip":
        log.warning("  %d: %d counties with no unmasked cell skipped (cells NoData in the predictions too):\n%s",
                    year, int(empty.sum()), rows[empty].to_string())
        rows, used, zid = rows[~empty], used[~empty], zid[~empty]
    elif empty.any():
        sys.exit(f"ERROR: {year}: counties with no unmasked cell:\n{rows[empty].to_string()}")
    for f in features:
        if f in bmean:
            rows[f] = np.divide(sums[f][zid], n_built[zid], out=np.zeros(len(zid)), where=n_built[zid] > 0)
        else:
            rows[f] = sums[f][zid] / n[zid]
    if bmean:
        nob = n_built[zid] == 0
        log.info("  %d: built-cell means of %s; %d counties without a built cell (value 0, kept): %s", year, bmean,
                 int(nob.sum()), rows.loc[nob, "GISJOIN"].tolist()[:30])
    if ctype is not None:
        bad = ~rows["ctype"].isin([0.0, 1.0])
        if bad.any():
            sys.exit(f"ERROR: {year}: {int(bad.sum())} kept counties without a county type (no row in the county_type "
                     f"source): {rows.loc[bad, 'GISJOIN'].tolist()[:20]}")
        log.info("  %d: ctype county means: urban %d, rural %d counties", year, int((rows["ctype"] == 1).sum()),
                 int((rows["ctype"] == 0).sum()))
    rows["pop"] = used["pop"].to_numpy()
    if cfg.get("water_mask"):
        rows.insert(rows.columns.get_loc("n_masked") + 1, "area_km2_polygon", used["area_km2"].to_numpy())
        rows["area_km2"] = n[zid] * CELL_KM ** 2
    else:
        rows["area_km2"] = used["area_km2"].to_numpy()
    rows["y"] = np.log(rows["pop"] / rows["area_km2"])
    log.info("  %d: %d counties in the table, %d used, %d cells", year, len(table), len(rows), n_study)
    return rows, qa, len(table), plural["table"] if plural else None, nbya["table"] if nbya else None


def main(argv=None):
    setup_logging()
    args = parse_args(argv)
    log_args(args)
    cfg = load_config(args.config)
    no_model_from(cfg, "county_features.py")
    cutout = args.cutout_root / cfg["name"]
    log.info("study %r %s | %d years %d-%d | use_status %s -> %s", cfg["name"], cfg["version"],
             len(cfg["years"]), cfg["years"][0], cfg["years"][-1], cfg["use_status"], out_dir(cfg, args.out_root))

    n_all = n_rows = 0
    mask_qa = []
    eras = year_filter(cfg, args.years)
    log.info("eras: %s | block_rows %s | unusable counties: %s", list(eras), cfg.get("block_rows"), cfg["unusable"])
    for era, e in eras.items():
        feats = e["features"]
        log.info("era %s | %d years %d-%d | features %s", era or "(none)", len(e["years"]), e["years"][0],
                 e["years"][-1], feats)
        parts, breaks, factors = [], [], []
        for year in e["years"]:
            rows, qa, n_table, brk, fac = year_rows(cutout, year, feats, cfg, args.out_root)
            parts.append(rows)
            if brk:
                breaks.append(brk)
            if fac is not None:
                factors.append(fac)
            n_all += n_table
            if qa:
                mask_qa.append(qa)
        df = pd.concat(parts, ignore_index=True)
        if not np.isfinite(df[feats + ["y"]].to_numpy()).all():
            sys.exit(f"ERROR: era {era}: non-finite county features or target")
        n_rows += len(df)
        log.info("era %s: %d training rows | %d counties (GISJOIN) | %d years", era or "(none)", len(df),
                 df["GISJOIN"].nunique(), df["year"].nunique())
        log.info("feature summary:\n%s", df[feats + ["y"]].describe().T.round(3).to_string())
        path = out_dir(cfg, args.out_root, era) / "features" / "county_features.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path, index=False)
        log.info("wrote %s", path)
        if breaks:  # classed plural: the breaks predict.py must find again
            pd.DataFrame(breaks).to_csv(path.parent / "plural_breaks.csv", index=False)
            log.info("wrote %s", path.parent / "plural_breaks.csv")
        if factors:  # nby_age: the county factors predict.py must find again
            pd.concat(factors, ignore_index=True).to_csv(path.parent / "nby_age_factor.csv", index=False)
            log.info("wrote %s", path.parent / "nby_age_factor.csv")

    if mask_qa:
        path = out_dir(cfg, args.out_root) / "qa" / "water_mask_by_year.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        qa = pd.DataFrame(mask_qa)
        if args.years and path.exists():  # --years (2020 added to v3_all): the other years' rows are kept
            old = pd.read_csv(path, float_precision="round_trip")  # kept rows written back unchanged
            qa = pd.concat([old[~old["year"].isin(qa["year"])], qa], ignore_index=True).sort_values("year")
        qa.to_csv(path, index=False)
        log.info("wrote %s", path)
    log.info("county-years: %d before status filtering (expected 314 for massachusetts), %d training rows "
             "over %d era(s)", n_all, n_rows, len(eras))
    log.info("DONE")


if __name__ == "__main__":
    main()
