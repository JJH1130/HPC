"""Tract classes from 2020 DEGURBA: two tract density breaks set on 2020, applied to every tract year 1910-2020
(request docs/handoff/tract_classes_2020_request.md; Stefan meeting 2026-12-18, points 4 and 6; docs/conus_plan.md
"Tract classes from 2020 DEGURBA + completeness ref 2020").

Why: county_plural.py classes each tract by its own density with the fixed Census urban-area tract thresholds (urban
>= 1,000 people per sq mi, peri-urban >= 500); in 1910 96 % of the evaluated tracts come out urban. Fixed density
thresholds are kept for every year, but the two thresholds are now set on 2020 tracts from an independent class
(DEGURBA on GHS 2020), as the strata PLURAL breaks were set on the 2010 GHS-SMOD shares. Setting them on "2020 urban
tracts" of the old thresholds would be circular (it returns 1,000 / 500). New outputs call the middle class
`intermediate` (decision 2026-12-19, docs/open_items.md); the old classes keep `peri_urban`.

Modes:
  config  (login node) the `tract_classes_2020:` block of configs/external_grids.yaml + every input of `ghs` and
          `breaks`; CONFIG OK or exit 1.
  ghs     (job, A1-A2) over the whole CONUS window in row strips of the model config's block_rows:
          GHS-POP R2023A 2020 moved to our 250 m cells with population kept (missed_cells.product_rows =
          external_city_maps.to_grid per column tile), the GHS-SMOD R2023A 2020 code of each cell centre
          (degurba_boxes.smod_on_cells, scheme A classes PER CELL, no block majority), and per 2020 tract (cells whose
          centre lies in it: tract_validate.read_tracts / tract_ids, all cells, no v5.7 mask) the GHS people in total,
          on urban-centre cells (SMOD 30) and on rural cells (11-13). Tract class = our adaptation of DEGURBA level 1
          (stage 2, 2021 manual; missed_cells.county_class) to tracts: urban if >= 50 % of the tract's GHS people sit
          on urban-centre cells; else rural if >= 50 % on rural cells; else intermediate; no GHS people -> no_ghs
          (left out of the breaks, counted). -> tract_degurba_2020.csv (every 2020 tract, `evaluated` = flag ok in
          v5.7's tract_errors_2020.csv).
  breaks  (local, tracked files only: tract_degurba_2020.csv + v5.7's tract_errors_<Y>.csv; A3-A4)
          A3 density of each evaluated 2020 tract with an A2 class = pop_obs / (n_cells x 0.0625 km2) (county_plural);
             u / r = shares of urban / rural tracts among them; t_urban = inverted-cdf quantile of the density at
             1 - u, t_rural = at r; urban if dens >= t_urban, intermediate if dens >= t_rural, else rural (t_rural >
             t_urban stops). Breaks in people per km2 and per sq mi next to the Census 1,000 / 500; 3 x 3 agreement of
             the A2 classes with the new density classes and with the old Census classes (2020).
          A4 the two breaks on every tract year (evaluated tracts, flag ok): tract counts per class (new and old side by
             side), per class tract MdAPE and median predicted / observed (observed > 0), for all tracts and on the
             fixed county sets of metrics_over_time.py (counties = zone_gisjoin tracted in every year from 1910 / 1920
             / 1940 / 1960), to separate the threshold effect from the sample effect.
          Sanity (log + sanity_2020.csv, before any reading): the class of the 2020 tracts of known counties (config
          `sanity`: New York County -> urban, DuPage -> urban / intermediate, Cherry County NE -> rural; share of the
          county's tracts in the expected classes >= min_share), share of the 2020 observed population per A2 class,
          breaks vs the Census thresholds.

Outputs (out_dir of the block, results/validation/conus/tract_classes_2020/): tract_degurba_2020.csv (ghs), breaks.csv,
agreement_2020.csv, tract_classes.csv.gz (year, GISJOIN, dens, class_old, class_new), class_counts.csv,
accuracy_by_class.csv, accuracy_by_class.png, sanity_2020.csv (breaks). hisdac_completeness.py --breaks reads
breaks.csv.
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
import degurba_boxes as db  # noqa: E402
import missed_cells as mcm  # noqa: E402
from external_compare import load_config, resolve  # noqa: E402

log = logging.getLogger("tract_classes_2020")
SQMI_KM2 = 2.589988110336        # km2 per square mile
CELL_KM2 = 0.0625
NEW_CLASSES = ("urban", "intermediate", "rural")
OLD_CLASSES = ("urban", "peri_urban", "rural")      # county_plural.py / hisdac_completeness.py names, unchanged
LEVEL1 = {"city": "urban", "town_suburb": "intermediate", "rural": "rural", "no_ghs": "no_ghs"}
OLD_TO_NEW = {"urban": "urban", "peri_urban": "intermediate", "rural": "rural"}
I_RURAL, I_URBAN = 0, 2                             # degurba_boxes.scheme_a class index: rural / peri_urban / urban / excluded
_TID = None                                         # tract ids of the window (set before the strip pool forks)


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["config", "ghs", "breaks"])
    p.add_argument("--config", type=Path, default=Path("configs/external_grids.yaml"))
    p.add_argument("--data-root", type=Path, help="$DATA_ROOT/raw/external (GHS-POP / GHS-SMOD 2020)")
    p.add_argument("--cutout-root", type=Path, help="<root>/<name>/zones (our grid)")
    p.add_argument("--tract-dir", type=Path, help="tracts_{YEAR}.gpkg")
    p.add_argument("--results", type=Path, default=Path("results/validation/conus"),
                   help="<results>/<version>/tract_errors_<YEAR>.csv")
    p.add_argument("--out-dir", type=Path, default=None, help="default: out_dir of the block")
    p.add_argument("--workers", type=int, default=int(os.environ.get("SLURM_CPUS_ON_NODE", "1")))
    p.add_argument("--block-rows", type=int, default=None, help="override the model config's block_rows (tests)")
    return p.parse_args(argv)


def tc_config(cfg: dict) -> dict:
    c = cfg.get("tract_classes_2020")
    if not c:
        sys.exit("ERROR: no tract_classes_2020 block in the config")
    for k in ("year", "model_config", "version", "ghs_pop", "smod", "tract_rule", "census_sqmi", "fixed_starts",
              "sanity", "out_dir"):
        if k not in c:
            sys.exit(f"ERROR: tract_classes_2020.{k} missing")
    c["year"] = int(c["year"])
    for k in ("ghs_pop", "smod"):
        if c["year"] not in [int(y) for y in c[k].get("years", [])]:
            sys.exit(f"ERROR: tract_classes_2020.{k}.years must hold {c['year']}")
    r = c["tract_rule"]
    if set(r) != {"urban_centre_share", "rural_share"}:
        sys.exit("ERROR: tract_classes_2020.tract_rule needs urban_centre_share and rural_share")
    s = c["census_sqmi"]
    if set(s) != {"urban", "intermediate"} or not s["urban"] > s["intermediate"] > 0:
        sys.exit("ERROR: tract_classes_2020.census_sqmi needs urban > intermediate > 0")
    c["fixed_starts"] = [int(y) for y in c["fixed_starts"]]
    for g, v in c["sanity"].items():
        if not set(v.get("expect", [])) <= set(NEW_CLASSES) or not v.get("expect") or not 0 < float(v["min_share"]) <= 1:
            sys.exit(f"ERROR: tract_classes_2020.sanity.{g}: expect = classes of {NEW_CLASSES}, min_share in (0, 1]")
    c["out_dir"] = Path(c["out_dir"])
    return c


def county_rule(c: dict) -> dict:
    """The tract rule in missed_cells.county_class's keys."""
    return {"city_urban_share": float(c["tract_rule"]["urban_centre_share"]),
            "rural_share": float(c["tract_rule"]["rural_share"])}


