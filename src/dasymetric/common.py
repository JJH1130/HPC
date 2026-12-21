"""Shared pieces of the dasymetric pipeline (design: docs/dasymetric_v1.md, changes in docs/dasymetric_v2.md,
docs/dasymetric_v3.md, docs/dasymetric_v3_1.md, docs/dasymetric_v4.md and docs/dasymetric_v4_1.md).

Stages (each runs on its own):
  county_features.py  cutout -> [<era>/]features/county_features.csv
  train.py            county_features.csv -> [<era>/]model/
  predict.py          model(s) + cutout -> predictions/pop_{YEAR}.tif, qa/reallocation_qa.csv, maps/

Settings: configs/model.yaml (version, statuses, eras or one feature list, feature groups, model +
search space). With `eras:`, each era has its own years, features and model under <version>/<era>/;
without it, one pooled model sits directly under <version>/ (v1, v2). `water_mask: true` (v3.1) drops the
cells that are all water and have no building in that year (water_frac == 1 and BUI == 0): county area and
features use the other cells only, and masked cells get no people. The study area name and years
come from the study-area config it points to (configs/study_area.yaml).
Paths come from CLI flags (the sbatch scripts fill them from sbatch/cluster_env.sh).

CONUS (docs/conus_plan.md; configs/conus_rf_v1.yaml) adds optional keys: `years` (subset of the study years),
`split` (tracked county train/test + fold table, configs/conus_split.csv), `block_rows` (cell features and
predictions are computed in strips of that many window rows; without it the whole window is one strip, as for
Massachusetts) and `unusable: skip` (used counties with 0 cells or no unmasked cell are dropped with a warning
instead of stopping the job).
"""
from __future__ import annotations

import logging
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
import yaml
from rasterio.windows import Window
from scipy import ndimage

log = logging.getLogger("dasymetric")

# Cell features (docs/dasymetric_v1.md, "Cell features"; v2 adds bldg_size, dist_built; v3 adds res_share,
# rent_share, ntl; v4.1 adds d_10k ... d_250k; CONUS v3_ntlv adds ntlv = VIIRS-like NTL, layer NTLV; Strata 3 adds
# ntlv2 = the same with layer NTLV2, VIIRS-like NTL Version2 for every year). County feature = mean over the county's
# cells. Which ones are used is set in configs/model.yaml.
LAYER_FEATURES = {"bui": "BUI", "bupl": "BUPL", "bupr": "BUPR", "bua": "BUA", "ntl": "NTL", "ntlv": "NTLV",
                  "ntlv2": "NTLV2"}
# v4.1: km to the nearest PLURAL place of each size class that year (src/grid/place_dist.py, docs/dasymetric_v4_1.md;
# layers/PLACEDIST/d_10k/{YEAR}_d_10k.tif, ...; 1940+ only)
PLACE_DIST = ["d_10k", "d_20k", "d_50k", "d_100k", "d_250k"]
LAYER_FEATURES.update({f: f"PLACEDIST/{f}" for f in PLACE_DIST})
DERIVED_FEATURES = {"bldg_size", "mu_ratio", "age", "dist_built", "year", "res_share", "rent_share",
                    "elev", "slope",  # v4: elev, slope from the static DEM layer (docs/dasymetric_v4.md)
                    "plural",  # PLURAL grid test (docs/conus_plan.md "PLURAL grid test"): see plural_spec()
                    "built_local",  # built-cell aggregation test: see built_local_setup()
                    "nby", "nby_age",  # NobuiltYear feature test: see nby_age_setup()
                    "nby_share", "undated_only", "bui_missing", "old_share",  # incompleteness features: INC_* below
                    "ctype"}  # county type models (control): 1 = urban county, 0 = rural; see county_type_setup()
# County type models (docs/conus_plan.md "County type models (Stefan point 5, second half)"): the `county_type:` block
# {source, column, threshold_file, types_file, mode, min_train}. A county of an era's year is urban when its `column`
# value in <source>/<era>/features/county_features.csv (PLURAL: the county mean, 0 urban ... 1 remote) is <= t (the
# row section threshold / name t of threshold_file, src/validation/county_type.py classify), else rural; the types must
# equal those of types_file (county_type.csv). mode separate = one model per type (train.py; predict.py gives each
# county's cells its type's model), mode feature = one model with the 0 / 1 feature ctype.
COUNTY_TYPE_MODES = ("separate", "feature")
COUNTY_TYPES = ("urban", "rural")   # code 1 / 0 (ctype); -1 = no source row
# County-class models (docs/conus_plan.md "County-class models"; request docs/handoff/class_models_request.md): the
# `class_models:` block {classes_file, column, min_train, merge_into}. A county's class = its fixed 2010 DEGURBA level 1
# class (`column` of classes_file = county_type.csv degurba_2010: city / town_suburb / rural, town_suburb written
# intermediate), the same in every year. A class with fewer than min_train TRAIN counties in a year is merged into
# merge_into (merge_classes). One model per class and year, its algorithm and features chosen by class CV
# (src/dasymetric/class_fit.py); predict.py gives each county's cells its class's model.
CLASSES = ("city", "intermediate", "rural")   # code 0 / 1 / 2 in predict.py; -1 = no class
CLASS_NAMES = {"city": "city", "town_suburb": "intermediate", "intermediate": "intermediate", "rural": "rural"}
CLASS_PLURAL = "plural"   # the feature the *_plc candidates add (every era of a class_models config holds it)
CLASS_MODEL_KINDS = ("rf", "lgbm")   # tree candidates: models.<kind> of the config
# Linear screening -> ML (docs/conus_plan.md "County-class models: linear screening -> ML"; request
# docs/handoff/class_models_screen_request.md): optional class_models keys screen_from (the OLS path whose kept features
# are the class's screened set) and screen_check (a results folder <dir>/<era>/class_candidates.csv whose screen_from
# rows the recomputed screening must equal, else stop). Without them class_fit.py runs the seven candidates as before.
CLASS_SCREEN_FROM = ("ols_back_plc",)
CLASS_SCREEN_KEYS = ("screen_from", "screen_check")
# NobuiltYear feature test (docs/conus_plan.md "NobuiltYear feature test"): cutout layer NOBUILT = HISDAC
# FBUY/NobuiltYear.tif (static, ~2016: records without a built year per cell), layers/NOBUILT/NOBUILT.tif.
NOBUILT_LAYER = "NOBUILT"
# HISDAC incompleteness features (docs/conus_plan.md "HISDAC incompleteness features (+ oracle)"; request
# docs/handoff/incompleteness_features_request.md). Cell values, a zero denominator -> 0:
#   nby_share     NOBUILT / (BUPR_INC_REF + NOBUILT)  static: share of today's records without a built year
#   undated_only  1 if BUI_Y = 0 and NOBUILT > 0      year Y: records, but none dated by Y
#   bui_missing   1 if BUPR_Y > 0 and BUI_Y = 0       year Y: dated records without floor area
#   old_share     BUPR_INC_OLD / BUPR_INC_REF         static: share of today's dated records built by 1940
# INC_REF = 2020 (the BUPR year of the cutout nearest the ZTRAX collection; 2015 is not a cutout layer; the same
# reference as hisdac_completeness --ref-year 2020).
INC_REF = 2020
INC_OLD = 1940
NBY_REF_YEAR = 2015  # nby_age: f_c(year) = sum BUPR_year / sum BUPR_2015 over the cell's 2010 county
FACTOR_TOL = 1e-12   # nby_age factors recomputed by predict.py = the ones county_features.py wrote
PLURAL_LAYERS = ("PLURAL", "PLURALC")  # cutout layers: 900 m PLURAL grid, bilinear / cubic (clipped to 0-1)
PLURAL_BREAKS = ("quantile", "equal")
# plural at prediction (PLURAL at county level only, docs/conus_plan.md): cell = the cell's own value (default, every
# version before); county_mean = the value of the cell's county in the model's county_features.csv (the value the model
# was trained on), so every cell of a county has the same plural
PLURAL_CELL_VALUES = ("cell", "county_mean")
FEATURES = set(LAYER_FEATURES) | DERIVED_FEATURES
# County aggregation of a cell feature (`aggregation:` block of the model config; built-cell aggregation test,
# docs/conus_plan.md "Built-cell aggregation test"): mean = over all unmasked cells of the county (default, every
# version before), built_mean = over the unmasked cells with BUI > 0 (0 for a county without one).
AGGREGATIONS = ("mean", "built_mean")
LAND_USE = ["A", "C", "GV", "I", "RC", "RI", "RO", "VL"]  # cutout layers/Land_Use/{CLASS}/{YEAR}_{CLASS}.tif
WATER_LAYER = "water_frac"  # cutout layers/water_frac/water_frac.tif (static) or {YEAR}_water_frac.tif (v4)
DEM_LAYER = "DEM"  # cutout layers/DEM/DEM.tif (static; GMTED2010 mean elevation averaged to 250 m, metres)
NODATA_OUT = -9999.0
CELL_KM = 0.25  # HISDAC cell size


