"""County-class models, linear screening -> ML (request docs/handoff/class_models_screen_request.md; design
docs/conus_plan.md "County-class models: linear screening -> ML"; fix of the cls design after Stefan's point 3 of
2026-12-18). Version Dasy_CONUS_RF_v3_all_nby_clss = the cls config + class_models.screen_from / screen_check: per class
and year the OLS backward elimination from v5.7's features + plural (ols_back_plc, must equal the cls run's) screens the
features, RF / LightGBM are fitted on the screened set only, the lower class CV RMSE on TRAIN counties wins, within 1 %
the RF (src/dasymetric/class_fit.py SCREEN_RULE). The cls version and its files stay as they are.

Wording: cv_rmse_train = cross-validated RMSE of log density on the TRAIN counties (v5.7's 5 folds, fold mean); TEST =
held-out counties, used only for the final comparison; TRAIN-county tracts are reported next to the choice, never used.

Modes:
  config   (login node / laptop) the clss config = the cls config apart from the version and the two screening keys
           (screen_from ols_back_plc, screen_check = the cls results folder); the cls config still passes
           class_models.py config; common.load_config passes -> CONFIG OK or exit 1.
  reuse    (login node, before submitting) the county features of cls can be reused when the configs differ only as
           above and every year's $D/<cls>/<era>/features/county_features.csv has the sha256 of the tracked
           results/dasymetric/conus/<cls>/<era>/county_features.csv: the features folders + qa/water_mask_by_year.csv
           are copied to clss (hashes checked after the copy; the results copies the features job would make are written;
           <clss>/features_reused.json) -> FEATURES REUSED; else nothing is copied -> FEATURES RECOMPUTE <reasons> (the
           submit then runs the features job). Exit 1 only on a failed copy.
  tracts   (job after the clss validate) median APE of the TRAIN-county tracts for every candidate of both runs (cls: 7 per
           class, clss: ols_back_plc / rf_screen / lgbm_screen). Unit: the cell. Each TRAIN county's cells (split part
           train, any used status, with a class) get exp(prediction) of a candidate of the county's model class (trees =
           the candidate's joblib on scratch; OLS = refitted on the class's TRAIN rows, models.make_ols); all-water cells
           without buildings get 0 (water mask, as predict.py); the county's census pop is spread over its cells by these
           weights (mass preserved per county, as predict.py). Tract = the evaluated tracts of the cls tract_errors_<Y>.csv
           (flag ok: one county, cells by centre) of TRAIN counties, est = pop_county x weight in the tract / weight in
           the county. Checks (else stop): each candidate model gives its test_predictions.csv (rtol 1e-9); cells per
           tract = n_cells; the chosen candidates of cls / clss give the tract pop_model of their tract_errors (rtol 1e-4).
           Per year, run, class, candidate: n tracts / counties, MdAPE, median predicted / observed; tract_pick_run /
           tract_pick_all = the lowest TRAIN-tract MdAPE among a run's model candidates / both runs' (what a tract-based
           choice would have picked; not used); rows candidate 'chosen' (each class by its chosen model) per run and v5.7
           on the same tracts -> train_tract_candidates.csv.
  compare  (tracked files only; a job after tracts, also local) v5.7 / ct / cls / clss as class_models.py compare
           (county: all TEST counties + by county class + OOF RMSE of each class's TRAIN counties; tracts: TEST-county
           tracts by 2020-DEGURBA tract class / county class / gap, validation only); v5.7 / ct / cls rows must equal the
           tracked class_models/class_comparison.csv (every shared column), clss county features = cls's, clss screened sets
           = cls's ols_back_plc rows, else stop before writing. screen_candidates.csv = the candidates of both runs
           (cv_rmse_train, test_rmse reported, chosen, train-tract MdAPE, tract picks); screen_chosen.csv = the chosen per
           class and year of both runs side by side. No selection here.
Outputs (--out-dir, results/validation/conus/class_screen/): train_tract_candidates.csv (tracts), class_screen_comparison.csv,
screen_candidates.csv, screen_chosen.csv, README.txt (compare).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "dasymetric")]
import class_models as cm  # noqa: E402  (county / tract rows, checks)
import incompleteness_compare as ic  # noqa: E402  (fold check)
import v54_nby_compare as vc  # noqa: E402  (county rows on all TEST counties)

log = logging.getLogger("class_screen")

YEARS = cm.YEARS
BASE, PLC, CLS = cm.BASE, cm.PLC, cm.CLS
CLSS = f"{BASE}_clss"
VERSIONS = {"v57": BASE, "ct": f"{BASE}_ct", "cls": CLS, "clss": CLSS}
RUNS = {"cls": CLS, "clss": CLSS}
CLSS_CONFIG = Path("configs/conus_rf_v3_all_nby_clss.yaml")
SCREEN_KEYS = {"screen_from": "ols_back_plc", "screen_check": f"results/dasymetric/conus/{CLS}"}
CONFIG_FREE = ("version", "class_models")
CLASSES = cm.CLASSES
CV_RENAME = {"cv_rmse": "cv_rmse_train", "cv_rmse_sd": "cv_rmse_train_sd", "cv_r2": "cv_r2_train"}
TEST_RTOL = 1e-9    # a loaded / refitted candidate gives its test_predictions.csv
POP_RTOL, POP_ATOL = 1e-4, 1e-2   # chosen candidates' tract sums = the tract pop_model (float32 maps)
OUT = Path("results/validation/conus/class_screen")
README = [
    "cv_rmse_train / cv_r2_train: cross-validated RMSE / R2 of log density on the TRAIN counties of the class (v5.7's 5 "
    "folds, fold mean); the clss choice uses only these (lower of rf_screen / lgbm_screen, within 1 % the RF).",
    "TEST = held-out counties (split part test): test_rmse / test_r2 and the TEST rows of class_screen_comparison.csv are "
    "used only for the final comparison.",
    "mdape_train_tracts: median APE of the evaluated tracts in TRAIN counties of the class (cells of a county allocated by "
    "the candidate, mass preserved per county); reported next to the choice, never used (tract_pick_* = what a tract-based "
    "choice would have picked).",
]


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["config", "reuse", "tracts", "compare"])
    p.add_argument("--years", type=int, nargs="+", default=YEARS)
    p.add_argument("--out-dir", type=Path, default=OUT)
    p.add_argument("--name", default="conus")
    p.add_argument("--results-root", type=Path, default=Path("results"))
    p.add_argument("--v57-config", type=Path, default=cm.V57_CONFIG)
    p.add_argument("--cls-config", type=Path, default=cm.CLS_CONFIG)
    p.add_argument("--clss-config", type=Path, default=CLSS_CONFIG)
    p.add_argument("--exclusions", type=Path, default=Path("results/hisdac_uncertainty/excluded_counties_t070.csv"))
    p.add_argument("--split", type=Path, default=Path("configs/conus_split.csv"))
    p.add_argument("--breaks", type=Path, default=Path("results/validation/conus/tract_classes_2020/breaks.csv"))
    p.add_argument("--check-cls", type=Path, default=Path("results/validation/conus/class_models/class_comparison.csv"))
    p.add_argument("--tract-candidates", type=Path, help="compare: train_tract_candidates.csv (default <out-dir>/...)")
    p.add_argument("--mape-min", type=float, default=10)
    # scratch (reuse / tracts)
    p.add_argument("--out-root", type=Path, help="dasymetric outputs: <out-root>/<name>/<version>/ ($HISDAC_SCRATCH/dasymetric)")
    p.add_argument("--cutout-root", type=Path, help="tracts: cutout is <cutout-root>/<name>/")
    p.add_argument("--tract-dir", type=Path, help="tracts: tracts_<YEAR>.gpkg")
    p.add_argument("--n-jobs", type=int, default=1, help="tracts: prediction threads")
    return p.parse_args(argv)


def load_yaml(path: Path) -> dict:
    import yaml
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- config

def config_problems(new: dict, cls: dict) -> list[str]:
    """Differences of the clss config from 'the cls config, version clss, class_models + the screening keys'."""
    bad = []
    if new.get("version") != CLSS:
        bad.append(f"version {new.get('version')} != {CLSS}")
    want = {**(cls.get("class_models") or {}), **SCREEN_KEYS}
    if new.get("class_models") != want:
        bad.append(f"class_models {new.get('class_models')} != the cls block + {SCREEN_KEYS}")
    for k in sorted((set(cls) | set(new)) - set(CONFIG_FREE)):
        if cls.get(k) != new.get(k):
            bad.append(f"{k}: {new.get(k)!r} != the cls config's {cls.get(k)!r}")
    return bad


def features_problems(new: dict, cls: dict) -> list[str]:
    """What could make the county features differ: every key but version / class_models, and the class_models block
    without the screening keys (they only change train.py)."""
    bad = [f"{k}: {new.get(k)!r} != the cls config's {cls.get(k)!r}"
           for k in sorted((set(cls) | set(new)) - set(CONFIG_FREE)) if cls.get(k) != new.get(k)]
    a = {k: v for k, v in (new.get("class_models") or {}).items() if k not in SCREEN_KEYS}
    if a != (cls.get("class_models") or {}):
        bad.append(f"class_models without the screening keys {a} != the cls block {cls.get('class_models')}")
    return bad


def cmd_config(args) -> int:
    import common
    rc = cm.cmd_config(cm.parse_args(["config", "--v57-config", str(args.v57_config), "--cls-config",
                                      str(args.cls_config)]))
    bad = [] if rc == 0 else [f"{args.cls_config} fails class_models.py config"]
    bad += config_problems(load_yaml(args.clss_config), load_yaml(args.cls_config))
    try:
        common.load_config(args.clss_config)
    except SystemExit as e:
        bad.append(f"common.load_config: {e}")
    for b in bad:
        print(f"CONFIG DIFFERS {args.clss_config}: {b}")
    if bad:
        print(f"ERROR: {len(bad)} differences")
        return 1
    print(f"CONFIG OK: {args.clss_config.name} = {args.cls_config.name} + class_models {SCREEN_KEYS}, version {CLSS}")
    return 0


# ---------------------------------------------------------------- reuse of the cls county features

def cmd_reuse(args) -> int:
    if args.out_root is None:
        sys.exit("ERROR: reuse needs --out-root")
    new, old = load_yaml(args.clss_config), load_yaml(args.cls_config)
    why = [f"config: {b}" for b in features_problems(new, old)]
    src_v, dst_v = args.out_root / args.name / old["version"], args.out_root / args.name / new["version"]
    pairs = []
    for y in args.years:
        era = f"Y{y}"
        f = src_v / era / "features" / "county_features.csv"
        t = args.results_root / "dasymetric" / args.name / old["version"] / era / "county_features.csv"
        if not f.exists() or not t.exists():
            why.append(f"{era}: {f if not f.exists() else t} not found")
            continue
        a, b = sha256(f), sha256(t)
        if a != b:
            why.append(f"{era}: sha256 of {f} ({a[:12]}) != tracked {t} ({b[:12]})")
        pairs.append((era, f.parent, a))
    q = src_v / "qa" / "water_mask_by_year.csv"
    if not q.exists():
        why.append(f"{q} not found")
    if why:
        for w in why:
            print(f"REASON {w}")
        print(f"FEATURES RECOMPUTE: {len(why)} reasons (nothing copied)")
        return 0
    files = {}
    for era, src, h in pairs:
        dst = dst_v / era / "features"
        dst.mkdir(parents=True, exist_ok=True)
        for f in sorted(src.iterdir()):
            if f.is_file():
                shutil.copy2(f, dst / f.name)
                if sha256(dst / f.name) != sha256(f):
                    print(f"ERROR: copy of {f} differs")
                    return 1
                files[str(dst / f.name)] = sha256(f)
        res = args.results_root / "dasymetric" / args.name / new["version"] / era
        res.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dst / "county_features.csv", res / "county_features.csv")   # as the features job
        print(f"COPIED {src} -> {dst} (county_features sha256 {h})")
    (dst_v / "qa").mkdir(parents=True, exist_ok=True)
    shutil.copy2(q, dst_v / "qa" / "water_mask_by_year.csv")
    shutil.copy2(q, args.results_root / "dasymetric" / args.name / new["version"] / "water_mask_by_year.csv")
    files[str(dst_v / "qa" / "water_mask_by_year.csv")] = sha256(q)
    (dst_v / "features_reused.json").write_text(json.dumps({"from": old["version"], "to": new["version"], "years": args.years,
                                                            "sha256": files}, indent=2))
    print(f"FEATURES REUSED from {old['version']}: {len(files)} files, county features = the tracked cls files (sha256)")
    return 0


# ---------------------------------------------------------------- candidates

def era_dir(args, version: str, year: int) -> Path:
    return args.results_root / "dasymetric" / args.name / version / f"Y{year}"


def candidates(args, run: str, year: int) -> pd.DataFrame:
    """A run's class_candidates.csv with the CV columns named *_train and role (cls: every candidate a model)."""
    path = era_dir(args, RUNS[run], year) / "class_candidates.csv"
    if not path.exists():
        sys.exit(f"ERROR: {path} not found")
    c = pd.read_csv(path, float_precision="round_trip").rename(columns=CV_RENAME)
    if "role" not in c:
        c["role"] = "model"
    c.insert(0, "run", run)
    c.insert(1, "version", RUNS[run])
    return c