# ---------------------------------------------------------------- A2: tract class (DEGURBA level 1 adapted)

def tract_class(ghs_total: np.ndarray, ghs_urban: np.ndarray, ghs_rural: np.ndarray, rule: dict):
    """(urban-centre share, rural share, class urban / intermediate / rural / no_ghs) per tract; rule = county_rule()."""
    total = np.asarray(ghs_total, float)
    us, rs = mcm.share(np.asarray(ghs_urban, float), total), mcm.share(np.asarray(ghs_rural, float), total)
    lv = mcm.county_class(us, rs, total, rule)
    return us, rs, np.array([LEVEL1[x] for x in lv], dtype=object)


def strip_work(task):
    try:
        return _strip_work(*task)
    except BaseException as e:   # sys.exit in a pool worker would hang the pool
        raise RuntimeError(f"strip {task[0]}-{task[1]}: {type(e).__name__}: {e}") from None


def _strip_work(r0: int, r1: int, ctx: dict) -> dict:
    """GHS people per tract: total, on urban-centre cells, on rural cells; cells per tract; GHS off every tract."""
    gt, crs, W, n = ctx["grid_t"], ctx["crs"], ctx["width"], ctx["n"]
    h = r1 - r0
    st = win_transform(Window(0, r0, W, h), gt)
    tid = _TID[r0:r1]
    codes = db.smod_on_cells(ctx["smod"], st, (h, W), crs)
    found = db.check_codes(codes, ctx["codes"], f"strip {r0}-{r1}")
    cls = db.scheme_a(codes, ctx["scheme_a"])              # per cell, no block majority
    ghs = mcm.product_rows(ctx["ghs_pop"], r0, r1, gt, crs, W, ctx["tile_cols"], ctx["subpixel_m"])
    m = tid > 0
    t = tid[m]
    acc = {"cells": np.bincount(t, minlength=n), "ghs": np.bincount(t, weights=ghs[m], minlength=n),
           "ghs_urban": np.bincount(t, weights=np.where(cls[m] == I_URBAN, ghs[m], 0.0), minlength=n),
           "ghs_rural": np.bincount(t, weights=np.where(cls[m] == I_RURAL, ghs[m], 0.0), minlength=n),
           "ghs_excluded": np.bincount(t, weights=np.where(cls[m] == 3, ghs[m], 0.0), minlength=n)}
    info = {"ghs_window": float(ghs.sum()), "ghs_no_tract": float(ghs[~m].sum())}
    return {"rows": (r0, r1), "acc": acc, "info": info, "codes": found}