def setup_logging():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S", stream=sys.stdout)


def add_common_args(p):
    p.add_argument("--config", type=Path, required=True, help="configs/model.yaml")
    p.add_argument("--out-root", type=Path, required=True,
                   help="outputs go to <out-root>/<study name>/<version>/")


def parse_years(y):
    if isinstance(y, dict):
        return list(range(y["start"], y["stop"] + 1, y.get("step", 1)))
    return sorted(int(v) for v in y)


def load_config(path: Path) -> dict:
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    own_years = cfg.pop("years", None)
    study_path = resolve_repo_path(cfg["study_area"], path)
    study = yaml.safe_load(study_path.read_text(encoding="utf-8"))
    cfg["name"] = study["name"]
    cfg["years"] = parse_years(study["years"])
    if own_years is not None:  # the model config restricts the study years (CONUS v2: no 1920)
        own = parse_years(own_years)
        extra = sorted(set(own) - set(cfg["years"]))
        if extra:
            sys.exit(f"ERROR: {path}: years {extra} are not study years of {study_path}")
        cfg["years"] = own
    cfg["split"] = resolve_repo_path(cfg.get("split"), path)
    # uncertainty filter: a CSV with a GISJOIN column, read by train.py only (features / predict run without it)
    cfg["exclude_counties"] = resolve_repo_path(cfg.get("exclude_counties"), path)
    if cfg["split"] and cfg.get("folds_from"):
        sys.exit(f"ERROR: {path}: give either `split` or `folds_from`, not both")
    cfg["unusable"] = str(cfg.get("unusable", "stop")).lower()
    if cfg["unusable"] not in ("stop", "skip"):
        sys.exit(f"ERROR: {path}: unusable must be stop or skip, not {cfg['unusable']!r}")
    cfg["eras"] = load_eras(cfg, path)
    used = list(dict.fromkeys(f for e in cfg["eras"].values() for f in e["features"]))  # first-use order
    cfg["all_features"] = used
    groups = cfg.get("feature_groups") or {}
    grouped = [f for members in groups.values() for f in members]
    unknown = sorted({f for f in used + grouped if f not in FEATURES})
    if unknown:
        sys.exit(f"ERROR: {path}: unknown features {unknown}; known: {sorted(FEATURES)}")
    twice = sorted(f for f, n in Counter(grouped).items() if n > 1)
    ungrouped = [f for f in used if f not in grouped]
    if twice or ungrouped:
        sys.exit(f"ERROR: {path}: feature_groups must list every feature exactly once; "
                 f"in no group {ungrouped}, in several groups {twice}")
    wm = cfg.get("water_mask", False)
    if wm not in (True, False, None) and str(wm).lower() != "yearly":
        sys.exit(f"ERROR: {path}: water_mask must be true, false or yearly, not {wm!r}")
    if cfg["model"] not in cfg["models"]:
        sys.exit(f"ERROR: {path}: model {cfg['model']!r} has no entry under models: {sorted(cfg['models'])}")
    cfg["plural"] = check_plural(cfg.get("plural"), "plural" in used, path)
    cfg["aggregation"], cfg["built_local"] = check_aggregation(cfg.get("aggregation"), used, path)
    cfg["nby_age"] = check_nby_age(cfg.get("nby_age"), "nby_age" in used, path)
    cfg["county_type"] = check_county_type(cfg.get("county_type"), cfg["eras"], path)
    cfg["class_models"] = check_class_models(cfg.get("class_models"), cfg, path)
    mf = cfg.get("model_from")  # predict.py only: the models / county features of another version (no training)
    if mf is not None and (not isinstance(mf, str) or not mf or mf == cfg["version"]):
        sys.exit(f"ERROR: {path}: model_from must be another version's name, got {mf!r}")
    cfg["model_from"] = mf
    return cfg


def no_model_from(cfg: dict, step: str):
    """county_features.py / train.py: a config with model_from has no features or training of its own."""
    if cfg.get("model_from"):
        sys.exit(f"ERROR: {cfg['version']} has model_from: {cfg['model_from']} (prediction only with that version's "
                 f"models and county features); {step} is not run for it")


def check_nby_age(spec, used: bool, path: Path):
    """The `nby_age:` block (NobuiltYear feature test): {bupr_ref: <CSV with GISJOIN, bupr_2015>} = the 2010-county
    sums of the raw HISDAC BUPR_2015 (src/grid/record_uncertainty.py, county_record_uncertainty.csv; the table the
    uncertainty filter uses). Needed when the feature nby_age is used."""
    if not used:
        if spec is not None:
            sys.exit(f"ERROR: {path}: nby_age: block given but the feature nby_age is not used")
        return None
    ref = resolve_repo_path(spec.get("bupr_ref") if isinstance(spec, dict) else None, path)
    if ref is None:
        sys.exit(f"ERROR: {path}: feature nby_age needs `nby_age: {{bupr_ref: <county_record_uncertainty.csv>}}`")
    return {"bupr_ref": ref}