def check_screened(cands: dict, year: int):
    """clss's ols_back_plc rows = cls's (features and CV RMSE)."""
    a = cands["clss"][cands["clss"]["candidate"] == "ols_back_plc"].set_index("class")
    b = cands["cls"][cands["cls"]["candidate"] == "ols_back_plc"].set_index("class")
    if set(a.index) != set(b.index):
        sys.exit(f"ERROR: {year}: classes of the screening differ: clss {sorted(a.index)}, cls {sorted(b.index)}")
    for c in a.index:
        if a.loc[c, "features"] != b.loc[c, "features"] or not cm.same(a.loc[c, "cv_rmse_train"], b.loc[c, "cv_rmse_train"]):
            sys.exit(f"ERROR: {year} {c}: clss screening {a.loc[c, 'features']!r} != cls ols_back_plc {b.loc[c, 'features']!r}")
        for m in ("rf_screen", "lgbm_screen"):
            r = cands["clss"][(cands["clss"]["class"] == c) & (cands["clss"]["candidate"] == m)]
            if len(r) != 1 or r["features"].iloc[0] != a.loc[c, "features"]:
                sys.exit(f"ERROR: {year} {c}: {m} is not fitted on the screened set {a.loc[c, 'features']!r}")
    log.info("  %d: screened sets of clss = cls's ols_back_plc %s", year, {c: a.loc[c, "features"] for c in a.index})