def run_strips(ctx: dict, rows: list, workers: int):
    tasks = [(r.start, r.stop, ctx) for r in rows]
    if workers <= 1:
        yield from map(strip_work, tasks)
        return
    import multiprocessing as mp
    with mp.get_context("fork").Pool(workers) as pool:   # the workers inherit _TID (no copy per task)
        yield from pool.imap(strip_work, tasks)


def ghs_inputs(args, cfg, c, model) -> tuple[dict, list]:
    y = c["year"]
    cut = args.cutout_root / model["name"]
    p = {"zones": cut / "zones" / f"zones_{y}.tif", "tracts": args.tract_dir / f"tracts_{y}.gpkg",
         "tract_errors": args.results / c["version"] / f"tract_errors_{y}.csv"}
    miss = [f"{k} {v}" for k, v in p.items() if not Path(v).exists()]
    for k in ("ghs_pop", "smod"):
        path, note = resolve(args.data_root, c[k], y)
        p[k] = path
        if path is None:
            miss.append(f"{k} {y}: {note}")
    for k, v in p.items():
        log.info("  input %-13s %s%s", k, v, "" if v is not None and Path(v).exists() else "  MISSING")
    return p, miss


def ghs(args, cfg, c) -> int:
    global _TID
    t0 = time.time()
    import common
    import tract_validate as tv
    for k in ("data_root", "cutout_root", "tract_dir"):
        if getattr(args, k) is None:
            sys.exit(f"ERROR: ghs needs --{k.replace('_', '-')}")
    model = mcm.model_settings(Path(c["model_config"]))
    if model["version"] != c["version"]:
        sys.exit(f"ERROR: {c['model_config']} is {model['version']}, tract_classes_2020.version is {c['version']}")
    p, miss = ghs_inputs(args, cfg, c, model)
    if miss:
        sys.exit(f"ERROR: {len(miss)} inputs missing: {miss}")
    block_rows = int(args.block_rows or model.get("block_rows") or 0)
    if not block_rows:
        sys.exit("ERROR: no block_rows")
    rb = db.rb_config(cfg)
    rule = county_rule(c)
    y = c["year"]
    log.info("RULE tract class %d = DEGURBA level 1 (stage 2, 2021 manual) adapted to tracts (our adaptation): GHS-POP "
             "%d on the tract's cells (centre in the tract, every cell); >= %.0f %% of the tract's GHS people on "
             "urban-centre cells (SMOD %s, per cell centre) -> urban; else >= %.0f %% on rural cells (SMOD %s) -> "
             "rural; else intermediate; no GHS people -> no_ghs", y, y, 100 * rule["city_urban_share"],
             rb["smod"]["scheme_a"]["urban"], 100 * rule["rural_share"], rb["smod"]["scheme_a"]["rural"])
    with rasterio.open(p["zones"]) as src:
        grid = {"transform": src.transform, "crs": src.crs, "shape": src.shape}
    tracts = tv.read_tracts(p["tracts"], grid, "")
    if tracts["GISJOIN"].duplicated().any():
        sys.exit(f"ERROR: {p['tracts']}: duplicated GISJOIN")
    _TID = tv.tract_ids(tracts, grid)
    n = len(tracts) + 1
    H, W = grid["shape"]
    ctx = {"grid_t": grid["transform"], "crs": grid["crs"], "width": W, "n": n, "smod": p["smod"],
           "codes": rb["smod"]["codes"], "scheme_a": rb["smod"]["scheme_a"], "ghs_pop": p["ghs_pop"],
           "tile_cols": int(cfg["missed_cells"]["tile_cols"]), "subpixel_m": float(cfg["city_maps"]["subpixel_m"])}
    rows = common.strips((H, W), block_rows)
    log.info("grid %d x %d, %d tracts, %d strips of %d rows, column tiles of %d, %d workers", H, W, len(tracts),
             len(rows), block_rows, ctx["tile_cols"], args.workers)
    acc, info, codes = None, {}, {}
    for res in run_strips(ctx, rows, args.workers):
        acc = res["acc"] if acc is None else {k: acc[k] + v for k, v in res["acc"].items()}
        for k, v in res["info"].items():
            info[k] = info.get(k, 0) + v
        for k, v in res["codes"].items():
            codes[k] = codes.get(k, 0) + v
    _TID = None
    log.info("SMOD %d codes on the cells: %s", y, codes)
    d = tract_table(tracts, acc, rule)
    te = pd.read_csv(p["tract_errors"], usecols=["GISJOIN", "flag", "n_cells"])
    ok = te[te["flag"] == "ok"]
    d["evaluated"] = d["GISJOIN"].isin(set(ok["GISJOIN"]))
    lost = sorted(set(ok["GISJOIN"]) - set(d["GISJOIN"]))
    if lost:
        sys.exit(f"ERROR: {len(lost)} evaluated tracts of {p['tract_errors']} are not in {p['tracts']}: {lost[:10]}")
    cm = d.merge(ok[["GISJOIN", "n_cells"]], on="GISJOIN")
    if not (cm["n_cells_grid"] == cm["n_cells"]).all():   # tract_validate counts every centre cell too
        sys.exit(f"ERROR: {int((cm['n_cells_grid'] != cm['n_cells']).sum())} evaluated tracts have another cell count "
                 f"here than n_cells in {p['tract_errors']} (another grid?)")
    log.info("MATCH cells per evaluated tract = n_cells of %s (%d tracts)", p["tract_errors"].name, len(cm))
    log.info("GHS-POP %d: %.0f people on the window, %.0f on tract cells, %.0f off every tract; on urban-centre / "
             "rural / excluded (water, nodata) cells of tracts %.0f / %.0f / %.0f", y, info["ghs_window"],
             d["ghs_total"].sum(), info["ghs_no_tract"], d["ghs_urban_centre"].sum(), d["ghs_rural"].sum(),
             float(acc["ghs_excluded"][1:].sum()))
    for scope, dd in (("all 2020 tracts", d), ("evaluated tracts", d[d["evaluated"]])):
        log.info("CLASSES %s (%d): %s", scope, len(dd), dd["class"].value_counts().to_dict())
    out = args.out_dir or c["out_dir"]
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / f"tract_degurba_{y}.csv", index=False)
    log.info("wrote %s, %.0f s", out / f"tract_degurba_{y}.csv", time.time() - t0)
    log.info("DONE")
    return 0