def check_county_type(spec, eras: dict, path: Path):
    """The `county_type:` block (county type models): {source: <version>, column, threshold_file, types_file, mode:
    separate | feature, min_train: k}. None without the block (every version before). mode feature needs the feature
    ctype in every era, mode separate none; ctype needs the block."""
    with_ct = [n for n, e in eras.items() if "ctype" in e["features"]]
    if spec is None:
        if with_ct:
            sys.exit(f"ERROR: {path}: feature ctype needs a `county_type:` block (mode feature)")
        return None
    need = ("source", "column", "threshold_file", "types_file", "mode", "min_train")
    if not isinstance(spec, dict) or any(k not in spec for k in need) or set(spec) - set(need):
        sys.exit(f"ERROR: {path}: county_type needs exactly the keys {need}, got {spec!r}")
    if spec["mode"] not in COUNTY_TYPE_MODES:
        sys.exit(f"ERROR: {path}: county_type.mode must be one of {COUNTY_TYPE_MODES}, got {spec['mode']!r}")
    if not isinstance(spec["min_train"], int) or spec["min_train"] < 1:
        sys.exit(f"ERROR: {path}: county_type.min_train must be an integer >= 1, got {spec['min_train']!r}")
    if spec["mode"] == "feature" and len(with_ct) != len(eras):
        sys.exit(f"ERROR: {path}: county_type mode feature needs the feature ctype in every era (missing in "
                 f"{sorted(set(eras) - set(with_ct))})")
    if spec["mode"] == "separate" and with_ct:
        sys.exit(f"ERROR: {path}: county_type mode separate takes no feature ctype (eras {with_ct})")
    return {**spec, "threshold_file": resolve_repo_path(spec["threshold_file"], path),
            "types_file": resolve_repo_path(spec["types_file"], path)}


def check_class_models(spec, cfg: dict, path: Path):
    """The `class_models:` block (county-class models): {classes_file, column, min_train, merge_into}. None without the
    block (every version before). Needs one-year eras that all hold the feature plural (continuous plural block), the
    tree spaces models.rf and models.lgbm, the split table, and no county_type / exclude_counties / era params /
    model_from."""
    if spec is None:
        return None
    need = ("classes_file", "column", "min_train", "merge_into")
    if not isinstance(spec, dict) or set(spec) - set(CLASS_SCREEN_KEYS) != set(need):
        sys.exit(f"ERROR: {path}: class_models needs exactly the keys {need} (+ optional {CLASS_SCREEN_KEYS}), got "
                 f"{spec!r}")
    if "screen_from" in spec or "screen_check" in spec:  # linear screening -> ML (class_fit.py; no keys = as before)
        if spec.get("screen_from") not in CLASS_SCREEN_FROM:
            sys.exit(f"ERROR: {path}: class_models.screen_from must be one of {CLASS_SCREEN_FROM}, got "
                     f"{spec.get('screen_from')!r}")
        if "screen_check" in spec and not spec["screen_check"]:
            sys.exit(f"ERROR: {path}: class_models.screen_check must name a results folder")
    if not isinstance(spec["min_train"], int) or spec["min_train"] < 1:
        sys.exit(f"ERROR: {path}: class_models.min_train must be an integer >= 1, got {spec['min_train']!r}")
    if spec["merge_into"] not in CLASSES:
        sys.exit(f"ERROR: {path}: class_models.merge_into must be one of {CLASSES}, got {spec['merge_into']!r}")
    bad = [n for n, e in cfg["eras"].items() if len(e["years"]) != 1 or CLASS_PLURAL not in e["features"] or e["params"]]
    if bad:
        sys.exit(f"ERROR: {path}: class_models needs one-year eras holding the feature {CLASS_PLURAL} and no params "
                 f"(not so: {bad})")
    if (cfg.get("plural") or {}).get("classes") is not None or (cfg.get("plural") or {}).get("cell_value"):
        sys.exit(f"ERROR: {path}: class_models needs the continuous plural block (classes null, cell values)")
    missing = [k for k in CLASS_MODEL_KINDS if k not in cfg["models"]]
    if missing:
        sys.exit(f"ERROR: {path}: class_models needs models.{' / models.'.join(missing)} (the tree candidates' spaces)")
    if cfg.get("county_type") or cfg.get("exclude_counties") or cfg.get("model_from"):
        sys.exit(f"ERROR: {path}: class_models does not go with county_type, exclude_counties or model_from")
    if not cfg.get("split"):
        sys.exit(f"ERROR: {path}: class_models needs the split table (its folds are the classes' CV folds)")
    out = {**spec, "classes_file": resolve_repo_path(spec["classes_file"], path)}
    if spec.get("screen_check"):
        out["screen_check"] = resolve_repo_path(spec["screen_check"], path)
    return out


def county_classes(cfg: dict) -> dict:
    """GISJOIN -> class (city / intermediate / rural) from the class_models classes file; one class per county over its
    rows (the 2010 class in every year), else stop; an unknown class value stops."""
    cm = cfg["class_models"]
    path = Path(cm["classes_file"])
    if not path.exists():
        sys.exit(f"ERROR: class_models classes file {path} not found (src/validation/county_type.py classify writes it)")
    t = pd.read_csv(path, dtype={"GISJOIN": str})
    if not {"GISJOIN", cm["column"]} <= set(t.columns):
        sys.exit(f"ERROR: {path}: needs GISJOIN and {cm['column']} columns")
    bad = sorted(set(t[cm["column"]].astype(str)) - set(CLASS_NAMES))
    if bad:
        rows = t[~t[cm["column"]].astype(str).isin(list(CLASS_NAMES))]
        sys.exit(f"ERROR: {path}: {cm['column']} values {bad} are not a class {sorted(CLASS_NAMES)} ({len(rows)} rows, "
                 f"counties {sorted(rows['GISJOIN'].unique())[:20]})")
    t["cls"] = t[cm["column"]].astype(str).map(CLASS_NAMES)
    n = t.groupby("GISJOIN")["cls"].nunique()
    if (n > 1).any():
        sys.exit(f"ERROR: {path}: counties with more than one class over the years: {sorted(n[n > 1].index)[:20]}")
    return dict(zip(t["GISJOIN"], t["cls"]))


def merge_classes(train_counts: dict, min_train: int, into: str) -> dict:
    """The fixed merge rule: class -> model class. A class with fewer than min_train TRAIN counties goes into `into`;
    `into` itself (with what it got) needs min_train, else stop (no silent fallback)."""
    to = {c: into if c != into and train_counts.get(c, 0) < min_train else c for c in CLASSES}
    n = sum(train_counts.get(c, 0) for c in CLASSES if to[c] == into)
    if n < min_train:
        sys.exit(f"ERROR: class {into} has {n} TRAIN counties after the merge (< {min_train}; counts {train_counts})")
    return to


def class_setup(cfg: dict, cm: dict, year: int, zones: np.ndarray, table: pd.DataFrame, used: pd.DataFrame) -> dict:
    """predict.py, county-class models: the classes of the year recomputed (county_classes + the stored merge) must equal
    the ones stored with the era models (cm = the bundle's class_models), else stop. Returns {names (model classes, code
    = position), lut (zone id -> code, -1 = no class), zones, missing (used zone ids without a class: they must have no
    unmasked cell)}."""
    stored = cm["classes"][year]
    cls_of = county_classes(cfg)
    got = {g: cm["merge"][cls_of[g]] for g in stored if g in cls_of}
    if got != stored:
        n = len(set(got.items()) ^ set(stored.items()))
        sys.exit(f"ERROR: {year}: county classes of {cfg['class_models']['classes_file']} (merge {cm['merge']}) differ "
                 f"from those of the era models ({n} differences); rerun train")
    names = [c for c in CLASSES if cm["merge"][c] == c]
    code = {c: i for i, c in enumerate(names)}
    ids = used["zone_id"].to_numpy()
    lut = np.full(int(max(zones.max(), ids.max(), table["zone_id"].max())) + 1, -1, np.int64)
    for z, g in zip(table["zone_id"], table["GISJOIN"]):
        if g in stored:
            lut[int(z)] = code[stored[g]]
    missing = ids[lut[ids] < 0]
    n = {c: int((lut[ids] == i).sum()) for c, i in code.items()}
    log.info("  %d: county classes = the era models' (%d counties %s; merge %s): each county's cells get its class's "
             "model; %d used counties without a class (must have no unmasked cell)", year, len(stored), n, cm["merge"],
             len(missing))
    return {"names": names, "lut": lut, "zones": zones, "missing": set(missing.tolist())}