def train_rows(cfg: dict, args, year: int, merge: dict, cls_of: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The TRAIN rows train.py fits on (status in train_status, split part train) + model class."""
    d = args.out_root / args.name / CLS / f"Y{year}" / "features" / "county_features.csv"
    cf = pd.read_csv(d, float_precision="round_trip")
    split = pd.read_csv(cfg["split"])
    part = cf["GISJOIN"].map(dict(zip(split["GISJOIN"], split["part"])))
    t = cf[(part == "train") & cf["status"].isin(cfg["train_status"])].reset_index(drop=True)
    t["model_class"] = t["GISJOIN"].map(cls_of).map(merge)
    return t, cf


def load_candidates(args, cfg, year: int, cands: dict, cls_of: dict) -> tuple[list, dict]:
    """Every candidate of both runs: (run, class, candidate, model, features); each checked on its TEST predictions."""
    import joblib

    from models import make_ols, set_threads
    merges = {}
    for run, v in RUNS.items():
        mg = pd.read_csv(era_dir(args, v, year) / "class_merge.csv")
        merges[run] = dict(zip(mg["class"], mg["model_class"]))
    if merges["cls"] != merges["clss"]:
        sys.exit(f"ERROR: {year}: class merge of cls {merges['cls']} != clss {merges['clss']}")
    trn, cf = train_rows(cfg, args, year, merges["cls"], cls_of)
    cols = []
    for run, v in RUNS.items():
        mdir = args.out_root / args.name / v / f"Y{year}" / "model"
        bundle = joblib.load(mdir / f"{cfg['model']}.joblib")
        stored = {c: m["candidate"] for c, m in bundle["class_models"]["models"].items()}
        ch = cands[run][cands[run]["chosen"].astype(bool)]
        if stored != dict(zip(ch["class"], ch["candidate"])):
            sys.exit(f"ERROR: {year} {run}: chosen candidates {stored} of {mdir} != class_candidates.csv")
        for r in cands[run].to_dict("records"):
            feats, c, name = str(r["features"]).split(), r["class"], r["candidate"]
            cdir = mdir / f"class_{c}" / name
            if r["kind"].startswith("ols"):
                rows = trn[trn["model_class"] == c]
                model = make_ols().fit(rows[feats], rows["y"])
            else:
                b = joblib.load(cdir / f"{r['kind']}.joblib")
                if list(b["features"]) != feats:
                    sys.exit(f"ERROR: {cdir}: model features {b['features']} != {feats}")
                model = b["model"]
                set_threads(model, args.n_jobs)
            tp = pd.read_csv(cdir / "test_predictions.csv", float_precision="round_trip")
            x = tp[["GISJOIN", "y_hat"]].merge(cf, on="GISJOIN", how="left")
            got = model.predict(x[feats])
            if not np.allclose(got, x["y_hat"].to_numpy(float), rtol=TEST_RTOL, atol=1e-12):
                sys.exit(f"ERROR: {year} {run} {c} {name}: the model does not give {cdir / 'test_predictions.csv'} "
                         f"(max |diff| {np.abs(got - x['y_hat']).max():.3g})")
            cols.append({"run": run, "class": c, "candidate": name, "model": model, "features": feats,
                         "chosen": bool(r["chosen"])})
    log.info("  %d: %d candidates loaded / refitted, each = its test_predictions.csv (rtol %g); merge %s", year,
             len(cols), TEST_RTOL, merges["cls"])
    return cols, merges["cls"]


# ---------------------------------------------------------------- one year: cells -> tracts

def weight_sums(args, cfg: dict, year: int, cols: list, model_class: dict) -> dict:
    """Per candidate column: weight sums per zone (Wz) and per tract (Wt) over the cells of TRAIN counties whose model
    class is the column's; + county pop per zone, the tracts and the zone table."""
    import common
    import tract_validate as tv
    cutout = args.cutout_root / cfg["name"]
    zones, table, grid = common.read_zones(cutout, year)
    used = common.county_selection(table, zones, cfg["use_status"], year, cfg["unusable"])
    ids = used["zone_id"].to_numpy()
    split = pd.read_csv(cfg["split"])
    spart = dict(zip(split["GISJOIN"], split["part"]))
    names = [c for c in CLASSES if c in set(model_class.values())]
    code_of = {c: i for i, c in enumerate(names)}
    nz = int(max(zones.max(), ids.max())) + 1
    lut = np.full(nz, -1, np.int64)
    sel = []
    for z, g in zip(used["zone_id"], used["GISJOIN"]):
        if spart.get(g) == "train" and g in model_class:
            lut[int(z)] = code_of[model_class[g]]
            sel.append(int(z))
    no_cls = [g for g in used["GISJOIN"] if spart.get(g) == "train" and g not in model_class]
    feats = cfg["eras"][common.era_of(cfg, year)]["features"]
    parts = common.strips(zones.shape, cfg.get("block_rows"))
    whole = len(parts) == 1
    full = {}
    plural = common.plural_setup(cutout, year, grid, zones, ids, cfg["plural"] if "plural" in feats else None,
                                 cfg.get("block_rows"))
    if not whole and "dist_built" in feats:
        full["dist_built"] = common.dist_built(cutout, year, grid)
    t0 = time.perf_counter()
    tracts = tv.read_tracts(args.tract_dir / f"tracts_{year}.gpkg", grid, "")
    tid = tv.tract_ids(tracts, grid)
    nt = len(tracts) + 1
    log.info("  %d: %d used counties, %d TRAIN counties with a class %s (%d TRAIN without a class), %d tracts on the "
             "grid (%.0f s), %d strips", year, len(used), len(sel), {c: int((lut == i).sum()) for c, i in code_of.items()},
             len(no_cls), len(tracts), time.perf_counter() - t0, len(parts))
    sel = np.array(sel, np.int64)
    Wz, Wt = np.zeros((len(cols), nz)), np.zeros((len(cols), nt))
    col_code = np.array([code_of[c["class"]] for c in cols])
    n_cells, n_masked = 0, 0
    t0 = time.perf_counter()
    for k, rws in enumerate(parts):
        mask = common.used_mask(zones[rws], sel)
        if not mask.any():
            continue
        X = common.cell_features(cutout, year, grid, mask, feats, None if whole else rws, full, plural)
        z = zones[rws][mask].astype(np.int64)
        t = tid[rws][mask]
        masked = (common.water_mask(cutout, year, grid, mask, cfg.get("water_mask"), None if whole else rws)[0]
                  if cfg.get("water_mask") else np.zeros(len(z), bool))
        code = lut[z]
        for j, c in enumerate(cols):
            s = code == col_code[j]
            if not s.any():
                continue
            w = np.exp(c["model"].predict(X.loc[s, c["features"]]))
            w[masked[s]] = 0.0
            Wz[j] += np.bincount(z[s], weights=w, minlength=nz)
            Wt[j] += np.bincount(t[s], weights=w, minlength=nt)
        n_cells += len(z)
        n_masked += int(masked.sum())
        if not whole and (k + 1) % 20 == 0:
            log.info("    %d strip %d/%d: %d cells so far (%.1f min)", year, k + 1, len(parts), n_cells,
                     (time.perf_counter() - t0) / 60)
    log.info("  %d: %d cells of TRAIN counties (%d water-masked), %d candidate columns in %.1f min", year, n_cells,
             n_masked, len(cols), (time.perf_counter() - t0) / 60)
    P = np.zeros(nz)
    P[ids] = used["pop"].to_numpy(float)
    return {"Wz": Wz, "Wt": Wt, "P": P, "tracts": tracts, "tid_counts": np.bincount(tid.ravel(), minlength=nt),
            "table": table}


def tract_estimates(ws: dict, te: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """est (n_cols x n_tracts) = P_zone x Wt / Wz for the evaluated tracts te (GISJOIN, zone_gisjoin, n_cells)."""
    pos = pd.Series(np.arange(1, len(ws["tracts"]) + 1), index=ws["tracts"]["GISJOIN"].to_numpy())
    if not te["GISJOIN"].isin(pos.index).all():
        sys.exit("ERROR: evaluated tracts missing from the tracts file")
    tpos = pos.loc[te["GISJOIN"]].to_numpy()
    if not (ws["tid_counts"][tpos] == te["n_cells"].to_numpy()).all():
        sys.exit("ERROR: cells per tract here != n_cells of the tract errors file")
    zid = te["zone_gisjoin"].map(dict(zip(ws["table"]["GISJOIN"], ws["table"]["zone_id"]))).to_numpy()
    if pd.isna(zid).any():
        sys.exit("ERROR: tracts whose county is not in the zone table")
    zid = zid.astype(np.int64)
    Wz = ws["Wz"][:, zid]
    with np.errstate(invalid="ignore", divide="ignore"):
        est = np.where(Wz > 0, ws["P"][zid][None, :] * ws["Wt"][:, tpos] / Wz, np.nan)
    return est, tpos, zid


def metric(obs: np.ndarray, est: np.ndarray) -> dict:
    pos = obs > 0
    return {"n_tracts": int(len(obs)), "mdape_train_tracts": vc.mdape(obs, est),
            "median_pred_obs": float(np.median(est[pos] / obs[pos])) if pos.any() else np.nan}


def cmd_tracts(args) -> int:
    import common
    for k in ("out_root", "cutout_root", "tract_dir"):
        if getattr(args, k) is None:
            sys.exit(f"ERROR: tracts needs --{k.replace('_', '-')}")
    cfg = common.load_config(args.clss_config)
    cls_of = common.county_classes(cfg)
    vroot = args.results_root / "validation" / args.name
    rows = []
    for y in args.years:
        log.info("===== %d =====", y)
        cands = {r: candidates(args, r, y) for r in RUNS}
        check_screened(cands, y)
        cols, merge = load_candidates(args, cfg, y, cands, cls_of)
        model_class = {g: merge[c] for g, c in cls_of.items()}
        ws = weight_sums(args, cfg, y, cols, model_class)
        te = {}
        for var, v in (("v57", BASE), *RUNS.items()):
            path = vroot / v / f"tract_errors_{y}.csv"
            if not path.exists():
                sys.exit(f"ERROR: {path} not found (the tracts job runs after the clss validate)")
            t = pd.read_csv(path)
            te[var] = t[t["flag"] == "ok"].set_index("GISJOIN")
        base = te["cls"][te["cls"]["part"] == "train"]
        base = base[base["zone_gisjoin"].isin(model_class.keys())]
        for var in ("v57", "clss"):
            if not set(base.index) <= set(te[var].index):
                sys.exit(f"ERROR: {y}: TRAIN tracts of cls not all evaluated in {var}")
        tr = base.reset_index()
        est, _, _ = tract_estimates(ws, tr)
        obs = tr["pop_obs"].to_numpy(float)
        mc = tr["zone_gisjoin"].map(model_class).to_numpy()
        comb = {run: np.full(len(tr), np.nan) for run in RUNS}
        for j, c in enumerate(cols):
            m = mc == c["class"]
            e = est[j, m]
            if np.isnan(e).any():
                sys.exit(f"ERROR: {y} {c['run']} {c['class']} {c['candidate']}: {int(np.isnan(e).sum())} tracts in "
                         "counties with no weight")
            if c["chosen"]:
                ref = te[c["run"]].loc[tr.loc[m, "GISJOIN"], "pop_model"].to_numpy(float)
                if not np.allclose(e, ref, rtol=POP_RTOL, atol=POP_ATOL):
                    k = int(np.argmax(np.abs(e - ref) / np.maximum(np.abs(ref), 1)))
                    sys.exit(f"ERROR: {y} {c['run']} {c['class']} chosen {c['candidate']}: tract sums differ from "
                             f"{RUNS[c['run']]}'s tract_errors_{y}.csv pop_model (e.g. {tr.loc[m, 'GISJOIN'].iloc[k]}: "
                             f"{e[k]} vs {ref[k]})")
                comb[c["run"]][m] = e
            rows.append({"year": y, "run": c["run"], "version": RUNS[c["run"]], "class": c["class"],
                         "candidate": c["candidate"], "chosen": c["chosen"],
                         "n_counties": int(tr.loc[m, "zone_gisjoin"].nunique()), **metric(obs[m], e)})
        log.info("  %d: chosen candidates of cls / clss = their tract_errors pop_model on %d TRAIN tracts (rtol %g)",
                 y, len(tr), POP_RTOL)
        for run in RUNS:
            for c in [*sorted(set(mc), key=CLASSES.index), "all"]:
                m = np.ones(len(tr), bool) if c == "all" else mc == c
                rows.append({"year": y, "run": run, "version": RUNS[run], "class": c, "candidate": "chosen",
                             "chosen": True, "n_counties": int(tr.loc[m, "zone_gisjoin"].nunique()),
                             **metric(obs[m], comb[run][m])})
        v57 = te["v57"].loc[tr["GISJOIN"], "pop_model"].to_numpy(float)
        for c in [*sorted(set(mc), key=CLASSES.index), "all"]:
            m = np.ones(len(tr), bool) if c == "all" else mc == c
            rows.append({"year": y, "run": "v57", "version": BASE, "class": c, "candidate": "v57", "chosen": True,
                         "n_counties": int(tr.loc[m, "zone_gisjoin"].nunique()), **metric(obs[m], v57[m])})
    out = pd.DataFrame(rows)
    out = add_tract_picks(out, {r: pd.concat([candidates(args, r, y) for y in args.years]) for r in RUNS})
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out_dir / "train_tract_candidates.csv", index=False)
    with pd.option_context("display.width", 230, "display.max_rows", 300):
        log.info("TRAIN-county tract MdAPE per candidate (reported, not used to choose):\n%s",
                 out.pivot_table(index=["year", "class"], columns=["run", "candidate"], values="mdape_train_tracts",
                                 sort=False).round(2).T.to_string())
    log.info("wrote %s", args.out_dir / "train_tract_candidates.csv")
    log.info("DONE")
    return 0


def add_tract_picks(out: pd.DataFrame, cands: dict) -> pd.DataFrame:
    """tract_pick_run / tract_pick_all on the candidate rows: the lowest TRAIN-tract MdAPE among a run's model
    candidates (role model) / among both runs' (ties: the first in run, candidate order)."""
    role = {}
    for run, c in cands.items():
        role.update({(run, int(r["year"]), r["class"], r["candidate"]): r["role"] for r in c.to_dict("records")})
    out = out.copy()
    out["role"] = [role.get((r["run"], int(r["year"]), r["class"], r["candidate"]),
                            "combined" if r["candidate"] in ("chosen", "v57") else None) for r in out.to_dict("records")]
    out["tract_pick_run"] = False
    out["tract_pick_all"] = False
    cand = out[out["role"] == "model"]
    for (y, c), g in cand.groupby(["year", "class"], sort=False):
        out.loc[g["mdape_train_tracts"].idxmin(), "tract_pick_all"] = True
        for _, h in g.groupby("run", sort=False):
            out.loc[h["mdape_train_tracts"].idxmin(), "tract_pick_run"] = True
    return out


# ---------------------------------------------------------------- compare

def check_clss_features(args, year: int):
    """clss county features = cls's (every column)."""
    a = pd.read_csv(era_dir(args, CLSS, year) / "county_features.csv", float_precision="round_trip")
    b = pd.read_csv(era_dir(args, CLS, year) / "county_features.csv", float_precision="round_trip")
    try:
        pd.testing.assert_frame_equal(a, b, check_exact=False, rtol=cm.TOL, atol=1e-12)
    except AssertionError as e:
        sys.exit(f"ERROR: {year}: {CLSS} county features differ from {CLS}'s: {e}")
    log.info("  %d: %s county features = %s's (%d counties, %d columns)", year, CLSS, CLS, len(a), a.shape[1])


def check_old(cmp: pd.DataFrame, path: Path, years) -> int:
    """v5.7 / ct / cls rows = the tracked class_comparison.csv (same sets, every shared value column)."""
    if not path.exists():
        sys.exit(f"ERROR: {path} not found (v5.7 / ct / cls rows cannot be checked)")
    old = pd.read_csv(path)
    key = ["variant", "year", "level", "set"]
    n = 0
    for var in ("v57", "ct", "cls"):
        a = cmp[(cmp["variant"] == var) & cmp["year"].isin(years)].set_index(key)
        b = old[(old["variant"] == var) & old["year"].isin(years)].set_index(key)
        if not len(b):
            sys.exit(f"ERROR: no {var} rows of {list(years)} in {path}")
        if set(a.index) != set(b.index):
            sys.exit(f"ERROR: {var}: rows here {len(a)}, in {path} {len(b)}; differing sets "
                     f"{sorted(set(a.index) ^ set(b.index))[:10]}")
        cols = [c for c in b.columns if c in a.columns and c != "version"]
        for k in b.index:
            for c in cols:
                x, z = a.at[k, c], b.at[k, c]
                if isinstance(z, str) or isinstance(x, str):
                    ok = str(x) == str(z) or (pd.isna(x) and pd.isna(z))
                else:
                    ok = cm.same(x, z)
                if not ok:
                    sys.exit(f"ERROR: {var} {k[1]} {k[2]} {k[3]} {c}: {x} here, {z} in {path}")
                n += 1
    log.info("MATCH v5.7 / ct / cls rows = %s (%d values)", path, n)
    return n


def cmd_compare(args) -> int:
    versions = ic.versions_present(args, VERSIONS)
    for k in ("v57", "cls", "clss"):
        if k not in versions:
            sys.exit(f"ERROR: no {VERSIONS[k]} era results under {args.results_root}")
    tc_path = args.tract_candidates or args.out_dir / "train_tract_candidates.csv"
    if not tc_path.exists():
        sys.exit(f"ERROR: {tc_path} not found (class_screen.py tracts writes it)")
    cls_of = cm.classes_of(args)
    b = pd.read_csv(args.breaks).set_index("name")
    breaks = (float(b.loc["t_urban", "per_km2"]), float(b.loc["t_rural", "per_km2"]))
    excl = set(pd.read_csv(args.exclusions)["GISJOIN"])
    split = pd.read_csv(args.split)
    split_test = set(split.loc[split["part"] == "test", "GISJOIN"])
    log.info("versions %s; years %s", versions, args.years)
    rows, cand = [], []
    for y in args.years:
        have = {k: v for k, v in versions.items() if (era_dir(args, v, y) / "metrics.json").exists()}
        ic.check_folds(args, have, y)
        cr = vc.county_rows(args, y, have, excl, split_test, rank_features=("nby", cm.PLURAL))
        for r in cr:
            r["variant"] = next(k for k, v in have.items() if v == r["version"])
        rows += cr + cm.county_class_rows(args, y, have, cls_of) + cm.tract_rows(args, y, have, excl, breaks, cls_of)
        check_clss_features(args, y)
        cs = {r: candidates(args, r, y) for r in RUNS}
        check_screened(cs, y)
        cand += list(cs.values())
    cmp = pd.DataFrame(rows)
    key = ["year", "level", "set"]
    ref = cmp[cmp["variant"] == "v57"].set_index(key)["mdape"]
    cmp["d_mdape"] = cmp["mdape"].to_numpy() - ref.reindex(pd.MultiIndex.from_frame(cmp[key])).to_numpy()
    check_old(cmp, args.check_cls, args.years)
    cands = pd.concat(cand, ignore_index=True)
    tc = pd.read_csv(tc_path)
    tcc = tc[~tc["candidate"].isin(["chosen", "v57"])]
    keep = ["run", "year", "class", "candidate", "n_tracts", "n_counties", "mdape_train_tracts", "median_pred_obs",
            "tract_pick_run", "tract_pick_all"]
    sc = cands.merge(tcc[keep].rename(columns={"n_counties": "n_tract_counties"}), on=["run", "year", "class",
                                                                                      "candidate"], how="left")
    miss = sc[sc["mdape_train_tracts"].isna()]
    if len(miss):
        sys.exit(f"ERROR: {len(miss)} candidates without a TRAIN-tract row in {tc_path}: "
                 f"{miss[['run', 'year', 'class', 'candidate']].to_dict('records')[:10]}")
    lead = ["run", "version", "year", "class", "candidate", "kind", "role", "n_features", "features", "cv_rmse_train",
            "cv_rmse_train_sd", "cv_r2_train", "test_rmse", "test_r2", "within_tie", "chosen", "mdape_train_tracts",
            "median_pred_obs", "tract_pick_run", "tract_pick_all"]
    sc = sc[lead + [c for c in sc.columns if c not in lead]]
    ch = sc[sc["chosen"].astype(bool)]
    wide = ch.pivot_table(index=["year", "class"], columns="run", values=["candidate", "features", "cv_rmse_train",
                                                                          "test_rmse", "mdape_train_tracts"],
                          aggfunc="first", sort=False)
    wide.columns = [f"{b}_{a}" for a, b in wide.columns]
    wide = wide.reset_index()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    lead = ["version", "variant", "year", "level", "set"]
    cmp = cmp[lead + [c for c in cmp.columns if c not in lead]]
    cmp.to_csv(args.out_dir / "class_screen_comparison.csv", index=False)
    sc.to_csv(args.out_dir / "screen_candidates.csv", index=False)
    wide.to_csv(args.out_dir / "screen_chosen.csv", index=False)
    (args.out_dir / "README.txt").write_text("\n".join(README) + "\n", encoding="utf-8")
    with pd.option_context("display.width", 240, "display.max_rows", 300, "display.max_colwidth", 80):
        c = cmp[(cmp["level"] == "county") & (cmp["set"] == "test_all")]
        log.info("COUNTY (all TEST counties; CV RMSE on v5.7's folds = TRAIN counties, pooled over classes):\n%s",
                 c[["variant", "year", "n", "mdape", "r2", "cv_rmse_train_all", "d_mdape"]].round(4).to_string(index=False))
        t = cmp[(cmp["level"] == "tract") & cmp["set"].isin(
            ["test", "test_urban", "test_intermediate", "test_rural", "test_gap", "test_no_gap",
             *[f"test_county_{k}" for k in CLASSES]])]
        log.info("TEST TRACTS MdAPE (final comparison only):\n%s",
                 t.pivot_table(index=["year", "variant"], columns="set", values="mdape", sort=False).round(2).to_string())
        log.info("CANDIDATES (cv_rmse_train chooses; test_rmse and TRAIN-tract MdAPE reported only):\n%s",
                 sc[["run", "year", "class", "candidate", "role", "n_features", "cv_rmse_train", "test_rmse",
                     "mdape_train_tracts", "chosen", "tract_pick_run", "tract_pick_all"]].round(4).to_string(index=False))
        log.info("CHOSEN cls vs clss:\n%s", wide.to_string(index=False))
    for line in README:
        log.info("NOTE %s", line)
    log.info("wrote %s (class_screen_comparison.csv, screen_candidates.csv, screen_chosen.csv, README.txt)", args.out_dir)
    log.info("DONE")
    return 0


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S",
                        stream=sys.stdout, force=True)
    args = parse_args(argv)
    if args.mode == "config":
        return cmd_config(args)
    if args.mode == "reuse":
        return cmd_reuse(args)
    for flag, value in vars(args).items():
        log.info("arg %s = %s", flag, value)
    if args.mode == "tracts":
        import common
        common.setup_logging()
        return cmd_tracts(args)
    return cmd_compare(args)


if __name__ == "__main__":
    sys.exit(main())