def tract_table(tracts: pd.DataFrame, acc: dict, rule: dict) -> pd.DataFrame:
    d = pd.DataFrame({"GISJOIN": tracts["GISJOIN"].to_numpy(), "county_gisjoin": tracts["county_gisjoin"].to_numpy(),
                      "n_cells_grid": acc["cells"][1:].astype(np.int64), "ghs_total": acc["ghs"][1:],
                      "ghs_urban_centre": acc["ghs_urban"][1:], "ghs_rural": acc["ghs_rural"][1:]})
    d["share_urban_centre"], d["share_rural"], d["class"] = tract_class(
        d["ghs_total"].to_numpy(), d["ghs_urban_centre"].to_numpy(), d["ghs_rural"].to_numpy(), rule)
    return d


# ---------------------------------------------------------------- A3: breaks

def density(t: pd.DataFrame) -> np.ndarray:
    return t["pop_obs"].to_numpy(float) / (t["n_cells"].to_numpy(float) * CELL_KM2)


def quantile_breaks(dens: np.ndarray, u: float, r: float) -> tuple[float, float]:
    """t_urban = inverted-cdf quantile of dens at 1 - u; t_rural = at r."""
    v = np.asarray(dens, float)
    if not len(v) or not np.isfinite(v).all():
        sys.exit("ERROR: breaks: no densities or non-finite densities")
    if not (0 < u < 1 and 0 < r < 1 and u + r <= 1):
        sys.exit(f"ERROR: breaks: shares urban {u}, rural {r} leave no break")
    t_u = float(np.quantile(v, 1 - u, method="inverted_cdf"))
    t_r = float(np.quantile(v, r, method="inverted_cdf"))
    if t_r > t_u:
        sys.exit(f"ERROR: breaks: t_rural {t_r} > t_urban {t_u}")
    return t_u, t_r