def read_threshold(path: Path) -> float:
    """t of a county type threshold.csv (the row section threshold, name t; exact float)."""
    if not Path(path).exists():
        sys.exit(f"ERROR: county_type threshold file {path} not found (src/validation/county_type.py classify writes it)")
    t = pd.read_csv(path, float_precision="round_trip")
    r = t[(t["section"] == "threshold") & (t["name"] == "t")]
    if len(r) != 1 or not np.isfinite(float(r["value"].iloc[0])):
        sys.exit(f"ERROR: {path}: needs one finite row section threshold / name t")
    return float(r["value"].iloc[0])


def county_types(cfg: dict, out_root: Path, era: str, year: int) -> pd.DataFrame:
    """GISJOIN, zone_id, year, value, ctype (1 urban / 0 rural) of every county of the source version's era features
    for `year`, by the threshold of threshold_file; must equal types_file's rows of the year (GISJOIN set and type),
    else stop."""
    ct = cfg["county_type"]
    src = out_root / cfg["name"] / ct["source"] / era / "features" / "county_features.csv"
    if not src.exists():
        sys.exit(f"ERROR: county_type source {ct['source']}: {src} not found")
    cf = pd.read_csv(src, float_precision="round_trip")
    if not {"year", "zone_id", "GISJOIN", ct["column"]} <= set(cf.columns):
        sys.exit(f"ERROR: {src}: needs year, zone_id, GISJOIN and {ct['column']} columns")
    cf = cf[cf["year"] == year]
    if not len(cf) or cf["GISJOIN"].duplicated().any() or not np.isfinite(cf[ct["column"]].to_numpy(float)).all():
        sys.exit(f"ERROR: {src}: {len(cf)} rows of {year}, duplicated GISJOINs or non-finite {ct['column']}")
    t = read_threshold(ct["threshold_file"])
    out = cf[["GISJOIN", "zone_id", "year"]].copy()
    out["value"] = cf[ct["column"]].to_numpy(float)
    out["ctype"] = (out["value"] <= t).astype(np.int64)
    if not Path(ct["types_file"]).exists():
        sys.exit(f"ERROR: county_type types file {ct['types_file']} not found (county_type.py classify writes it)")
    ref = pd.read_csv(ct["types_file"], float_precision="round_trip")
    ref = ref[ref["year"] == year]
    got = dict(zip(out["GISJOIN"], np.where(out["ctype"] == 1, "urban", "rural")))
    want = dict(zip(ref["GISJOIN"], ref["type"]))
    if got != want:
        bad = sorted(k for k in set(got) | set(want) if got.get(k) != want.get(k))
        sys.exit(f"ERROR: {year}: county types from {src} with t = {t!r} differ from {ct['types_file']} for {len(bad)} "
                 f"counties: {bad[:20]}")
    n = np.bincount(out["ctype"], minlength=2)
    log.info("  %d: county type from %s %s <= t = %.6f -> urban %d, rural %d counties (= %s)", year, ct["source"],
             ct["column"], t, int(n[1]), int(n[0]), Path(ct["types_file"]).name)
    return out.assign(t=t)


def county_type_setup(cfg: dict, out_root: Path, era: str, year: int, zones: np.ndarray, table: pd.DataFrame,
                      used: pd.DataFrame) -> dict | None:
    """The county types of one year as a lookup by zone id (None without the county_type block): {t, lut (1 urban,
    0 rural, -1 no source row), zones, missing (used zone ids without a source row: they must have no unmasked cell),
    table (county_types)}. zone_id / GISJOIN of the source rows must match the zone table."""
    if not cfg.get("county_type"):
        return None
    ct = county_types(cfg, out_root, era, year)
    gis = table.set_index("zone_id")["GISJOIN"].reindex(ct["zone_id"]).to_numpy()
    if (gis != ct["GISJOIN"].to_numpy()).any():
        sys.exit(f"ERROR: {year}: zone_id / GISJOIN of the county_type source differ from the cutout's zone table")
    ids = used["zone_id"].to_numpy()
    extra = sorted(set(ct["zone_id"]) - set(ids))
    if extra:
        sys.exit(f"ERROR: {year}: {len(extra)} counties of the county_type source are not used here: {extra[:20]}")
    lut = np.full(int(max(zones.max(), ids.max(), ct["zone_id"].max())) + 1, -1, np.int64)
    lut[ct["zone_id"].to_numpy()] = ct["ctype"].to_numpy()
    missing = ids[lut[ids] < 0]
    if len(missing):
        log.info("  %d: %d used counties without a county_type source row (must have no unmasked cell): %s", year,
                 len(missing), missing[:20].tolist())
    return {"t": float(ct["t"].iloc[0]), "lut": lut, "zones": zones, "missing": set(missing.tolist()), "table": ct}


def check_aggregation(spec, used, path: Path):
    """The `aggregation:` block: {feature: mean | built_mean, built_local: {window: k}} -> ({feature: method} for the
    features not aggregated by the default mean, {"window": k} or None). Without the block every feature is a mean (as
    every version before). built_local (a cell's local built share, k x k window, k odd >= 3) needs its window and is
    a mean."""
    spec = dict(spec or {})
    bl = spec.pop("built_local", None)
    if "built_local" in used:
        k = bl.get("window") if isinstance(bl, dict) else None
        if not isinstance(k, int) or k < 3 or k % 2 == 0:
            sys.exit(f"ERROR: {path}: feature built_local needs `aggregation: {{built_local: {{window: k}}}}` with an odd "
                     f"k >= 3, got {bl!r}")
        bl = {"window": k}
    elif bl is not None:
        sys.exit(f"ERROR: {path}: aggregation.built_local given but the feature built_local is not used")
    bad = {f: m for f, m in spec.items() if f not in used or m not in AGGREGATIONS or f == "built_local"}
    if bad:
        sys.exit(f"ERROR: {path}: aggregation needs used features with a method in {AGGREGATIONS}, got {bad}")
    return {f: m for f, m in spec.items() if m != "mean"}, bl


def check_plural(spec, used: bool, path: Path):
    """The `plural:` block (PLURAL grid test): {layer: PLURAL | PLURALC, classes: null | k >= 2, breaks: quantile |
    equal, cell_value: cell | county_mean}. Needed when the feature plural is used; without classes plural = the cell
    value (0-1). cell_value (predict.py only; default cell) is kept in the result only when it is county_mean, so the
    block of every earlier config loads as before."""
    if not used:
        return None
    if not isinstance(spec, dict) or spec.get("layer") not in PLURAL_LAYERS:
        sys.exit(f"ERROR: {path}: feature plural needs a `plural:` block with layer one of {PLURAL_LAYERS}, got {spec!r}")
    k = spec.get("classes")
    if k is not None and (not isinstance(k, int) or k < 2 or spec.get("breaks") not in PLURAL_BREAKS):
        sys.exit(f"ERROR: {path}: plural classes must be an integer >= 2 with breaks one of {PLURAL_BREAKS}, got {spec!r}")
    cv = spec.get("cell_value", "cell")
    if cv not in PLURAL_CELL_VALUES:
        sys.exit(f"ERROR: {path}: plural cell_value must be one of {PLURAL_CELL_VALUES}, got {cv!r}")
    out = {"layer": spec["layer"], "classes": k, "breaks": spec.get("breaks") if k else None}
    if cv != "cell":
        out["cell_value"] = cv
    return out