def classes_new(dens: np.ndarray, t_urban: float, t_rural: float) -> np.ndarray:
    dens = np.asarray(dens, float)
    return np.where(dens >= t_urban, "urban", np.where(dens >= t_rural, "intermediate", "rural"))


def classes_old(dens: np.ndarray, urban_sqmi: float, inter_sqmi: float) -> np.ndarray:
    """The Census tract thresholds of county_plural.py / hisdac_completeness.py (names unchanged)."""
    dens = np.asarray(dens, float)
    return np.where(dens >= urban_sqmi / SQMI_KM2, "urban", np.where(dens >= inter_sqmi / SQMI_KM2, "peri_urban",
                                                                       "rural"))


def agreement(a2: np.ndarray, dens_cls: np.ndarray, scheme: str, cols) -> pd.DataFrame:
    """3 x 3 counts (A2 class rows x density class columns) in long form + one agreement row (matching names;
    old peri_urban = intermediate)."""
    rows = []
    for k in NEW_CLASSES:
        for j in cols:
            rows.append({"scheme": scheme, "degurba_class": k, "density_class": j,
                         "tracts": int(((a2 == k) & (dens_cls == j)).sum())})
    match = np.array([OLD_TO_NEW.get(x, x) for x in dens_cls], dtype=object) == a2
    rows.append({"scheme": scheme, "degurba_class": "all", "density_class": "agreement", "tracts": len(a2),
                 "share": float(match.mean()) if len(a2) else np.nan})
    return pd.DataFrame(rows)


def read_breaks(path: Path) -> tuple[float, float]:
    b = pd.read_csv(path).set_index("name")
    return float(b.loc["t_urban", "per_km2"]), float(b.loc["t_rural", "per_km2"])


# ---------------------------------------------------------------- A4: every year

def read_years(vdir: Path) -> dict[int, pd.DataFrame]:
    """Evaluated tracts (flag ok) of every tract_errors_<Y>.csv, as metrics_over_time.read_tracts."""
    import re
    out = {}
    for f in sorted(vdir.glob("tract_errors_*.csv")):
        m = re.fullmatch(r"tract_errors_(\d{4})\.csv", f.name)
        if not m:
            continue
        t = pd.read_csv(f, usecols=["GISJOIN", "county_gisjoin", "zone_gisjoin", "flag", "n_cells", "pop_obs",
                                    "pop_model"])
        out[int(m.group(1))] = t[t["flag"] == "ok"].drop(columns="flag").reset_index(drop=True)
    return out


def fixed_sets(tracts: dict, starts) -> dict[str, set]:
    """metrics_over_time.fixed_sets' rule: counties (zone_gisjoin) tracted in every year from S on."""
    years = sorted(tracts)
    counties = {y: set(t["zone_gisjoin"]) for y, t in tracts.items()}
    out = {}
    for s in starts:
        ys = [y for y in years if y >= s]
        if ys:
            out[f"from_{s}"] = set.intersection(*(counties[y] for y in ys))
    return out


def mdape(obs: np.ndarray, pred: np.ndarray) -> float:
    pos = obs > 0   # as tract_validate.mdape
    return float(np.median(np.abs(pred[pos] - obs[pos]) / obs[pos]) * 100) if pos.any() else np.nan


def accuracy_rows(set_name: str, y: int, t: pd.DataFrame) -> list[dict]:
    rows = []
    obs, pred = t["pop_obs"].to_numpy(float), t["pop_model"].to_numpy(float)
    for scheme, col, classes in (("new", "class_new", NEW_CLASSES), ("old", "class_old", OLD_CLASSES)):
        for k in (*classes, "all"):
            m = np.ones(len(t), bool) if k == "all" else (t[col] == k).to_numpy()
            pos = m & (obs > 0)
            rows.append({"set": set_name, "year": y, "scheme": scheme, "class": k, "tracts": int(m.sum()),
                         "counties": int(t.loc[m, "zone_gisjoin"].nunique()),
                         "mdape": mdape(obs[m], pred[m]) if m.any() else np.nan,
                         "median_pred_obs": float(np.median(pred[pos] / obs[pos])) if pos.any() else np.nan,
                         "share_over": float(np.mean(pred[pos] > obs[pos])) if pos.any() else np.nan})
    return rows


def sanity_rows(c: dict, d20: pd.DataFrame, b: dict) -> pd.DataFrame:
    rows = []
    for g, v in c["sanity"].items():
        t = d20[d20["county_gisjoin"] == g]
        for col in ("class", "class_new"):
            n = len(t)
            share = float(t[col].isin(v["expect"]).mean()) if n else np.nan
            rows.append({"check": "county_class", "county": g, "name": v.get("name", ""), "classes_of": col,
                         "tracts": n, "expect": "/".join(v["expect"]), "min_share": float(v["min_share"]),
                         "value": share, "counts": str(t[col].value_counts().to_dict()),
                         "as_expected": bool(n and share >= float(v["min_share"]))})
    pop = d20["pop_obs"].sum()
    for k in (*NEW_CLASSES, "no_ghs"):
        m = d20["class"] == k
        rows.append({"check": "pop_share_2020", "classes_of": "class", "expect": k, "tracts": int(m.sum()),
                     "value": float(d20.loc[m, "pop_obs"].sum() / pop) if pop > 0 else np.nan})
    for k in ("t_urban", "t_rural"):
        rows.append({"check": "break_vs_census", "expect": k, "value": b[k]["per_sqmi"],
                     "counts": f"census {b[k]['census_per_sqmi']:g} per sq mi"})
    return pd.DataFrame(rows)