def resolve_repo_path(value, config_path: Path):
    """A path in a config: absolute as is, relative = relative to the repo root (the configs/ folder's parent)."""
    if not value:
        return None
    p = Path(value)
    return p if p.is_absolute() else config_path.resolve().parent.parent / p


def year_filter(cfg: dict, years) -> dict:
    """The eras holding one of `years` (the --years flag of county_features / train); all eras for None."""
    if not years:
        return cfg["eras"]
    bad = sorted(set(years) - set(cfg["years"]))
    if bad:
        sys.exit(f"ERROR: --years {bad} not in the config years {cfg['years']}")
    return {n: e for n, e in cfg["eras"].items() if set(e["years"]) & set(years)}


def load_eras(cfg: dict, path: Path) -> dict:
    """{era name: {years, features, params}}. Without `eras:` there is one unnamed era ("") with all years and
    the top-level `features` (v1, v2). With eras, every study year must be in exactly one era. `params`
    (optional, v3_3) = fixed hyperparameters for that era instead of the search."""
    eras = cfg.get("eras")
    if not eras:
        return {"": {"years": list(cfg["years"]), "features": list(cfg["features"]), "params": {}}}
    if "features" in cfg:
        sys.exit(f"ERROR: {path}: give either `features` or `eras`, not both")
    out = {}
    for name, e in eras.items():
        years = [y for y in parse_years(e["years"]) if y in cfg["years"]]
        if not years:
            sys.exit(f"ERROR: {path}: era {name} has no study year")
        out[str(name)] = {"years": years, "features": list(e["features"]), "params": e.get("params") or {}}
    n = Counter(y for e in out.values() for y in e["years"])
    missing = [y for y in cfg["years"] if not n[y]]
    twice = sorted(y for y, k in n.items() if k > 1)
    if missing or twice:
        sys.exit(f"ERROR: {path}: every study year must be in exactly one era; in none {missing}, in several {twice}")
    return out


def out_dir(cfg: dict, out_root: Path, era: str = "") -> Path:
    """<out-root>/<name>/<version>[/<era>]"""
    return out_root / cfg["name"] / cfg["version"] / era


def era_of(cfg: dict, year: int) -> str:
    return next(name for name, e in cfg["eras"].items() if year in e["years"])


def era_groups(cfg: dict, features) -> dict:
    """feature_groups restricted to `features` (groups with none of them are left out)."""
    groups = {g: [f for f in m if f in features] for g, m in (cfg.get("feature_groups") or {}).items()}
    return {g: m for g, m in groups.items() if m}


def log_args(args):
    for flag, value in vars(args).items():
        log.info("arg %s = %s", flag, value)


# ---------------------------------------------------------------- cutout inputs

def read_zones(cutout: Path, year: int):
    """zones_{YEAR}.tif (0 = outside the selected counties) + its table + grid profile."""
    tif, csv = cutout / "zones" / f"zones_{year}.tif", cutout / "zones" / f"zones_{year}.csv"
    for f in (tif, csv):
        if not f.exists():
            sys.exit(f"ERROR: {f} not found (run grid_cutout for {year} first)")
    with rasterio.open(tif) as src:
        zones = src.read(1)
        grid = {"transform": src.transform, "crs": src.crs, "shape": zones.shape}
    table = pd.read_csv(csv)
    return zones, table, grid


def county_selection(table: pd.DataFrame, zones: np.ndarray, use_status, year: int,
                     unusable: str = "stop") -> pd.DataFrame:
    """Counties whose status is used, with n_cells. A used county with no cells or no pop can't be reallocated
    (docs/cutout.md, Open items): the job stops, or with unusable = skip (CONUS) the county is dropped with a
    warning and its cells are NoData."""
    counts = np.bincount(zones.ravel(), minlength=int(table["zone_id"].max()) + 1)
    t = table.copy()
    t["n_cells"] = counts[t["zone_id"].to_numpy()].astype(int)
    used = t[t["status"].isin(use_status)].copy()
    bad = (used["n_cells"] == 0) | ~(used["pop"] > 0) | ~(used["area_km2"] > 0)
    if bad.any() and unusable == "skip":
        log.warning("  %d: %d used counties skipped (0 cells, pop <= 0 or area <= 0; their cells are NoData):\n%s",
                    year, int(bad.sum()), used[bad].to_string())
        return used[~bad]
    if bad.any():
        sys.exit(f"ERROR: {year}: used counties with 0 cells, pop <= 0 or area <= 0 "
                 f"(needs a decision before modeling):\n{used[bad].to_string()}")
    return used


def used_mask(zones: np.ndarray, zone_ids) -> np.ndarray:
    """zones in zone_ids, by lookup table (np.isin is slow on ~10^8 cells)."""
    ids = np.asarray(zone_ids, dtype=np.int64)
    lut = np.zeros(max(int(zones.max()), int(ids.max(initial=0))) + 1, bool)
    lut[ids] = True
    return lut[zones]


def strips(shape, block_rows=None) -> list[slice]:
    """Row slices covering the window: one slice for None (whole window), else block_rows rows each."""
    h = shape[0]
    step = int(block_rows) if block_rows else h
    return [slice(r, min(r + step, h)) for r in range(0, h, step)]


def layer_path(cutout: Path, layer: str, year: int | None) -> Path:
    if year is not None:  # layers/BUI/{YEAR}_BUI.tif; Land_Use/RO -> layers/Land_Use/RO/{YEAR}_RO.tif
        return cutout / "layers" / layer / f"{year}_{Path(layer).name}.tif"
    exact = cutout / "layers" / layer / f"{Path(layer).name}.tif"  # water_frac/water_frac.tif, DEM/DEM.tif
    if exact.exists():  # the folder may also hold yearly files (v4: water_frac/{YEAR}_water_frac.tif)
        return exact
    hits = sorted((cutout / "layers" / layer).glob("*.tif"))  # single-file layer (FBUY)
    if len(hits) != 1:
        sys.exit(f"ERROR: expected exactly one .tif in {cutout / 'layers' / layer}, found {[h.name for h in hits]}")
    return hits[0]


def read_layer_full(cutout: Path, layer: str, year: int | None, grid: dict, rows: slice | None = None):
    """Layer array (float64) + its nodata mask, for the whole window or the row strip `rows`. The layer must be
    on the zones grid."""
    path = layer_path(cutout, layer, year)
    if not path.exists():
        sys.exit(f"ERROR: {path} not found (run grid_cutout first)")
    with rasterio.open(path) as src:
        if (src.height, src.width) != grid["shape"] or src.transform != grid["transform"]:
            sys.exit(f"ERROR: {path} is not on the zones grid ({src.width}x{src.height} {src.transform})")
        if rows is None:
            arr = src.read(1).astype("float64")
        else:
            arr = src.read(1, window=Window(0, rows.start, src.width, rows.stop - rows.start)).astype("float64")
        nodata = src.nodata
    bad = ~np.isfinite(arr)
    if nodata is not None:
        bad |= arr == nodata
    return arr, bad, path


def read_layer(cutout: Path, layer: str, year: int | None, grid: dict, mask: np.ndarray,
               rows: slice | None = None) -> np.ndarray:
    """Layer values at the masked cells (float64) of the window, or of the strip `rows` (mask then has the
    strip's shape). The masked cells must not be nodata (0 is a value: "no building")."""
    arr, bad, path = read_layer_full(cutout, layer, year, grid, rows)
    if bad[mask].any():
        sys.exit(f"ERROR: {path}: {int(bad[mask].sum())} nodata cells inside the used counties")
    return arr[mask]


def dist_built(cutout: Path, year: int, grid: dict) -> np.ndarray:
    """Whole-window distance (km) from each cell centre to the nearest cell with BUA_Y = 1; 0 on built
    cells (docs/dasymetric_v2.md). Uses the full window, so built cells outside the study counties count.
    Nodata cells count as unbuilt."""
    bua, bad, path = read_layer_full(cutout, "BUA", year, grid)
    built = (bua == 1) & ~bad
    if not built.any():
        sys.exit(f"ERROR: {path}: no built cell (BUA = 1) in the window for {year}; dist_built undefined")
    if bad.any():
        log.info("  %d: BUA has %d nodata cells in the window (treated as unbuilt for dist_built)",
                 year, int(bad.sum()))
    d = ndimage.distance_transform_edt(~built)  # float64; CONUS window: ~1.7 GB, ~4 GB peak inside scipy
    d *= CELL_KM  # in place: no second whole-window copy
    return d


def water_mask(cutout: Path, year: int, grid: dict, mask: np.ndarray, mode=True, rows: slice | None = None):
    """Year-specific water mask of the masked cells (docs/dasymetric_v3_1.md): True where the cell is all
    permanent water (water_frac == 1, layers/water_frac/ from src/grid/water_frac.py) and has no building in
    that year (BUI == 0). Cells with buildings are never masked. `mode` = the config's water_mask: true reads
    the static water_frac.tif (v3.1, HydroLAKES reservoirs never water); "yearly" reads {YEAR}_water_frac.tif
    (v4, Global Dam Watch reservoirs water from their completion year; docs/dasymetric_v4.md).
    Returns (masked, n_water_built), the second being the all-water cells kept because BUI > 0 (QA).
    Water is never a feature."""
    if str(mode).lower() == "yearly":
        wf = read_layer(cutout, WATER_LAYER, year, grid, mask, rows)
    else:
        wf = read_layer(cutout, WATER_LAYER, None, grid, mask, rows)
    if wf.size and (wf.min() < 0 or wf.max() > 1):
        sys.exit(f"ERROR: water_frac outside 0-1 ({wf.min()}..{wf.max()}); rerun src/grid/water_frac.py")
    bui = read_layer(cutout, "BUI", year, grid, mask, rows)
    full = wf >= 1
    return full & (bui == 0), int((full & (bui > 0)).sum())


def dem_rows(cutout: Path, grid: dict, rows: slice | None = None) -> np.ndarray:
    """Elevation (m) from layers/DEM/DEM.tif for the whole window or the row strip `rows`. Nodata (sea in
    GMTED2010) is set to 0 m so that coastal cells and slope near the shore stay defined; the number of such
    cells is logged for the whole window (strips: not logged)."""
    arr, bad, path = read_layer_full(cutout, DEM_LAYER, None, grid, rows)
    if bad.any():
        if rows is None:
            log.info("  DEM: %d nodata cells in the window set to 0 m (sea)", int(bad.sum()))
        arr[bad] = 0.0
    return arr


def slope_deg(dem: np.ndarray) -> np.ndarray:
    """Slope in degrees on the 250 m grid (central differences, numpy.gradient; edges one-sided)."""
    dzdy, dzdx = np.gradient(dem, CELL_KM * 1000.0)
    return np.degrees(np.arctan(np.hypot(dzdx, dzdy)))


def terrain(cutout: Path, grid: dict, rows: slice | None = None):
    """(elev, slope) of the whole window or of the row strip `rows`. A strip is read with one extra row above
    and below (where the window has one), so its central differences use the same neighbours as the whole
    window and the strips give exactly the whole-window slope (CONUS, docs/conus_plan.md); the window's own
    first and last rows stay one-sided, as for the whole window."""
    if rows is None:
        dem = dem_rows(cutout, grid)
        return dem, slope_deg(dem)
    lo, hi = max(rows.start - 1, 0), min(rows.stop + 1, grid["shape"][0])
    dem = dem_rows(cutout, grid, slice(lo, hi))
    keep = slice(rows.start - lo, rows.stop - lo)
    return dem[keep], slope_deg(dem)[keep]


def plural_setup(cutout: Path, year: int, grid: dict, zones: np.ndarray, ids, spec: dict | None,
                 block_rows=None) -> dict | None:
    """The plural feature of one year (PLURAL grid test; docs/conus_plan.md "PLURAL grid test"): {layer, inner,
    table}. inner = the k - 1 inner class breaks (None = continuous): `equal` = 1/k, ..., (k-1)/k; `quantile` =
    the 1/k, ..., (k-1)/k quantiles (numpy linear) of the layer over all cells of the used counties that year (the
    "study cells", water-masked cells included; read in strips of block_rows rows). Class = 1 + number of inner
    breaks <= value (1 ... k). table = one row for plural_breaks.csv (breaks + cell share per class)."""
    if spec is None:
        return None
    k = spec["classes"]
    if not k:
        return {"layer": spec["layer"], "inner": None, "table": None}
    vals = []
    for rws in strips(zones.shape, block_rows):
        m = used_mask(zones[rws], ids)
        if m.any():
            vals.append(read_layer(cutout, spec["layer"], year, grid, m, rws))
    v = np.concatenate(vals)
    q = np.arange(1, k) / k
    inner = q.copy() if spec["breaks"] == "equal" else np.quantile(v, q)
    n = len(v)
    share = np.bincount(np.digitize(v, inner), minlength=k) / n
    del vals, v
    table = {"year": year, "layer": spec["layer"], "breaks": spec["breaks"], "classes": k, "study_cells": n,
             **{f"break_{i}": float(b) for i, b in enumerate(inner, 1)},
             **{f"share_{i}": float(s) for i, s in enumerate(share, 1)}}
    log.info("  %d: plural %s %d classes (%s breaks over %d study cells): inner breaks %s | cell share per class %s",
             year, spec["layer"], k, spec["breaks"], n, np.round(inner, 4).tolist(), np.round(share, 4).tolist())
    if len(np.unique(inner)) < len(inner):
        log.warning("  %d: plural breaks repeat (%s): some classes are empty", year, inner.tolist())
    return {"layer": spec["layer"], "inner": inner, "table": table}


def plural_classes(values: np.ndarray, inner: np.ndarray) -> np.ndarray:
    """Class number 1 ... k of each value (1 + number of inner breaks <= value), as float."""
    return (np.digitize(values, inner) + 1).astype("float64")


def built_local_setup(cfg: dict, zones: np.ndarray, ids) -> dict | None:
    """What built_local needs besides the cutout (None if the config has no built_local): the window size, the year's
    zone grid + used zone ids and the water-mask mode, so the strips can rebuild the study mask over their halo rows."""
    if not cfg.get("built_local"):
        return None
    return {"window": cfg["built_local"]["window"], "zones": zones, "ids": np.asarray(ids),
            "water_mask": cfg.get("water_mask")}