def draw(path: Path, acc: pd.DataFrame, counts: pd.DataFrame, sets: list):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"urban": "#c0392b", "intermediate": "#e69f00", "peri_urban": "#e69f00", "rural": "#2e7d32",
              "all": "#444444"}
    fig, axes = plt.subplots(2, len(sets), figsize=(3.4 * len(sets), 7), sharey="row", squeeze=False)
    for j, s in enumerate(sets):
        ax = axes[0, j]
        for scheme, ls, classes in (("new", "-", NEW_CLASSES), ("old", "--", OLD_CLASSES)):
            for k in (*classes, "all"):
                if k == "all" and scheme == "old":
                    continue
                d = acc[(acc["set"] == s) & (acc["scheme"] == scheme) & (acc["class"] == k) & (acc["tracts"] > 0)]
                ax.plot(d["year"], d["mdape"], ls=ls, marker="o", ms=2.5, lw=1.8 if k == "all" else 1.2,
                        color=colors[k], label=f"{k} ({scheme})" if j == 0 else None)
        ax.set_title("all tracts" if s == "all" else f"fixed counties {s[5:]}+", fontsize=9)
        ax.grid(color="#e5e5e5", lw=0.6)
        ax = axes[1, j]
        for scheme, ls, classes in (("new", "-", NEW_CLASSES), ("old", "--", OLD_CLASSES)):
            for k in classes:
                d = counts[(counts["set"] == s) & (counts["scheme"] == scheme) & (counts["class"] == k)]
                ax.plot(d["year"], 100 * d["share"], ls=ls, marker="o", ms=2.5, lw=1.2, color=colors[k])
        ax.set_xlabel("census year", fontsize=8)
        ax.grid(color="#e5e5e5", lw=0.6)
    axes[0, 0].set_ylabel("v5.7 tract MdAPE (%)")
    axes[1, 0].set_ylabel("share of tracts (%)")
    fig.legend(loc="lower center", ncol=7, fontsize=8, frameon=False)
    fig.suptitle("Tract classes by density: breaks from 2020 DEGURBA (solid) vs Census 1,000 / 500 per sq mi (dashed)",
                 fontsize=10)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def breaks(args, cfg, c) -> int:
    y0 = c["year"]
    out = args.out_dir or c["out_dir"]
    vdir = args.results / c["version"]
    src = out / f"tract_degurba_{y0}.csv"
    if not src.exists():
        sys.exit(f"ERROR: {src} missing (run the ghs mode first)")
    d = pd.read_csv(src, dtype={"GISJOIN": str})
    tracts = read_years(vdir)
    if y0 not in tracts:
        sys.exit(f"ERROR: no {vdir}/tract_errors_{y0}.csv")
    t20 = tracts[y0]
    ev = d[d["evaluated"]]
    if set(ev["GISJOIN"]) != set(t20["GISJOIN"]):
        sys.exit(f"ERROR: the evaluated tracts of {src} differ from {vdir}/tract_errors_{y0}.csv (flag ok)")
    d20 = t20.merge(d[["GISJOIN", "class", "ghs_total"]], on="GISJOIN")
    d20["dens"] = density(d20)
    no_ghs = int((d20["class"] == "no_ghs").sum())
    k = d20[d20["class"] != "no_ghs"]
    u, r = float((k["class"] == "urban").mean()), float((k["class"] == "rural").mean())
    t_u, t_r = quantile_breaks(k["dens"].to_numpy(), u, r)
    cs = c["census_sqmi"]
    b = {"t_urban": {"share_a2": u, "per_km2": t_u, "per_sqmi": t_u * SQMI_KM2, "census_per_sqmi": cs["urban"]},
         "t_rural": {"share_a2": r, "per_km2": t_r, "per_sqmi": t_r * SQMI_KM2, "census_per_sqmi": cs["intermediate"]}}
    k_new = classes_new(k["dens"].to_numpy(), t_u, t_r)
    br = pd.DataFrame([{"name": n, "year": y0, "tracts": len(k), "no_ghs_left_out": no_ghs, **v,
                        "census_per_km2": v["census_per_sqmi"] / SQMI_KM2,
                        "share_reached": float(np.mean(k_new == ("urban" if n == "t_urban" else "rural")))}
                       for n, v in b.items()])
    log.info("RULE breaks: density = pop_obs / (n_cells x %.4f km2) of the %d evaluated %d tracts with a DEGURBA class "
             "(%d no_ghs left out); A2 shares urban %.4f, rural %.4f; t_urban = inverted-cdf quantile at %.4f, t_rural "
             "at %.4f; urban >= t_urban, intermediate >= t_rural, else rural", CELL_KM2, len(k), y0, no_ghs, u, r,
             1 - u, r)
    log.info("BREAKS t_urban %.3f per km2 = %.1f per sq mi (Census %g), t_rural %.3f per km2 = %.1f per sq mi (Census "
             "%g); shares reached urban %.4f, rural %.4f", t_u, t_u * SQMI_KM2, cs["urban"], t_r, t_r * SQMI_KM2,
             cs["intermediate"], br["share_reached"].iloc[0], br["share_reached"].iloc[1])
    a2 = k["class"].to_numpy()
    ag = pd.concat([agreement(a2, k_new, "new", NEW_CLASSES),
                    agreement(a2, classes_old(k["dens"].to_numpy(), cs["urban"], cs["intermediate"]), "old",
                              OLD_CLASSES)], ignore_index=True)
    for sch in ("new", "old"):
        g = ag[(ag["scheme"] == sch) & (ag["degurba_class"] != "all")]
        log.info("AGREEMENT %d %s density classes (columns) vs DEGURBA tract classes (rows); agreement %.4f\n%s", y0,
                 sch, float(ag[(ag["scheme"] == sch) & (ag["degurba_class"] == "all")]["share"].iloc[0]),
                 g.pivot_table(index="degurba_class", columns="density_class", values="tracts", sort=False).to_string())
    # A4: every year
    sets = fixed_sets(tracts, c["fixed_starts"])
    for s, cc in sets.items():
        log.info("fixed set %s: %d counties (metrics_over_time rule)", s, len(cc))
    tc, acc, cnt = [], [], []
    for y in sorted(tracts):
        t = tracts[y].copy()
        t["dens"] = density(t)
        t["class_new"] = classes_new(t["dens"].to_numpy(), t_u, t_r)
        t["class_old"] = classes_old(t["dens"].to_numpy(), cs["urban"], cs["intermediate"])
        tc.append(t.assign(year=y)[["year", "GISJOIN", "dens", "class_old", "class_new"]])
        for s, sel in [("all", None), *sets.items()]:
            tt = t if sel is None else t[t["zone_gisjoin"].isin(sel)]
            if sel is not None and not len(tt):
                continue
            if sel is not None and y < int(s[5:]):
                continue
            acc += accuracy_rows(s, y, tt)
            for sch, col, classes in (("new", "class_new", NEW_CLASSES), ("old", "class_old", OLD_CLASSES)):
                for kk in classes:
                    n = int((tt[col] == kk).sum())
                    cnt.append({"set": s, "year": y, "scheme": sch, "class": kk, "tracts": n,
                                "share": n / len(tt) if len(tt) else np.nan})
    acc, cnt = pd.DataFrame(acc), pd.DataFrame(cnt)
    tcl = pd.concat(tc, ignore_index=True)
    with pd.option_context("display.width", 200, "display.max_rows", 200):
        w = cnt[cnt["set"] == "all"].pivot_table(index="year", columns=["scheme", "class"], values="tracts", sort=False)
        log.info("COUNTS tracts per class and year (all tracts):\n%s", w.to_string())
        w = acc[(acc["set"] == "all")].pivot_table(index="year", columns=["scheme", "class"], values="mdape", sort=False)
        log.info("MdAPE by class and year (all tracts):\n%s", w.round(1).to_string())
    d20["class_new"] = classes_new(d20["dens"].to_numpy(), t_u, t_r)
    san = sanity_rows(c, d20, b)
    for r_ in san.itertuples():
        if r_.check == "county_class":
            log.info("SANITY %s %s (%s): %d tracts, %s %s; share in %s %.3f (>= %.2f) -> %s", r_.county, r_.name,
                     r_.classes_of, r_.tracts, r_.classes_of, r_.counts, r_.expect, r_.value, r_.min_share,
                     "as expected" if r_.as_expected else "NOT AS EXPECTED")
        else:
            log.info("SANITY %s %s %.4f %s", r_.check, r_.expect, r_.value, "" if pd.isna(r_.counts) else r_.counts)
    out.mkdir(parents=True, exist_ok=True)
    br.to_csv(out / "breaks.csv", index=False, float_format="%.6f")
    ag.to_csv(out / f"agreement_{y0}.csv", index=False, float_format="%.6f")
    tcl.to_csv(out / "tract_classes.csv.gz", index=False, float_format="%.3f")
    cnt.to_csv(out / "class_counts.csv", index=False, float_format="%.6f")
    acc.to_csv(out / "accuracy_by_class.csv", index=False, float_format="%.4f")
    san.to_csv(out / f"sanity_{y0}.csv", index=False, float_format="%.6f")
    draw(out / "accuracy_by_class.png", acc, cnt, ["all", *sets])
    log.info("wrote %s (6 CSV + 1 PNG)", out)
    log.info("DONE")
    return 0