def box_sum(a: np.ndarray, h: int) -> np.ndarray:
    """Exact sum of the integer array a over the (2h + 1) x (2h + 1) window around each cell (cells outside a = 0),
    by a summed-area table."""
    p = np.pad(a.astype(np.int64), h)
    c = np.zeros((p.shape[0] + 1, p.shape[1] + 1), np.int64)
    c[1:, 1:] = p.cumsum(0).cumsum(1)
    k = 2 * h + 1
    H, W = a.shape
    return c[k:k + H, k:k + W] - c[:H, k:k + W] - c[k:k + H, :W] + c[:H, :W]


def built_local_rows(cutout: Path, year: int, grid: dict, spec: dict, rows: slice | None = None) -> np.ndarray:
    """built_local of every cell of the window or of the row strip `rows` (built-cell aggregation test): among the
    study cells in the k x k window around the cell, the share with BUI > 0. Study cell = a cell of a used county that
    the water mask keeps (water_frac == 1 and BUI == 0 = masked; as county_features.py). Cells outside the study cells
    (sea, outside the US, masked water, unused counties) count neither as built nor in the denominator; study cells of
    the neighbouring county count. A strip is read with (k - 1) / 2 halo rows each side, so strips = whole window.
    Cells with no study cell in their window (only non-study cells themselves) get 0."""
    h = spec["window"] // 2
    H = grid["shape"][0]
    r0, r1 = (0, H) if rows is None else (max(rows.start - h, 0), min(rows.stop + h, H))
    hal = slice(r0, r1)
    study = used_mask(spec["zones"][hal], spec["ids"])
    bui, bad, _ = read_layer_full(cutout, "BUI", year, grid, hal)
    built = (bui > 0) & ~bad
    if spec["water_mask"]:
        yearly = str(spec["water_mask"]).lower() == "yearly"
        wf, wbad, _ = read_layer_full(cutout, WATER_LAYER, year if yearly else None, grid, hal)
        study &= ~((wf >= 1) & ~wbad & ~built)
    num, den = box_sum(study & built, h), box_sum(study, h)
    out = np.divide(num, den, out=np.zeros(num.shape), where=den > 0)
    keep = slice(0, r1 - r0) if rows is None else slice(rows.start - r0, rows.stop - r0)
    return out[keep]


def nby_age_setup(cutout: Path, year: int, grid: dict, zones: np.ndarray, used: pd.DataFrame, spec: dict | None,
                  block_rows=None) -> dict | None:
    """The nby_age factor of every used county in one year (NobuiltYear feature test): f_c = sum of the cutout's BUPR_year
    over all cells of the county (zones = 2010 counties) / the county's BUPR_2015 sum from spec["bupr_ref"], clipped to
    0-1; f_c = 1 where BUPR_2015 = 0. Assumption: the undated records of a county have the age distribution of its dated
    ones. Returns {f: factor per zone id (lookup array), zones, table: one row per county for nby_age_factor.csv}."""
    if spec is None:
        return None
    ref_path = spec["bupr_ref"]
    if not Path(ref_path).exists():
        sys.exit(f"ERROR: nby_age: {ref_path} not found (src/grid/record_uncertainty.py writes it)")
    ref = pd.read_csv(ref_path)
    col = f"bupr_{NBY_REF_YEAR}"
    if not {"GISJOIN", col} <= set(ref.columns) or ref["GISJOIN"].duplicated().any():
        sys.exit(f"ERROR: nby_age: {ref_path} needs one row per GISJOIN with a {col} column")
    ids = used["zone_id"].to_numpy()
    nz = int(max(zones.max(), ids.max())) + 1
    s = np.zeros(nz)
    for rws in strips(zones.shape, block_rows):
        m = used_mask(zones[rws], ids)
        if m.any():
            s += np.bincount(zones[rws][m], weights=read_layer(cutout, "BUPR", year, grid, m, rws), minlength=nz)
    t = used[["zone_id", "GISJOIN"]].copy()
    t.insert(0, "year", year)
    t[f"bupr_{year}"] = s[ids]
    t = t.merge(ref[["GISJOIN", col]].rename(columns={col: f"bupr_ref_{NBY_REF_YEAR}"}), on="GISJOIN", how="left")
    if t[f"bupr_ref_{NBY_REF_YEAR}"].isna().any():
        miss = t.loc[t[f"bupr_ref_{NBY_REF_YEAR}"].isna(), "GISJOIN"].tolist()
        sys.exit(f"ERROR: nby_age {year}: {len(miss)} used counties not in {ref_path}: {miss[:20]}")
    b = t[f"bupr_{year}"].to_numpy(float)
    r = t[f"bupr_ref_{NBY_REF_YEAR}"].to_numpy(float)
    zero = r <= 0
    ratio = np.divide(b, r, out=np.full(len(b), np.nan), where=~zero)
    t["ratio"] = ratio
    t["factor"] = np.where(zero, 1.0, np.clip(np.nan_to_num(ratio), 0.0, 1.0))
    t["rule"] = np.where(zero, "bupr_2015_zero", np.where(ratio > 1, "clipped_1", "ratio"))
    f = np.zeros(nz)
    f[t["zone_id"].to_numpy()] = t["factor"].to_numpy()
    q = np.quantile(t["factor"], [0, 0.1, 0.5, 0.9, 1])
    log.info("  %d: nby_age factor over %d counties: quantiles 0/10/50/90/100 %% %s | clipped to 1 (BUPR_%d > BUPR_%d) "
             "%d | BUPR_%d = 0 (factor 1) %d", year, len(t), np.round(q, 4).tolist(), year, NBY_REF_YEAR,
             int((t["rule"] == "clipped_1").sum()), NBY_REF_YEAR, int(zero.sum()))
    own = f"bupr_{year}"
    if own in ref.columns:  # the same sums as record_uncertainty.py from the raw HISDAC BUPR (logged only)
        d = t[["GISJOIN", own]].merge(ref[["GISJOIN", own]], on="GISJOIN", suffixes=("", "_ref"))
        diff = (d[own] - d[own + "_ref"]).abs()
        (log.info if (diff == 0).all() else log.warning)(
            "  %d: cutout BUPR_%d county sums vs %s: %d of %d equal, max |diff| %.6g", year, year, Path(ref_path).name,
            int((diff == 0).sum()), len(d), float(diff.max()) if len(d) else 0.0)
    return {"f": f, "zones": zones, "table": t}


def check_factors(nbya: dict, path: Path, year: int):
    """nby_age: the factors recomputed for prediction must be the ones the county features (and so the model) used, from
    <era>/features/nby_age_factor.csv; stops on a difference."""
    if not path.exists():
        sys.exit(f"ERROR: {path} not found (county_features.py writes it with nby_age)")
    old = pd.read_csv(path)
    old = old[old["year"] == year].set_index("GISJOIN")["factor"]
    new = nbya["table"].set_index("GISJOIN")["factor"]
    if set(old.index) != set(new.index):
        sys.exit(f"ERROR: {year}: nby_age counties differ from {path} ({len(set(old.index) ^ set(new.index))} counties)")
    d = (new - old.loc[new.index]).abs()
    if not (d <= FACTOR_TOL).all():
        sys.exit(f"ERROR: {year}: nby_age factors differ from {path} for {int((d > FACTOR_TOL).sum())} counties "
                 f"(max |diff| {float(d.max()):.3g}): {d[d > FACTOR_TOL].index.tolist()[:20]}")
    log.info("  %d: nby_age factors = %s (%d counties)", year, path, len(new))