# ---------------------------------------------------------------- config

def config(args, cfg, c) -> int:
    model = mcm.model_settings(Path(c["model_config"]))
    probs = []
    if model["version"] != c["version"]:
        probs.append(f"{c['model_config']} is {model['version']}, the block's version is {c['version']}")
    for k in ("ghs_pop", "smod"):
        for prod, spec in cfg["products"].items():
            if spec.get("path") == c[k]["path"]:
                probs.append(f"{k}: the block's path is product {prod}'s path (keep 2020 out of products)")
    if c["year"] in [int(y) for y in cfg["products"]["ghs_pop"].get("years", [])]:
        probs.append(f"products.ghs_pop.years holds {c['year']} (evaluate / city maps would run for it)")
    if c["year"] in [int(y) for y in cfg["rural_boxes"]["smod"].get("years", [])]:
        probs.append(f"rural_boxes.smod.years holds {c['year']}")
    if args.data_root is not None and args.cutout_root is not None and args.tract_dir is not None:
        _, miss = ghs_inputs(args, cfg, c, model)
        probs += [f"missing {m}" for m in miss]
    vdir = args.results / c["version"]
    if not (vdir / f"tract_errors_{c['year']}.csv").exists():
        probs.append(f"missing {vdir}/tract_errors_{c['year']}.csv")
    for p in probs:
        log.error("CONFIG %s", p)
    if probs:
        return 1
    log.info("CONFIG OK: tract_classes_2020 year %d, version %s, GHS-POP %s, SMOD %s, rule %s, out %s", c["year"],
             c["version"], c["ghs_pop"]["path"], c["smod"]["path"], c["tract_rule"], c["out_dir"])
    return 0


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S",
                        stream=sys.stdout, force=True)
    args = parse_args(argv)
    for flag, value in vars(args).items():
        log.info("arg %s = %s", flag, value)
    cfg = load_config(args.config)
    c = tc_config(cfg)
    if args.mode == "config":
        return config(args, cfg, c)
    if args.mode == "ghs":
        return ghs(args, cfg, c)
    return breaks(args, cfg, c)


if __name__ == "__main__":
    sys.exit(main())