def cell_features(cutout: Path, year: int, grid: dict, mask: np.ndarray, names, rows: slice | None = None,
                  full: dict | None = None, plural: dict | None = None, blocal: dict | None = None,
                  nbya: dict | None = None, ctype: dict | None = None) -> pd.DataFrame:
    """Cell features (docs/dasymetric_v1.md, v2) for the masked cells, columns in `names` order. With `rows`,
    only that strip of the window is read (mask has the strip's shape). dist_built needs the whole window: it is
    computed once and kept in `full` (one dict per year, shared by its strips). elev / slope are read per strip
    (slope with one halo row each side, `terrain`). plural = the year's plural_setup() (needed for feature plural);
    blocal = built_local_setup() (needed for feature built_local); nbya = nby_age_setup() (needed for feature nby_age;
    nby is the NOBUILT layer as it is); ctype = county_type_setup() (needed for feature ctype: the county's type, 1 urban /
    0 rural, -1 for a county without a source row)."""
    cache = {}
    full = {} if full is None else full

    def sub(arr):  # the masked cells of a whole-window array
        return arr[mask] if rows is None else arr[rows][mask]

    def layer(name, y=year):
        if (name, y) not in cache:
            cache[(name, y)] = read_layer(cutout, name, y, grid, mask, rows)
        return cache[(name, y)]

    out = {}
    for f in names:
        if f in LAYER_FEATURES:
            out[f] = layer(LAYER_FEATURES[f])
        elif f == "bldg_size":  # BUI / BUPL where BUPL > 0, else 0 (mean building size)
            ui, pl = layer("BUI"), layer("BUPL")
            out[f] = np.divide(ui, pl, out=np.zeros_like(pl), where=pl > 0)
        elif f == "mu_ratio":  # BUPR / BUPL where BUPL > 0, else 0 (multi-unit proxy)
            pl, pr = layer("BUPL"), layer("BUPR")
            out[f] = np.divide(pr, pl, out=np.zeros_like(pl), where=pl > 0)
        elif f == "age":  # Y - FBUY where 0 < FBUY <= Y, else 0 (years since first settlement)
            fbuy = layer("FBUY", None)
            out[f] = np.where((fbuy > 0) & (fbuy <= year), year - fbuy, 0.0)
        elif f in ("res_share", "rent_share"):  # Land_Use shares (docs/dasymetric_v3.md)
            ro, ri = layer("Land_Use/RO"), layer("Land_Use/RI")
            if f == "res_share":  # (RO + RI) / all eight classes
                total = sum(layer(f"Land_Use/{c}") for c in LAND_USE)
                out[f] = np.divide(ro + ri, total, out=np.zeros_like(total), where=total > 0)
            else:  # RI / (RO + RI)
                out[f] = np.divide(ri, ro + ri, out=np.zeros_like(ri), where=(ro + ri) > 0)
        elif f == "dist_built":  # km to the nearest built cell (whole window), 0 for built cells
            if "dist_built" not in full:
                full["dist_built"] = dist_built(cutout, year, grid)
            out[f] = sub(full["dist_built"])
        elif f in ("elev", "slope"):  # v4: static terrain from the DEM layer (docs/dasymetric_v4.md)
            if "terrain" not in cache:  # the strip (+ 1 halo row each side) or the whole window
                cache["terrain"] = terrain(cutout, grid, rows)
            out[f] = cache["terrain"][0 if f == "elev" else 1][mask]
        elif f == "plural":  # PLURAL grid test: the cell value, or its class number with breaks
            if plural is None:
                sys.exit("ERROR: feature plural without plural_setup() (the config's plural: block)")
            if plural.get("county") is not None:  # cell_value county_mean: the county's value (predict.py)
                out[f] = plural["county"][sub(plural["zones"])]
                continue
            v = layer(plural["layer"])
            out[f] = v if plural["inner"] is None else plural_classes(v, plural["inner"])
        elif f == "built_local":  # local built share of the study cells around the cell (k x k)
            if blocal is None:
                sys.exit("ERROR: feature built_local without built_local_setup() (the config's aggregation block)")
            out[f] = built_local_rows(cutout, year, grid, blocal, rows)[mask]
        elif f == "nby":  # records without a built year in the cell (static, every year the same)
            out[f] = layer(NOBUILT_LAYER, None)
        elif f == "nby_age":  # nby x the cell's county factor of the year (nby_age_setup)
            if nbya is None:
                sys.exit("ERROR: feature nby_age without nby_age_setup() (the config's nby_age: block)")
            out[f] = layer(NOBUILT_LAYER, None) * nbya["f"][sub(nbya["zones"])]
        elif f == "nby_share":  # records without a built year / (dated records by INC_REF + those), static
            nb, pr = layer(NOBUILT_LAYER, None), layer("BUPR", INC_REF)
            den = pr + nb
            out[f] = np.divide(nb, den, out=np.zeros_like(den), where=den > 0)
        elif f == "undated_only":  # no dated record by the year (BUI_Y = 0) but records without a built year
            out[f] = ((layer("BUI") == 0) & (layer(NOBUILT_LAYER, None) > 0)).astype("float64")
        elif f == "bui_missing":  # dated records by the year without floor area
            out[f] = ((layer("BUPR") > 0) & (layer("BUI") == 0)).astype("float64")
        elif f == "old_share":  # dated records by INC_OLD / dated records by INC_REF, static
            old, ref = layer("BUPR", INC_OLD), layer("BUPR", INC_REF)
            out[f] = np.divide(old, ref, out=np.zeros_like(ref), where=ref > 0)
        elif f == "ctype":  # county type models (control): the cell's county type, the same for every cell
            if ctype is None:
                sys.exit("ERROR: feature ctype without county_type_setup() (the config's county_type: block)")
            out[f] = ctype["lut"][sub(ctype["zones"])].astype("float64")
        elif f == "year":
            out[f] = np.full(int(mask.sum()), float(year))
    return pd.DataFrame(out, columns=list(names))


# ---------------------------------------------------------------- outputs

def write_tif(path: Path, arr, transform, crs, nodata):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    predictor = 3 if np.issubdtype(arr.dtype, np.floating) else 2
    profile = dict(driver="GTiff", width=arr.shape[1], height=arr.shape[0], count=1, dtype=arr.dtype,
                   crs=crs, transform=transform, nodata=nodata, compress="deflate", predictor=predictor,
                   tiled=True, blockxsize=256, blockysize=256, BIGTIFF="IF_SAFER")
    with rasterio.open(part, "w", **profile) as dst:
        dst.write(arr, 1)
    os.replace(part, path)  # the final name only ever holds a complete file


if __name__ == "__main__":
    # sbatch helpers: `python src/dasymetric/common.py --print-name-version configs/model.yaml`,
    # `... --print-eras configs/model.yaml` (era names, space separated; empty line without eras)
    if len(sys.argv) != 3 or sys.argv[1] not in ("--print-name-version", "--print-eras"):
        sys.exit("usage: common.py --print-name-version|--print-eras <configs/model.yaml>")
    c = load_config(Path(sys.argv[2]))
    print(" ".join(c["eras"]) if sys.argv[1] == "--print-eras" else f"{c['name']} {c['version']}")
