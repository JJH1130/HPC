# Running the CONUS dasymetric models (Dasy_CONUS_RF_v1 - v4, v1_bui, v3_bui, model family n60, v3_all + 2020, v3_ntl, v3_ntlv), the external comparison, metrics over time, the HISDAC record uncertainty, the uncertainty filter, the PLURAL grid test, v5.6 for all years, the external comparison with v5.6 and the meeting city maps

Plan, decisions and the scale table: `docs/conus_plan.md`. Configs: `configs/conus_study_area.yaml` (window, years,
layers, water, distances), `configs/conus_rf_v1.yaml` ... `configs/conus_rf_v4.yaml`, `conus_rf_v1_bui.yaml`, `conus_rf_v3_bui.yaml`, `conus_{rf,lgbm,xgb,cat}_v3_n60.yaml`, `conus_rf_v3_all.yaml`, `conus_rf_v3_ntl.yaml`, `conus_rf_v3_ntlv.yaml` (models), `configs/external_grids.yaml`
(external products, section 8), split table
`configs/conus_split.csv` (made once, 2026-10-23; never regenerate it). The Massachusetts configs
(`configs/study_area.yaml`, `configs/model.yaml`) and runbooks are unchanged.

All jobs are the usual stage scripts (`sbatch/*.sh`, account `ucb852_asc1`, env `hisdac`), submitted by
`sbatch/submit_conus.sh` with the CONUS config and CONUS resources. Order: **step 0 (trial) first**; the pilot
(1920 / 1960 / 2010) only after Claude has read the trial logs.

**Status:** trial passed 2026-10-23 (jobs 34814376-34814382; result in `docs/conus_plan.md`, "Trial result"). Fixed
before the pilot (2026-10-24): 4 counties without a CSV row filled from NHGIS (`filled_nhgis`), per-county JRC
no-data QA, pilot resources from the trial. Pilot passed 2026-10-26 (jobs 34918220-34918231; `docs/conus_plan.md`,
"Pilot result"). Section 2 (v3 + v4, BUI check, density classes) ran 2026-10-26 (jobs 34921582-34921594; county maps
failed on a CRS bug, fixed). Next: section 3 (BUI fix, v1_bui + v3_bui for 1920 / 1960 / 2010, county maps). Section 3 ran 2026-10-26 (jobs 34926193-34926203). Next: section 4
(model family). Section 4 ran 2026-10-27 (jobs 34932548-34932563; RF chosen). Next: section 5
(all census years 1900-2010). Section 5 ran 2026-10-27 (jobs 34939345-34939353). Next: section 6 (night lights
test, 2000 / 2010). Section 6 ran 2026-10-28 (jobs 34956826-34956833). Next: section 7 (VIIRS-like night lights).
Section 7 ran 2026-10-28 (jobs 34961482-34961489). Next: section 8 (external products on the same tracts; written
2026-10-28, not run yet). Written 2026-10-30, not run yet: section 9 (county MdAPE + fixed tract sets: 1900-2010 computed on
the laptop, no job needed), section 10 (2020 added to v3_all: pre-check, then `submit_conus.sh y2020`), section 11
(HISDAC record uncertainty: download, then `submit_conus.sh uncertainty`). Sections 8, 10 and 11 are independent.
Section 10 ran 2026-10-29 (jobs 35053415-35053424). Section 11 block 1 ran 2026-10-29: `BUPR_contemp.tif` is not in the
Dataverse archive; the job runs without it (NobuiltYear only; job 35056349, 2026-10-29). Written 2026-10-30, not run
yet: section 12 (uncertainty filter, `submit_conus.sh uncfilter`).
Written 2026-11-03, not run yet: section 18c (meeting city maps rerun: common scatter axes, gap blocks for every city / year, `submit_conus.sh citymeeting`).

## Inputs / outputs

| | Path |
|---|---|
| county input (in) | `/projects/jaju1407/data/processed/census/counties_std_2010.gpkg` (`Checking_Std_Counties.md`) |
| county input (out) | `/projects/jaju1407/data/processed/census_conus/counties_{YEAR}.gpkg` (1920 / 1960 / 2010; 1900-2010 from section 5) |
| HISDAC | `/pl/active/Leyk_Lab/data/HISDAC_US_V2` (read only) |
| water | `/projects/jaju1407/data/raw/water/jrc_occurrence/` (21 tiles), `.../water/gdw/GDW_v1_0_shp/` |
| PLURAL | `/projects/jaju1407/data/raw/plural/plural_2023/` |
| tracts | `/projects/jaju1407/data/processed/tract/tracts_{YEAR}.gpkg` |
| cutout (scratch) | `/scratch/alpine/jaju1407/hisdac/cutouts/conus/` (~5-10 GB) |
| models, predictions (scratch) | `/scratch/alpine/jaju1407/hisdac/dasymetric/conus/Dasy_CONUS_RF_v{1,2,3,4}/`, `..._v{1,3}_bui/` |
| BUI fix (scratch) | cutout `layers/BUI/` = fixed (from section 3 on), `layers/BUI_raw/` = original |
| DEM (v3, v4) | `/projects/jaju1407/data/raw/dem/gmted2010/mn75_grd` -> cutout `layers/DEM/DEM.tif` |
| NTL (v3_ntl) | `/projects/jaju1407/data/raw/ntl/Harmonized_DN_NTL_{YEAR}_*.tif` -> cutout `layers/NTL/{YEAR}_NTL.tif` (2000, 2010) |
| NTLV (v3_ntlv) | `/projects/jaju1407/data/raw/ntl/viirs_like/v1/{YEAR}/*.tif` (`sbatch/ntlv_download.sh`) -> cutout `layers/NTLV/{YEAR}_NTLV.tif` (2000, 2010) |
| external products (section 8) | `/projects/jaju1407/data/raw/external/{ghs_pop,worldpop,gpw4,grump1,fang_jawitz,docs}/` (`sbatch/external_download.sh`) -> tract sums `/scratch/alpine/jaju1407/hisdac/external/conus/sums/` |
| results (git) | `results/census_conus/`, `results/cutout/conus/`, `results/dasymetric/conus/<version>/`, `results/validation/conus/<version>/`, `results/validation/conus/external/` |
| job ids | `logs/conus_trial_jobs.txt`, `logs/conus_pilot_jobs.txt`, `logs/conus_v3v4_jobs.txt`, `logs/conus_bui_jobs.txt`, `logs/conus_models_jobs.txt`, `logs/conus_all_jobs.txt`, `logs/conus_ntl_jobs.txt`, `logs/conus_ntlv_jobs.txt`, `logs/conus_external_jobs.txt` |

## 0. Trial: measure time and memory (1960, v1)

What it runs (one chain): county input for 1920/1960/2010 → cutout for 1960 only → water (1960) and distances
(1960) → v1 features (1960) → v1 train (1960) → v1 prediction of **3 strips only** (`--measure 3`: times them and
extrapolates the year; writes no raster, no map). No tract validation. Expected: ~1-2 h in total plus queue.

Preflight + submit (login node; one block; nothing is submitted if an input is missing):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
source sbatch/cluster_env.sh
ok=1
for f in $DATA_ROOT/processed/census/counties_std_2010.gpkg configs/conus_split.csv \
         $HISDAC_DIR/BUI/1960_BUI.tif $HISDAC_DIR/BUA/1960_BUA.tif $HISDAC_DIR/Land_Use/RO/Count_1960_RO.tif \
         $DATA_ROOT/raw/water/gdw/GDW_v1_0_shp/GDW_reservoirs_v1_0.shp \
         $DATA_ROOT/raw/plural/plural_2023/PLURAL_CSV/PLURAL_CSV/place_level_remoteness_all_scaled_across_years.csv; do
    [[ -e $f ]] || { echo "MISSING $f"; ok=0; }
done
n=$(ls $DATA_ROOT/raw/water/jrc_occurrence/occurrence_*.tif | wc -l)
echo "JRC tiles: $n (need 21)"; [[ $n -ge 21 ]] || ok=0
echo "split rows: $(($(wc -l < configs/conus_split.csv) - 1)) (expect 3109)"
if (( ok )); then bash sbatch/submit_conus.sh trial; else echo "NOT SUBMITTED: fix the MISSING inputs above first"; fi
```

Good: no `MISSING` line, `JRC tiles: 21`, `split rows: 3109`, and one line with 7 job ids (also in
`logs/conus_trial_jobs.txt`). If `counties_std_2010.gpkg` is missing, run `Checking_Std_Counties.md` first.

Monitor (login node):

```bash
cd /projects/jaju1407/HPC
squeue -u jaju1407
for j in $(grep -oE '[0-9]{6,}' logs/conus_trial_jobs.txt); do f=$(ls logs/*.$j.out 2>/dev/null); [[ -n $f ]] && { echo "== $f"; tail -n 4 "$f"; }; done
```

Check (each log ends with `DONE` and `== done`):
- `census_conus`: one line per year `1920: {'ok': ..., 'no_value': ...}` (1920: about 55 `no_value`, incl. the 4 polygons without a CSV row), `DONE`
- `grid_cutout`: `window: full`, `window: col_off 0 row_off 0 | 18459 x 11615 cells`, 12 layer lines for 1960 (4 HISDAC + 8 Land_Use),
  `zones 1960: 3109 counties`; a `got 0 cells` warning lists tiny counties (send it); `du -sh` at the end
- `water_frac`: `... of 3358 blocks ... (blocks with study cells), 16 worker process(es)`, `block N/N`,
  `study_uncovered_cells` 0 (no "no JRC coverage" error), QA points Quabbin / Lake Mead 1960 `full_water: ok`
- `place_dist`: five `1960 d_...: N places` lines, QA points Boston / Denver / Ely, `wrote 5 layers for 1960`
- `dasymetric_features`: `strip 5/23 ...` progress, `1960: water mask ...`, `era Y1960: ~3,0xx training rows`;
  `used counties skipped` warnings are allowed (send them)
- `dasymetric_train`: `split ...: 3109 counties, 2487 train / 622 test`, `era Y1960: split: ~2,4xx train rows ...
  ~6xx test rows`, five `fold` lines, `best params`, `CV RMSE ...`, `TEST (scored once, ... test counties): RMSE ...`
- `dasymetric_predict`: `dist_built on the whole window in N s`, three `strip` lines with `features ... s, RF ... s`,
  `MEASURE 1960: ... about N min for pass 1; nothing written`, `DONE (measure only)`

Close the loop (login node, after the last job left `squeue`): records elapsed time and peak memory of every job,
then pushes logs + small results.

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_trial_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_trial_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_trial_seff.txt
cat logs/conus_trial_sacct.txt
git add logs/ results/census_conus results/cutout/conus results/dasymetric/conus
git commit -m "run: CONUS trial (1960) logs + results"
git pull --rebase
git push
```

Then tell Claude; it reads the logs and sets the pilot wall times / cores in `sbatch/submit_conus.sh` (or tells you
to pass e.g. `PREDICT_TIME=12:00:00`).

## 1. Pilot: 1920, 1960, 2010 (v1 and v2)

Only after the trial was reviewed. One chain: county input → cutout (all three years; 1960 is rewritten) → water
and distances → features, train, predict for v1 and v2 (v2 after v1: it compares with v1's test predictions and
2010 map) → tract validation of both (all states, train / test counties reported separately).

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
grep -E '^(version|years|split|block_rows|compare_with):' configs/conus_rf_v1.yaml configs/conus_rf_v2.yaml
ls /projects/jaju1407/data/processed/tract/tracts_{1920,1960,2010}.gpkg
bash sbatch/submit_conus.sh pilot
```

Good: v1 shows `version: Dasy_CONUS_RF_v1`, `split: configs/conus_split.csv`, `block_rows: 512`; v2 shows
`years: [1960, 2010]`, `compare_with: Dasy_CONUS_RF_v1`; the three tract files exist; 14 job ids are printed (also in
`logs/conus_pilot_jobs.txt`). Wall times can be raised without editing anything, e.g.
`PREDICT_TIME=12:00:00 bash sbatch/submit_conus.sh pilot`.

Monitor: as in step 0 with `logs/conus_pilot_jobs.txt`. Check, in addition to step 0:
- `census_conus`: per year `filled from NHGIS ... area NHGIS / 2010 ...` or `not filled ...: no_value` lines for
  Miami-Dade, Shannon, Broomfield, Bedford city, each ending `-> filled_nhgis (within 0.95-1.05: training +
  allocation)` or `-> filled_nhgis_alloc (outside ...: allocation only)`; 2010: no `no_value` left
- `water_frac`: `JRC no data by county (zones 2010): N counties with any; top 20 ...` table
- `dasymetric_train`: `N rows trained on with status ['filled_nhgis']: [...]` and, if any area ratio is outside
  0.95-1.05, `rows with a status outside train_status ... left out of training and test: [...]`
- `water_frac`: `JRC no data in study cells: mean share ... | cells with share > 0.5: N` (decides whether
  `nodata_as_water` is safe inland)
- `dasymetric_predict`: per year `strip k/23 ... ETA ... min`, then `1960 (Y1960): N counties, N cells (N masked) |
  ... | max rel diff ... | bad cells 0`, `1960: N min`, `plot` lines (maps at 1 km), `mass check: ... 0 fail | bad
  cells 0`, `DONE`
- `dasymetric_train` (v2): `Dasy_CONUS_RF_v1 on the same N test rows (its own y): RMSE ...`
- `validate_tract`: `split ...: {'train': 2487, 'test': 622}`, per year `all / train / test` lines for model and
  baseline, `DONE`

Close the loop (login node):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_pilot_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_pilot_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_pilot_seff.txt
du -sh results/validation/conus/* results/dasymetric/conus/*
git add logs/ results/census_conus results/cutout/conus results/dasymetric/conus results/validation/conus
git commit -m "run: CONUS pilot (1920, 1960, 2010; v1 + v2) logs + results"
git pull --rebase
git push
```

`tract_errors_2010.csv` has one row per tract (~73 k rows, ~8 MB); if `du` shows the validation folders above
~50 MB, commit only `metrics_by_year.csv` + `qa_totals.csv` and tell Claude.

## 2. v3 + v4, BUI check, density classes, county maps (2026-10-27)

On the pilot cutout (water and distances of 1960 / 2010 are reused; nothing is recomputed). One submission, 14 jobs:

| Job | Needs | What |
|---|---|---|
| `bui_qa` | nothing | BUI quantiles, cells above 1e7 / 3e7 / 1e8, top 50 cells per year with county -> `results/cutout/conus/bui_quantiles.csv`, `bui_top.csv`; prints the HISDAC README / metadata files (BUI unit). Nothing waits for it: if it fails, the rest still runs |
| `grid_cutout --layers DEM` | nothing | GMTED2010 averaged onto the HISDAC grid (float32) -> cutout `layers/DEM/DEM.tif`; zones and the other layers are kept |
| `validate_tract` v1, v2 | nothing | rerun on the pilot predictions: same metrics + the density classes (`subset` `dens_0_50`, `dens_50_500`, `dens_500_2000`, `dens_2000_plus`, column `area_share`) |
| features, train, predict, validate for v3 and for v4 | DEM | 1960 + 2010; compared with v1 (same split and folds) |
| `county_maps` | v4 predict + validate, v1/v2 validation reruns | 2010, 4 rural counties, v1 / v2 / v4 side by side -> `results/validation/conus/county_maps/` |

Preflight + submit (login node; nothing is submitted if an input is missing):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
source sbatch/cluster_env.sh
C=$HISDAC_SCRATCH/cutouts/conus; D=$HISDAC_SCRATCH/dasymetric/conus
ok=1
for f in $DATA_ROOT/raw/dem/gmted2010/mn75_grd $C/window.json $C/zones/zones_2010.tif          $C/layers/BUI/{1920,1960,2010}_BUI.tif $C/layers/water_frac/{1960,2010}_water_frac.tif          $C/layers/PLACEDIST/d_250k/{1960,2010}_d_250k.tif          $D/Dasy_CONUS_RF_v1/predictions/pop_{1920,1960,2010}.tif $D/Dasy_CONUS_RF_v2/predictions/pop_{1960,2010}.tif          $D/Dasy_CONUS_RF_v1/Y2010/model/oof_predictions.csv $DATA_ROOT/processed/census_conus/counties_2010.gpkg          $DATA_ROOT/processed/tract/tracts_{1920,1960,2010}.gpkg          $DATA_ROOT/raw/plural/plural_2023/PLURAL_SHP/PLURAL_SHP/plural_indices_scaled_across_years_2010.shp; do
    [[ -e $f ]] || { echo "MISSING $f"; ok=0; }
done
grep -E '^(version|years|compare_with):' configs/conus_rf_v3.yaml configs/conus_rf_v4.yaml
grep -n 'name: DEM' configs/conus_study_area.yaml
if (( ok )); then bash sbatch/submit_conus.sh v3v4; else echo "NOT SUBMITTED: fix the MISSING inputs above first"; fi
```

Good: no `MISSING` line; v3 / v4 show `years: [1960, 2010]` and `compare_with: Dasy_CONUS_RF_v1`; one `name: DEM` line;
one line with 14 job ids (also in `logs/conus_v3v4_jobs.txt`). If a scratch file is missing (purged or never written),
send Claude the `MISSING` lines: the pilot chain (section 1) has to be rerun first.

Monitor: as in step 0 with `logs/conus_v3v4_jobs.txt`. Check:
- `bui_qa`: `doc files under /pl/active/...: N` + the printed README text, `tags of .../BUI/...tif`, per year
  `1920: N cells, N with BUI > 0 ... | p50 ... max ... | above caps {...}`, `top 50: N in the 50 most populous
  counties, N elsewhere ...`, a `top cells by county` table, `DONE`
- `grid_cutout` (DEM): `--layers ['DEM']: window matches ...`, `1 to warp onto it`, one line
  `DEM  float64, warped (average) -> float32 ... | min ... max ...` (min about -100 m Death Valley / sea level, max about
  4,300 m), `DONE`
- `dasymetric_features` v3 / v4: `strip 5/23` progress, `feature summary` with `elev` (m) and `slope` (degrees) rows,
  `era Y2010: ~3,1xx training rows`
- `dasymetric_train` v3 / v4: `split ...: 2487 train / 622 test`, `CV RMSE ...`, `TEST ...`, `Dasy_CONUS_RF_v1 on the
  same N test rows ...`
- `dasymetric_predict` v3 / v4: `mass check: ... 0 fail | bad cells 0`, `DONE`
- `validate_tract` (all four): per year `all model all n=...` lines, then `by observed tract density (people/km2),
  MdAPE %` table, `DONE`
- `county_maps`: `metros: N PLURAL places with >= 250000 people in 2010`, per county and version `pop ... | on BUI = 0
  cells ... % | people-weighted km to <place> ...`, four `plot ... county_G..._2010.png` lines, `DONE`

Close the loop (login node, after the last job left `squeue`):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_v3v4_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_v3v4_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_v3v4_seff.txt
cat logs/conus_v3v4_sacct.txt
du -sh results/validation/conus/* results/dasymetric/conus/* results/cutout/conus
git add logs/ results/cutout/conus results/dasymetric/conus results/validation/conus
git commit -m "run: CONUS v3 + v4, BUI check, density classes, county maps (logs + results)"
git pull --rebase
git push
```

## 3. BUI fix, v1_bui + v3_bui (1920, 1960, 2010), county maps (2026-10-27)

On the pilot cutout with the DEM layer of section 2 (water, distances reused). One submission, 11 jobs
(`docs/conus_plan.md`, "BUI fix and v3 base rerun"):

| Job | Needs | What |
|---|---|---|
| `bui_fix` (CONUS) | nothing | BUI > 3e7 sq ft -> median of the 3 x 3 neighbours, every year, in place on `layers/BUI/` (original kept in `layers/BUI_raw/`) -> `results/cutout/conus/bui_fix_summary.csv`, `bui_fixed_{YEAR}.csv` |
| `bui_fix --check` (Massachusetts) | nothing | count only, raw HISDAC BUI over the Massachusetts window -> `results/cutout/massachusetts/bui_check_summary.csv`. Nothing waits for it |
| features, train, predict, validate for v1_bui and for v3_bui | `bui_fix` | 1920 + 1960 + 2010; v1_bui compared with v1, v3_bui with v3 (same split and folds) |
| `county_maps` | both predicts + validations | 2010, the 4 counties, v1_bui / v2 / v3_bui / v4 -> `results/validation/conus/county_maps/` |

Block 1, preflight + submit (login node; nothing is submitted if an input is missing):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
source sbatch/cluster_env.sh
C=$HISDAC_SCRATCH/cutouts/conus
D=$HISDAC_SCRATCH/dasymetric/conus
P=$DATA_ROOT/raw/plural/plural_2023
need=()
need+=($C/window.json $C/zones/zones_{1920,1960,2010}.tif)
need+=($C/layers/BUI/{1920,1960,2010}_BUI.tif $C/layers/BUPL/{1920,1960,2010}_BUPL.tif)
need+=($C/layers/DEM/DEM.tif $C/layers/water_frac/{1920,1960,2010}_water_frac.tif)
need+=($D/Dasy_CONUS_RF_v{1,3}/Y2010/model/oof_predictions.csv)
need+=($D/Dasy_CONUS_RF_v{1,2,3,4}/predictions/pop_2010.tif)
need+=(results/validation/conus/Dasy_CONUS_RF_v{2,4}/tract_errors_2010.csv)
need+=(results/cutout/massachusetts/window.json $HISDAC_DIR/BUI/2010_BUI.tif)
need+=($DATA_ROOT/processed/census_conus/counties_2010.gpkg)
need+=($DATA_ROOT/processed/tract/tracts_{1920,1960,2010}.gpkg)
need+=($P/PLURAL_SHP/PLURAL_SHP/plural_indices_scaled_across_years_2010.shp)
need+=($P/PLURAL_CSV/PLURAL_CSV/place_level_remoteness_all_scaled_across_years.csv)
ok=1
for f in "${need[@]}"; do [[ -e $f ]] || { echo "MISSING $f"; ok=0; }; done
echo "checked ${#need[@]} inputs"
grep -n '^bui_cap' configs/conus_study_area.yaml
grep -c '^bui_cap' configs/study_area.yaml
grep -E '^(version|compare_with):' configs/conus_rf_v1_bui.yaml configs/conus_rf_v3_bui.yaml
ls $C/layers/BUI_raw 2>/dev/null
if (( ok )); then bash sbatch/submit_conus.sh bui; else echo "NOT SUBMITTED: fix the MISSING inputs above first"; fi
echo "== end of block 1"
```

Good: no `MISSING` line, `checked 30 inputs`, one `bui_cap: {max: 3.0e+7, ...}` line, `0` (Massachusetts has no cap),
the two versions with `compare_with: Dasy_CONUS_RF_v1` / `Dasy_CONUS_RF_v3`, no `BUI_raw` listing (first run), then
one line `bui_fix N | ma_check N | v1_bui features N train N predict N validate N | v3_bui ... | county_maps N`
(11 ids, also in `logs/conus_bui_jobs.txt`) and `== end of block 1`. If `== end of block 1` is missing, the paste was
cut: run `cat logs/conus_bui_jobs.txt` and `squeue -u $USER` before pasting again (never submit twice).

Block 2, monitor:

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
for j in $(grep -oE '[0-9]{6,}' logs/conus_bui_jobs.txt); do f=$(ls logs/*.$j.out 2>/dev/null); [[ -n $f ]] && { echo "== $f"; tail -n 3 "$f"; }; done
echo "== end of block 2"
```

Good: the last lines of the started jobs (`== done ...` when finished) and `== end of block 2`. Check in the logs:
- `bui_fix` (CONUS): per year `moved .../layers/BUI/{YEAR}_BUI.tif -> .../BUI_raw/...` (first run only), then
  `{YEAR}: N cells above 3e+07 ...` with N = 10 / 119 / 298 (1920 / 1960 / 2010, as `bui_qa`), `max ... -> ...` at
  most 3e+07, a `largest` table, `summary`, `DONE`
- `bui_fix --check` (Massachusetts): `check only, nothing written` per year (22 years; a warning for a year without
  a raw file), `years with cells above the cap: [...]`, `DONE`
- features / train / predict / validate: as in section 2; train v1_bui `Dasy_CONUS_RF_v1 (its saved out-of-fold
  predictions ...)` for every year; v3_bui the same for 1960 / 2010 and `compare_with Dasy_CONUS_RF_v3 skipped` for 1920
- `county_maps`: `shapefile CRS ... -> cutout CRS ESRI:102039`, `metros: N PLURAL places ...`, four `plot ...` lines, `DONE`

Block 3, close the loop (after the last job left `squeue`):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_bui_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_bui_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_bui_seff.txt
cat logs/conus_bui_sacct.txt
du -sh results/validation/conus/* results/dasymetric/conus/* results/cutout/*
git add logs/ results/cutout results/dasymetric/conus results/validation/conus
git commit -m "run: CONUS BUI fix, v1_bui + v3_bui (1920/1960/2010), county maps (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3"
```

Good: `sacct` shows `COMPLETED` for every job, `git push` ends with `main -> main`, the last commit is the
`run: CONUS BUI fix ...` one, then `== end of block 3`.

## 4. Model family: RF / LightGBM / XGBoost / CatBoost, 60 candidates each (2026-10-27)

On the BUI-fixed cutout with v3_bui's features (`docs/conus_plan.md`, "Model family"). First the env update
(xgboost, catboost), then one submission of 16 jobs:

| Job | Needs | What |
|---|---|---|
| `test_env_hisdac` | nothing | env check incl. LightGBM / XGBoost / CatBoost search, pickle, SHAP. Every other job waits for it |
| `validate_tract` v3_bui | env check | rerun with `--gap-share 0.05`: parts `no_gap` / `gap` (20-candidate reference) |
| train, predict, validate for RF / LGBM / XGB / CAT n60 | env check | 1920 + 1960 + 2010; features copied from v3_bui at submit time; compared with v3_bui (same folds, checked) |
| `compare_models` | the 5 validations | `results/validation/conus/model_comparison.csv` + a summary per year in the log |
| `county_maps` | the 4 predicts + validations | 2010, the 4 counties, the four n60 models -> `results/validation/conus/county_maps/` |

Block 0, env update (login node, then the compile node; about 5-15 min):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
sinteractive --partition=acompile --qos=compile --ntasks=4 --time=01:00:00
```

Then, inside `sinteractive` (the prompt shows a compute node):

```bash
export USER=jaju1407
export TMPDIR=/scratch/alpine/jaju1407/tmp
mkdir -p "$TMPDIR"
eval "$(/projects/jaju1407/software/miniforge3/bin/conda shell.bash hook)"
cd /projects/jaju1407/HPC/envs/hisdac
conda env update -f environment.yml -p /projects/jaju1407/software/envs/hisdac --prune
conda activate /projects/jaju1407/software/envs/hisdac
python -c "import numpy as np, catboost, xgboost, lightgbm, shap, sklearn; from sklearn.model_selection import RandomizedSearchCV as R; X = np.random.rand(60, 3); R(catboost.CatBoostRegressor(verbose=0, allow_writing_files=False, thread_count=1), {'depth': [2, 3]}, n_iter=2, cv=2).fit(X, X[:, 0]); print('ENV UPDATED | xgboost', xgboost.__version__, '| catboost', catboost.__version__, '| lightgbm', lightgbm.__version__, '| shap', shap.__version__, '| sklearn', sklearn.__version__)"
cd /projects/jaju1407/HPC
echo "== end of block 0"
exit
```

Good: `conda env update` ends without an error, then one line `ENV UPDATED | xgboost 3.x | catboost 1.2.8 or later
| ...`, `== end of block 0`, and `exit` returns to the login node. If the `python -c` line prints a traceback, stop
and send it to Claude (do not run block 1).

Block 1, preflight + submit (login node; nothing is copied or submitted if an input is missing or the env lacks a
package):

```bash
cd /projects/jaju1407/HPC
git log --oneline -1
source sbatch/cluster_env.sh
C=$HISDAC_SCRATCH/cutouts/conus
D=$HISDAC_SCRATCH/dasymetric/conus
V=$D/Dasy_CONUS_RF_v3_bui
P=$DATA_ROOT/raw/plural/plural_2023
need=()
need+=($V/Y{1920,1960,2010}/features/county_features.csv)
need+=($V/Y{1920,1960,2010}/model/oof_predictions.csv $V/Y{1920,1960,2010}/model/test_predictions.csv)
need+=($V/predictions/pop_{1920,1960,2010}.tif $V/qa/reallocation_qa.csv)
need+=($C/zones/zones_{1920,1960,2010}.tif $C/layers/BUI/{1920,1960,2010}_BUI.tif)
need+=($C/layers/DEM/DEM.tif $C/layers/water_frac/{1920,1960,2010}_water_frac.tif)
need+=($DATA_ROOT/processed/tract/tracts_{1920,1960,2010}.gpkg)
need+=($DATA_ROOT/processed/census_conus/counties_2010.gpkg)
need+=($P/PLURAL_SHP/PLURAL_SHP/plural_indices_scaled_across_years_2010.shp)
need+=($P/PLURAL_CSV/PLURAL_CSV/place_level_remoteness_all_scaled_across_years.csv)
ok=1
for f in "${need[@]}"; do [[ -e $f ]] || { echo "MISSING $f"; ok=0; }; done
echo "checked ${#need[@]} inputs"
$ENVS/hisdac/bin/python -c "import xgboost, catboost, lightgbm; print('env ok | catboost', catboost.__version__)" || ok=0
grep -E '^(version|model|compare_with):|n_iter' configs/conus_{rf,lgbm,xgb,cat}_v3_n60.yaml
if (( ok )); then bash sbatch/submit_conus.sh models; else echo "NOT SUBMITTED: fix the MISSING inputs / env above first"; fi
echo "== end of block 1"
```

Good: no `MISSING` line, `checked 29 inputs`, `env ok | catboost 1.2.8` (or later), per config `version`, `model`
(rf / lgbm / xgb / catboost), `compare_with: Dasy_CONUS_RF_v3_bui`, `n_iter: 60`, then `copied Dasy_CONUS_RF_v3_bui
features ...`, one line `env_check N | validate Dasy_CONUS_RF_v3_bui N | rf train N predict N validate N | lgbm ...
| xgb ... | cat ... | compare_models N | county_maps N` (16 ids, also in `logs/conus_models_jobs.txt`) and
`== end of block 1`. If `== end of block 1` is missing, the paste was cut: run `cat logs/conus_models_jobs.txt` and
`squeue -u $USER` before pasting again (never submit twice).

Block 2, monitor:

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
for j in $(grep -oE '[0-9]{6,}' logs/conus_models_jobs.txt); do f=$(ls logs/*.$j.out 2>/dev/null); [[ -n $f ]] && { echo "== $f"; tail -n 3 "$f"; }; done
echo "== end of block 2"
```

Good: the last lines of the started jobs (`== done ...` when finished) and `== end of block 2`. Check in the logs:
- `test_env_hisdac`: `lightgbm ok: search ...`, `xgboost ok: search ...`, `catboost ok: search ...` (each `top x0`),
  `ENV OK`. If it fails, every other job stays `(DependencyNeverSatisfied)`: `scancel` them and send the log
- `dasymetric_train` (each model, per era): `model <name> | search 60 of continuous candidates | 5 folds`, the
  `search space` line, `best params {...} (search N s)`, `CV RMSE ...`, `TEST ...`, `Dasy_CONUS_RF_v3_bui (its saved
  out-of-fold predictions, same folds ...)`, `DONE`
- `dasymetric_predict`: `mass check: ... 0 fail | bad cells 0`, `DONE`
- `validate_tract` (5): per year `BUI gap counties (floor area per person < 5 % of the median ...): 533 / 479 / 416
  of ...` (1920 / 1960 / 2010), `N evaluated tracts in N gap counties`, `DONE`
- `compare_models`: one table per year (5 versions), `chosen hyperparameters`, `wrote ... model_comparison.csv`,
  `DONE`
- `county_maps`: four `plot ...` lines, `DONE`

Block 3, close the loop (after the last job left `squeue`):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_models_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_models_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_models_seff.txt
cat logs/conus_models_sacct.txt
du -sh results/validation/conus/* results/dasymetric/conus/*
git add logs/ results/dasymetric/conus results/validation/conus
git commit -m "run: CONUS model family (RF/LGBM/XGB/CAT n60), v3_bui gap validation, comparison (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3"
```

Good: `sacct` shows `COMPLETED` for all 16 jobs, `git push` ends with `main -> main`, the last commit is the
`run: CONUS model family ...` one, then `== end of block 3`.

## 5. All census years 1900-2010: Dasy_CONUS_RF_v3_all (2026-10-27)

The CONUS base (RF, v3 features, 60 candidates; `docs/conus_plan.md`, "All census years") for the 12 census years of
Stefan's CSV, one era per year. Everything runs as batch jobs; **no step needs a compute node** (no env change: the
hisdac env of section 4 has everything). One submission of 9 jobs, each waiting for the one before (bui_fix and
water_frac side by side):

| Job | What | Estimate (from the 3-year runs) |
|---|---|---|
| `census_conus` | all 12 years (1920 / 1960 / 2010 rewritten the same) | < 5 min |
| `grid_cutout --years <9 new>` | 1900, 1910, 1930, 1940, 1950, 1970, 1980, 1990, 2000: BUI, BUPL, BUPR, BUA, Land_Use (1940+ only), zones; DEM kept; `cutout_qa.csv` keeps the old years' rows | ~10 min |
| `bui_fix --years <9 new>` | BUI cap on the new years (`bui_fixed_{YEAR}.csv`; the summary keeps the old rows); the fixed 1920 / 1960 / 2010 are not touched | ~2 min |
| `water_frac` | all 12 yearly layers (GDW completion years), so the QA points (1920 / 1960 / 2010) and one QA file stay as before; the 3 old layers come out the same | ~30-45 min |
| features, train, predict | 12 eras; train = 12 searches of 60 candidates | ~15 min, ~1.5-2 h, ~1 h |
| `validate_tract` | 1910-2010 (no tracts in 1900), split parts, density classes, `--gap-share 0.05`, areal weighting | ~20-30 min |
| `compare_models` (summary) | `results/validation/conus/Dasy_CONUS_RF_v3_all/summary_by_year.csv` + `mdape_by_year.png`; repro check against `Dasy_CONUS_RF_v3_n60` | < 1 min |

Block 0, preflight + submit (login node; nothing is submitted if an input is missing or the env fails):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
source sbatch/cluster_env.sh
C=$HISDAC_SCRATCH/cutouts/conus
D=$HISDAC_SCRATCH/dasymetric/conus
N=$D/Dasy_CONUS_RF_v3_n60
NEW="1900 1910 1930 1940 1950 1970 1980 1990 2000"
need=()
for y in 1900 1910 1920 1930 1940 1950 1960 1970 1980 1990 2000 2010; do need+=($DATA_ROOT/processed/census/counties_$y.gpkg); done
need+=($DATA_ROOT/processed/census/counties_std_2010.gpkg $DATA_ROOT/processed/census/counties_2020.gpkg)
for y in $NEW; do for n in BUI BUPL BUPR BUA; do need+=($HISDAC_DIR/$n/${y}_$n.tif); done; done
for y in 1940 1950 1970 1980 1990 2000; do for c in A C GV I RC RI RO VL; do need+=($HISDAC_DIR/Land_Use/$c/Count_${y}_$c.tif); done; done
need+=($C/window.json $C/layers/DEM/DEM.tif $C/layers/BUI_raw/{1920,1960,2010}_BUI.tif)
need+=($N/Y{1920,1960,2010}/model/oof_predictions.csv $N/Y{1920,1960,2010}/model/test_predictions.csv)
need+=(results/validation/conus/Dasy_CONUS_RF_v3_n60/metrics_by_year.csv)
for y in 1910 1920 1930 1940 1950 1960 1970 1980 1990 2000 2010; do need+=($DATA_ROOT/processed/tract/tracts_$y.gpkg); done
need+=($DATA_ROOT/raw/water/jrc_occurrence $DATA_ROOT/raw/water/gdw/GDW_v1_0_shp/GDW_reservoirs_v1_0.shp)
ok=1
for f in "${need[@]}"; do [[ -e $f ]] || { echo "MISSING $f"; ok=0; }; done
echo "checked ${#need[@]} inputs"
per=$(du -cb $C/layers/*/1960_*.tif $C/layers/Land_Use/*/1960_*.tif $C/zones/zones_1960.* | tail -1 | cut -f1)
echo "cutout: 1960 files $((per / 1000000)) MB -> 9 new years ~$((9 * per / 1000000)) MB"
v=$(du -sb $N | cut -f1)
echo "Dasy_CONUS_RF_v3_n60 (3 years) $((v / 1000000)) MB -> Dasy_CONUS_RF_v3_all (12 years) ~$((4 * v / 1000000)) MB"
r=$(du -cb results/validation/conus/Dasy_CONUS_RF_v3_n60 results/dasymetric/conus/Dasy_CONUS_RF_v3_n60 | tail -1 | cut -f1)
echo "results in git (3 years) $((r / 1000000)) MB -> 12 years ~$((4 * r / 1000000)) MB"
df -h $HISDAC_SCRATCH | tail -1
curc-quota 2>/dev/null | grep -iE "scratch|projects" || true
$ENVS/hisdac/bin/python -c "import sklearn, rasterio, geopandas, shap; print('env ok | sklearn', sklearn.__version__)" || ok=0
grep -E '^(version|compare_with):|^years:' configs/conus_rf_v3_all.yaml configs/conus_study_area.yaml
if (( ok )); then bash sbatch/submit_conus.sh all; else echo "NOT SUBMITTED: fix the MISSING inputs / env above first"; fi
echo "== end of block 0"
```

Good: no `MISSING` line, `checked 123 inputs`, the size lines (cutout ~9 x the 1960 files, v3_all ~4 x v3_n60; the
scratch `df` / `curc-quota` line must show far more free space than their sum), `env ok | sklearn ...`, the
`version` / `years` / `compare_with` lines (`Dasy_CONUS_RF_v3_all`, `{start: 1900, stop: 2010, step: 10}` in both
files, `Dasy_CONUS_RF_v3_n60`), then one line `census_conus N | grid_cutout N | bui_fix N | water_frac N | features N
| train N | predict N | validate N | summary N` (9 ids, also in `logs/conus_all_jobs.txt`) and `== end of block 0`.
If `== end of block 0` is missing, the paste was cut: run `cat logs/conus_all_jobs.txt; squeue -u $USER` before
pasting again (never submit twice).

If a `counties_{YEAR}.gpkg` of `processed/census` is MISSING (NHGIS nominal counties, made for 1810-2020 on
2026-09-29, job 33163853): `conus_counties.py` needs it in every year, because 4 of the 2010 polygons have no CSV row
(Broomfield CO, Miami-Dade FL, Shannon SD, Bedford city VA; 1960: 0.94 M people, 0.5 %; 1920: 45 k) and are filled
from it; without the file the job stops. Do not go on without the fill: rebuild the file (about 5 min,
`sbatch sbatch/census_prepare.sh --years <YEAR>`, `docs/runbooks/Preparing_Census.md`), then rerun block 0.

Block 1, monitor:

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
for j in $(grep -oE '[0-9]{6,}' logs/conus_all_jobs.txt); do f=$(ls logs/*.$j.out 2>/dev/null); [[ -n $f ]] && { echo "== $f"; tail -n 3 "$f"; }; done
echo "== end of block 1"
```

Good: the last lines of the started jobs (`== done ...` when finished) and `== end of block 1`. Check in the logs:
- `census_conus`: 12 years, `filled from NHGIS` lines for the 4 polygons, `DONE`
- `grid_cutout`: `DEM kept (static, already in the cutout ...)`, 9 years of BUI / BUPL / BUPR / BUA, Land_Use for
  1940, 1950, 1970-2000, `zones` for the 9 years, `DONE`
- `bui_fix`: the 9 new years, `years with cells above the cap: [...]`, `DONE`
- `water_frac`: `yearly layers [1900, ..., 2010]`, the 6 QA points `ok`, `wrote 12 yearly layers`, `DONE`
- `dasymetric_features`: 12 eras, `DONE`
- `dasymetric_train`: per era `search 60 of continuous candidates`, `best params`, `CV RMSE`, `TEST`; Y1920 / Y1960
  / Y2010 also `Dasy_CONUS_RF_v3_n60 (its saved out-of-fold predictions, same folds ...)`, the others `compare_with
  Dasy_CONUS_RF_v3_n60 has no era ...`; `DONE`
- `dasymetric_predict`: `mass check by year` (12 rows, `fail` 0), `mass check: ... 0 fail | bad cells 0`, `DONE`
- `validate_tract`: 11 years (1910-2010), `BUI gap counties ...` per year, `DONE`
- `compare_models` (summary): `repro 1920 / 1960 / 2010 vs Dasy_CONUS_RF_v3_n60: ... -> SAME`, one table per year,
  `mass check ...: 0 county-years fail`, `wrote .../mdape_by_year.png`, `DONE`

Block 2, close the loop (after the last job left `squeue`):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_all_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_all_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_all_seff.txt
cat logs/conus_all_sacct.txt
du -sh results/census_conus results/cutout/conus results/dasymetric/conus/Dasy_CONUS_RF_v3_all results/validation/conus/Dasy_CONUS_RF_v3_all
git add logs/ results/census_conus results/cutout/conus results/dasymetric/conus/Dasy_CONUS_RF_v3_all results/validation/conus/Dasy_CONUS_RF_v3_all
git commit -m "run: CONUS RF v3 all census years 1900-2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 2"
```

Good: `sacct` shows `COMPLETED` for all 9 jobs, `git push` ends with `main -> main`, the last commit is the `run: CONUS
RF v3 all census years ...` one, then `== end of block 2`.

## 6. Night lights test: Dasy_CONUS_RF_v3_ntl, 2000 / 2010 (2026-10-28)

`Dasy_CONUS_RF_v3_all` + `ntl` for 2000 and 2010 (`docs/conus_plan.md`, "NTL test"): does night light improve the
tract allocation on ~2,500 counties (Massachusetts dropped it on 14)? Same model, 60 candidates, split, folds,
statuses, water mask and strips as v3_all; compared with it on the same CV / TEST rows and tracts. No env change, no
compute node. One submission of 8 jobs:

| Job | What | Estimate (from v3_all, 12 years) |
|---|---|---|
| `grid_cutout --layers NTL` | `layers/NTL/{2000,2010}_NTL.tif` in the existing cutout (Harmonized DN, nearest, int16); nothing else re-cut | ~10 min |
| `ntl_qa` | DN range, Boston box (the old DN >= 60 rule: a 2010 failure is a known rule artifact), NTL-BUI Spearman, lights outside the counties, glow at the coast / border, top counties; **nothing waits for it** | ~10 min |
| features, train, predict | 2 eras (Y2000, Y2010) with 9 features; train = 2 searches of 60 candidates | ~5 min, ~20-30 min, ~10 min |
| `validate_tract` | 2000 / 2010, split parts, density classes, `--gap-share 0.05` | ~5 min |
| `compare_models` | `results/validation/conus/ntl_comparison.csv`: v3_all vs v3_ntl, 2000 / 2010, + ntl rank (permutation, SHAP) | < 1 min |
| `county_maps` | 2010, Chelan WA / Reno KS / Fremont CO / Macoupin IL, v3_all vs v3_ntl -> `results/validation/conus/county_maps_ntl/` (+ `county_maps.csv`: share of people on BUI = 0 cells) | ~5 min |

Block 0, preflight + submit (login node; `submit_conus.sh ntl` checks every input again and submits nothing if one
is missing):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
source sbatch/cluster_env.sh
ls -l /projects/jaju1407/data/raw/ntl/Harmonized_DN_NTL_{2000,2010}_*.tif
C=$HISDAC_SCRATCH/cutouts/conus
A=$HISDAC_SCRATCH/dasymetric/conus/Dasy_CONUS_RF_v3_all
ls $C/layers/NTL 2>/dev/null && echo "NOTE: layers/NTL exists already (it will be rewritten the same)"
ls -d $A/Y2000/model $A/Y2010/model $A/predictions/pop_2010.tif
df -h $HISDAC_SCRATCH | tail -1
$ENVS/hisdac/bin/python -c "import sklearn, rasterio, shap; print('env ok | sklearn', sklearn.__version__)"
grep -E '^(version|compare_with|years):' configs/conus_rf_v3_ntl.yaml
grep -n 'name: NTL' configs/conus_study_area.yaml
bash sbatch/submit_conus.sh ntl
echo "== end of block 0"
```

Good: one `Harmonized_DN_NTL_2000_*.tif` and one `..._2010_*.tif`, the three v3_all paths listed, `env ok | sklearn
...`, `version: Dasy_CONUS_RF_v3_ntl`, `years: [2000, 2010]`, `compare_with: Dasy_CONUS_RF_v3_all`, the `name: NTL`
line, then one line `ntl_cutout N | ntl_qa N | features N | train N | predict N | validate N | compare N |
county_maps N` (8 ids, also in `logs/conus_ntl_jobs.txt`) and `== end of block 0`. A `MISSING ...` list + `ERROR:
nothing submitted` means an input is gone (scratch purge?): send it to Claude. If `== end of block 0` is missing, the
paste was cut: run `cat logs/conus_ntl_jobs.txt; squeue -u $USER` before pasting again (never submit twice).

Block 1, monitor:

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
for j in $(grep -oE '[0-9]{6,}' logs/conus_ntl_jobs.txt); do f=$(ls logs/*.$j.out 2>/dev/null); [[ -n $f ]] && { echo "== $f"; tail -n 3 "$f"; }; done
echo "== end of block 1"
```

Good: the last lines of the started jobs (`== done ...` when finished) and `== end of block 1`. Check in the logs:
- `grid_cutout`: `--layers ['NTL']: window matches ...`, two `NTL` lines (`warped (nearest)`, min 0, max <= 63), `DONE`
- `ntl_qa`: per year `DN 0..63`, `Spearman ntl~bui`, an `edges:` line and the top counties; `wrote .../ntl_glow_counties.csv`.
  It may end with `ERROR: NTL QA failed: 2010: no cell with DN >= 60 in the box` (the Massachusetts rule artifact):
  expected, nothing waits for it
- `dasymetric_features`: eras Y2000, Y2010 with `ntl` in the feature list, `DONE`
- `dasymetric_train`: per era `search 60 of continuous candidates`, the permutation / SHAP tables (ntl's place),
  `Dasy_CONUS_RF_v3_all (its saved out-of-fold predictions, same folds ...)`, `TEST`, `DONE`
- `dasymetric_predict`: `mass check ... 0 fail`, `DONE`
- `validate_tract`: 2000 / 2010, `BUI gap counties ...`, `DONE`
- `compare_models`: one table per year (v3_all and v3_ntl), `rank of ntl ...`, `wrote .../ntl_comparison.csv`, `DONE`
- `county_maps`: 4 PNGs + `county_maps.csv` in `county_maps_ntl/`, `DONE`

Block 2, close the loop (after the last job left `squeue`):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_ntl_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_ntl_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_ntl_seff.txt
cat logs/conus_ntl_sacct.txt
du -sh results/cutout/conus results/dasymetric/conus/Dasy_CONUS_RF_v3_ntl results/validation/conus/Dasy_CONUS_RF_v3_ntl results/validation/conus/county_maps_ntl
git add logs/ results/cutout/conus results/dasymetric/conus/Dasy_CONUS_RF_v3_ntl results/validation/conus/Dasy_CONUS_RF_v3_ntl results/validation/conus/ntl_comparison.csv results/validation/conus/county_maps_ntl
git commit -m "run: CONUS RF v3 + night lights 2000/2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 2"
```

Good: `sacct` shows `COMPLETED` for 7 jobs (`ntl_qa` may be `FAILED` on the DN >= 60 rule: fine, its CSVs are
copied anyway), `git push` ends with `main -> main`, the last commit is the `run: CONUS RF v3 + night lights ...`
one, then `== end of block 2`.

## 7. VIIRS-like night lights: Dasy_CONUS_RF_v3_ntlv, 2000 / 2010 (2026-10-28)

The DMSP `ntl` of section 6 halved the tract error in BUI gap counties but raised it elsewhere (glow on empty land;
`docs/conus_plan.md`, "NTL test result"). Same test with the VIIRS-like NTL of Chen et al. (2021, Version1, 15
arc-seconds, radiance; `docs/data_sources.md`): `Dasy_CONUS_RF_v3_ntlv` = v3_ntl with `ntlv` instead of `ntl`,
compared with v3_all and v3_ntl (`docs/conus_plan.md`, "VIIRS-like NTL test"). No env change.

| Job | What | Estimate (from section 6) |
|---|---|---|
| `ntlv_download.sh` (login node, not a job) | Dataverse API -> file ids + md5 -> `2000_Version1.zip`, `2010_Version1.zip` (59 + 79 MB) -> `viirs_like/v1/{2000,2010}/` | a few min |
| `ntlv_check` (`sbatch --wait`) | CRS, cell size, value range, nodata, sea mask (sample points), coverage of the CONUS window -> `results/cutout/conus/ntlv_check.csv` | ~2 min |
| `grid_cutout --layers NTLV` | `layers/NTLV/{2000,2010}_NTLV.tif` (float32, nearest; sea mask -> 0, counted inside the counties); nothing else re-cut | ~5 min |
| `ntl_qa --layer NTL NTLV` | both layers side by side: range, box (DMSP: DN >= 60 rule, may fail again; VIIRS-like: p99 of lit cells, warning only), Spearman, edge / interior lit share and glow of BUI = 0 cells (`ntl_edges_compare.csv`); **nothing waits for it** | ~5 min |
| features, train, predict | 2 eras (Y2000, Y2010), 9 features, 2 x 60 candidates | ~6, ~20, ~11 min |
| `validate_tract` | 2000 / 2010, split parts, density classes, `--gap-share 0.05` | ~7 min |
| `compare_models` | `results/validation/conus/ntl_viirs_comparison.csv`: v3_all / v3_ntl / v3_ntlv, 2000 / 2010, tract MdAPE gap / no_gap / density classes, rank of ntl and ntlv | < 1 min |
| `county_maps` | 2010, Chelan WA, Reno KS, Fremont CO, Macoupin IL (BUI gap), DuPage IL (BUI gap); v3_all / v3_ntl / v3_ntlv -> `results/validation/conus/county_maps_ntlv/` (+ `county_maps.csv`: share of people on BUI = 0 cells) | ~3 min |

Block 0, download + check (login node; the check is a small job, `--wait` returns when it ends):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/ntlv_download.sh
ls -l /projects/jaju1407/data/raw/ntl/viirs_like/v1/2000 /projects/jaju1407/data/raw/ntl/viirs_like/v1/2010
sbatch --wait sbatch/ntlv_check.sh; echo "ntlv_check exit code $?"
f=$(ls -t logs/ntlv_check.*.out | head -1); echo "== $f"; tail -n 32 "$f"
echo "== end of block 0"
```

Good: `Dataverse API reached: dataset version ... | license CC0 1.0`, `2000_Version1.zip: md5 ok` and the same for
2010, one `.tif` per year folder (no `WARNING`), `ntlv_check exit code 0`, and in the check log per year `EPSG:4326 |
cell 0.004167 deg = 15.00 arc-sec`, `covers the window: True`, the window box counts, the sample points (sea / lake:
`nodata` or `0`, cities: large values), `DONE`, then `== end of block 0`. A nonzero exit code or an `ERROR` line:
send the output to Claude and do not go on to block 1.

If the download fails (`curl: (6)`, `(7)`, `(28)`, or `ERROR: ... md5`), get the two files on the laptop instead:
open https://doi.org/10.7910/DVN/YGIVCD, folder `Version1`, download `2000_Version1.zip` and `2010_Version1.zip`.
Upload them to `/projects/jaju1407/data/raw/ntl/viirs_like/v1/` with the OnDemand Files app
(https://ondemand.rc.colorado.edu -> Files -> Upload), or from the laptop's PowerShell through the data-transfer node:

```powershell
scp $HOME\Downloads\2000_Version1.zip $HOME\Downloads\2010_Version1.zip jaju1407@dtn.rc.colorado.edu:/projects/jaju1407/data/raw/ntl/viirs_like/v1/
```

Good: both files listed at 100 %. Then run block 0 again: the script finds the zips, checks their md5 and only unpacks.

Block 1, preflight + submit (login node; `submit_conus.sh ntlv` checks every input again and submits nothing if one
is missing):

```bash
cd /projects/jaju1407/HPC
source sbatch/cluster_env.sh
C=$HISDAC_SCRATCH/cutouts/conus
D=$HISDAC_SCRATCH/dasymetric/conus
ls $C/layers/NTLV 2>/dev/null && echo "NOTE: layers/NTLV exists already (it will be rewritten the same)"
ls -d $C/layers/NTL/2000_NTL.tif $C/layers/NTL/2010_NTL.tif $D/Dasy_CONUS_RF_v3_all/predictions/pop_2010.tif $D/Dasy_CONUS_RF_v3_ntl/predictions/pop_2010.tif
cut -d, -f1,3,6,7,9,14 results/cutout/conus/ntlv_check.csv
df -h $HISDAC_SCRATCH | tail -1
grep -E '^(version|compare_with|years):' configs/conus_rf_v3_ntlv.yaml
grep -n 'name: NTLV' configs/conus_study_area.yaml
bash sbatch/submit_conus.sh ntlv
echo "== end of block 1"
```

Good: the four paths listed, the check table (`year,crs,dtype,nodata,cell_arcsec,covers_window` with `EPSG:4326`,
`15.0`, `True` for 2000 and 2010), `version: Dasy_CONUS_RF_v3_ntlv`, `years: [2000, 2010]`, `compare_with:
Dasy_CONUS_RF_v3_all`, the `name: NTLV` line, then one line `ntlv_cutout N | ntl_qa N | features N | train N |
predict N | validate N | compare N | county_maps N` (8 ids, also in `logs/conus_ntlv_jobs.txt`) and `== end of block
1`. A `MISSING ...` list + `ERROR: nothing submitted` means an input is gone (scratch purge?) or block 0 did not
finish: send it to Claude. If `== end of block 1` is missing, the paste was cut: run `cat logs/conus_ntlv_jobs.txt;
squeue -u $USER` before pasting again (never submit twice).

Block 2, monitor:

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
for j in $(grep -oE '[0-9]{6,}' logs/conus_ntlv_jobs.txt); do f=$(ls logs/*.$j.out 2>/dev/null); [[ -n $f ]] && { echo "== $f"; tail -n 3 "$f"; }; done
echo "== end of block 2"
```

Good: the last lines of the started jobs (`== done ...` when finished) and `== end of block 2`. Check in the logs:
- `grid_cutout`: `--layers ['NTLV']: window matches ...`, per year `nodata_to 0: N nodata cells set to 0 (M of them
  inside the ... zones)` (only when the sea is stored as nodata) and an `NTLV` line (`warped (nearest)`, min >= 0), `DONE`
- `ntl_qa`: per layer and year the range, box and `edges` lines, the `edges side by side` table, `wrote
  .../ntl_edges_compare.csv`. It may end with `ERROR: NTL QA failed: NTL 2010: no cell with DN >= 60 in the box` (the
  known DMSP rule artifact): expected; any `NTLV ...` line in that error is not
- `dasymetric_features`: eras Y2000, Y2010 with `ntlv` in the feature list, `DONE`
- `dasymetric_train`: per era `search 60 of continuous candidates`, the permutation / SHAP tables (ntlv's place),
  `Dasy_CONUS_RF_v3_all (its saved out-of-fold predictions, same folds ...)`, `TEST`, `DONE`
- `dasymetric_predict`: `mass check ... 0 fail`, `DONE`
- `validate_tract`: 2000 / 2010, `BUI gap counties ...`, `DONE`
- `compare_models`: one table per year (v3_all, v3_ntl, v3_ntlv), `tract MdAPE (%) by part`, `rank of ntl ...`,
  `rank of ntlv ...`, `wrote .../ntl_viirs_comparison.csv`, `DONE`
- `county_maps`: 5 PNGs + `county_maps.csv` in `county_maps_ntlv/`, `DONE`

Block 3, close the loop (after the last job left `squeue`):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_ntlv_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_ntlv_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_ntlv_seff.txt
cat logs/conus_ntlv_sacct.txt
du -sh results/cutout/conus results/dasymetric/conus/Dasy_CONUS_RF_v3_ntlv results/validation/conus/Dasy_CONUS_RF_v3_ntlv results/validation/conus/county_maps_ntlv
git add logs/ results/cutout/conus results/dasymetric/conus/Dasy_CONUS_RF_v3_ntlv results/validation/conus/Dasy_CONUS_RF_v3_ntlv results/validation/conus/ntl_viirs_comparison.csv results/validation/conus/county_maps_ntlv
git commit -m "run: CONUS RF v3 + VIIRS-like night lights 2000/2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3"
```

Good: `sacct` shows `COMPLETED` for 7 jobs (`ntl_qa` may be `FAILED` on the DMSP DN >= 60 rule only: fine, its CSVs
are copied anyway), `git push` ends with `main -> main`, the last commit is the `run: CONUS RF v3 + VIIRS-like ...`
one, then `== end of block 3`.

## 8. External gridded population products vs v5.4 on the same tracts (2026-10-28)

How good is v5.4 (= `Dasy_CONUS_RF_v3_all`) next to published population grids, on the same tracts with the same
metrics (`docs/conus_plan.md`, "External comparison"; request `docs/handoff/external_grids_request.md`)? Products and
years: `configs/external_grids.yaml`; sources, licenses and each product's US input unit: `docs/data_sources.md`. The
products are summed per tract in their own CRS (exactextract, no reprojection or resampling of the rasters); v5.4 and
areal weighting are taken from `tract_errors_{YEAR}.csv` on the same tracts. Env change: `exactextract`, `py7zr`,
`openpyxl` (block 1a).

| Step | Where | What | Estimate |
|---|---|---|---|
| env update | `sinteractive` (acompile) | three packages added to `envs/hisdac/environment.yml` | 5-15 min |
| `.netrc` (once, optional) | login node | NASA Earthdata login for GPW v4.11 and GRUMP v1; without it both are skipped | 1 min |
| `external_download.sh` | login node, not a job | GHS-POP 4 x 4.2-5.1 GB, WorldPop 2 x 4.0 GB (size checked), Fang & Jawitz 602 MB (md5) + unpack, GPW 2 x 405 MB + GRUMP 2 x ~280 MB (zip checked) + GPW / GRUMP documents -> `$DATA_ROOT/raw/external/` (~27 GB) | 20-90 min (network) |
| inventory | login node | per product and year: the file found, CRS, cell size, nodata, bounds; USA rows of the GPWv4 country summary -> `results/validation/conus/external/external_inventory.csv` | seconds |
| `extract` x product | jobs, no dependency | tract sums per year -> `$HISDAC_SCRATCH/external/conus/sums/<product>_<year>.csv` | GHS-POP / WorldPop: unknown (100 m, 46-72k tracts per year; 16 cores, 6 h / 4 h wall); 1 km products: minutes |
| `evaluate` | after all extract jobs (`afterany`) | `external_comparison.csv` (product x year x method) + `external_mdape_by_year.png`; a product without sums is a `missing` row | minutes |

Block 1a, env update (login node, then the compile node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
sinteractive --partition=acompile --qos=compile --ntasks=4 --time=01:00:00
```

Then, inside `sinteractive` (the prompt shows a compute node):

```bash
export USER=jaju1407
export TMPDIR=/scratch/alpine/jaju1407/tmp
mkdir -p "$TMPDIR"
eval "$(/projects/jaju1407/software/miniforge3/bin/conda shell.bash hook)"
cd /projects/jaju1407/HPC/envs/hisdac
conda env update -f environment.yml -p /projects/jaju1407/software/envs/hisdac --prune
conda activate /projects/jaju1407/software/envs/hisdac
python -c "import exactextract, py7zr, openpyxl, rasterio, geopandas; print('ENV UPDATED | exactextract', exactextract.__version__, '| py7zr', py7zr.__version__, '| openpyxl', openpyxl.__version__)"
cd /projects/jaju1407/HPC
echo "== end of block 1a"
exit
```

Good: one line `ENV UPDATED | exactextract 0.x | py7zr 1.x | openpyxl 3.x`, `== end of block 1a`, and `exit` returns
to the login node. A traceback: stop and send it to Claude.

Earthdata login (once, optional; login node). An account from https://urs.earthdata.nasa.gov/users/new. This asks for
the user name and password (the password is not shown and does not go into the shell history), so paste it alone:

```bash
read -p "Earthdata user name: " EDU; read -s -p "Earthdata password: " EDP; echo
printf 'machine urs.earthdata.nasa.gov login %s password %s\n' "$EDU" "$EDP" >> ~/.netrc; chmod 600 ~/.netrc; unset EDP
grep -c urs.earthdata.nasa.gov ~/.netrc
```

Good: the last line prints `1`. Without an account skip this: GPW v4.11 and GRUMP v1 are then left out and everything
else runs.

Block 1b, download + check (login node; the download takes a while, keep the terminal open; a broken run resumes when
the block is pasted again):

```bash
cd /projects/jaju1407/HPC
git log --oneline -1
mkdir -p logs
f=logs/external_download.$(date +%Y%m%d_%H%M).log
bash sbatch/external_download.sh 2>&1 | tee "$f"; echo "download exit code ${PIPESTATUS[0]}"
bash sbatch/external_compare.sh inventory 2>&1 | tail -n 45
echo "== end of block 1"
```

Good: `download exit code 0`; in the summary `ghs_pop: ok`, `worldpop: ok`, `fang_jawitz: ok`, and `gpw4: ok` /
`grump1: ok` (or `skipped` without `.netrc`); the Fang & Jawitz listing shows `pop_m3_*` and `pop_m5_*` folders; the
inventory ends with `products with all files: ghs_pop worldpop gpw4 grump1 fj_m3 fj_m5` (fewer without `.netrc`),
`wrote .../external_inventory.csv`, `DONE`, then `== end of block 1`. Exit code 1 or `ERROR:` lines: the summary says
which product; the others are fine and block 2 can still run (it submits only products with all files), but send the
log `logs/external_download.*.log` to Claude with the block 3 commit. If the GPWv4 country summary was downloaded, the
inventory also prints its USA rows (the US input unit): keep them in the log.

Block 2, preflight + submit (login node; nothing is submitted if an input or a package is missing):

```bash
cd /projects/jaju1407/HPC
source sbatch/cluster_env.sh
ls $DATA_ROOT/processed/tract/tracts_{1910,1920,1930,1940,1950,1970,1980,1990,2000,2010}.gpkg | wc -l
ls results/validation/conus/Dasy_CONUS_RF_v3_all/tract_errors_{1910,1920,1930,1940,1950,1970,1980,1990,2000,2010}.csv | wc -l
df -h $HISDAC_SCRATCH | tail -1
bash sbatch/submit_conus.sh external
squeue -u $USER
echo "== end of block 2"
```

Good: `10` and `10`, then one line `extract_ghs_pop N | extract_worldpop N | ... | evaluate N` (also in
`logs/conus_external_jobs.txt`), `== not downloaded (skipped): ` (empty, or `gpw4 grump1` without `.netrc`), the jobs in
`squeue`, then `== end of block 2`. `MISSING ...` + `ERROR: nothing submitted`: send it to Claude. If `== end of block
2` is missing, the paste was cut: run `cat logs/conus_external_jobs.txt; squeue -u $USER` before pasting again (never
submit twice). The jobs need no attention: a failed extract job only turns that product into `missing` rows.

Block 3, close the loop (later, after the last job left `squeue`; evaluate starts after all extract jobs end):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_external_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_external_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_external_seff.txt
cat logs/conus_external_sacct.txt
ls -l results/validation/conus/external/
git add logs/ results/validation/conus/external
git commit -m "run: external gridded population products vs v5.4 on tracts (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3"
```

Good: `squeue` shows no `external_*` job; `sacct` lists every job of `conus_external_jobs.txt` with `COMPLETED` (an
extract job `FAILED` / `TIMEOUT` is allowed: its product is `missing` in the table; `evaluate` must be `COMPLETED`);
`external_comparison.csv`, `external_mdape_by_year.png` and `external_inventory.csv` listed; `git push` ends with
`main -> main`; the last commit is the `run: external ...` one; then `== end of block 3`. If jobs are still in
`squeue`, wait and paste the block again later.

What to look for in the logs (Claude reads them after the pull):
- `extract`: per year the raster header, `N tracts: ... fully inside the raster, ... with nodata pixels ...`, the
  product's population in the tracts vs the census, `DONE`
- `evaluate`: per product and year `kept / left out` (outside the raster, nodata pixels: e.g. coastal tracts that reach
  over the sea), the MdAPE table (product, v5.4 and areal weighting on the same tracts), the MAPE / p90 / gap / density
  table, `missing (skipped): ...` for products without sums, `DONE`

## 9. County MdAPE and fixed tract sets for v5.4 (2026-10-30)

County MdAPE (TEST and CV counties, model before allocation) and tract MdAPE on fixed county sets (counties tracted in
every year from 1910 / 1920 / 1940 / 1960 on) next to all tracts, by year (`docs/conus_plan.md`, "Metrics over
time"; request `docs/handoff/validation_2020_uncertainty_request.md`, part A). No job is needed for 1900-2010:
`src/validation/metrics_over_time.py` reads only tracked result files and was run on the laptop (results committed in
`results/validation/conus/Dasy_CONUS_RF_v3_all/`). The 2020 chain (section 10) runs it again as a job
(`sbatch/metrics_over_time.sh`) so 2020 is included. To rerun it alone (login node, then a light job):

```bash
cd /projects/jaju1407/HPC
git pull
mkdir -p logs
sbatch sbatch/metrics_over_time.sh --version Dasy_CONUS_RF_v3_all
echo "== end of block 9"
```

Good: `Submitted batch job N`, then `== end of block 9`. In its log: `recomputed R2 = reported TEST R2 / pooled OOF R2
in all N rows`, `all-tracts MdAPE vs metrics_by_year.csv: max |difference| ...e-15`, `DONE`.

## 10. 2020 added to v5.4 (Dasy_CONUS_RF_v3_all, era Y2020) (2026-10-30)

2020 from the NHGIS 2020 counties on the 2010 polygons, the same model settings as the other years
(`docs/conus_plan.md`, "2020"). Only 2020 is computed (`--years 2020`); 1900-2010 stay as they are and are checked in
block 3. Tract validation, `summary_by_year.csv` / `mdape_by_year.png` and section 9's metrics are redone for
1900-2020.

| Step | Job | What | Estimate (from v3_all, jobs 34939345-34939353) |
|---|---|---|---|
| pre-check | login node, not a job | inputs for 2020 + the v3_all outputs on scratch; Land_Use 2020 vs 2015 | 2-5 min |
| census_conus | `census_conus.sh --years 2020` | NHGIS 2020 on the 2010 polygons -> `counties_2020.gpkg`, `results/census_conus/counties_2020_nhgis_match.csv` | 2 min |
| grid_cutout | `--years 2020` | BUI / BUPL / BUPR / BUA / Land_Use 2020 + zones 2020 | 3 min |
| bui_fix, water_frac | `--years 2020`; water all 13 years | BUI cap; GDW yearly water (old layers deterministic) | 1 min; 15 min |
| features / train / predict | `--years 2020` | Y2020 era (60 candidates) + 2020 map | 2 / 10 / 5 min |
| validate | 1910-2020 | `metrics_by_year.csv`, `tract_errors_2020.csv` (old years must come out the same) | 15 min |
| summary, metrics_over_time | after validate | `summary_by_year.csv`, `mdape_by_year.png`, section 9's files with 2020 | 1 min each |

Block 1, pre-check (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/y2020_precheck.sh 2>&1 | tee logs/y2020_precheck.txt | tail -n 45
echo "== end of block 1"
```

Good: every line `ok`, NHGIS 2020 `3108 counties`, Connecticut `8 units` (G0900010 ... G0900150, the old
counties, not planning regions), `G4601020` present and `G4601130` / `G5105150` `not in 2020`, the eight Land_Use lines `differs from 2015`,
then `PRECHECK OK` and `== end of block 1`. **Stop and send the output to Claude** (do not run block 2) if any line says
`MISSING`, `PRECHECK FAILED`, Connecticut has 9 units, or a Land_Use class is `IDENTICAL to 2015` or missing: then the
Land_Use rule for 2020 has to be decided first (`docs/conus_plan.md`, "2020", Land_Use 2020).

Block 2, submit (login node; nothing is submitted if an input is missing):

```bash
cd /projects/jaju1407/HPC
bash sbatch/submit_conus.sh y2020
squeue -u $USER
echo "== end of block 2"
```

Good: one line `census_conus N | grid_cutout N | bui_fix N | water_frac N | features N | train N | predict N |
validate N | summary N | metrics_over_time N` (also in `logs/conus_y2020_jobs.txt`), 10 jobs in `squeue`, then `==
end of block 2`. `MISSING ...` + `ERROR: nothing submitted`: send it to Claude. If `== end of block 2` is missing, the
paste was cut: run `cat logs/conus_y2020_jobs.txt; squeue -u $USER` before pasting again (never submit twice).

Block 3, close the loop (after the last job left `squeue`; ~1 h): sacct / seff, the reproducibility check of
1900-2010, commit.

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_y2020_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_y2020_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_y2020_seff.txt
cat logs/conus_y2020_sacct.txt
R=results/dasymetric/conus/Dasy_CONUS_RF_v3_all; Q=results/validation/conus/Dasy_CONUS_RF_v3_all
if git diff --quiet -- $R/Y19?0 $R/Y2000 $R/Y2010 $Q/tract_errors_19?0.csv $Q/tract_errors_2000.csv $Q/tract_errors_2010.csv; then echo "REPRO OK: 1900-2010 model files and tract errors unchanged"; else echo "REPRO DIFFERS:"; git diff --stat -- $R/Y19?0 $R/Y2000 $R/Y2010 $Q/tract_errors_19?0.csv $Q/tract_errors_2000.csv $Q/tract_errors_2010.csv; fi
for f in $R/cv_summary.csv $R/reallocation_qa.csv $R/water_mask_by_year.csv $Q/metrics_by_year.csv $Q/summary_by_year.csv results/census_conus/counties_conus_summary.csv; do echo "$f: $(git diff -U0 -- $f | grep -c '^-[^-]') old lines changed (must be 0)"; done
git add logs/ results/
git commit -m "run: 2020 added to Dasy_CONUS_RF_v3_all (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3"
```

Good: no `census_conus` ... `metrics_over_time` job left in `squeue`; every job `COMPLETED` in `sacct`; `REPRO OK:
1900-2010 model files and tract errors unchanged`; six lines ending `0 old lines changed (must be 0)`; `git push`
ends with `main -> main`; then `== end of block 3`. `REPRO DIFFERS` or a count above 0: still commit and push (the
diff is the evidence), and tell Claude. If jobs are still in `squeue`, wait and paste the block again later.

What to look for in the logs (Claude reads them after the pull):
- `census_conus`: `Connecticut units 8`, the match rules (`same_code` 3,106-3,107, `remapped` 1, `merged_into` 1),
  statuses, the polygons not matched 1:1, no `not allocated` warning, the area-ratio range
- `train`: `era Y2020`, 60 candidates, `compare_with ... has no era Y2020`, TEST R2; `--years: cv_summary.csv keeps
  the rows of eras [...]` (12 eras)
- `predict`: `--years: reallocation_qa.csv keeps ... rows of years [1900 ... 2010]`, mass check 0 fail
- `compare_models`: the 2020 row; `metrics_over_time`: the fixed sets now need 2020 tracts too

## 11. HISDAC record uncertainty: share of records without a built year (2026-10-30)

Share of property records without a built year per county, compared with the BUI gap counties, and tables of how many
counties / people remain at each threshold (`docs/conus_plan.md`, "HISDAC record uncertainty"). Diagnosis only;
independent of section 10. Ratios (column names say the definition):

- `ratio_A_contemp = (BUPR_contemp - BUPR_2015) / BUPR_contemp`: needs `BUPR_contemp.tif`.
- `ratio_A_nby = NobuiltYear / (BUPR_2015 + NobuiltYear)` (+ `ratio_A_nby_2020` with BUPR_2020): the same share from
  NobuiltYear; needs NobuiltYear to be a count.
- `ratio_B_<year> = NobuiltYear / (BUPR_year + NobuiltYear)` per census year (upper bound); needs a count.

**Status 2026-10-30:** block 1 ran 2026-10-29: `BUPR_contemp.tif` is **not** in the Dataverse BUPR.tar
(`logs/hisdac_extra_download.txt`, `results/hisdac_uncertainty/BUPR.tar_members.txt`); its location is asked of Stefan.
The job runs without it (`ratio_A_nby` + `ratio_B`): **skip block 1, go to block 2.** If NobuiltYear turns out to be a 0/1
flag, no ratio can be computed without contemp; the job then writes only the value distribution and still ends
`COMPLETED` (exit 0). When the file turns up, put it at `/projects/jaju1407/data/raw/hisdac_extra/BUPR_contemp.tif` and
run blocks 2-3 again: `ratio_A_contemp` is added and compared with `ratio_A_nby`.

| Step | Where | What | Estimate |
|---|---|---|---|
| download | login node in tmux, not a job | Dataverse file listing; `BUPR_contemp.tif` alone, or the BUPR archive to scratch and only that file unpacked -> `$DATA_ROOT/raw/hisdac_extra/` | ran 2026-10-29 (archive 660 MB, 12 s; no contemp in it) |
| record_uncertainty | job, 2 cores, 2 h wall | NobuiltYear value pass, then grid / cell checks, county ratios, gap comparison, threshold tables + figure -> `results/hisdac_uncertainty/` | 20-40 min (NobuiltYear + 15 CONUS rasters read in strips; estimate) |

Block 1, download (done 2026-10-29; only again if Stefan names a new Dataverse source and the script is changed for
it). Login node, inside tmux so a dropped connection does not stop it:

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
tmux new -s hisdac_dl
```

Then, inside tmux:

```bash
cd /projects/jaju1407/HPC
mkdir -p logs
bash sbatch/hisdac_extra_download.sh 2>&1 | tee logs/hisdac_extra_download.txt | tail -n 40
echo "== end of block 1"
```

Good: the file table of the dataset, then either `BUPR_contemp.tif is a file of its own` or `archive BUPR... ` +
`md5 ok` + `unpacking only .../BUPR_contemp.tif`, then `== raster: 18459 x 11615 ...` (or another size: that is
checked in block 2), `DOWNLOAD OK` and `== end of block 1`. Leave tmux with `exit` when it is done (if the connection
drops: log in again and `tmux attach -t hisdac_dl`). `ERROR:` (no such file, md5 mismatch, a 403 for a restricted
file): send `logs/hisdac_extra_download.txt` to Claude.

Block 2, submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh uncertainty
squeue -u $USER
echo "== end of block 2"
```

Good: `BUPR_contemp not found (...): NobuiltYear only ...` (or `BUPR_contemp found ...`), then `record_uncertainty N`
(also in `logs/conus_uncertainty_jobs.txt`), the job in `squeue`, `== end of block 2`. `MISSING ...`: send it to Claude.

Block 3, close the loop (after the job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
j=$(grep -oE '[0-9]{6,}' logs/conus_uncertainty_jobs.txt)
sacct -j "$j" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU | tee logs/conus_uncertainty_sacct.txt
seff "$j" > logs/conus_uncertainty_seff.txt; cat logs/conus_uncertainty_seff.txt
grep -E "NobuiltYear: max|outcome|DONE" logs/record_uncertainty.$j.out
ls -l results/hisdac_uncertainty/
git add logs/ results/hisdac_uncertainty
git commit -m "run: HISDAC record uncertainty (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3"
```

Good: `record_uncertainty` `COMPLETED`; the grep shows `NobuiltYear: max ... -> a COUNT ...` (or `a 0/1 FLAG`) and a
`DONE` line; with a count the folder lists `county_record_uncertainty.csv`, `threshold_table.csv`,
`threshold_counties.png`, `grid_check.csv`, `cell_check.csv`, `nobuilt_values.csv` and the gap files (with a flag and no
contemp: only `nobuilt_values.csv`, `grid_check.csv`, `cell_check.csv`); `git push` ends with `main -> main`;
`== end of block 3`.

What to look for in the log: `BUPR_contemp not found` (expected now), the grid line of each raster (`direct` or
`WarpedVRT nearest onto the zones`), `NobuiltYear: max ... -> a COUNT ...` or `a 0/1 FLAG`, `C3 ratio_A_nby` quantiles,
`ratio_A_nby 2015 vs 2020` (difference and counties above each threshold), the C4 overlap and the C5 tables, `DONE`.
With contemp also: the cell check (d == NobuiltYear share, d < 0 cells, `cells_a_*`), counties with contemp <
BUPR_2015, `ratio_A_contemp vs ratio_A_nby`.

## 12. Uncertainty filter sensitivity: u090 / u070 / u050 vs v5.4 (2026-10-30)

Counties with unreliable HISDAC records left out of training and testing, allocated by the model of the others
(`docs/conus_plan.md`, "Uncertainty filter"). Three thresholds on `ratio_A_nby` (0.9 / 0.7 / 0.5) plus two fixed rules
(records / area missing), 1920 / 1960 / 2010 / 2020, compared with v5.4 on the same county sets. Needs the results of
section 11 (`results/hisdac_uncertainty/county_record_uncertainty.csv`, in git) and v5.4 (section 5 + 10).

| Step | Job | What | Estimate |
|---|---|---|---|
| uncertainty_filter | 1 core, 30 min wall | BUI_2015 county sums, the three rules -> `results/hisdac_uncertainty/excluded_counties_t{090,070,050}.csv` + summaries | a few minutes |
| features (x3) | 6 cores, 45 min | county features of the 4 years (same as v5.4's) | ~6 min each |
| train (x3) | 16 cores, 2 h | per year: search (60) + fit without the excluded counties, TEST score, `excluded_predictions.csv` | ~35 min each |
| predict (x3) | 32 cores, 1 h | allocation of every county (excluded ones included), map 2010 | ~16 min each |
| validate (x3) | 8 cores, 1 h | tracts 1920 / 1960 / 2010 / 2020 | ~5 min each |
| filter_compare | 1 core, 15 min | `results/validation/conus/uncertainty_filter/` + the rule line | < 1 min |

The three versions run side by side; the whole chain ~1-1.5 h after the jobs start (estimates). Override a wall time:
`FILTER_TIME`, `FEATURES_TIME`, `TRAIN_TIME`, `PREDICT_TIME`, `VALIDATE_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh uncfilter
squeue -u $USER
echo "== end of block 1"
```

Good: `PRECHECK: 0 missing ...`, then one line `uncertainty_filter N | u090 features ... | ... | filter_compare N` (also in
`logs/conus_uncfilter_jobs.txt`), 14 jobs in `squeue`, `== end of block 1`. `MISSING ...` + `ERROR: nothing
submitted`: send the output to Claude (nothing was submitted).

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_uncfilter_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
f=$(ls -t logs/uncertainty_filter.*.out 2>/dev/null | head -1); [[ -n $f ]] && grep -E "records rule|area rule|NOTE|t = 0" "$f"
echo "== end of block 2"
```

Good: states `PENDING` / `RUNNING` / `COMPLETED`, and once the first job is done its lines (`records rule: median ...`,
`area rule: ...`, the even / odd `NOTE`, one `t = 0.x` line per threshold) and `== end of block 2`. A `FAILED` job:
the later ones stay `PENDING (DependencyNeverSatisfied)`; `scancel` them and send the log to Claude.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_uncfilter_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_uncfilter_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_uncfilter_seff.txt
cat logs/conus_uncfilter_sacct.txt
grep -h "RULE RESULT" logs/filter_compare.*.out | tail -1
git add logs/ results/
git commit -m "run: uncertainty filter u090 / u070 / u050 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3"
```

Good: every job `COMPLETED`, one `RULE RESULT: ...` line (the rule's pick; the decision is yours), `git push` ends with
`main -> main`, `== end of block 3`.

What to look for in the logs: `uncertainty_filter` (rule medians, counties per rule, pop kept, sets nested: True),
`train` (`exclude_counties: N rows left out ...`, CV / TEST vs v5.4 on the same rows, `excluded counties ... RMSE`),
`predict` (mass preserved as before), `filter_compare` (the (a) / (b) set sizes per year, MdAPE table, selection, `DONE`).

## 13. PLURAL grid test: v5.6 + plural, 1940 / 1980 / 2010 (2026-10-30)

Siqiao's 900 m PLURAL grid (`index3`) on the 250 m grid as one more feature of v5.6 (`docs/conus_plan.md`, "PLURAL
grid test"): continuous (bilinear `plc`, cubic `plcc`) and classed (3 / 5 classes, quantile `pq*` / equal `pe*`
breaks). v5.6 (`Dasy_CONUS_RF_v3_u070`) gets 1940 and 1980 first (its other years stay as they are). Needs the
PLURAL files in `/projects/jaju1407/data/raw/plural/siqiao_2026/PLURAL_grid_data/`, the CONUS cutout (1940 / 1980 / 2010
with water), v5.6 (section 12) and v5.4 (section 5) on scratch.

| Step | Job | What | Estimate |
|---|---|---|---|
| plural_cutout | 8 cores, 1 h | `grid_cutout.sh --layers PLURAL PLURALC`: 2 warps x 3 years; cubic clip counts in the log | a few minutes |
| plural_qa | 8 cores, 45 min | coast / border leak of the 0 fill (edge vs interior), points -> `results/cutout/conus/plural_qa.csv`, `plural_points.csv`; nothing waits for it | ~5 min |
| v5.6 features / train / predict | 6 / 16 / 32 cores | 1940 + 1980 only (`--years`) | ~3 / 20 / 8 min |
| v5.6 validate | 8 cores, 1.5 h | tracts of all six v5.6 years (old ones must come out the same) | ~10 min |
| variants (x6) features / train / predict / validate | 6 / 16 / 32 / 8 cores | 1940 / 1980 / 2010, side by side; train waits for v5.6's train | ~5 / 30 / 12 / 6 min |
| plural_compare | 4 cores, 45 min | table, figure, best classed variant, county maps 2010 -> `results/validation/conus/plural_grid/` | ~5 min |

31 jobs; the whole chain ~1.5-2 h after the jobs start (estimates). Override a wall time: `CUTOUT_TIME`, `QA_TIME`,
`FEATURES_TIME`, `TRAIN_TIME`, `PREDICT_TIME`, `VALIDATE_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
ls -l /projects/jaju1407/data/raw/plural/siqiao_2026/PLURAL_grid_data/index3_*_900_US.tif
bash sbatch/submit_conus.sh plural
squeue -u $USER | wc -l
echo "== end of block 1"
```

Good: three `index3_{1940,1980,2010}_900_US.tif` files listed, `PRECHECK: 0 missing ...`, then one line `plural_cutout N |
plural_qa N | v5.6 features N ... | plural_compare N` (also in `logs/conus_plural_jobs.txt`), 32 from `wc -l` (31 jobs + the
header line, if nothing else of yours is queued), `== end of block 1`. `MISSING ...` + `ERROR: nothing submitted`: send the
output to Claude (nothing was submitted).

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_plural_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
f=$(ls -t logs/grid_cutout.*.out 2>/dev/null | head -1); [[ -n $f ]] && grep -E "PLURAL|clip" "$f" | tail -8
f=$(ls -t logs/plural_qa.*.out 2>/dev/null | head -1); [[ -n $f ]] && grep -E " edge | interior " "$f" | tail -6
echo "== end of block 2"
```

Good: states `PENDING` / `RUNNING` / `COMPLETED`; once the cutout is done, `PLURAL 1940 ... warped (bilinear)` lines and
`PLURALC ...: clip [0, 1]: N cells below ..., N above ...` per year; once plural_qa is done, the edge / interior lines;
`== end of block 2`. A `FAILED` job: the later ones stay `PENDING (DependencyNeverSatisfied)`; `scancel` them and send
the log to Claude.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_plural_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_plural_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_plural_seff.txt
cat logs/conus_plural_sacct.txt
B=results/dasymetric/conus/Dasy_CONUS_RF_v3_u070
V=results/validation/conus/Dasy_CONUS_RF_v3_u070
ch=$(git status --porcelain $B/Y1920 $B/Y1960 $B/Y2010 $B/Y2020 $V/tract_errors_{1920,1960,2010,2020}.csv | wc -l)
del=$(git diff -U0 -- $B/cv_summary.csv $B/reallocation_qa.csv $B/water_mask_by_year.csv $V/metrics_by_year.csv | grep -c '^-[^-]' || true)
echo "v5.6 OLD YEARS: $ch changed files, $del removed CSV lines (0 and 0 = unchanged)"
grep -h "RULE RESULT" logs/plural_compare.*.out | tail -1
git add logs/ results/
git commit -m "run: PLURAL grid test, v5.6 1940 / 1980 + six plural variants (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3"
```

Good: every job `COMPLETED`, `v5.6 OLD YEARS: 0 changed files, 0 removed CSV lines`, one `RULE RESULT: best classed
variant ...` line (picks only the map variant; keeping PLURAL is your decision), `git push` ends with `main -> main`,
`== end of block 3`. Any number other than 0 in `OLD YEARS`: commit anyway and tell Claude.

What to look for in the logs: `grid_cutout` (clip counts of PLURALC per year), `plural_qa` (outside pixels exactly 0
~1.0, edge vs interior, deficit, points), `dasymetric_features` of a classed variant (`plural PLURAL k classes ...: inner
breaks [...] | cell share per class [...]`), `train` (CV / TEST vs v5.6), `predict` (`plural breaks = ...`, mass
preserved), `plural_compare` (tract MdAPE / MAPE tables, TEST counties + plural rank, `RULE RESULT`, county maps summary).

## 14. v5.6 for all census years 1900-2020 (2026-10-30)

v5.6 (`Dasy_CONUS_RF_v3_u070`, the final version) gets its seven missing years (1900 1910 1930 1950 1970 1990 2000),
then the summaries next to v5.4 (`docs/conus_plan.md`, "v5.6 all years"). One chain, submitted once: every job waits
for the one before, so nothing has to be done between submission and block 3. Needs the CONUS cutout of all years
(section 5), v5.4 (sections 5, 10) and v5.6's six years (sections 12, 13) on scratch.

| Step | Job | What | Estimate |
|---|---|---|---|
| features | 6 cores, 1 h | county features of the 7 new years | ~15 min |
| train | 16 cores, 3 h | 7 eras: search (60) + fit without the excluded counties, TEST, comparison with v5.4 | ~45 min |
| predict | 32 cores, 2 h | allocation of the 7 years | ~35 min |
| validate | 8 cores, 2 h | tracts of every tract year (1910-2020; 1900 has none) | ~25 min |
| compare_models, metrics_over_time | 1 core, 20 min each | `summary_by_year.csv` / `mdape_by_year.png`, `county_metrics_by_year.csv` / `fixed_tract_metrics.csv` / `mdape_over_time.png` | < 1 min |

6 jobs; ~2 h after the first one starts (estimates). Override a wall time: `FEATURES_TIME`, `TRAIN_TIME`,
`PREDICT_TIME`, `VALIDATE_TIME`, `SUMMARY_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh v56all
squeue -u $USER
echo "== end of block 1"
```

Good: `SKIP 1900 tract validation: no .../tracts_1900.gpkg (as v5.4)`, `PRECHECK: 0 missing ... | tract years: 1910 1920 ...
2020`, one line `features N | train N | predict N | validate N | summary N | metrics_over_time N` (also in
`logs/conus_v56all_jobs.txt`), 6 jobs in `squeue`, `== end of block 1`. `MISSING ...` + `ERROR: nothing submitted`: send
the output to Claude (nothing was submitted).

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_v56all_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
f=$(ls -t logs/dasymetric_train.*.out 2>/dev/null | head -1); [[ -n $f ]] && grep -E "^.*era Y[0-9]{4}: model|exclude_counties:" "$f" | tail -4
echo "== end of block 2"
```

Good: states `PENDING` / `RUNNING` / `COMPLETED`; while train runs, one `era Y<year>: model rf ...` line per era started;
`== end of block 2`. A `FAILED` job: the later ones stay `PENDING (DependencyNeverSatisfied)`; `scancel` them and send the
log to Claude.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_v56all_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_v56all_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_v56all_seff.txt
cat logs/conus_v56all_sacct.txt
B=results/dasymetric/conus/Dasy_CONUS_RF_v3_u070
V=results/validation/conus/Dasy_CONUS_RF_v3_u070
ch=$(git status --porcelain $B/Y1920 $B/Y1940 $B/Y1960 $B/Y1980 $B/Y2010 $B/Y2020 $V/tract_errors_{1920,1940,1960,1980,2010,2020}.csv | wc -l)
del=$(git diff -U0 -- $B/cv_summary.csv $B/reallocation_qa.csv $B/water_mask_by_year.csv $V/metrics_by_year.csv | grep -c '^-[^-]' || true)
echo "v5.6 OLD YEARS: $ch changed files, $del removed CSV lines (0 and 0 = unchanged)"
ls $V/summary_by_year.csv $V/mdape_by_year.png $V/county_metrics_by_year.csv $V/fixed_tract_metrics.csv $V/mdape_over_time.png
git add logs/ results/
git commit -m "run: v5.6 (u070) all census years 1900-2020 + summaries next to v5.4 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3"
```

Good: every job `COMPLETED`, `v5.6 OLD YEARS: 0 changed files, 0 removed CSV lines`, the five summary files listed, `git
push` ends with `main -> main`, `== end of block 3`. Any number other than 0 in `OLD YEARS`: commit anyway and tell Claude.

What to look for in the logs: `dasymetric_train` (per era `exclude_counties: N rows left out ...`, CV / TEST vs v5.4,
`--years: cv_summary.csv keeps the rows of eras [...]`), `dasymetric_predict` (`--years: reallocation_qa.csv keeps N rows`,
mass check), `validate_tract` (one block per year), `compare_models` (kept / excluded t070 columns),
`metrics_over_time` (`recomputed R2 = reported ...`, `... minus Dasy_CONUS_RF_v3_all` tables).

## 15. County feature aggregation diagnosis, v5.6 1960 / 2010 (2026-10-30)

Stefan item 5: how far cell values lie outside the range of the county means the model learned from, and what other
county aggregates (built-cell mean / median, built share, concentration) look like (`docs/conus_plan.md`, "County
feature aggregation: diagnosis"). One job, no training, no prediction. Needs v5.6's prediction rasters and county
features of 1960 / 2010 on scratch (sections 12 / 14) and the CONUS cutout.

| Step | Job | What | Estimate |
|---|---|---|---|
| aggregation_diag | 8 cores, 1:30 | cells of 1960 and 2010 (strips), aggregates, ranges, summaries, figure | ~15-25 min, ~15 GB |

Override: `AGG_TIME=03:00:00`, `AGG_TASKS=16`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh aggdiag
squeue -u $USER
echo "== end of block 1"
```

Good: `PRECHECK: 0 missing (...)`, one line `aggregation_diag N` (also in `logs/conus_aggdiag_jobs.txt`), the job in
`squeue`, `== end of block 1`. `MISSING ...` + `ERROR: nothing submitted`: send the output to Claude (scratch purged?
nothing was submitted).

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
id=$(grep -oE '[0-9]{6,}' logs/conus_aggdiag_jobs.txt | head -1)
sacct -j "$id" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
f=logs/aggregation_diag.$id.out; [[ -f $f ]] && grep -E "== [0-9]{4}|recomputed means|kept cells|wrote .*county_aggregates" "$f" | tail -6
echo "== end of block 2"
```

Good: `PENDING` / `RUNNING` / `COMPLETED`; while it runs, `== 1960 (era Y1960)`, `recomputed means = county_features.csv
for N counties`, `wrote .../county_aggregates_1960.csv`, then the same for 2010; `== end of block 2`.

Block 3, close the loop (after the job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
id=$(grep -oE '[0-9]{6,}' logs/conus_aggdiag_jobs.txt | head -1)
sacct -j "$id" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_aggdiag_sacct.txt
seff "$id" > logs/conus_aggdiag_seff.txt
cat logs/conus_aggdiag_sacct.txt
grep -E "DONE|ERROR" logs/aggregation_diag.$id.out | tail -2
ls results/aggregation/conus/
git add logs/ results/aggregation/
git commit -m "run: county feature aggregation diagnosis, v5.6 1960 / 2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3"
```

Good: `COMPLETED`, `DONE`, 9 files listed (`county_aggregates_{1960,2010}.csv`, `extrapolation.csv`,
`cell_vs_county_quantiles.csv`, `aggregate_correlations.csv`, `tract_error_by_county_{1960,2010}.csv`,
`aggregate_vs_tract_error.csv`, `cell_vs_county_2010.png`), `git push` ends with `main -> main`, `== end of block 3`.
A `FAILED` job: commit the log anyway (same block) and tell Claude.

What to look for in the log: `recomputed means = county_features.csv` (both years), `county sets`, `allocated pop on
the kept cells vs census: max rel. diff`, the median = 0 lines per feature, the tables `outside the training range`,
`every feature inside the range`, `Spearman with y`, `Spearman among ...`, `county tract MdAPE vs aggregates`.

## 16. Built-cell aggregation test: bc3 / bc5 / bc9, 1960 / 2010 (2026-10-31)

v5.6 with built-cell county means of bui / bldg_size / mu_ratio / res_share / rent_share and the new feature
built_local (k x k window, k = 3 / 5 / 9), against v5.6 on the same tracts and counties (`docs/conus_plan.md`,
"Built-cell aggregation test"). Needs v5.6's 1960 / 2010 outputs on scratch (sections 12 / 14) and the CONUS cutout.
Submitted once; every job waits for the ones it needs.

| Step | Job | What | Estimate |
|---|---|---|---|
| aggregation_diag v5.6 | 8 cores, 1:30 | v5.6's cells again (people on empty cells) -> `builtcell/diag/base/` | ~20 min |
| features (x 3) | 6 cores, 45 min | 1960 / 2010 with built_local | ~5 min |
| train (x 3) | 16 cores, 2 h | 2 eras, 60 candidates, comparison with v5.6 | ~15 min |
| predict (x 3) | 32 cores, 1 h | allocation 1960 / 2010 | ~10 min |
| validate (x 3) | 8 cores, 1 h | tracts 1960 / 2010 (gap counties from v5.6) | ~5 min |
| aggregation_diag (x 3) | 8 cores, 1:30 | the variant's cells -> `builtcell/diag/bc<k>/` | ~20 min |
| builtcell_compare | 4 cores, 45 min | table, figure, ranks, window rule, county maps 2010 | ~3 min |

17 jobs; ~1.5 h after the first ones start (estimates). Override: `FEATURES_TIME`, `TRAIN_TIME`, `PREDICT_TIME`,
`VALIDATE_TIME`, `AGG_TIME`, `AGG_TASKS`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh builtcell
squeue -u $USER
echo "== end of block 1"
```

Good: `PRECHECK: 0 missing (...)`, one line `v5.6 aggregation_diag N | bc3 features N train N ... | builtcell_compare N`
(also in `logs/conus_builtcell_jobs.txt`), 17 jobs in `squeue`, `== end of block 1`. `MISSING ...` + `ERROR: nothing
submitted`: send the output to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_builtcell_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
grep -h "built-cell means of" $(ls -t logs/dasymetric_features.*.out | head -3) 2>/dev/null | tail -6
echo "== end of block 2"
```

Good: states `PENDING` / `RUNNING` / `COMPLETED`; once the features jobs ran, `built-cell means of [...]; N counties
without a built cell` per year and variant; `== end of block 2`. A `FAILED` job: the jobs after it stay `PENDING
(DependencyNeverSatisfied)`; `scancel` them and send the log.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_builtcell_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_builtcell_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_builtcell_seff.txt
cat logs/conus_builtcell_sacct.txt
grep -h "RULE RESULT" $(ls -t logs/builtcell_compare.*.out | head -1)
ls results/validation/conus/builtcell/ results/validation/conus/builtcell/diag/
git add logs/ results/
git commit -m "run: built-cell aggregation test bc3 / bc5 / bc9, 1960 / 2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3"
```

Good: every job `COMPLETED`, one `RULE RESULT: k = ...` line, `builtcell_comparison.csv` / `.png`,
`builtcell_feature_ranks.csv`, `builtcell_choice.txt`, `county_maps` and `diag/` with `base bc3 bc5 bc9` listed, `git
push` ends with `main -> main`, `== end of block 3`. Failed jobs: commit anyway (same block) and tell Claude.

What to look for in the logs: `dasymetric_features` (`built-cell means of ...; N counties without a built cell`),
`dasymetric_train` (CV vs v5.6 per era, built_local in the importance lines), `dasymetric_predict` (mass check),
`aggregation_diag` (`recomputed means = county_features.csv`, `allocated people on empty cells`), `builtcell_compare`
(tables, `RULE RESULT`).

## 17. External comparison with v5.6: tract numbers + city maps (2026-11-03)

The external comparison of section 8 again with v5.6 (`Dasy_CONUS_RF_v3_u070`; v5.4 as a second column, MAPE next to
MdAPE, input class block / county) and city maps of v5.6 next to GHS-POP / Fang & Jawitz M5 (+ WorldPop in 2010) for
Denver, Salt Lake City, Chicago and Boston, 1980 / 2010 (`docs/conus_plan.md`, "External comparison with v5.6";
request `docs/handoff/external_v56_request.md`). No download and no extract: the tract sums of section 8 on scratch
(`$HISDAC_SCRATCH/external/conus/sums/`) are reused. If they were purged, the pre-check says so and nothing is submitted
(the extract would then be a separate request). Needs v5.6's `pop_1980.tif` / `pop_2010.tif` and the cutout's BUI on
scratch.

| Step | Job | What | Estimate |
|---|---|---|---|
| pre-check | login node | 26 sums files, 20 tract error files, city-map inputs (`external_city_maps.sh --check`) | seconds |
| evaluate | 2 cores, 30 min | v5.6 / v5.4 / areal weighting / product on each product's tracts (`--strict-sums`) -> `external_comparison_v56.csv` + `external_mdape_by_year_v56.png` | minutes |
| city maps | 2 cores, 45 min | 8 maps (4 cities x 2 years) -> `city_maps/{city}_{year}.png` + `city_maps_summary.csv` (now `city_maps_internal_with_fj/`) | minutes (estimate) |

Override: `EVAL_TIME`, `MAPS_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh externalv56
squeue -u $USER
echo "== end of block 1 (success = PRECHECK ... 0 missing, CHECK OK, one 'evaluate N | city_maps N' line)"
```

Good: `PRECHECK sums + tract errors: 0 missing`, `CHECK OK: 9 inputs for 4 cities x 2 years`, one line
`evaluate N | city_maps N` (also in `logs/conus_externalv56_jobs.txt`), two jobs in `squeue`, `== end of block 1`.
`MISSING ...` + `ERROR: nothing submitted`: send the output (and `logs/conus_externalv56_check.txt`) to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_externalv56_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
for j in ${ids//,/ }; do f=$(ls logs/*.$j.out 2>/dev/null) && grep -hE "=====|wrote|DONE|ERROR" $f | tail -4; done
echo "== end of block 2 (success = states listed; DONE in both logs once finished)"
```

Good: `PENDING` / `RUNNING` / `COMPLETED`; the city maps log shows `===== <city> <year>` and `wrote .../<city>_<year>.png`
per map; both logs end with `DONE` once finished; `== end of block 2`.

Block 3, close the loop (after both jobs left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_externalv56_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_externalv56_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_externalv56_seff.txt
cat logs/conus_externalv56_sacct.txt
ls results/validation/conus/external/ results/validation/conus/external/city_maps_internal_with_fj/
git add logs/ results/validation/conus/external
git commit -m "run: external comparison with v5.6 (tract numbers + city maps; logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = both COMPLETED, files listed, push ends with main -> main)"
```

Good: both jobs `COMPLETED`; `external_comparison_v56.csv`, `external_mdape_by_year_v56.png` (next to the old v5.4
files) and in `city_maps_internal_with_fj/` (was `city_maps/` until 2026-11-03) 8 PNGs + `city_maps_summary.csv`; `git push` ends with `main -> main`; `== end of block 3`.
A `FAILED` job: commit anyway (same block) and tell Claude.

What to look for in the logs: evaluate: per product and year `kept / left out`, the MdAPE and MAPE tables (class,
product, v5.6, v5.4, areal weighting), `DONE`; city maps: the inputs, per map the centre / window / cells in the mask,
per product `k = ..., people in the box (... on masked cells), ... in the read window` and the Spearman, the summary
table, `DONE`.

## 18. Meeting city maps, 2010: v5.6 vs GHS-POP / WorldPop + 1 km scatter (2026-11-03)

One figure per city (Boston, Denver, Chicago; 2010) for the meeting with Stefan: maps v5.6 | GHS-POP | WorldPop (no F&J)
and 1 km block scatter plots v5.6 vs each product with Spearman rho; for Chicago the 1 km blocks where v5.6 is far below
GHS-POP (v5.6 / GHS < 0.25 and GHS >= 1,000 people per km2, fixed before the run) are outlined and checked against
HISDAC (BUI > 0, NobuiltYear > 0). Same boxes, move to our cells, mask and 1 km blocks as section 17 (the rho must equal
section 17's: Boston GHS 0.935 / WorldPop 0.932, Denver 0.891 / 0.886, Chicago 0.849 / 0.851). Request
`docs/handoff/city_maps_meeting_request.md`; code `src/validation/external_city_meeting.py` (`city_meeting` block of
`configs/external_grids.yaml`). No download. NobuiltYear: the CONUS cutout has none, so `$HISDAC_DIR/FBUY/NobuiltYear.tif`
is read onto the box (read only; same grid as the cutout per `results/hisdac_uncertainty/grid_check.csv`); without it
the NobuiltYear columns are NA and the log says so. Section 17's maps stay as they are (now `city_maps_internal_with_fj/`).

| Step | Job | What | Estimate |
|---|---|---|---|
| pre-check | login node | v5.6 `pop_2010.tif`, cutout `2010_BUI.tif`, GHS-POP / WorldPop 2010, NobuiltYear (`external_city_meeting.sh --check`) | seconds |
| maps | 2 cores, 30 min | 3 figures -> `city_maps_meeting/{boston,denver,chicago}_2010.png` + `meeting_summary.csv` + `chicago_gap_blocks.csv` | ~1 min (section 17's 8 maps took 49 s) |

Override: `MEET_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh citymeeting
squeue -u $USER
echo "== end of block 1 (success = CHECK OK ... NobuiltYear hisdac, one 'city_meeting N' line)"
```

Good: `CHECK OK: 4 inputs for 3 cities, 2010; NobuiltYear hisdac`, one line `city_meeting N` (also in
`logs/conus_citymeeting_jobs.txt`), one job in `squeue`, `== end of block 1`. `NobuiltYear ... -> NA` instead of
`hisdac`: the job still runs (NobuiltYear columns NA); say so to Claude. `ERROR: nothing submitted`: send the output and
`logs/conus_citymeeting_check.txt`.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
j=$(grep -oE '[0-9]{6,}' logs/conus_citymeeting_jobs.txt)
sacct -j "$j" -X --format=JobID,JobName%24,State,Elapsed,ReqCPUS
grep -hE "=====|wrote|DONE|ERROR" logs/external_city_meeting.$j.out 2>/dev/null | tail -5
echo "== end of block 2 (success = state listed; DONE once finished)"
```

Good: `PENDING` / `RUNNING` / `COMPLETED`; `===== <city> 2010` and `wrote .../<city>_2010.png` per city; `DONE` at the
end; `== end of block 2`.

Block 3, close the loop (after the job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
j=$(grep -oE '[0-9]{6,}' logs/conus_citymeeting_jobs.txt)
sacct -j "$j" --format=JobID,JobName%24,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_citymeeting_sacct.txt
seff "$j" > logs/conus_citymeeting_seff.txt
cat logs/conus_citymeeting_sacct.txt
ls results/validation/conus/external/city_maps_meeting/
git add logs/ results/validation/conus/external/city_maps_meeting
git commit -m "run: meeting city maps 2010 (v5.6 vs GHS-POP / WorldPop, Chicago gap blocks; logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = COMPLETED, 5 files listed, push ends with main -> main)"
```

Good: `COMPLETED`; `boston_2010.png`, `chicago_2010.png`, `denver_2010.png`, `meeting_summary.csv`,
`chicago_gap_blocks.csv`; `git push` ends with `main -> main`; `== end of block 3`. `FAILED`: commit anyway (same block)
and tell Claude.

What to look for in the log: the inputs (NobuiltYear path and `hisdac`), per city the window, per product `k = 4`,
people in the box and the Spearman (= section 17), for Chicago the `gap` / `dense_not_gap` lines (blocks, people, cell
shares BUI > 0 / NobuiltYear > 0), the summary and gap tables, `DONE`.

### 18b. Rerun after the display fixes + 1980 (2026-11-03)

Request `docs/handoff/city_maps_meeting_fix_request.md`. Same mode, same job; display only, the numbers may not change:
scale bar on a white box on every map, the three maps one size and spacing (maps and scatter plots in two
sub-figures), log ticks 0.01 / 0.1 / 1 / 10 ..., one "0 (n blocks)" band only where there are 0 blocks, the Chicago
panel gap vs other dense blocks side by side; + 1980 (v5.6 | GHS-POP, one scatter plot; WorldPop starts in 2000):
`{city}_1980.png` and 1980 rows in `meeting_summary.csv`. Before writing, the job compares rho / blocks / box totals
with the committed `meeting_summary.csv` (2010) and `city_maps_internal_with_fj/city_maps_summary.csv` (1980 and
2010), and the gap table with the committed `chicago_gap_blocks.csv`; a difference stops it with nothing written
(`ERROR: ... differs from ...`). Section 17's maps moved to `city_maps_internal_with_fj/` (README.txt: not for the
meeting; drawn before the display fix).

Rerun 2026-11-03 for `docs/handoff/city_maps_meeting_fix2_request.md` (1980 figures: the "0 (n blocks)" band
label overlapped the lowest tick, the x-axis title was cut): the same two blocks. The 0 band now sits apart from the
lowest tick (gap grows with the decades the axis spans; vertical label on x), at most 7 decade ticks, PNGs saved with
a tight bounding box. The run again compares with the previous outputs (now 2010 + 1980 rows: `meeting_summary.csv`
15 rows).

Block 1, submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh citymeeting
squeue -u $USER
echo "== end of block 1 (success = CHECK OK: 7 inputs for 3 cities x 2 years; NobuiltYear hisdac, one 'city_meeting N' line)"
```

Good: `CHECK OK: 7 inputs for 3 cities x 2 years; NobuiltYear hisdac`, one line `city_meeting N`, one job in `squeue`,
`== end of block 1`. `ERROR: nothing submitted`: send the output and `logs/conus_citymeeting_check.txt` (a missing
`pop_1980.tif` / `1980_BUI.tif` / GHS-POP 1980 = purged from scratch).

Block 2, logs + results (after the job left `squeue`; a few minutes):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
j=$(grep -oE '[0-9]{6,}' logs/conus_citymeeting_jobs.txt)
sacct -j "$j" --format=JobID,JobName%24,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_citymeeting_sacct.txt
seff "$j" > logs/conus_citymeeting_seff.txt
cat logs/conus_citymeeting_sacct.txt
grep -hE "MATCH|differs|DONE" logs/external_city_meeting.$j.out
ls results/validation/conus/external/city_maps_meeting/
git add logs/ results/validation/conus/external/city_maps_meeting
git commit -m "run: meeting city maps, display fixes + 1980 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 2 (success = COMPLETED, 3 MATCH lines, DONE, 8 files listed, push ends with main -> main)"
```

Good: `COMPLETED`; three `MATCH` lines (previous `meeting_summary.csv`: 9 rows, 15 after the 1980 run; `city_maps_summary.csv`: 15 rows;
`chicago_gap_blocks.csv`: 2 rows) and `DONE`; `boston_1980.png`, `boston_2010.png`, `chicago_1980.png`,
`chicago_2010.png`, `chicago_gap_blocks.csv`, `denver_1980.png`, `denver_2010.png`, `meeting_summary.csv`; `git push`
ends with `main -> main`; `== end of block 2`. `ERROR: ... differs from ...` (state `FAILED`, nothing written in the
results folder): commit the logs anyway (same block) and send the line to Claude.

### 18c. Rerun: common scatter axes, gap blocks for every city / year (2026-11-03)

Request `docs/handoff/city_maps_meeting_fix3_request.md`. Same mode, same job, numbers unchanged (checked in the run):
- every scatter plot on one square range, 0.01 - 30,000 people per km2 on both axes, ticks 0.01 / 0.1 / 1 / 10 / 100 /
  1,000 / 10,000 in all six figures; blocks with 0 < v < 0.01 as triangles on the axis edge, "< 0.01 (n)" in the
  legend; 0 blocks on the band "0 (n)" (same width on x and y);
- gap blocks (v5.6 / GHS-POP < 0.25, GHS-POP >= 1,000 per km2) outlined / orange in every city and year, the text
  panel gap vs other dense blocks in every figure ("gap blocks: 0" when none); one table `gap_blocks.csv` (city, year,
  group). Its Chicago 2010 rows are compared with the committed `chicago_gap_blocks.csv`, which the job then removes
  (log line `removed ...`); the `git add` below records the removal. NobuiltYear is one present-day layer, the same
  for 1980 and 2010;
- every figure the same size and layout (an empty, labelled WorldPop slot in 1980), saved with a fixed 0.3 inch white
  margin on every side, so nothing is cut.

Block 1, submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh citymeeting
squeue -u $USER
echo "== end of block 1 (success = CHECK OK: 7 inputs for 3 cities x 2 years; NobuiltYear hisdac, one 'city_meeting N' line)"
```

Good: `CHECK OK: 7 inputs for 3 cities x 2 years; NobuiltYear hisdac`, one line `city_meeting N`, one job in `squeue`,
`== end of block 1`.

Block 2, logs + results (after the job left `squeue`; a few minutes):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
j=$(grep -oE '[0-9]{6,}' logs/conus_citymeeting_jobs.txt)
sacct -j "$j" --format=JobID,JobName%24,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_citymeeting_sacct.txt
seff "$j" > logs/conus_citymeeting_seff.txt
cat logs/conus_citymeeting_sacct.txt
grep -hE "MATCH|differs|removed|DONE" logs/external_city_meeting.$j.out
ls results/validation/conus/external/city_maps_meeting/
git add -A logs/ results/validation/conus/external/city_maps_meeting
git commit -m "run: meeting city maps, common scatter axes + gap blocks for every city / year (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 2 (success = COMPLETED, 3 MATCH lines, removed chicago_gap_blocks.csv, DONE, 8 files, push main -> main)"
```

Good: `COMPLETED`; three `MATCH` lines (`meeting_summary.csv` 15 rows, `city_maps_summary.csv` 15 rows,
`chicago_gap_blocks.csv` 2 rows), `removed .../chicago_gap_blocks.csv`, `DONE`; files `boston_1980.png`,
`boston_2010.png`, `chicago_1980.png`, `chicago_2010.png`, `denver_1980.png`, `denver_2010.png`, `gap_blocks.csv`,
`meeting_summary.csv`; `git push` ends with `main -> main`; `== end of block 2`. `ERROR: ... differs from ...`:
nothing was written; commit the logs anyway (same block) and send the line to Claude.

## 19. NobuiltYear feature test: v5.6 + nby / + nby_age, 1910 / 1940 / 1960 / 1980 / 2010 (2026-11-04)

Request `docs/handoff/nobuiltyear_feature_request.md`; design `docs/conus_plan.md` "NobuiltYear feature test". One
change against v5.6: one more cell feature, either `nby` (HISDAC NobuiltYear = records without a built year, the same
value every year) or `nby_age` (NobuiltYear x the county factor f_c(year) = BUPR_year / BUPR_2015 of the cell's 2010
county, clipped to 0-1; 1 where BUPR_2015 = 0). Configs `conus_rf_v3_u070_nby.yaml` / `conus_rf_v3_u070_nbya.yaml` (v5.6
split, folds, t070 exclusions, search space, 60 candidates). v5.6 is not rerun. No selection rule: both variants are
reported, the user decides. Needs v5.6's outputs of the five years on scratch (sections 12-14), the CONUS cutout, the
meeting-map inputs (section 18) and `$HISDAC_DIR/FBUY/NobuiltYear.tif`. Submitted once; every job waits for the ones it
needs.

| Step | Job | What | Estimate |
|---|---|---|---|
| cutout | 8 cores, 1 h | `grid_cutout.sh --layers NOBUILT` (static, int32, as DEM) | ~3 min |
| features (x 2) | 6 cores, 1 h | 5 years, + nby / nby_age (`nby_age_factor.csv` per era) | ~6 min |
| train (x 2) | 16 cores, 3 h | 5 eras, 60 candidates, comparison with v5.6 | ~30 min |
| predict (x 2) | 32 cores, 1:30 | allocation of the 5 years (nby_age: factors checked = the features') | ~20 min |
| validate (x 2) | 8 cores, 1 h | tracts of the 5 years (gap counties from v5.6) | ~10 min |
| nobuilt_compare | 4 cores, 1 h | tables, people on BUI = 0 cells, city gap blocks, ranks | ~15 min |

10 jobs; ~1.5 h after the first ones start (estimates). Override: `CUTOUT_TIME`, `FEATURES_TIME`, `TRAIN_TIME`,
`PREDICT_TIME`, `VALIDATE_TIME`, `COMPARE_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh nobuilt
squeue -u $USER
echo "== end of block 1 (success = CHECK OK line, PRECHECK: 0 missing, one 'nobuilt_cutout N | nby ... | nobuilt_compare N' line, 10 jobs)"
```

Good: `CHECK OK: 7 inputs for 3 cities x 2 years; ...` (the meeting-map inputs), `PRECHECK: 0 missing of the inputs
(...)`, one line `nobuilt_cutout N | nby features N train N predict N validate N | nbya ... | nobuilt_compare N` (also in
`logs/conus_nobuilt_jobs.txt`), 10 jobs in `squeue`, `== end of block 1`. `MISSING ...` + `ERROR: nothing submitted`:
send the output to Claude (`logs/conus_nobuilt_city_check.txt` holds the city-map check).

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_nobuilt_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
grep -hE "NOBUILT|nby_age factor over|county sums vs" logs/grid_cutout.*.out $(ls -t logs/dasymetric_features.*.out | head -2) 2>/dev/null | tail -12
echo "== end of block 2 (success = states PENDING / RUNNING / COMPLETED, no FAILED)"
```

Good: states `PENDING` / `RUNNING` / `COMPLETED`; once the cutout ran, a `NOBUILT` line (min 0, max 24246, nodata
cells 0); once the features ran, per year of nbya `nby_age factor over N counties: quantiles ...` and `cutout BUPR_<year>
county sums vs county_record_uncertainty.csv: N of N equal`; `== end of block 2`. A `FAILED` job: the jobs after it stay
`PENDING (DependencyNeverSatisfied)`; `scancel` them and send the log.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_nobuilt_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_nobuilt_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_nobuilt_seff.txt
cat logs/conus_nobuilt_sacct.txt
grep -hE "MATCH|differs|DONE" $(ls -t logs/nobuilt_compare.*.out | head -1)
ls results/validation/conus/nobuilt/
git add logs/ results/
git commit -m "run: NobuiltYear feature test nby / nbya, 1910-2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = every job COMPLETED, MATCH gap_blocks.csv 6 rows, DONE, 4 CSVs, push main -> main)"
```

Good: every job `COMPLETED`; `MATCH .../gap_blocks.csv: 6 rows (n_blocks, pop_v56, pop_ghs_pop)` (v5.6's own gap blocks =
the meeting maps'), `DONE`; `nobuilt_cells.csv`, `nobuilt_city_gaps.csv`, `nobuilt_comparison.csv`,
`nobuilt_feature_ranks.csv`; `git push` ends with `main -> main`; `== end of block 3`. Failed jobs: commit anyway (same
block) and tell Claude.

What to look for in the logs: `grid_cutout` (the NOBUILT line), `dasymetric_features` (nbya: factor quantiles, clipped
/ zero counts, `county sums vs ...: N of N equal`), `dasymetric_train` (CV vs v5.6 per era, nby / nby_age in the
importance lines), `dasymetric_predict` (nbya: `nby_age factors = ...`, mass check), `nobuilt_compare` (lines `SUMMARY`:
tract MdAPE / MAPE by set, TEST counties + ranks, people on BUI = 0 cells, city gap blocks, feature ranks).

## 20. v5.4 + NobuiltYear without the filter, 1910 / 1940 / 1960 / 1980 / 2010 (2026-11-04)

Request `docs/handoff/v54_nby_request.md`; design `docs/conus_plan.md` "v5.4 + NobuiltYear (no filter)". Question: if
`nby` carries the record uncertainty as a feature, is the t070 county filter still needed? One change against v5.4:
`Dasy_CONUS_RF_v3_all_nby` = v5.4 (no `exclude_counties`) + `nby` (the NOBUILT layer of section 19). v5.4, v5.6 and v5.6
+ nby are not rerun. The comparison reports county metrics on ALL TEST counties (reporting rule of 2026-11-04). Side by
side, a diagnosis without a model: are the undated records older buildings (FBUY of cells with / without NobuiltYear)?
No selection rule: the user decides. Needs the CONUS cutout with NOBUILT (section 19), v5.4's era files of the five
years on scratch (section 9), the predictions of v5.4 / v5.6 / v5.6 + nby on scratch, the NobuiltYear test results in
git and the meeting-map inputs (section 18).

| Step | Job | What | Estimate |
|---|---|---|---|
| features | 6 cores, 40 min | 5 years, v5.4 features + nby | ~10 min |
| train | 16 cores, 2 h | 5 eras, 60 candidates, all train counties (~2,350-2,490), comparison with v5.4 | ~45 min |
| predict | 32 cores, 1 h | allocation of the 5 years | ~20 min |
| validate | 8 cores, 30 min | tracts of the 5 years (gap counties from v5.6) | ~6 min |
| v54_nby_compare | 4 cores, 45 min | four versions: all TEST counties, tracts, people on BUI = 0 cells, city gap blocks, ranks | ~6 min |
| undated_age_diag | 2 cores, 1 h | FBUY of built cells with / without undated records + county Spearman (no dependency) | ~20 min |

6 jobs; ~1.5 h after the first one starts (estimates from the NobuiltYear test's sacct). Override: `FEATURES_TIME`,
`TRAIN_TIME`, `PREDICT_TIME`, `VALIDATE_TIME`, `COMPARE_TIME`, `DIAG_TIME`.

**CURC maintenance 2026-11-04 (Wed) 06:30-18:30 MT.** Slurm holds a job whose wall time would not end before the
window starts until the window is over. The pre-check prints `TIME ...` lines: the minutes left, the chain estimate and
which jobs would run only after the maintenance (`TIME NOTE: ...`). Submitting is fine either way; the jobs then simply
start at 18:30 MT. Another window: `MAINT_START="YYYY-MM-DD HH:MM" MAINT_END="..." bash sbatch/submit_conus.sh v54nby`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh v54nby
squeue -u $USER
echo "== end of block 1 (success = CHECK OK line, PRECHECK: 0 missing, TIME lines, one 'v54_nby features N ... | undated_age_diag N' line, 6 jobs)"
```

Good: `CHECK OK: ...` (the meeting-map inputs), `PRECHECK: 0 missing of the inputs (...)`, `TIME now ...` + either
`TIME OK: ...`, `TIME NOTE: ... run AFTER the maintenance ...`, `TIME maintenance in progress ...` or `TIME maintenance
window is over ...`; one line `v54_nby features N train N predict N validate N | v54_nby_compare N | undated_age_diag N`
(also in `logs/conus_v54nby_jobs.txt`), 6 jobs in `squeue` (`(ReqNodeNotAvail, Reserved for maintenance)` = waiting for
the window, expected); `== end of block 1`. `MISSING ...` + `ERROR: nothing submitted`: send the output to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_v54nby_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
squeue -u $USER -o "%.10i %.20j %.8T %.30R"
grep -hE "SUMMARY|DONE" $(ls -t logs/undated_age_diag.*.out 2>/dev/null | head -1) 2>/dev/null | tail -4
echo "== end of block 2 (success = states PENDING / RUNNING / COMPLETED, no FAILED)"
```

Good: states `PENDING` / `RUNNING` / `COMPLETED` (pending reason `Dependency`, or `Reserved for maintenance` during the
window); once the diagnosis ran, its `SUMMARY` / `DONE` lines; `== end of block 2`. A `FAILED` job: the jobs after it
stay `PENDING (DependencyNeverSatisfied)`; `scancel` them and send the log.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_v54nby_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_v54nby_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_v54nby_seff.txt
cat logs/conus_v54nby_sacct.txt
grep -hE "MATCH|DIFFERS|differs|DONE" $(ls -t logs/v54_nby_compare.*.out | head -1)
grep -h "DONE" $(ls -t logs/undated_age_diag.*.out | head -1)
ls results/validation/conus/nobuilt/ results/hisdac_uncertainty/undated_age_diag.csv
git add logs/ results/
git commit -m "run: v5.4 + nby without the filter + undated-record age diagnosis, 1910-2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = every job COMPLETED, MATCH lines (gap_blocks.csv 6 rows, nobuilt_cells.csv 10 rows, nobuilt_city_gaps.csv 24 rows), no DIFFERS, DONE twice, v54_nby_* CSVs, push main -> main)"
```

Good: every job `COMPLETED`; `MATCH .../gap_blocks.csv: 6 rows`, `MATCH .../nobuilt_cells.csv: 10 rows` (v5.6 and v5.6 +
nby x 5 years), `MATCH .../nobuilt_city_gaps.csv: 24 rows` (2 versions x 3 cities x 2 years x 2 sets), no `DIFFERS`
(the reported TEST R2 recomputed), `DONE` from both jobs; `v54_nby_comparison.csv`, `v54_nby_cells.csv`,
`v54_nby_city_gaps.csv`, `v54_nby_feature_ranks.csv` next to the unchanged `nobuilt_*` files, and
`undated_age_diag.csv`; `git push` ends with `main -> main`; `== end of block 3`. Failed jobs: commit anyway (same
block) and tell Claude.

What to look for in the logs: `dasymetric_train` (CV vs v5.4 per era, nby in the importance lines), `v54_nby_compare`
(lines `SUMMARY`: county on ALL TEST counties first, then kept / excluded t070 labelled, CV by its own set, tracts,
cells, city gap blocks, rank of nby; a `WARNING ... cells with a prediction differ from Dasy_CONUS_RF_v3_u070` = v5.4's
mask differs in a city box, counted in `mask_diff_cells`), `undated_age_diag` (lines `SUMMARY`: FBUY by group, county
Spearman).

## 21. v5.7 for all census years 1900-2020 (2026-11-04)

Request `docs/handoff/v57_all_years_request.md`; design `docs/conus_plan.md` "v5.7 all years". v5.7
(`Dasy_CONUS_RF_v3_all_nby` = v5.4, no filter, + nby; chosen 2026-11-04) gets the eight missing years (1900 / 1920 /
1930 / 1950 / 1970 / 1990 / 2000 / 2020) as v5.6 did in section 14; the five years run in section 20 stay as they are
(their era blocks in the config are byte for byte as run; a snapshot before the run is checked after it). County
numbers on ALL TEST counties (reporting rule 2026-11-04). Needs the CONUS cutout of all years incl. NOBUILT (sections
9 / 10 / 19), v5.4's era files of the eight years on scratch, v5.6's county features of every tract year (gap
counties), v5.7's five eras on scratch, the external tract sums on scratch (section 8, 2026-10-30) and the meeting-map
inputs (section 18).

| Step | Job | What | Estimate |
|---|---|---|---|
| snapshot | login node, in the pre-check | hashes / rows of the five kept years -> `logs/conus_v57all_kept_years.json` | seconds |
| features | 6 cores, 40 min | 8 years, v5.4 features + nby (`--years`) | ~8 min |
| train | 16 cores, 2:30 | 8 eras, 60 candidates, compared with v5.4 | ~35 min |
| predict | 32 cores, 1:30 | allocation of the 8 years | ~25 min |
| validate | 8 cores, 1 h | every tract year 1910-2020 (gap counties from v5.6) | ~16 min |
| kept_years_check | 1 core, 15 min | the snapshot again: `KEPT YEARS OK` | < 1 min |
| compare_models + metrics_over_time | 1 core, 20 min each | summaries next to v5.4 / v5.6, checked against `v54_nby_comparison.csv` | < 1 min |
| external_city_meeting | 2 cores, 45 min | meeting maps of v5.7 (after predict) + v5.6 recomputed and checked | ~3 min |
| external_evaluate | 2 cores, 30 min | tract comparison with v5.7 as reference (after validate: needs v5.7's tracts) | minutes |

9 jobs, one submit; ~1.5 h after the first one starts. Override: `FEATURES_TIME`, `TRAIN_TIME`, `PREDICT_TIME`,
`VALIDATE_TIME`, `SUMMARY_TIME`, `MEET_TIME`, `EVAL_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh v57all
squeue -u $USER
echo "== end of block 1 (success = CHECK OK line, PRECHECK: 0 missing, SNAPSHOT line, one 'features N | train N | ... | external_evaluate N' line, 9 jobs)"
```

Good: `CHECK OK: ...` (meeting-map inputs of v5.7 and v5.6), `SKIP 1900 tract validation`, `PRECHECK: 0 missing of the
inputs (...) | tract years: 1910 ... 2020`, `SNAPSHOT <n> items of years [1910, 1940, 1960, 1980, 2010] -> logs/...`, one
line `features N | train N | predict N | validate N | kept_years_check N | summary N | metrics_over_time N | city_meeting
N | external_evaluate N` (also in `logs/conus_v57all_jobs.txt`), 9 jobs in `squeue`; `== end of block 1`. `MISSING ...`
+ `ERROR: nothing submitted`: send the output to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_v57all_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
squeue -u $USER -o "%.10i %.20j %.8T %.30R"
echo "== end of block 2 (success = states PENDING / RUNNING / COMPLETED, no FAILED)"
```

Good: `PENDING` (reason `Dependency`) / `RUNNING` / `COMPLETED`; `== end of block 2`. A `FAILED` job: the jobs after it
stay `PENDING (DependencyNeverSatisfied)`; `scancel` them and send the log. A `FAILED` kept_years_check means a kept year
changed: nothing waits for it; send its log.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_v57all_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_v57all_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_v57all_seff.txt
cat logs/conus_v57all_sacct.txt
grep -h "KEPT YEARS" $(ls -t logs/kept_years_check.*.out | head -1)
grep -hE "MATCH|DONE" $(ls -t logs/compare_models.*.out | head -1) $(ls -t logs/metrics_over_time.*.out | head -1)
grep -hE "MATCH|DONE" $(ls -t logs/external_city_meeting.*.out | head -1) $(ls -t logs/external_evaluate.*.out | head -1)
V=results/validation/conus/Dasy_CONUS_RF_v3_all_nby
ls $V/summary_by_year.csv $V/mdape_by_year.png $V/county_metrics_by_year.csv $V/mdape_over_time.png \
   results/validation/conus/external/city_maps_meeting_v57/meeting_summary_v56_v57.csv \
   results/validation/conus/external/external_comparison_v57.csv
git status --short results/validation/conus/external/city_maps_meeting/ results/validation/conus/external/external_comparison_v56.csv
git add logs/ results/
git commit -m "run: v5.7 all years 1900-2020 + summaries + meeting maps v5.7 + external comparison v5.7 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = every job COMPLETED, KEPT YEARS OK, MATCH lines, DONE lines, the six files listed, nothing under city_maps_meeting/ or external_comparison_v56.csv changed, push main -> main)"
```

Good: every job `COMPLETED`; `KEPT YEARS OK: <n> items`; `MATCH v54_nby_comparison.csv ...` (3 versions x county /
tract, in both summaries), `MATCH .../city_maps_meeting/meeting_summary.csv` + `gap_blocks.csv` (v5.6 recomputed) and
`MATCH .../external_comparison_v56.csv` (v5.6 / v5.4 / product rows unchanged), a `DONE` per job; the six files listed;
`git status` prints nothing for the v5.6 meeting folder and the v56 table; `git push` ends with `main -> main`; `== end
of block 3`. Failed jobs or `KEPT YEARS DIFFERS`: commit anyway (same block) and tell Claude.

What to look for in the logs: `dasymetric_train` (CV vs v5.4 per new era, nby in the importance lines),
`compare_models` (`county TEST, before allocation` table: all TEST first, kept / excluded t070 labelled; tract MdAPE
by part), `metrics_over_time` (v5.7 minus v5.4 / minus v5.6 per year), `external_city_meeting` (`SUMMARY v5.6 vs v5.7
side by side`), `external_evaluate` (tract MdAPE / MAPE per product with v5.7, v5.6, v5.4 columns).

## 22. v5.7 with nby_age instead of nby, 1910 / 1940 / 1960 / 1980 / 2010 (2026-11-18)

Request `docs/handoff/v57_nbya_request.md` (Stefan 2026-11-17 item 1); design `docs/conus_plan.md` "v5.7 with nby_age
instead of nby". One change against v5.7: `Dasy_CONUS_RF_v3_all_nbya` = v5.7's eras of the five years with `nby` ->
`nby_age` (NobuiltYear x the county's BUPR_year / BUPR_2015, clipped 0-1; the feature of the NobuiltYear test, section
19). v5.4, v5.6, v5.7 and v5.6 + nby_age are not rerun. County metrics on ALL TEST counties (reporting rule); the choice
is by county CV RMSE on v5.7's CV counties only, the user decides. Needs the CONUS cutout with NOBUILT (section 19),
v5.7's era files of the five years on scratch, the predictions of v5.4 / v5.6 / v5.7 / v5.6 + nby_age on scratch, the
nobuilt / v54_nby results in git and the meeting-map inputs (section 18).

| Step | Job | What | Estimate |
|---|---|---|---|
| config check | login node, in the pre-check | the config = v5.7's eras with nby -> nby_age, every other setting as v5.7 (`CONFIG OK`) | seconds |
| features | 6 cores, 40 min | 5 years, v5.7 features with nby_age; factors -> `<era>/nby_age_factor.csv` | ~5 min |
| factor check | 1 core, 15 min | factors = the NobuiltYear test's (common counties), county features = v5.7's with nby -> nby_age (`FACTORS OK`; else train never starts) | < 1 min |
| train | 16 cores, 2 h | 5 eras, 60 candidates, compared with v5.7 | ~21 min |
| predict | 32 cores, 1 h | allocation of the 5 years | ~14 min |
| validate | 8 cores, 30 min | tracts of the 5 years (gap counties from v5.6) | ~4 min |
| v57_nbya_compare | 4 cores, 45 min | five versions: all TEST counties, tracts, people on BUI = 0 cells, city gap blocks, ranks, f_c summary, CV rule; checks against v54_nby_* / nobuilt_* | ~5 min |

6 jobs, one submit; ~1 h after the first one starts (from v54nby's sacct). Override: `FEATURES_TIME`, `FACTOR_TIME`,
`TRAIN_TIME`, `PREDICT_TIME`, `VALIDATE_TIME`, `COMPARE_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh v57nbya
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK, CHECK OK, PRECHECK: 0 missing, one 'features N | factor_check N | ... | v57_nbya_compare N' line, 6 jobs)"
```

Good: `CONFIG OK: configs/conus_rf_v3_all_nbya.yaml = ...`, `CHECK OK: ...` (meeting-map inputs), `PRECHECK: 0 missing
of the inputs (...)`, one line `features N | factor_check N | train N | predict N | validate N | v57_nbya_compare N` (also
in `logs/conus_v57nbya_jobs.txt`), 6 jobs in `squeue`; `== end of block 1`. `CONFIG DIFFERS` / `MISSING ...` + `ERROR:
nothing submitted`: send the output to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_v57nbya_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
squeue -u $USER -o "%.10i %.20j %.8T %.30R"
grep -hE "FACTORS|SUMMARY nby_age" $(ls -t logs/v57_nbya_factors.*.out 2>/dev/null | head -1) 2>/dev/null
echo "== end of block 2 (success = states PENDING / RUNNING / COMPLETED, no FAILED; FACTORS OK once the factor check ran)"
```

Good: `PENDING` (reason `Dependency`) / `RUNNING` / `COMPLETED`; once the factor check ran, `FACTORS OK: 5 years, ...`;
`== end of block 2`. A `FAILED` factor check (`FACTORS DIFFER` or `ERROR: ...`): train / predict / validate / compare
stay `PENDING (DependencyNeverSatisfied)`; `scancel` them and send the log. Any other `FAILED` job: the same.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_v57nbya_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_v57nbya_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_v57nbya_seff.txt
cat logs/conus_v57nbya_sacct.txt
grep -h "FACTORS" $(ls -t logs/v57_nbya_factors.*.out | head -1)
grep -hE "MATCH|RULE|DONE" $(ls -t logs/v57_nbya_compare.*.out | head -1)
ls results/validation/conus/nobuilt/v57_nbya_*.csv
git add logs/ results/
git commit -m "run: v5.7 with nby_age instead of nby, 1910-2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = every job COMPLETED, FACTORS OK, 8 MATCH lines, RULE line, DONE, 7 v57_nbya_*.csv, push main -> main)"
```

Good: every job `COMPLETED`; `FACTORS OK: 5 years, ...`; seven `MATCH` lines in the compare log (`v54_nby_comparison.csv`
with v5.4 / v5.6 / v5.7 / areal weighting, `nobuilt_comparison.csv` twice (tracts, county), `v54_nby_cells.csv`,
`nobuilt_cells.csv`, `v54_nby_city_gaps.csv`, `nobuilt_city_gaps.csv`) + `MATCH .../gap_blocks.csv` from the city part;
`RULE: v5.7 + nby_age has the lower county CV RMSE in k of 5 years ...`; `DONE`; seven files `v57_nbya_{comparison,
cells, city_gaps, feature_ranks, factor_summary, factor_check, cv_rule}.csv` (`factor_check` from the factor job)
next to the unchanged `nobuilt_*` / `v54_nby_*`; `git push` ends with `main -> main`; `== end of block 3`.
Failed jobs: commit anyway (same block) and tell Claude.

What to look for in the logs: `v57_nbya_factors` (lines `SUMMARY nby_age factor f_c per year`: how small f_c is in the
early years, `nby_kept_share`), `dasymetric_train` (CV vs v5.7 per era, nby_age in the importance lines),
`v57_nbya_compare` (lines `SUMMARY`: county on ALL TEST counties first, kept / excluded t070 labelled, CV + ranks,
tracts, cells, city gap blocks, f_c, the CV rule; `RULE` line).

## 23. PLURAL on v5.7: six variants, 1940 / 1980 / 2010 (2026-11-19)

Request `docs/handoff/v57_plural_density_request.md` part A (Stefan 2026-11-17 item 2); design `docs/conus_plan.md`
"PLURAL on v5.7". `Dasy_CONUS_RF_v3_all_nby_{plc,plcc,pq3,pq5,pe3,pe5}` = v5.7's eras of the three PLURAL years +
`plural`, the plural blocks of the v5.6 PLURAL test (section 13 / `docs/conus_plan.md` "PLURAL grid test"). v5.6,
v5.7 and the v5.6 + plural versions are not rerun; the PLURAL / PLURALC cutout layers exist already. County metrics on
ALL TEST counties (reporting rule); the choice is by county CV RMSE vs v5.7 only, the user decides. Needs the CONUS
cutout with PLURAL / PLURALC / NOBUILT, v5.7's era files of the three years and the predictions of v5.6 / v5.7 on
scratch, the v5.6 PLURAL test, nobuilt and plural_grid results in git.

| Step | Job | What | Estimate |
|---|---|---|---|
| config check | login node, in the pre-check | six configs = v5.7's eras + plural, plural blocks as the v5.6 test, every other setting as v5.7 (`CONFIG OK`) | seconds |
| features x 6 | 6 cores, 40 min each, side by side | 3 years, v5.7 features + plural; classed: breaks -> `<era>/plural_breaks.csv` | ~5 min |
| features check | 1 core, 15 min | county plural + breaks = the v5.6 test's, other county features = v5.7's (`FEATURES OK`; else train never starts) | < 1 min |
| train x 6 | 16 cores, 2 h each | 3 eras, 60 candidates, compared with v5.7 | ~15 min |
| predict x 6 | 32 cores, 1 h each | allocation of the 3 years | ~10 min |
| validate x 6 | 8 cores, 30 min each | tracts of the 3 years (gap counties from v5.6) | ~4 min |
| v57_plural_compare | 4 cores, 1 h | v5.7 + six, v5.6 + six (reference): all TEST counties, tracts, people on BUI = 0 cells, ranks, CV rule; checks against v54_nby_* / plural_comparison.csv | ~10 min |

26 jobs, one submit; ~1 h after the first one starts if the six chains run side by side (estimate). Override:
`FEATURES_TIME`, `CHECK_TIME`, `TRAIN_TIME`, `PREDICT_TIME`, `VALIDATE_TIME`, `COMPARE_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh v57plural
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK, PRECHECK: 0 missing, one 'plc features N | ... | v57_plural_compare N' line, 26 jobs)"
```

Good: `CONFIG OK: 6 configs = ...`, `PRECHECK: 0 missing of the inputs (...)`, maybe `NOTE: k v5.6 + plural predictions
not on scratch` (their cell rows are left out; fine), one line `plc features N | ... | pe5 train N predict N validate N
| features_check N | v57_plural_compare N` (also in `logs/conus_v57plural_jobs.txt`), 26 jobs in `squeue`;
`== end of block 1`. `CONFIG DIFFERS` / `MISSING ...` + `ERROR: nothing submitted`: send the output to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_v57plural_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
squeue -u $USER -o "%.10i %.20j %.8T %.30R"
grep -hE "FEATURES" $(ls -t logs/v57_plural_features.*.out 2>/dev/null | head -1) 2>/dev/null
echo "== end of block 2 (success = states PENDING / RUNNING / COMPLETED, no FAILED; FEATURES OK once the check ran)"
```

Good: `PENDING` (reason `Dependency`) / `RUNNING` / `COMPLETED`; once the check ran, `FEATURES OK: 6 variants x 3
years, ...`; `== end of block 2`. A `FAILED` features check (`FEATURES DIFFER` or `ERROR: ...`): every train / predict /
validate / compare stays `PENDING (DependencyNeverSatisfied)`; `scancel` them and send the log. Any other `FAILED`
job: the same.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_v57plural_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_v57plural_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_v57plural_seff.txt
cat logs/conus_v57plural_sacct.txt
grep -h "FEATURES" $(ls -t logs/v57_plural_features.*.out | head -1)
grep -hE "MATCH|RULE|DONE" $(ls -t logs/v57_plural_compare.*.out | head -1)
ls results/validation/conus/plural_grid_v57/
git add logs/ results/
git commit -m "run: PLURAL on v5.7, six variants, 1940 / 1980 / 2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = every job COMPLETED, FEATURES OK, 4 MATCH lines, 7 RULE lines, DONE, 5 plural_v57_*.csv, push main -> main)"
```

Good: every job `COMPLETED`; `FEATURES OK: 6 variants x 3 years, ...`; four `MATCH` lines in the compare log
(`v54_nby_comparison.csv` with v5.6 / v5.7 / areal weighting, `plural_comparison.csv` twice (tracts, county),
`v54_nby_cells.csv`); six lines `RULE: v57_<variant> has the lower county CV RMSE in k of 3 years ...` + `RULE: the user
decides ...`; `DONE`; five files `plural_v57_{comparison, cells, feature_ranks, cv_rule, features_check}.csv`;
`git push` ends with `main -> main`; `== end of block 3`. Failed jobs: commit anyway (same block) and tell Claude.

What to look for in the logs: `v57_plural_features` (per variant / year: plural = the v5.6 test's, breaks),
`dasymetric_train` (CV vs v5.7 per era, plural in the importance lines), `v57_plural_compare` (lines `SUMMARY`: county
on ALL TEST counties first, kept / excluded t070 labelled, CV + ranks, tracts and their change vs the own base, people
on cells, ranks of plural / nby, the CV rule; `RULE` lines).

## 24. City boxes by density class + cell types, v5.7 and v5.7 + PLURAL pq5 (2026-11-19)

Requests `docs/handoff/v57_plural_density_request.md` part B (Stefan 2026-11-17 item 4) and
`docs/handoff/city_density_run_request.md` (two versions + cell-type shares); design `docs/conus_plan.md` "City boxes by
density class" (+ "Run request 2026-11-19"). One job (2 cores, 30 min; `DENS_TIME`). Inputs = the meeting maps' (section
18) + the cell types: `pop_{2010,1980}.tif` of v5.7 and of `Dasy_CONUS_RF_v3_all_nby_pq5` (section 23) on scratch,
GHS-POP / WorldPop under `$DATA_ROOT/raw/external`, the cutout's `layers/BUI/{2010,1980}_BUI.tif`, NobuiltYear (as the
meeting maps: `$HISDAC_DIR/FBUY/NobuiltYear.tif`), and in git `city_maps_meeting_v57/meeting_summary_v56_v57.csv` +
`gap_blocks.csv`. v5.7 is checked against them; pq5 is not (no earlier numbers; logged). Other versions:
`citydensity <VERSION> <LABEL>` with `DENS_CHECK_WITH=<meeting_summary_a_b.csv>` (or `none`), and `DENS_EXTRA=<V=LABEL>`
(or `none`) before the submit line.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh citydensity
squeue -u $USER
echo "== end of block 1 (success = CHECK OK, NobuiltYear line, 'v5.7_pq5 ... NOT checked', one 'city_density N (... extra ...)' line)"
```

Good: `input NobuiltYear /pl/active/.../FBUY/NobuiltYear.tif (hisdac)`, `extra version Dasy_CONUS_RF_v3_all_nby_pq5
(v5.7_pq5): whole box NOT checked (no earlier numbers)`, `CHECK OK: inputs for 3 cities x 2 years`, one line `city_density
N (Dasy_CONUS_RF_v3_all_nby v5.7; extra Dasy_CONUS_RF_v3_all_nby_pq5=v5.7_pq5)`; `== end of block 1`. `ERROR: nothing
submitted` (`MISSING ...` / `ERROR: ...`): send the output to Claude.

Block 2, close the loop (after the job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
j=$(grep -oE '[0-9]{6,}' logs/conus_citydensity_jobs.txt | head -1)
sacct -j "$j" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU | tee logs/conus_citydensity_sacct.txt
seff "$j" | tee logs/conus_citydensity_seff.txt
grep -hE "MATCH|add up|NOT checked|DONE|ERROR" logs/external_city_density.$j.out
ls results/validation/conus/external/city_density_classes_v57/
git add logs/ results/validation/conus/external/city_density_classes_v57/
git commit -m "run: city boxes by density class + cell types, v5.7 and v5.7 + PLURAL pq5 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 2 (success = COMPLETED, 2 MATCH lines, 2 'classes add up', 'cell types add up', DONE, 2 CSV + 12 PNG, push main -> main)"
```

Good: `COMPLETED`; in the log `MATCH .../meeting_summary_v56_v57.csv: ... whole-box numbers of v5.7`, `MATCH
.../gap_blocks.csv: 12 gap / dense_not_gap groups`, `classes add up to all` twice (v5.7, pq5), `cell types add up: 6
city-years`, `v5.7_pq5 (...): whole box NOT checked`, `DONE`; files `density_class_summary.csv`,
`cell_type_shares.csv`, six `<city>_<year>.png` + six `<city>_<year>_cell_types.png`; `git push` ends with `main ->
main`; `== end of block 2`. A `FAILED` job or an `ERROR` line (e.g. `whole box differs`, `of the gap blocks differs`):
commit the log anyway (same block) and tell Claude.

## 25. PLURAL at county level only: pq5 / plc models with the county plural, 1940 / 1980 / 2010 (2026-11-19)

Request `docs/handoff/plural_countymean_request.md`; design `docs/conus_plan.md` "PLURAL at county level only". No
features or training: `Dasy_CONUS_RF_v3_all_nby_{pq5,plc}cm` predict with the trained models of pq5 / plc (section
23), every cell's plural replaced by its county's plural (`model_from`, `plural: {cell_value: county_mean}`). A cause
check of the tract loss of PLURAL, not a selection; the interpretation rule is fixed and printed first in the compare
log. Needs on scratch the pq5 / plc era models + county features and the v5.7 / pq5 / plc predictions (section 23), v5.6's
county features (gap counties), the CONUS cutout with PLURAL / NOBUILT; in git the plural_grid_v57 tables.

| Step | Job | What | Estimate |
|---|---|---|---|
| config check + snapshot | login node, in the pre-check | cm configs = PLURAL configs + county_mean / model_from (`CONFIG OK`); sha256 of the reused models -> `logs/conus_pluralcm_models.json` (`SNAPSHOT OK`) | < 1 min |
| pluralcm_variance | 4 cores, 1 h | between / within county variance of plural / bui / nby / bldg_size (no model) | ~15 min |
| predict x 2 | 32 cores, 1 h each | TEST check of the reused model, then allocation of the 3 years | ~15 min |
| validate x 2 | 8 cores, 30 min each | tracts of the 3 years (gap counties from v5.6) | ~9 min |
| pluralcm_compare | 4 cores, 1 h | model check, five versions: counties, tracts, cells, built contrast, rule; checks against plural_v57_* | ~15 min |

6 jobs, one submit; ~40 min after the first one starts (estimate). Override: `DIAG_TIME`, `PREDICT_TIME`,
`VALIDATE_TIME`, `COMPARE_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh pluralcm
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK, PRECHECK: 0 missing, SNAPSHOT OK: 15 files, one 'variance N | pq5cm predict N validate N | plccm ... | compare N' line, 6 jobs)"
```

Good: `CONFIG OK: 2 cm configs = ...`, `PRECHECK: 0 missing of the inputs (...)`, `SNAPSHOT OK: 15 files of 2 PLURAL
versions x 3 years -> logs/conus_pluralcm_models.json`, one line `variance N | pq5cm predict N validate N | plccm predict
N validate N | compare N` (also in `logs/conus_pluralcm_jobs.txt`), 6 jobs in `squeue`; `== end of block 1`. `CONFIG
DIFFERS` / `MISSING ...` + `ERROR: nothing submitted`: send the output to Claude. `NOTE: ... exists already` is fine (a
rerun overwrites the cm folder).

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_pluralcm_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
squeue -u $USER -o "%.10i %.20j %.8T %.30R"
grep -hE "^.{9}INFO MODEL|ERROR" $(ls -t logs/dasymetric_predict.*.out | head -2) 2>/dev/null | cut -c1-200
echo "== end of block 2 (success = states PENDING / RUNNING / COMPLETED, no FAILED; MODEL ... -> OK lines once the predicts started)"
```

Good: `PENDING` (reason `Dependency`) / `RUNNING` / `COMPLETED`; once a predict job started, three lines `MODEL
Dasy_CONUS_RF_v3_all_nby_<v>cm era Y<year>: ... -> OK` per job; `== end of block 2`. A `FAILED` predict (`not the same
model` or another `ERROR`): its validate and the compare stay `PENDING (DependencyNeverSatisfied)`; `scancel` them and
send the log.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_pluralcm_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_pluralcm_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_pluralcm_seff.txt
cat logs/conus_pluralcm_sacct.txt
grep -hE "VARIANCE OK|ERROR" $(ls -t logs/pluralcm_variance.*.out | head -1)
grep -hE "MODEL|MATCH|RULE: [a-z]|DONE|ERROR" $(ls -t logs/pluralcm_compare.*.out | head -1) | cut -c1-200
ls results/validation/conus/plural_grid_v57/countymean/
git add logs/ results/
git commit -m "run: PLURAL at county level only, pq5cm / plccm, 1940 / 1980 / 2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = every job COMPLETED, VARIANCE OK, 6 MODEL ... OK, 3 MATCH lines, 6 RULE result lines, DONE, 6 pluralcm_*.csv, push main -> main)"
```

Good: every job `COMPLETED`; `VARIANCE OK: 3 years x 5 features, ...`; in the compare log six `MODEL
Dasy_CONUS_RF_v3_all_nby_<v>cm <year> <- ...: OK` lines, three `MATCH` lines (`plural_v57_comparison.csv`,
`plural_v57_cells.csv`, `contrast people = cell people`), six lines `RULE: <pq5|plc> <year> all tracts: ... -> <outcome>`
(+ the rule text first and `RULE: a cause check ...` last), `DONE`; six files `pluralcm_{comparison, cells,
built_contrast, rule, model_check, variance_split}.csv`; `git push` ends with `main -> main`; `== end of block 3`.
Failed jobs: commit anyway (same block) and tell Claude.

What to look for in the logs: `pluralcm_compare` lines `SUMMARY` (county numbers = the PLURAL versions', tracts by set
and their change vs v5.7, people on cells, built contrast, variance table, the interpretation table) and `RULE`.

## 26. DEGURBA boxes: rural / peri-urban / urban by the Degree of Urbanisation, 8 new boxes + 3 cities (2026-11-21)

Request `docs/handoff/rural_boxes_request.md`; design `docs/conus_plan.md` "DEGURBA boxes". Classes A = GHS-SMOD R2023A
(main), B = the stage I rules on v5.7's density (check). Box choice once by a fixed rule (`select` job, only while
`rural_boxes.boxes` of `configs/external_grids.yaml` is empty; it writes the 8 boxes there), then the `run` job. Needs
on scratch the v5.7 / v5.7 pq5 predictions 1980 / 2010 and the cutout BUI (as section 24), in `$DATA_ROOT` GHS-POP /
WorldPop (section 8), GHS-SMOD (block 0) and `processed/census_conus/counties_2010.gpkg`, in git the meeting table.
The earlier `city_density_classes_v57/` is not touched.

| Step | Job | What | Estimate |
|---|---|---|---|
| 0 | login node | GHS-SMOD 1980 / 2010 (~31 MB) + GHSL Data Package PDF | minutes |
| select | `degurba_select` | candidates per county, 8 boxes -> config + `boxes_selected.csv` | 4 cores, 1 h wall |
| run | `degurba_run` | 11 boxes x 2 years, A / B classes, cell types, 22 PNGs | 4 cores, 1 h wall |

Block 0, GHS-SMOD download (login node, not a job):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
PRODUCTS=ghs_smod bash sbatch/external_download.sh 2>&1 | tee logs/ghs_smod_download.txt
ls -l $DATA_ROOT/raw/external/ghs_smod/
echo "== end of block 0 (success = 2 'size ok' lines, 2 sha256 lines, the class-code lines, ghs_smod: ok)"
```

(`$DATA_ROOT` comes from `source sbatch/cluster_env.sh`; if `ls` says it is empty, run `source sbatch/cluster_env.sh`
first.) Good: `GHS_SMOD_E1980_..._V2_0.tif: size ok (14642448 bytes)` and `E2010 ... (16230068 bytes)`, two `sha256`
lines, `docs/GHSL_Data_Package_2023.pdf (...)`, lines `SMOD class codes in the Data Package` with 30 / 23 / 22 / 21 / 13 /
12 / 11 / 10 next to the class names (or `pdftotext not found`), two header lines (`ESRI:54009` or a Mollweide WKT, 1000 m
res, nodata), `ghs_smod: ok`. A `WARNING ... size changed`, codes other than these, or `FAILED`: send the output to
Claude before block 1.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
mkdir -p logs
bash sbatch/submit_conus.sh degurbaboxes
squeue -u $USER
echo "== end of block 1 (success = 'BOXES EMPTY', CHECK OK, a 'box selection job N' line, one 'select N | run M' line)"
```

Good: `boxes in configs/external_grids.yaml: BOXES EMPTY`, `CHECK OK: inputs for 2 years; boxes EMPTY`, `input NobuiltYear
... (hisdac)`, `box selection job N (the run waits for it)`, `select N | run M`; `== end of block 1`. `MISSING ...` /
`ERROR: nothing submitted`: send the output to Claude. (If the boxes are chosen already the select job is left out:
`boxes chosen already`, then only `run M`.)

Block 2, close the loop (after both jobs left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
cat logs/conus_degurbaboxes_jobs.txt
for j in $(grep -oE '[0-9]{6,}' logs/conus_degurbaboxes_jobs.txt); do
    sacct -j "$j" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU
    seff "$j"
done | tee logs/conus_degurbaboxes_sacct.txt
grep -hE "CHOSEN|SELECT OK|SMOD codes in the counties|ERROR" logs/degurba_select.*.out
grep -hE "RULE|MATCH|add up|DONE|ERROR" logs/degurba_run.*.out
git diff --stat configs/external_grids.yaml
ls results/validation/conus/external/degurba_boxes_v57/
git add logs/ configs/external_grids.yaml results/validation/conus/external/degurba_boxes_v57/
git commit -m "run: DEGURBA boxes, 8 rural / peri-urban boxes chosen + classes A / B, v5.7 and v5.7 pq5 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 2 (success = 2 COMPLETED, 8 CHOSEN, SELECT OK, MATCH, 'classes add up', 'cell types add up', DONE, config +8 lines, push main -> main)"
```

Good: both jobs `COMPLETED`; select log: eight `... -> CHOSEN` lines (one per region x type; `REFUSED` lines before
them are normal), `SMOD codes in the counties`, `SELECT OK`; run log: `RULE A`, `RULE B` (gap filling < 15 km2, 5-of-8
smoothing repeated, built-up condition NOT used; per box `gap blocks filled`, `blocks added by smoothing`), `MATCH .../meeting_summary_v56_v57.csv`, `classes add up to all`, `cell types add up`,
`DONE`; `git diff --stat` shows `configs/external_grids.yaml` changed (the 8 boxes); in the folder 5 CSV
(`boxes_selected`, `density_class_summary`, `cell_type_shares`, `totals_side_by_side`, `box_classes`) + 16 maps + 22
cell-type PNGs; `git push` ends with `main -> main`; `== end of block 2`. A `FAILED` job or an `ERROR` line (e.g.
`SMOD codes [..] not in the config's code table`, `every rural candidate in ... refused`, `whole box differs`): commit
anyway (same block) and tell Claude.

What to look for in the run log: `SUMMARY totals` (our / product per A class | B class | full blocks | whole box),
`SUMMARY per box type` (pooled city / peri_urban / rural blocks), `SUMMARY cell types per box type`.

## 27. Unbuilt-cell overlap: same cells as GHS-POP / WorldPop, 11 DEGURBA boxes (2026-11-21)

Request `docs/handoff/unbuilt_overlap_request.md`; design `docs/conus_plan.md` "Unbuilt-cell overlap". One job, after
section 26: the same boxes (the 8 in `configs/external_grids.yaml` + 3 cities; not chosen again) and cell values, the
run's `cell_type_shares.csv` in git as the check. Same inputs as section 26 (scratch predictions, cutout BUI, GHS-POP /
WorldPop, GHS-SMOD, NobuiltYear). 4 cores, 1 h wall (`OVERLAP_TIME`).

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh unbuiltoverlap
squeue -u $USER
echo "== end of block 1 (success = 'BOXES SET 8', CHECK OK, one 'overlap N' line)"
```

Good: `boxes in configs/external_grids.yaml: BOXES SET 8`, `CHECK OK: inputs for 2 years; boxes SET`, the
`cell_type_shares.csv` input line without MISSING, `overlap N`; `== end of block 1`. `ERROR: nothing submitted`: send
the output to Claude.

Block 2, close the loop (after the job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
j=$(grep -oE '[0-9]{6,}' logs/conus_unbuiltoverlap_jobs.txt | head -1)
sacct -j "$j" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU | tee logs/conus_unbuiltoverlap_sacct.txt
seff "$j" | tee logs/conus_unbuiltoverlap_seff.txt
grep -hE "RULE overlap|within 0 - 1|MATCH|DONE|ERROR" logs/unbuilt_overlap.$j.out
ls -l results/validation/conus/external/degurba_boxes_v57/unbuilt_overlap.*
git status --short results/
git add logs/ results/validation/conus/external/degurba_boxes_v57/unbuilt_overlap.*
git commit -m "run: unbuilt-cell overlap with GHS-POP / WorldPop, 11 DEGURBA boxes (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 2 (success = COMPLETED, 'within 0 - 1', MATCH cell_type_shares, DONE, 2 files, push main -> main)"
```

Good: `COMPLETED`; `RULE overlap ...`, `overlaps within 0 - 1: N rows`, `MATCH .../cell_type_shares.csv: N group sums`,
`DONE`; `unbuilt_overlap.csv` and `unbuilt_overlap.png`; `git status --short results/` lists only these two (the run's
other tables unchanged); `git push` ends with `main -> main`; `== end of block 2`. `FAILED` or an `ERROR` line (e.g.
`people of v57 in ... here, ... in cell_type_shares.csv`): commit the log anyway (same block) and tell Claude.

What to look for in the log: `SUMMARY box types` (per box type x year x subset x group x pair: overlap_dist /
overlap_amount / overlap_random / Spearman).

## 28. 1980 missed cells: GHS-POP / GHS-BUILT on HISDAC unbuilt cells, PLURAL capture (2026-11-25)

Request `docs/handoff/missed_cells_1980_request.md`; design `docs/conus_plan.md` "1980 missed cells". One job, no model
change. Needs on scratch the v5.7 / v5.7 pq5 / v5.4 predictions 1980 and the cutout zones / BUI / PLURAL 1980, in
`$DATA_ROOT` GHS-POP 1980 (section 8), GHS-SMOD 1980 (section 26) and GHS-BUILT-S 1980 (block 0), in git the DEGURBA
boxes' `cell_type_shares.csv` (box check). 8 cores, 3 h wall (`MISSED_TIME`, `MISSED_TASKS`; estimate).

Block 0, GHS-BUILT-S download (login node, not a job; ~1.5 GB):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
PRODUCTS=ghs_built bash sbatch/external_download.sh 2>&1 | tee logs/ghs_built_download.txt
source sbatch/cluster_env.sh
ls -l $DATA_ROOT/raw/external/ghs_built/
echo "== end of block 0 (success = 'size ok (1463166581 bytes)', one sha256 line, one header line, ghs_built: ok)"
```

Good: `GHS_BUILT_S_E1980_GLOBE_R2023A_54009_100_V1_0.tif: size ok (1463166581 bytes)`, one `sha256` line, a header line
(`ESRI:54009` or a Mollweide WKT, res 100, dtype, nodata), `ghs_built: ok`. A `WARNING ... size changed` or `FAILED`:
send the output to Claude before block 1.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
mkdir -p logs
bash sbatch/submit_conus.sh missed1980
squeue -u $USER
echo "== end of block 1 (success = CHECK OK, a 'remoteness' line, one 'missed_cells N' line)"
```

Good: `CHECK OK: inputs for 1980 (3 maps, ['v57', 'pq5', 'v54']), block_rows 512`, `remoteness: ...` (PLACEDIST 1980
found, or `PLURAL only`), `NobuiltYear source: hisdac`, `missed_cells N`; `== end of block 1`. `MISSING ...` / `ERROR:
nothing submitted`: send the output to Claude.

Block 2, close the loop (after the job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
j=$(grep -oE '[0-9]{6,}' logs/conus_missed1980_jobs.txt | head -1)
sacct -j "$j" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU | tee logs/conus_missed1980_sacct.txt
seff "$j" | tee logs/conus_missed1980_seff.txt
grep -hE "RULE|remoteness|census 1980|MATCH|capture:|DONE|ERROR" logs/missed_cells.$j.out
ls -l results/validation/conus/missed_cells_1980/
git add logs/ results/validation/conus/missed_cells_1980/
git commit -m "run: 1980 missed cells, GHS-POP / GHS-BUILT on HISDAC unbuilt cells + PLURAL capture (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 2 (success = COMPLETED, census check, MATCH cell_type_shares, capture line, DONE, 5 files, push main -> main)"
```

Good: `COMPLETED`; `RULE ...` lines (no threshold, county class, groups), `v5.7 county sums = census 1980: N counties`,
`MATCH .../cell_type_shares.csv: 297 box sums (11 boxes x ...)`, `capture: the GHS score >= every other score ...`,
`DONE`; 3 CSV + 2 PNG; `git push` ends with `main -> main`; `== end of block 2`. `FAILED` (e.g. `OUT_OF_MEMORY`: rerun
block 1 with `MISSED_TASKS=12 bash sbatch/submit_conus.sh missed1980`; `TIMEOUT`: `MISSED_TIME=06:00:00`) or an `ERROR`
line (e.g. `box ... here, ... in cell_type_shares.csv`, `county sums != census`): commit the log anyway (same block)
and tell Claude.

What to look for in the log: `mask / outside` and `GHS people: ... outside the mask` lines, `SUMMARY unbuilt shares by
county class`, `SUMMARY county class x cell class`, `SUMMARY capture`, `SUMMARY Spearman`.

## 29. Cap allocation 1980: county caps per cell group x scores inside, 1980 tracts (2026-11-25)

Request `docs/handoff/cap_allocation_1980_request.md`; design `docs/conus_plan.md` "Cap allocation 1980". One job, no
new dasymetric training. Needs everything of section 28 (it rereads the same cells) plus `tracts_1980.gpkg` in
`$DATA_ROOT/processed/tract` and, in git, `county_missed_1980.csv` (section 28's result), v5.7's
`tract_errors_1980.csv`, the v5.7 / plc county features 1980, the split and `excluded_counties_t070.csv`. 12 cores,
3 h wall (`CAP_TASKS`, `CAP_TIME`; estimate).

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
mkdir -p logs
bash sbatch/submit_conus.sh cap1980
squeue -u $USER
echo "== end of block 1 (success = CHECK OK line, one 'cap_allocation N' line)"
```

Good: `CHECK OK: inputs for 1980, caps [...] x scores [...], block_rows 512`, `remoteness: ...`, `NobuiltYear source:
hisdac`, `cap_allocation N`; `== end of block 1`. `MISSING ...` / `ERROR: nothing submitted`: send the output to Claude.

Block 2, close the loop (after the job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
j=$(grep -oE '[0-9]{6,}' logs/conus_cap1980_jobs.txt | head -1)
sacct -j "$j" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU | tee logs/conus_cap1980_sacct.txt
seff "$j" | tee logs/conus_cap1980_seff.txt
grep -hE "RULE|MATCH|census 1980|cap model|group capture:|DONE|ERROR" logs/cap_allocation.$j.out
ls -l results/validation/conus/cap_allocation_1980/
git add logs/ results/validation/conus/cap_allocation_1980/
git commit -m "run: cap allocation 1980, county caps per cell group x scores, 1980 tracts (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 2 (success = COMPLETED, 3 MATCH lines, 2 cap model lines, DONE, 7 files, push main -> main)"
```

Good: `COMPLETED`; `RULE ...` lines; `v5.7 county sums = census 1980`; three `MATCH` lines (`county_missed_1980.csv`,
cap v57 + score v57 = v5.7 cells, the tract sums of `tract_errors_1980.csv`); two `cap model ...` lines (model,
model_noplural); `group capture: ...`; `DONE`; 7 files (6 tables + 1 PNG); `git push` ends with `main -> main`.
`FAILED` (`OUT_OF_MEMORY`: rerun block 1 with `CAP_TASKS=16 bash sbatch/submit_conus.sh cap1980`; `TIMEOUT`:
`CAP_TIME=06:00:00`) or an `ERROR` line: commit the log anyway (same block) and tell Claude.

What to look for in the log: `tracts 1980: ...` and `tract part ...` lines (tracts / counties per part), the per
combination lines (renormalized counties, zero-score groups), `SUMMARY cap model`, `SUMMARY pooled group shares`,
`SUMMARY tract MdAPE`, `SUMMARY tract d_mdape`, `SUMMARY group capture`.

## 30. Cap transfer: group shares learned in 2010, applied to 1940 / 1960 / 1980 / 2010 (2026-11-26)

Request `docs/handoff/cap_transfer_request.md`; design `docs/conus_plan.md` "Cap transfer (learn 2010, apply
1940-1980)". One job (`cap_allocation.py transfer`), no new dasymetric training. Needs GHS-POP 2010 (section 8),
GHS-BUILT-S total + NRES 2015 (block 0), the v5.7 predictions / cutout zones / BUI of 1940 / 1960 / 1980 / 2010, pq5 and
PLURAL of 1940 / 1980 / 2010, NobuiltYear, `tracts_{YEAR}.gpkg`, and in git v5.7's `tract_errors_{YEAR}.csv` / county
features, `county_missed_1980.csv` (fixed county classes), `county_record_uncertainty.csv`, the split and
`excluded_counties_t070.csv`. 12 cores, 4 h wall (`TRANSFER_TASKS`, `TRANSFER_TIME`; estimate). The 1980 results of
section 29 are not touched.

Block 0, GHS-BUILT-S 2015 total + NRES download (login node, IO only, 2.3 GB; minutes):

```bash
cd /projects/jaju1407/HPC
git pull
PRODUCTS=ghs_built_2015 bash sbatch/external_download.sh 2>&1 | tee logs/external_download_ghs_built_2015.txt
echo "== end of block 0 (success = '== ...E2015...: size ok' twice, two sha256 lines, 'ghs_built_2015: ok')"
```

Good: `GHS_BUILT_S_E2015_...tif: size ok (1967811165 bytes)`, `GHS_BUILT_S_NRES_E2015_...tif: size ok (308623638
bytes)`, two `sha256` lines, two header lines (`ESRI:54009`, 100 m), summary `ghs_built_2015: ok`. `WARNING: ... size
changed` or `ERROR`: send the output to Claude.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
mkdir -p logs
bash sbatch/submit_conus.sh captransfer
squeue -u $USER
echo "== end of block 1 (success = FEATURES + CHECK OK lines, one 'cap_transfer N' line)"
```

Good: `FEATURES common to the eras of [2010, 1940, 1960, 1980] ... (9): [...]`, `CHECK OK: inputs for [2010, 1940,
1960, 1980] ...`, `NobuiltYear source: ...`, `cap_transfer N`; no `NRES ... not found` warning; `== end of block 1`.
`MISSING ...` / `ERROR: nothing submitted`: send the output to Claude.

Block 2, close the loop (after the job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
j=$(grep -oE '[0-9]{6,}' logs/conus_captransfer_jobs.txt | head -1)
sacct -j "$j" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU | tee logs/conus_captransfer_sacct.txt
seff "$j" | tee logs/conus_captransfer_seff.txt
grep -hE "FEATURES|RULE|MATCH|census (1940|1960|1980|2010)|cap model|f_c |DONE|ERROR|NRES" logs/cap_transfer.$j.out
ls -l results/validation/conus/cap_transfer/
git add logs/ results/validation/conus/cap_transfer/
git commit -m "run: cap transfer, group shares learned in 2010 applied to 1940-2010, tracts (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 2 (success = COMPLETED, 4 MATCH lines, 2 cap model lines, DONE, 7 files, push main -> main)"
```

Good: `COMPLETED`; `RULE ...` lines; `v5.7 county sums = census <year>` for the four years; four `MATCH <year>: v57 +
v57 = v5.7 ...` lines; two `cap model P / B ...` lines; four `f_c <year>` lines; `DONE`; 7 files (6 tables + 1 PNG);
`git push` ends with `main -> main`. `FAILED` (`OUT_OF_MEMORY`: rerun block 1 with `TRANSFER_TASKS=16 bash
sbatch/submit_conus.sh captransfer`; `TIMEOUT`: `TRANSFER_TIME=08:00:00`) or an `ERROR` line: commit the log anyway
(same block) and tell Claude.

What to look for in the log: `tracts <year>: ...` and `tract part ...` lines (tracts / counties per part and year),
`bres_negative_cells` in the 2010 cell line, the per combination lines (renormalized counties, zero-score groups),
`SUMMARY cap models`, `SUMMARY f_c by year`, `SUMMARY pooled group shares`, `SUMMARY tract mdape`, `SUMMARY tract
d_mdape`.

## 31. Unit ratios part B: allocated people per record / built cell vs county tract error (2026-11-26)

Request `docs/handoff/unit_ratios_request.md`; design `docs/conus_plan.md` "Unit ratios". Part A ran on the laptop
(`python src/validation/unit_ratios.py local`, tracked files; results committed). Part B is one job: v5.7 predictions,
cutout zones / BUI / BUPR of 1940 / 1960 / 1980 / 2010, NobuiltYear, and in git v5.7's `tract_errors_{YEAR}.csv`,
`county_record_uncertainty.csv`, `county_missed_1980.csv`, `excluded_counties_t070.csv`. 8 cores, 1 h (`RATIOS_TIME`;
estimate).

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
mkdir -p logs
bash sbatch/submit_conus.sh unitratios
squeue -u $USER
echo "== end of block 1 (success = CHECK OK line, one 'unit_ratios N' line)"
```

Good: `CHECK OK: inputs for [1940, 1960, 1980, 2010], block_rows 512`, `NobuiltYear source: ...`, `unit_ratios N`;
`== end of block 1`. `MISSING ...` / `ERROR: nothing submitted`: send the output to Claude.

Block 2, close the loop (after the job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
j=$(grep -oE '[0-9]{6,}' logs/conus_unitratios_jobs.txt | head -1)
sacct -j "$j" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU | tee logs/conus_unitratios_sacct.txt
seff "$j" | tee logs/conus_unitratios_seff.txt
grep -hE "RULE|census (1940|1960|1980|2010)|counties with >=|DONE|ERROR" logs/unit_ratios.$j.out
ls -l results/validation/conus/unit_ratios/
git add logs/ results/validation/conus/unit_ratios/
git commit -m "run: unit ratios part B, allocated people per record / built cell vs tract MdAPE (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 2 (success = COMPLETED, 4 census lines, DONE, 8 files, push main -> main)"
```

Good: `COMPLETED`; two `RULE` lines; `v5.7 county sums = census <year>` for the four years; four `<year>: N counties,
...` lines; `DONE`; 8 files in the folder (part A's 5 + `allocated_ratios.csv`, `ratio_vs_tract.csv`,
`ratio_vs_tract.png`); `git push` ends with `main -> main`. `FAILED` (`TIMEOUT`: `RATIOS_TIME=03:00:00`) or an `ERROR`
line: commit the log anyway (same block) and tell Claude.

What to look for in the log: the BUPR share on the v5.7 cells per year (`BUPR on the v5.7 cells ... of ... in the county
table`), `SUMMARY alloc_*` (county medians by class), `SUMMARY Spearman ...`.

## 32. Strata: PLURAL area type x cell group, scores inside the strata; v5.7 + NTL / NTLV (+ PLURAL), 2010 (2026-11-26)

Request `docs/handoff/strata_request.md`; design `docs/conus_plan.md` "Strata (PLURAL area type x cell group)". Four
new versions, 2010 only: `Dasy_CONUS_RF_v3_all_nby_{ntl,ntlv,pq5ntl,pq5ntlv}` = v5.7's era Y2010 + `ntl` / `ntlv` /
`ntl` + `plural` / `ntlv` + `plural` (the pq5 plural block), every other setting = v5.7's. Then one strata job (1940 /
1980 / 2010): v5.7's people per county x area type x cell group kept, the cells inside each stratum ordered by another
model (1940 / 1980: pq5; 2010: pq5 + the four new), the score per stratum chosen on TRAIN-county tracts, reported on
TEST-county tracts. v5.7 itself is not changed or rerun. GHS-SMOD 2010 enters only the two PLURAL breaks. Needs the
CONUS cutout with NTL / NTLV / PLURAL / NOBUILT (exist since sections 6 / 7 / 13 / 19), v5.7's era Y2010 and the
v5.7 / pq5 predictions of 1940 / 1980 / 2010 on scratch, GHS-SMOD 2010 (section 26 block 0), tracts.

| Step | Job | What | Estimate |
|---|---|---|---|
| config check | login node, in the pre-check | four configs = v5.7's Y2010 + additions, plural block = pq5's, layers in the study area (`CONFIG OK`); `strata.sh --check` (`CHECK OK`) | seconds |
| features x 4 | 6 cores, 40 min each, side by side | 2010, v5.7 features + ntl / ntlv (+ plural, quantile breaks) | ~3 min |
| train x 4 | 16 cores, 2 h each | era Y2010, 60 candidates, compared with v5.7 | ~10 min |
| predict x 4 | 32 cores, 1 h each | allocation 2010 | ~6 min |
| validate x 4 | 8 cores, 30 min each | 2010 tracts (gap counties from v5.6) | ~3 min |
| strata | 12 cores, 3 h | breaks (2010), strata, ~50 stratum swaps + combined + full models per year, TEST report | ~30-60 min |
| compare_models | 1 core, 20 min | v5.7 / pq5 / the four, 2010: county CV / all TEST, tracts (reference rows) | < 1 min |

18 jobs, one submit; ~1-1.5 h after the first one starts (estimate). Override: `FEATURES_TIME`, `TRAIN_TIME`,
`PREDICT_TIME`, `VALIDATE_TIME`, `STRATA_TIME`, `STRATA_TASKS`, `SUMMARY_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh strata
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK, CHECK OK, PRECHECK: 0 missing, one 'ntl features N | ... | strata N | compare_models N' line, 18 jobs)"
```

Good: `CONFIG OK: [...] = v5.7's era Y2010 + {...}`, `CHECK OK: inputs for [2010, 1940, 1980] (breaks from 2010), ...`,
four lines `input 2010 score <new> ... (made by this chain)`, `PRECHECK: 0 missing of the inputs (...)`, one line `ntl
features N train N predict N validate N | ... | strata N | compare_models N` (also in `logs/conus_strata_jobs.txt`), 18
jobs in `squeue`; `== end of block 1`. `CONFIG DIFFERS` / `MISSING ...` + `ERROR: nothing submitted`: send the output to
Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_strata_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
squeue -u $USER -o "%.10i %.20j %.8T %.30R"
grep -hE "BREAKS|MATCH|DONE|ERROR" $(ls -t logs/strata.*.out 2>/dev/null | head -1) 2>/dev/null
echo "== end of block 2 (success = states PENDING / RUNNING / COMPLETED, no FAILED; BREAKS / MATCH lines once strata runs)"
```

Good: `PENDING` (reason `Dependency`) / `RUNNING` / `COMPLETED`; once the strata job runs, `BREAKS t1 = ..., t2 = ...`
and `MATCH <year>: score v57 everywhere = v5.7 ...`; `== end of block 2`. A `FAILED` job: the later ones of its chain
(and strata / compare_models) stay `PENDING (DependencyNeverSatisfied)`; `scancel` them and send the log.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_strata_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_strata_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_strata_seff.txt
cat logs/conus_strata_sacct.txt
grep -hE "BREAKS|agreement|MATCH|RULE|DONE|ERROR" $(ls -t logs/strata.*.out | head -1)
ls results/validation/conus/strata/
git add logs/ results/
git commit -m "run: strata (PLURAL area type x cell group) + v5.7 + NTL / NTLV (+ PLURAL) 2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = every job COMPLETED, BREAKS, 3 MATCH lines, 3 RULE lines, DONE, 7 files in strata/, push main -> main)"
```

Good: every job `COMPLETED`; `BREAKS t1 = ..., t2 = ... from N cells: ...` + `agreement 0.xxxx`; three `MATCH` lines
(2010, 1940, 1980); three `RULE` lines; `DONE`; seven files in `results/validation/conus/strata/` (`breaks.csv`,
`strata_cells.csv`, `stratum_scores.csv`, `chosen.csv`, `test_metrics.csv`, `strata_mdape.png`,
`model_comparison_2010.csv`); `git push` ends with `main -> main`; `== end of block 3`. Failed jobs: commit anyway
(same block) and tell Claude.

What to look for in the log: `strata` (the confusion matrix PLURAL type x SMOD class, the area type shares per year,
one line per stratum with the TRAIN MdAPE of every score and the choice, `SUMMARY` tables: chosen, TRAIN / TEST d MdAPE
per stratum and score, TEST MdAPE by method and part); `compare_models` (the four new versions next to v5.7 / pq5).

## 33. Strata 2: coordinate search over the 9 strata (2010) + 2000 / 2020 (2026-12-02)

Request `docs/handoff/strata2_request.md`; design `docs/conus_plan.md` "Strata 2 (search + 2000 / 2020)". One submit:
NTLV 2020 (VIIRS-like **Version2**: Version1 has no plain 2020 file) checked and cut, new eras `Y2000` of
`Dasy_CONUS_RF_v3_all_nby_ntl` and `Y2000` / `Y2020` of `Dasy_CONUS_RF_v3_all_nby_ntlv` (v5.7's era of the year +
the feature, `--years`; their 2010 eras and the NTL / NTLV 2000 / 2010 cut files must stay as they are: snapshot +
`kept_years_check`), then one `strata2` job: the 2010 coordinate search (start = section 32's chosen set, its TEST
numbers reproduced first) and 2000 / 2020 (area type from PLURAL 2010 with the same breaks; (a) the final 2010 set
transferred by feature, (b) per-year selection), reported on TEST-county tracts. v5.7 itself is not changed or rerun.

| Step | Job | What | Estimate |
|---|---|---|---|
| block 0 | login node | `VERSION=2 YEARS=2020 bash sbatch/ntlv_download.sh` -> `$DATA_ROOT/raw/ntl/viirs_like/v2/2020/` (md5) | 1-2 min |
| pre-check | login node | `strata.py config` (`CONFIG OK`), inputs, `strata2.sh --check` (`CHECK OK`), kept-years snapshots `logs/conus_strata2_kept_{ntl,ntlv}.json` | seconds |
| ntlv_check | 2 cores, 20 min | NTLV sources 2000 / 2010 (v1) / 2020 (v2): CRS, coverage, values -> `results/cutout/conus/ntlv_check.csv` | ~1 min |
| cutout | 4 cores, 1 h | `grid_cutout.sh --layers NTLV --years 2020` (only the 2020 file is written) | ~5 min |
| features / train / predict / validate | as section 32 | + ntl: 2000; + ntlv: 2000 / 2020 (after the cut); validate every year of the version | ~30 min per chain |
| kept_years_check x 2 | 1 core | the 2010 eras (+ NTL / NTLV 2000 / 2010 cut files) = snapshot: `KEPT YEARS OK` | < 1 min |
| strata2 | 12 cores, 1:30 h | three year passes (2010, 2000, 2020), ~45 swaps per year, searches on tract vectors | ~10-20 min |
| compare_models | 1 core, 20 min | v5.7 / + ntl / + ntlv, 2000 / 2020 -> `strata2/model_comparison_2000_2020.csv` | < 1 min |

14 jobs; ~1.5 h after the first one starts (estimate). Override: `CUTOUT_TIME`, `FEATURES_TIME`, `TRAIN_TIME`,
`PREDICT_TIME`, `VALIDATE_TIME`, `STRATA2_TIME`, `STRATA2_TASKS`, `SUMMARY_TIME`.

Block 0, NTLV 2020 download (login node; ~80 MB from Harvard Dataverse):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
VERSION=2 YEARS=2020 bash sbatch/ntlv_download.sh 2>&1 | tee logs/ntlv_download_v2_2020.txt
ls -l /projects/jaju1407/data/raw/ntl/viirs_like/v2/2020/
echo "== end of block 0 (success = 2020_Version2.zip: md5 ok, one .tif unpacked, no WARNING, == done)"
```

Good: `== Dataverse API reached: dataset version 10 1 | license CC0 1.0`, `2020_Version2.zip: downloading file id
13295279` then `md5 ok (79M)`, one `.tif` in the listing, no `WARNING`, `== done`. `WARNING: ... md5 changed` or `has N
.tif files`, or `ERROR`: stop and send the log (no route to Dataverse: the laptop route of section 7, block 0, into
`viirs_like/v2/2020/`).

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
bash sbatch/submit_conus.sh strata2
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK, NTLV 2020 source, CHECK OK, PRECHECK: 0 missing, 2 SNAPSHOT lines, one 'ntlv_check N | ... | strata2 N | compare_models N' line, 14 jobs)"
```

Good: `CONFIG OK: [...] = v5.7's era Y2010 (+ the eras {'ntl': [2000], 'ntlv': [2000, 2020]}) + {...}`, `NTLV 2020
source: .../v2/2020/<name>.tif`, `CHECK OK: search inputs for [2010, 2000, 2020], ...`, lines `input 2000 score ntl ...
(made by this chain)` (3 of them), `AREA TYPE 2000: PLURAL 2010 ...` / `AREA TYPE 2020: ...`, `LAYER SOURCE 2020: NTLV
Version2 2020 ...`, `PRECHECK: 0 missing of the inputs (...)`, `SNAPSHOT n items of years [2010] -> logs/conus_strata2_kept_ntl.json`
(and `_ntlv.json`), one line `ntlv_check N | cutout NTLV 2020 N | ntl features N ... kept N | ntlv ... | strata2 N |
compare_models N` (also in `logs/conus_strata2_jobs.txt`), 14 jobs in `squeue`; `== end of block 1`. `CONFIG DIFFERS`
/ `MISSING ...` + `ERROR: nothing submitted`: send the output to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_strata2_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
squeue -u $USER -o "%.10i %.20j %.8T %.30R"
grep -hE "KEPT YEARS" $(ls -t logs/kept_years_check.*.out 2>/dev/null | head -2) 2>/dev/null
grep -hE "MATCH|FINAL|TRANSFER|PER YEAR|DONE|ERROR" $(ls -t logs/strata2.*.out 2>/dev/null | head -1) 2>/dev/null
echo "== end of block 2 (success = states PENDING / RUNNING / COMPLETED, no FAILED; KEPT YEARS OK x 2 once they ran)"
```

Good: `PENDING` (reason `Dependency`) / `RUNNING` / `COMPLETED`; `KEPT YEARS OK: n items (years [2010])` twice; once
strata2 runs: `MATCH 2010: ... = the strata run's test_metrics.csv`, `FINAL 2010 after N passes (converged True)`,
`TRANSFER 2000 / 2020`, `PER YEAR ...`; `== end of block 2`. A `FAILED` job: the later ones of its chain (and strata2 /
compare_models) stay `PENDING (DependencyNeverSatisfied)`; `scancel` them and send the log.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_strata2_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_strata2_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_strata2_seff.txt
cat logs/conus_strata2_sacct.txt
grep -hE "KEPT YEARS" $(ls -t logs/kept_years_check.*.out | head -2)
grep -hE "BREAKS|MATCH|FINAL|TRANSFER|PER YEAR|AREA TYPE|LAYER SOURCE|DONE|ERROR" $(ls -t logs/strata2.*.out | head -1)
ls results/validation/conus/strata2/
git add logs/ results/
git commit -m "run: strata 2 (2010 coordinate search; 2000 / 2020 + ntl / + ntlv eras, transfer and per-year sets) (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = every job COMPLETED, KEPT YEARS OK x 2, MATCH lines, FINAL ... converged True, DONE, 7 files in strata2/, push main -> main)"
```

Good: every job `COMPLETED`; `KEPT YEARS OK` twice; `MATCH 2010: strata cells ...`, `MATCH 2010: {'v5.7': 'v5.7',
'start': 'combined'} = the strata run's test_metrics.csv`, `MATCH <year>: score v57 everywhere = v5.7 ...` for 2010 /
2000 / 2020; `FINAL 2010 after N passes (converged True)`; `DONE`; seven files in `results/validation/conus/strata2/`
(`search_path.csv`, `final_set.csv`, `transfer_rules.csv`, `chosen_by_year.csv`, `test_metrics.csv`,
`strata2_mdape.png`, `model_comparison_2000_2020.csv`); `git push` ends with `main -> main`; `== end of block 3`.
`converged False` is not a failure (max 5 passes reached; the set after pass 5 is reported): tell Claude. Failed jobs:
commit anyway (same block) and tell Claude.

## 34. Strata 3: NTLV Version2 for every year, selection and transfer redone (2026-12-03)

Request `docs/handoff/strata3_ntlv2_request.md`; design `docs/conus_plan.md` "Strata 3 (NTLV Version2 for every
year)". User decision 2026-12-03: the VIIRS-like NTL **Version2** in 2000 / 2010 / 2020 (Strata 2 had Version1 in 2000 /
2010). One submit: Version2 sources checked, new cutout layer `NTLV2` cut (the NTL / NTLV cut files must stay: snapshot +
`kept_years_check`), `ntl_qa` pair check (NTLV2 2020 = NTLV 2020, else the chain stops; Version1 vs Version2 2000 / 2010
logged), new versions `Dasy_CONUS_RF_v3_all_nby_ntlv2` (2000 / 2010 / 2020; twin check of Y2020 against `_ntlv`) and
`_pq5ntlv2` (2010), then one `strata3` job (2010 chosen from scratch, 2000 / 2020 transfer + per year; the strata2
rows recomputed and checked) and `compare_models`. v5.7 and the Strata / Strata 2 results are not changed.

| Step | Job | What | Estimate |
|---|---|---|---|
| block 0 | login node | `VERSION=2 YEARS="2000 2010" bash sbatch/ntlv_download.sh` -> `viirs_like/v2/{2000,2010}/` (md5) | 2-4 min |
| pre-check | login node | `strata.py config` (`CONFIG OK` + `CONFIG OK strata3`), NTLV2 sources, inputs, `strata3.sh strata3 --check` (`CHECK OK`), snapshot `logs/conus_strata3_kept.json` | seconds |
| ntlv_check | 2 cores, 20 min | NTLV2 sources 2000 / 2010 / 2020 -> `results/cutout/conus/ntlv2_check.csv` | ~1 min |
| cutout | 4 cores, 1 h | `grid_cutout.sh --layers NTLV2` (three files) | ~5 min |
| ntl_qa | 8 cores, 45 min | NTLV2 QA + pair NTLV / NTLV2: 2020 identical (else FAILED), 2000 / 2010 logged -> `strata3/ntlv_v1_v2.csv` | ~5 min |
| kept_years_check | 1 core | NTL / NTLV cut files = snapshot: `KEPT YEARS OK` | < 1 min |
| + ntlv2 | features 6 / train 16 / predict 32 / validate 8 cores | three eras; twin features check between features and train (stops the chain on a difference), twin models check after predict (report only) | ~1 h |
| + pq5ntlv2 | as + ntlv2 | era Y2010 | ~40 min |
| strata3 | 12 cores, 1:30 h | three year passes (2010, 2000, 2020) with the new and the strata2 score maps | ~15-25 min |
| compare_models | 1 core, 20 min | v5.7 / + ntl / + ntlv / + ntlv2 / + pq5ntlv2, 2000 / 2010 / 2020 -> `strata3/model_comparison_ntlv2.csv` | < 1 min |

16 jobs; ~2 h after the first one starts (estimate). Override: `CUTOUT_TIME`, `QA_TIME`, `FEATURES_TIME`, `TRAIN_TIME`,
`PREDICT_TIME`, `VALIDATE_TIME`, `STRATA3_TIME`, `STRATA3_TASKS`, `SUMMARY_TIME`.

Block 0, Version2 2000 / 2010 download (login node; ~250 MB from Harvard Dataverse):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
VERSION=2 YEARS="2000 2010" bash sbatch/ntlv_download.sh 2>&1 | tee logs/ntlv_download_v2_2000_2010.txt
ls -l /projects/jaju1407/data/raw/ntl/viirs_like/v2/2000/ /projects/jaju1407/data/raw/ntl/viirs_like/v2/2010/ /projects/jaju1407/data/raw/ntl/viirs_like/v2/2020/
echo "== end of block 0 (success = 2000_Version2.zip and 2010_Version2.zip: md5 ok, one .tif each, no WARNING, == done)"
```

Good: `== Dataverse API reached: dataset version 11 0 | license CC0 1.0`, `2000_Version2.zip: downloading file id
13295261` then `md5 ok (86M)`, `2010_Version2.zip: downloading file id 13295266` then `md5 ok (150M)`, one `.tif` in
each of the three listings (2020 from section 33), no `WARNING`, `== done`; `== end of block 0`. `WARNING: ... md5
changed` or `has N .tif files`, or `ERROR`: stop and send the log (no route to Dataverse: the laptop route of section 7,
block 0, into `viirs_like/v2/<year>/`).

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
bash sbatch/submit_conus.sh strata3
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK + CONFIG OK strata3, 3 NTLV2 source lines, CHECK OK, PRECHECK: 0 missing, SNAPSHOT 5 items, one 'ntlv_check N | ... | strata3 N | compare_models N' line, 16 jobs)"
```

Good: `CONFIG OK: [...]` and `CONFIG OK strata3: ['Dasy_CONUS_RF_v3_all_nby_ntlv2', 'Dasy_CONUS_RF_v3_all_nby_pq5ntlv2']
= v5.7's era Y2010 (+ the eras {'ntlv2': [2000, 2020]}) + {...}`, `NTLV2 2000 source: .../v2/2000/<name>.tif` (and 2010,
2020), `CHECK OK: strata3 inputs for [2010, 2000, 2020], ...`, lines `input <year> score ntlv2 ... (made by this chain)`
(3) and `pq5ntlv2` (1), `REFERENCE 2010 (strata2): sets ['start', 'search'], full [...]` (and 2000 / 2020), `AREA TYPE
2000: PLURAL 2010 ...` / `2020`, `LAYER SOURCE ...` x 3, `PRECHECK: 0 missing of the inputs (...)`, `SNAPSHOT 5 items of
years [] -> logs/conus_strata3_kept.json`, one line `ntlv_check N | cutout NTLV2 N | ntl_qa N | kept N | ntlv2 features N
twin N train N predict N twin_models N validate N | pq5ntlv2 ... | strata3 N | compare_models N` (also in
`logs/conus_strata3_jobs.txt`), 16 jobs in `squeue`; `== end of block 1`. A `NOTE: ... exists` line is fine. `CONFIG
DIFFERS` / `MISSING ...` + `ERROR: nothing submitted`: send the output to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_strata3_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
squeue -u $USER -o "%.10i %.20j %.8T %.30R"
grep -hE "PAIR MATCH|NTL QA failed" $(ls -t logs/ntl_qa.*.out 2>/dev/null | head -1) 2>/dev/null
grep -hE "KEPT YEARS" $(ls -t logs/kept_years_check.*.out 2>/dev/null | head -1) 2>/dev/null
grep -hE "TWIN|SAME MODEL|MODEL DIFFERS" $(ls -t logs/strata3.*.out 2>/dev/null | head -3) 2>/dev/null
echo "== end of block 2 (success = states PENDING / RUNNING / COMPLETED, no FAILED; PAIR MATCH 2020, KEPT YEARS OK, TWIN FEATURES OK once they ran)"
```

Good: `PENDING` (reason `Dependency`) / `RUNNING` / `COMPLETED`; once they ran `PAIR MATCH 2020: NTLV2 = NTLV (values and
nodata)`, `KEPT YEARS OK: 5 items (years [])`, `TWIN FEATURES OK Y2020: ... equal (exact) after {'ntlv': 'ntlv2'}`, and
later `SAME MODEL Y2020 ...` or `MODEL DIFFERS Y2020 ...` (both are results, not failures: tell Claude which);
`== end of block 2`. A `FAILED` job: the later ones of its chain stay `PENDING (DependencyNeverSatisfied)`; `scancel`
them and send the log.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_strata3_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_strata3_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_strata3_seff.txt
cat logs/conus_strata3_sacct.txt
grep -hE "PAIR" $(ls -t logs/ntl_qa.*.out | head -1)
grep -hE "KEPT YEARS" $(ls -t logs/kept_years_check.*.out | head -1)
grep -hE "BREAKS|MATCH|SINGLE|SEARCH|FINAL|TRANSFER|AREA TYPE|LAYER SOURCE|TWIN|SAME MODEL|MODEL DIFFERS|DONE|ERROR" $(ls -t logs/strata3.*.out | head -3)
ls results/validation/conus/strata3/
git add logs/ results/
git commit -m "run: strata 3 (NTLV Version2 for 2000 / 2010 / 2020: + ntlv2 / + pq5ntlv2, selection and transfer redone) (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = every job COMPLETED, PAIR MATCH 2020, KEPT YEARS OK, TWIN FEATURES OK, MATCH lines for strata2's rows, DONE, 9 files in strata3/, push main -> main)"
```

Good: every job `COMPLETED`; `PAIR NTLV/NTLV2 2000 ...` / `2010` / `2020` lines and `PAIR MATCH 2020`; `KEPT YEARS OK`;
`TWIN FEATURES OK Y2020` and one of `SAME MODEL Y2020` / `MODEL DIFFERS Y2020`; `MATCH 2010: strata cells ...`, `MATCH
<year>: score v57 everywhere = v5.7 ...` and `MATCH <year>: {...} = strata2's test_metrics.csv` for 2010 / 2000 / 2020;
`FINAL 2010: ...`, `TRANSFER 2000 / 2020`, `DONE`; nine files in `results/validation/conus/strata3/` (`search_path.csv`,
`final_set.csv`, `transfer_rules.csv`, `chosen_by_year.csv`, `test_metrics.csv`, `strata3_mdape.png`,
`model_comparison_ntlv2.csv`, `ntlv_v1_v2.csv`, `twin_2020.csv`) and `ntlv2_check.csv`, `ntlv2_qa.csv`,
`ntlv_ntlv2_pair.csv` in `results/cutout/conus/`; `git push` ends with `main -> main`;
`== end of block 3`. Failed jobs: commit anyway (same block) and tell Claude.

## 35. County type models (Stefan point 5, second half) (2026-12-05)

Request `docs/handoff/county_type_request.md`; design `docs/conus_plan.md` "County type models (Stefan point 5, second
half)". One submit: config + input checks + a snapshot of the files read, `classify` (county type from county PLURAL,
threshold from the 2010 DEGURBA county share; guard >= 300 TRAIN counties per type and year, else the chain stops), two
new versions `Dasy_CONUS_RF_v3_all_nby_ct` (two models per year) and `_ctf` (one model + `ctype`) for 1940 / 1980 /
2010, the kept-files check, the six-strata job and `compare_models`. v5.7 and earlier results are not changed. No new
data (GHS-POP 2010 / GHS-SMOD 2010 are on the cluster).

| Step | Job | What | Estimate |
|---|---|---|---|
| pre-check | login node | `county_type.py config` (`CONFIG OK`), files, `county_type.sh classify --check` / `strata --check` (`CHECK OK`), snapshot `logs/conus_countytype_kept.json` | seconds |
| classify | 8 cores, 1:30 h | DEGURBA 2010 county classes, s, t, types 1940 / 1980 / 2010, guard -> `county_type/county_type.csv`, `threshold.csv` | ~10-20 min |
| ct, ctf | features 6 / train 16 / predict 32 / validate 8 cores | three eras each (ct: two searches per era) | ~1 h each, in parallel |
| kept_years_check | 1 core | the v5.7 maps / plc county features / strata3 maps = snapshot: `KEPT YEARS OK` | < 1 min |
| strata | 12 cores, 1:30 h | six strata 1940 / 1980 / 2010 (+ strata3's 2010 sets checked) | ~15-25 min |
| compare_models | 1 core, 20 min | v5.7 / ct / ctf + county type parts -> `county_type/model_comparison.csv` | < 1 min |

12 jobs; ~1.5-2 h after the first one starts (estimate). Override: `CLASSIFY_TIME`, `FEATURES_TIME`, `TRAIN_TIME`,
`PREDICT_TIME`, `VALIDATE_TIME`, `COUNTYTYPE_TIME`, `COUNTYTYPE_TASKS`, `SUMMARY_TIME`.

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh countytype
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK, two CHECK OK lines, PRECHECK: 0 missing, SNAPSHOT 11 items, one 'classify N | ct ... | ctf ... | kept N | strata N | compare_models N' line, 12 jobs)"
```

Good: `CONFIG OK: ['Dasy_CONUS_RF_v3_all_nby_ct', 'Dasy_CONUS_RF_v3_all_nby_ctf'] = v5.7's eras [...] + {...}`, `CHECK
OK: classify inputs (...)`, `CHECK OK: county type strata inputs for [1940, 1980, 2010], ...` with lines `input <year>
score ct ... (made by this chain)` (and ctf) and `input county_type ... (made by this chain)`, `PRECHECK: 0 missing of
the inputs (...)`, `SNAPSHOT 11 items of years [] -> logs/conus_countytype_kept.json`, one line `classify N | ct
features N train N predict N validate N | ctf features N ... | kept N | strata N | compare_models N` (also in
`logs/conus_countytype_jobs.txt`), 12 jobs in `squeue`; `== end of block 1`. A `NOTE: ... exists` line is fine. `CONFIG
DIFFERS` / `MISSING ...` + `ERROR: nothing submitted`: send the output to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_countytype_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
squeue -u $USER -o "%.10i %.20j %.8T %.30R"
grep -hE "THRESHOLD|GUARD|TYPES" $(ls -t logs/county_type.*.out 2>/dev/null | tail -1) 2>/dev/null
echo "== end of block 2 (success = states PENDING / RUNNING / COMPLETED, no FAILED; THRESHOLD and GUARD OK once classify ran)"
```

Good: `PENDING` (reason `Dependency`) / `RUNNING` / `COMPLETED`; once classify ran `THRESHOLD s = ... -> t = ...`,
`TYPES 1940 / 1980 / 2010: {...}` and `GUARD OK: every type has >= 300 TRAIN counties ...`; `== end of block 2`.
`GUARD FAILED: ...` (classify FAILED, the rest `DependencyNeverSatisfied`): a result, not a bug: `scancel` the rest, go
to block 3 and tell Claude the counts. Another `FAILED` job: `scancel` the pending ones and send the log.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_countytype_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_countytype_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_countytype_seff.txt
cat logs/conus_countytype_sacct.txt
grep -hE "KEPT YEARS" $(ls -t logs/kept_years_check.*.out | head -1)
grep -hE "CAVEAT|THRESHOLD|TYPES|GUARD|MATCH|SINGLE|SEARCH|TEST MdAPE|DONE|ERROR" $(ls -t logs/county_type.*.out | head -2)
ls results/validation/conus/county_type/
git add logs/ results/
git commit -m "run: county type models (ct / ctf 1940 / 1980 / 2010, six strata) (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = every job COMPLETED, GUARD OK, KEPT YEARS OK, MATCH lines incl. strata3's test_metrics, DONE x 2, 7 files in county_type/, push main -> main)"
```

Good: every job `COMPLETED`; `GUARD OK`, `KEPT YEARS OK: 11 items`, `MATCH <year>: score v57 everywhere = v5.7 ...` for
1940 / 1980 / 2010, `MATCH 2010: {...} = strata3's test_metrics.csv`, `SINGLE` / `SEARCH` lines for each year, `DONE`
(classify and strata); seven files in `results/validation/conus/county_type/` (`county_type.csv`, `threshold.csv`,
`model_comparison.csv`, `search_path.csv`, `chosen_by_year.csv`, `test_metrics.csv`, `county_type_mdape.png`); `git push`
ends with `main -> main`; `== end of block 3`. Failed jobs: commit anyway (same block) and tell Claude.

## 36. Tract classes from 2020 DEGURBA + HISDAC completeness with reference 2020 (2026-12-20)

Request `docs/handoff/tract_classes_2020_request.md` (Stefan meeting 2026-12-18, points 4 and 6); design
`docs/conus_plan.md` "Tract classes from 2020 DEGURBA + completeness ref 2020". New data: GHS-POP and GHS-SMOD R2023A
epoch 2020 (`docs/data_sources.md`), downloaded on the login node first (block 0). One submit: input + config check,
`ghs` job (GHS people per 2020 tract on urban-centre / rural cells -> tract class), `breaks` job (two density breaks
from the 2020 classes, applied to every tract year 1910-2020; tracked files only, so it also runs locally), then HISDAC
completeness with `--ref-year 2020 --breaks` for 1940-2020 into `hisdac_completeness_ref2020/` (the 2010-reference
results stay). No model, v5.7 or strata output changes.

| Step | Job | What | Estimate |
|---|---|---|---|
| block 0 | login node | `PRODUCTS=ghs_2020 bash sbatch/external_download.sh`: GHS-POP 2020 (5.6 GB) + GHS-SMOD 2020 (17 MB), size + sha256 | 5-20 min |
| pre-check | login node | files, NHGIS column A41AA2020, `tract_classes_2020.sh config` (`CONFIG OK`) | seconds |
| ghs | 8 cores, 1:30 h | whole CONUS window in strips -> `tract_classes_2020/tract_degurba_2020.csv` | ~10-30 min |
| breaks | 1 core, 20 min | breaks / agreement / classes / counts / accuracy / sanity + figure | < 2 min |
| completeness ref 2020 | 16 cores, 2:30 h | 9 years, rel = 1 for every 2020 tract (else stop) -> `hisdac_completeness_ref2020/` | ~1.5-2 h (the 2010 run of 8 years) |

3 jobs; ~2-2.5 h after the first one starts (estimate). Override: `TRACTCLASS_TIME`, `TRACTCLASS_TASKS`, `COMP_TIME`.

Block 0, download (login node, once; IO only, not a job):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
PRODUCTS=ghs_2020 bash sbatch/external_download.sh 2>&1 | tee logs/external_download_ghs2020.txt
ls -la /projects/jaju1407/data/raw/external/ghs_pop/ /projects/jaju1407/data/raw/external/ghs_smod/
echo "== end of block 0 (success = two 'size ok' lines, two sha256 lines, 'ghs_2020: ok' in the summary)"
```

Good: `== GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0.tif: size ok (5588564329 bytes)` and the same for
`GHS_SMOD_E2020_..._V2_0.tif` (16727742), two `sha256 ...` lines, the header lines (`ESRI:54009`, 100 m / 1000 m),
`ghs_2020: ok`; `== end of block 0`. A `WARNING: ... size changed` line = the file was replaced at the source: send
the output to Claude before submitting. `FAILED`: run the block again (it resumes).

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
mkdir -p logs
bash sbatch/submit_conus.sh tractclass2020
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK, PRECHECK: 0 missing, one 'tract_classes_2020 ghs N | breaks N | hisdac_completeness ref2020 N' line, 3 jobs)"
```

Good: `CONFIG OK: tract_classes_2020 year 2020, ...`, `PRECHECK: 0 missing of the inputs (...)`, one line
`tract_classes_2020 ghs N | breaks N | hisdac_completeness ref2020 N` (also in `logs/conus_tractclass2020_jobs.txt`), 3
jobs in `squeue`; `== end of block 1`. A `NOTE: ... exists` line is fine. `MISSING ...` / `CONFIG ...` + `ERROR:
nothing submitted`: send the output to Claude (a missing `A41AA2020` column = the NHGIS extract lacks 2020).

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_tractclass2020_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
grep -hE "MATCH|CLASSES|BREAKS|SANITY" $(ls -t logs/tract_classes_2020.*.out 2>/dev/null | head -2) 2>/dev/null
echo "== end of block 2 (success = states PENDING / RUNNING / COMPLETED, no FAILED)"
```

Good: `PENDING` (reason `Dependency`) / `RUNNING` / `COMPLETED`; once ghs ran `MATCH cells per evaluated tract = n_cells
...` and `CLASSES evaluated tracts (...)`; once breaks ran `BREAKS t_urban ...` and `SANITY` lines; `== end of block
2`. A `FAILED` job: `scancel` the pending ones and send the log.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_tractclass2020_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_tractclass2020_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_tractclass2020_seff.txt
cat logs/conus_tractclass2020_sacct.txt
grep -hE "RULE|MATCH|CLASSES|BREAKS|AGREEMENT|SANITY|DONE|ERROR" $(ls -t logs/tract_classes_2020.*.out | head -2)
grep -hE "kept|ERROR|class_new" $(ls -t logs/hisdac_completeness.*.out | head -1)
ls results/validation/conus/tract_classes_2020/ results/validation/conus/hisdac_completeness_ref2020/
git add logs/ results/
git commit -m "run: tract classes from 2020 DEGURBA + HISDAC completeness ref 2020 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = 3 jobs COMPLETED, DONE x 2, 8 files in tract_classes_2020/, 6 in hisdac_completeness_ref2020/, push main -> main)"
```

Good: three `COMPLETED`; `DONE` (ghs, breaks); `SANITY` lines (read by Claude; `NOT AS EXPECTED` is a result to
report, not a failure); eight files in `tract_classes_2020/` (`tract_degurba_2020.csv`, `breaks.csv`,
`agreement_2020.csv`, `tract_classes.csv.gz`, `class_counts.csv`, `accuracy_by_class.csv`, `accuracy_by_class.png`,
`sanity_2020.csv`) and six in `hisdac_completeness_ref2020/` (`completeness_tracts.csv.gz`, `tract_counts.csv`,
`summary.csv`, `summary_class_new.csv`, `completeness.png`, `completeness_class_new.png`); `git push` ends with `main ->
main`; `== end of block 3`. Failed jobs: commit anyway (same block) and tell Claude. The `breaks` step can be rerun
locally (`python src/validation/tract_classes_2020.py breaks`) once `tract_degurba_2020.csv` is in git.

## 37. HISDAC incompleteness features (2026-12-20)

Request `docs/handoff/incompleteness_features_request.md` (Stefan meeting 2026-12-18, point 5); design
`docs/conus_plan.md` "HISDAC incompleteness features (+ oracle)". Part A only (Part B, the oracle, waits for NHGIS
county housing data). Two submits: first one **count** job (bui_missing / undated_only cells per year; the fixed rule
decides whether bui_missing is run), its result pushed; then **incomplete** = four or five versions (v5.7 eras 1910 /
1940 / 1980 / 2010 + nby_share / undated_only / (bui_missing) / old_share / all kept) x features / train / predict /
validate, then one compare job. No new data; v5.7 and every earlier output unchanged (new version folders only).

| Step | Job | What | Estimate |
|---|---|---|---|
| 1 pre-check | login node | configs (`CONFIG OK`), cutout layers (BUPR 1940 / 2020, NOBUILT, BUI / BUPR / zones / water of the 4 years), v5.7 files | seconds |
| 1 count | 4 cores, 1 h | 4 years of strips -> `incompleteness/bui_missing_counts.csv`, `BUI_MISSING keep|drop` | ~10-30 min |
| 2 pre-check | login node | as 1 + `decide` (the count CSV in git) -> `BUI_MISSING`, `INC_CONFIG` | seconds |
| 2 per version | features 6 / 0:50, train 16 / 3:00, predict 32 / 2:00, validate 8 / 1:00 | 4 eras each (4 or 5 versions side by side) | ~4-5 h per chain |
| 2 compare | 1 core, 20 min | `incompleteness_{comparison,shap,cv_rule}.csv` | < 2 min |

17 or 21 jobs; ~5 h after the first ones start, if the versions run side by side (estimate, from countytype's three
eras). Overrides: `INC_COUNT_TIME`, `FEATURES_TIME`, `TRAIN_TIME`, `PREDICT_TIME`, `VALIDATE_TIME`, `SUMMARY_TIME`.

Block 0: no download (all inputs exist).

Block 1, pre-check + count job (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh incompletecount
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK, PRECHECK: 0 missing, one 'incompleteness count N' line, 1 job)"
```

Good: `CONFIG OK: conus_rf_v3_all_nby_ns.yaml = v5.7 eras ...`, `PRECHECK: 0 missing of the inputs (...)`, `incompleteness
count N` (also in `logs/conus_incompletecount_jobs.txt`); `== end of block 1`. `MISSING ...` / `CONFIG DIFFERS ...` +
`ERROR: nothing submitted`: send the output to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_incompletecount_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%22,State,Elapsed,ReqCPUS
grep -hE "COUNT|BUI_MISSING" $(ls -t logs/incompleteness.*.out 2>/dev/null | head -1) 2>/dev/null
echo "== end of block 2 (success = PENDING / RUNNING / COMPLETED, no FAILED)"
```

Block 3, close the loop of the count job (after it left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_incompletecount_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%22,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_incompletecount_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_incompletecount_seff.txt
cat logs/conus_incompletecount_sacct.txt
grep -hE "RULE|COUNT|BUI_MISSING|DONE|ERROR" $(ls -t logs/incompleteness.*.out | head -1)
cat results/validation/conus/incompleteness/bui_missing_counts.csv
git add logs/ results/
git commit -m "run: HISDAC incompleteness count step (logs + bui_missing_counts.csv)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = COMPLETED, four COUNT lines, BUI_MISSING keep or drop, DONE, push main -> main)"
```

Good: `COMPLETED`; four `COUNT <year>: ...` lines, `BUI_MISSING keep` or `BUI_MISSING drop` (both are results, not
failures; drop = bui_missing is not run, Claude reports it), `DONE`; `git push` ends with `main -> main`.

Block 4, pre-check + submit the versions (login node, after block 3 is pushed):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
bash sbatch/submit_conus.sh incomplete
squeue -u $USER
echo "== end of block 4 (success = CONFIG OK, BUI_MISSING + INC_CONFIG lines, PRECHECK: 0 missing, one 'bui_missing ... | compare N' line, 17 or 21 jobs)"
```

Good: `CONFIG OK ...`, `BUI_MISSING keep|drop`, `INC_CONFIG configs/conus_rf_v3_all_nby_inc[_nobm].yaml`, `PRECHECK: 0
missing ...`, one line `bui_missing keep (...) | ns features N train N predict N validate N | ... | compare N` (also in
`logs/conus_incomplete_jobs.txt`); 21 jobs (keep) or 17 (drop). A `NOTE: ... exists already` line is fine on a rerun.

Block 5, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_incomplete_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%24,State,Elapsed,ReqCPUS
echo "== end of block 5 (success = PENDING / RUNNING / COMPLETED, no FAILED)"
```

A `FAILED` job: `scancel` the pending ones of that chain and send the log to Claude.

Block 6, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_incomplete_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%24,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_incomplete_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_incomplete_seff.txt
grep -E "^[0-9]+ " logs/conus_incomplete_sacct.txt | awk '{print $3}' | sort | uniq -c
grep -hE "MATCH|RULE|DONE|ERROR" $(ls -t logs/incompleteness.*.out | head -1)
ls results/validation/conus/incompleteness/
git add logs/ results/
git commit -m "run: HISDAC incompleteness features ns / uo / bm / os / inc (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 6 (success = all COMPLETED, MATCH v5.7 rows, RULE table, DONE, push main -> main)"
```

Good: every job `COMPLETED`; `MATCH v5.7 rows = ... (88 values ...)`, the `RULE kept_on_county_cv ...` table, `DONE`;
four files in `results/validation/conus/incompleteness/`; `git push` ends with `main -> main`. Failed jobs: commit
anyway (same block) and tell Claude. `compare` also runs locally once the results are in git
(`python src/validation/incompleteness_compare.py compare`).

## 38. County-class models (2026-12-22)

Request `docs/handoff/class_models_request.md` (Stefan meeting 2026-12-18, point 3); design `docs/conus_plan.md`
"County-class models". Step 1 (do the 2010 DEGURBA classes differ?) ran locally on tracked files (numbers in
conus_plan). Step 2 = one new version `Dasy_CONUS_RF_v3_all_nby_cls`: per year (1940 / 1980 / 2010) and county class
(city / intermediate / rural) seven candidates (OLS full / backward, RF, LightGBM, with and without plural), chosen by
class CV with the fixed rule in `src/dasymetric/class_fit.py`, each county's cells by its class's model; then tracts
validate and one compare job puts it next to v5.7, ct and ctf. No new data; v5.7 and every earlier output unchanged
(new version folder only). One submit.

| Step | Job | What | Estimate |
|---|---|---|---|
| pre-check | login node | config (`CONFIG OK`), cutout layers of the 3 years incl. PLURAL, v5.7 / plc / ct / ctf files, classes, tracked check tables | seconds |
| features | 6 cores, 0:40 | 3 eras, v5.7 features + plural | ~10 min |
| train | 16 cores, 2:00 | per era and class 7 candidates (2 RF + 2 LightGBM searches of 60 candidates, 3 OLS) + selection | ~1 h |
| predict | 32 cores, 1:30 | cells by class model, mass preserved | ~15 min |
| validate | 8 cores, 0:45 | tract errors 1940 / 1980 / 2010 (gap counties of v5.6) | ~6 min |
| compare | 1 core, 0:20 | `class_{comparison,chosen,explain,merge}.csv`; v5.7 / ct / ctf rows checked | ~1 min |

5 jobs, one chain; ~1.5 h after the first one starts (estimate; no candidate count trimmed). Overrides:
`FEATURES_TIME`, `TRAIN_TIME`, `PREDICT_TIME`, `VALIDATE_TIME`, `SUMMARY_TIME`.

Block 0: no download (all inputs exist).

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh classmodels
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK, PRECHECK: 0 missing, one 'cls features N ... | compare N' line, 5 jobs)"
```

Good: `CONFIG OK: conus_rf_v3_all_nby_cls.yaml = v5.7 eras [1940, 1980, 2010] + plural, ...`, `PRECHECK: 0 missing of the
inputs (...)`, one line `cls features N train N predict N validate N | compare N` (also in
`logs/conus_classmodels_jobs.txt`); 5 jobs. A `NOTE: ... exists already` line is fine on a rerun. `MISSING ...` /
`CONFIG DIFFERS ...` + `ERROR: nothing submitted`: send the output to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_classmodels_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%24,State,Elapsed,ReqCPUS
grep -hE "RULE merge|CHOSEN" $(ls -t logs/dasymetric_train.*.out 2>/dev/null | head -1) 2>/dev/null
echo "== end of block 2 (success = PENDING / RUNNING / COMPLETED, no FAILED)"
```

While train runs, the `RULE merge` / `CHOSEN <class> <year>: ...` lines appear class by class. A `FAILED` job: `scancel`
the pending ones of the chain and send the log to Claude.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_classmodels_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%24,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_classmodels_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_classmodels_seff.txt
grep -E "^[0-9]+ " logs/conus_classmodels_sacct.txt | awk '{print $3}' | sort | uniq -c
grep -hE "RULE|CHOSEN" $(ls -t logs/dasymetric_train.*.out | head -1) | cut -c1-220
grep -hE "MATCH|DONE|ERROR" $(ls -t logs/class_models.*.out | head -1)
ls results/validation/conus/class_models/
git add logs/ results/
git commit -m "run: county-class models Dasy_CONUS_RF_v3_all_nby_cls 1940 / 1980 / 2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = 5 COMPLETED, RULE / CHOSEN lines, two MATCH lines, DONE, push main -> main)"
```

Good: 5 `COMPLETED`; three `RULE merge ...` lines (one per year; `no class merged` expected: city has 84-86 TRAIN
counties), `RULE selection: ...`, nine `CHOSEN <class> <year>: <candidate> [...]` lines; `MATCH v5.7 rows = ...
(156 values)` and `MATCH v5.7 / ct / ctf rows = ... (108 values)`, `DONE`; `class_comparison.csv`, `class_chosen.csv`,
`class_explain.csv`, `class_merge.csv` next to the `step1_*` files; `git push` ends with `main -> main`. Failed jobs:
commit anyway (same block) and tell Claude. `compare` also runs locally once the results are in git
(`python src/validation/class_models.py compare`); `step1` is local only (`python src/validation/class_models.py step1`).

## 39. County-class models: linear screening -> ML (2026-12-22)

Request `docs/handoff/class_models_screen_request.md`; design `docs/conus_plan.md` "County-class models: linear
screening -> ML". New version `Dasy_CONUS_RF_v3_all_nby_clss` (1940 / 1980 / 2010): per county class the OLS backward
elimination (`ols_back_plc`, must equal the cls run's lists) screens the features, RF / LightGBM are fitted on the
screened set only, the lower class CV RMSE on TRAIN counties wins (within 1 %: RF). Then tracts validate, one job
computes the TRAIN-county tract MdAPE of every candidate of cls and clss (reported, not used), and one compare job puts
clss next to v5.7 / ct / cls. The cls county features are reused when their hashes match (login node, before
submitting); else a features job runs first. No new data; cls and every earlier output unchanged. One submit.

| Step | Job | What | Estimate |
|---|---|---|---|
| pre-check | login node | config (`CONFIG OK`), cutout layers incl. PLURAL, cls models / features / candidates, v5.7 / plc / ct / cls files, tracked check tables | seconds |
| reuse | login node | cls county features -> clss if the sha256 = the tracked copies (`FEATURES REUSED`), else `FEATURES RECOMPUTE` + a features job (6 cores, 0:40) | seconds |
| train | 16 cores, 1:30 | per era and class: OLS screen + 1 RF + 1 LightGBM search of 60 on the screened set | ~30 min |
| predict | 32 cores, 1:30 | cells by class model, mass preserved | ~20 min |
| validate | 8 cores, 0:45 | tract errors of clss | ~6 min |
| tracts | 32 cores, 6:00 | every candidate of cls (7) and clss (3) per class on the TRAIN counties' cells -> TRAIN-tract MdAPE | ~1-3 h |
| compare | 1 core, 0:20 | `class_screen_comparison.csv`, `screen_candidates.csv`, `screen_chosen.csv`, README; v5.7 / ct / cls rows checked | ~1 min |

5 jobs (6 with features), one chain; ~2-4 h after the first one starts (estimates). Overrides: `FEATURES_TIME`,
`TRAIN_TIME`, `PREDICT_TIME`, `VALIDATE_TIME`, `SCREEN_TIME`, `SCREEN_TASKS`, `SUMMARY_TIME`.

Block 0: no download (all inputs exist).

Block 1, pre-check + reuse + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh classscreen
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK x2, PRECHECK: 0 missing, FEATURES REUSED (or RECOMPUTE), one 'clss features ... | compare N' line)"
```

Good: two `CONFIG OK` lines (cls, clss), `PRECHECK: 0 missing of the inputs (...)`, `COPIED ...` x3 + `FEATURES REUSED
from Dasy_CONUS_RF_v3_all_nby_cls: ...` (then `clss features reused train N ...`, 5 jobs) or `FEATURES RECOMPUTE: ...`
with `REASON ...` lines (then `clss features N train N ...`, 6 jobs; fine, send the reasons along). `MISSING ...` /
`CONFIG DIFFERS ...` + `ERROR: nothing submitted`: send the output to Claude.

Block 2, progress (login node, any time):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_classscreen_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%24,State,Elapsed,ReqCPUS
grep -hE "SCREEN|CHOSEN" $(ls -t logs/dasymetric_train.*.out 2>/dev/null | head -1) 2>/dev/null | cut -c1-220
grep -hE "candidates loaded|chosen candidates|strip [0-9]+/" $(ls -t logs/class_screen.*.out 2>/dev/null | head -1) 2>/dev/null | tail -5
echo "== end of block 2 (success = PENDING / RUNNING / COMPLETED, no FAILED)"
```

While train runs, `SCREEN = ...` (the screened set equals cls's) and `CHOSEN <class> <year>: rf_screen|lgbm_screen ...`
lines appear class by class. A `FAILED` job: `scancel` the pending ones of the chain and send the log to Claude.

Block 3, close the loop (after every job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_classscreen_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%24,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_classscreen_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_classscreen_seff.txt
grep -E "^[0-9]+ " logs/conus_classscreen_sacct.txt | awk '{print $3}' | sort | uniq -c
grep -hE "SCREEN =|CHOSEN" $(ls -t logs/dasymetric_train.*.out | head -1) | cut -c1-220
grep -hE "chosen candidates|DONE|ERROR" $(ls -t logs/class_screen.*.out | head -2)
grep -hE "MATCH|DONE|ERROR" $(ls -t logs/class_screen.*.out | head -1)
ls results/validation/conus/class_screen/
git add logs/ results/
git commit -m "run: county-class models with linear screening Dasy_CONUS_RF_v3_all_nby_clss 1940 / 1980 / 2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = all COMPLETED, 9 SCREEN = / 9 CHOSEN lines, 3 'chosen candidates' lines, MATCH, DONE x2, push main -> main)"
```

Good: every job `COMPLETED`; nine `SCREEN = .../class_candidates.csv: [...]` and nine `CHOSEN <class> <year>:
rf_screen|lgbm_screen [...]` lines; three `<year>: chosen candidates of cls / clss = their tract_errors pop_model on N
TRAIN tracts` lines and `DONE` (tracts); `MATCH v5.7 / ct / cls rows = ... (N values)` and `DONE` (compare);
`class_screen_comparison.csv`, `screen_candidates.csv`, `screen_chosen.csv`, `train_tract_candidates.csv`, `README.txt`;
`git push` ends with `main -> main`. Failed jobs: commit anyway (same block) and tell Claude. `compare` also runs locally
once the results are in git (`python src/validation/class_screen.py compare`).

## 40. Stratum error decomposition (2026-12-23)

Request `docs/handoff/stratum_decomp_request.md`; design `docs/conus_plan.md` "Stratum error decomposition". Diagnosis
only: no new model, nothing adopted, every earlier output unchanged. One job reads v5.7's maps of 1940 / 1980 / 2010
with the strata run's strata (PLURAL area type with its t1 / t2 x cell group; 9 strata + none) and asks how much of
v5.7's tract log error lies between strata (wrong people per county x stratum) and how much within (wrong cell order):
part A = variance of ln(pred / obs) split into between counties / within counties explained by the stratum shares /
rest; part B = one multiplier per stratum fitted on TRAIN tracts (county totals kept; national and per 2010 DEGURBA
county class), reported on TEST tracts = the most a between-stratum correction could gain. No new data.

| Step | Job | What | Estimate |
|---|---|---|---|
| pre-check | login node | config (`CONFIG OK`), v5.7 maps + cutout zones / BUI / PLURAL of the three years, tracts, tracked tables; `--check` of the job (`CHECK OK`) | seconds |
| stratum_decomp | 12 cores, 1:00 | three year passes (strata run: 6 min), P / Q, checks (MATCH x3: v5.7 cells / tract file, strata cells, v5.7 TEST rows), parts A / B, known counties | ~10-20 min |

1 job; overrides `STRATDEC_TIME`, `STRATDEC_TASKS`.

Block 0: no download (all inputs exist).

Block 1, pre-check + submit (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
bash sbatch/submit_conus.sh stratumdecomp
squeue -u $USER
echo "== end of block 1 (success = CONFIG OK, PRECHECK: 0 missing, CHECK OK, one 'stratum_decomp N' line)"
```

Good: `CONFIG OK: stratum_decomp years [1940, 1980, 2010], ...`, `PRECHECK: 0 missing of the inputs (...)`, `CHECK OK:
inputs for [1940, 1980, 2010], block_rows ...` (+ the NobuiltYear source line), `stratum_decomp <jobid>`. `MISSING ...` /
`CONFIG DIFFERS ...` + `ERROR: nothing submitted`: send the output to Claude.

Block 2, progress (login node, any time; the greps never wait on an empty file list):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_stratumdecomp_jobs.txt | paste -sd,)
sacct -j "$ids" -X --format=JobID,JobName%24,State,Elapsed,ReqCPUS
f=$(ls -t logs/stratum_decomp.*.out 2>/dev/null | head -1)
if [[ -n $f ]]; then grep -hE "=====|MATCH|SUMS|VAR [0-9]+ all|FIT|ERROR" "$f" | cut -c1-220 | tail -20; else echo "no stratum_decomp log yet"; fi
echo "== end of block 2 (success = PENDING / RUNNING / COMPLETED, no FAILED)"
```

Per year: `===== <year> =====`, three `MATCH` lines (score v57 = v5.7 cells and tract file; strata cells = the strata
run's; v5.7 TEST rows = the strata run's test_metrics.csv), `SUMS`, three `VAR` lines (all / train / test), four `FIT`
lines (national + three classes). A `FAILED` job: send the log to Claude.

Block 3, close the loop (after the job left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_stratumdecomp_jobs.txt | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%24,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_stratumdecomp_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_stratumdecomp_seff.txt
grep -E "^[0-9]+ " logs/conus_stratumdecomp_sacct.txt | awk '{print $3}' | sort | uniq -c
f=$(ls -t logs/stratum_decomp.*.out 2>/dev/null | head -1)
if [[ -n $f ]]; then grep -hE "MATCH|VAR [0-9]+ |FIT|WARNING|DONE|ERROR" "$f" | cut -c1-220; else echo "no stratum_decomp log"; fi
ls results/validation/conus/stratum_decomp/
git add logs/ results/
git commit -m "run: stratum error decomposition of v5.7 1940 / 1980 / 2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = COMPLETED, MATCH x9, 9 VAR / 12 FIT lines, DONE, 8 files, push main -> main)"
```

Good: `COMPLETED`; nine `MATCH` lines, nine `VAR` lines, twelve `FIT` lines (`WARNING ... ln m at the bound` lines are
allowed: send them along), `DONE`; `README.txt`, `calib_metrics.csv`, `known_counties.csv`, `multipliers.csv`,
`stratum_decomp.png`, `tract_strata_{1940,1980,2010}.csv.gz`, `variance.csv`; `git push` ends with `main -> main`. A
failed job: commit anyway (same block) and tell Claude.

## 41. Within-stratum scores, tract-trained (2026-12-23)

Request `docs/handoff/stratum_scores_request.md`; design `docs/conus_plan.md` "Within-stratum scores (tract-trained)".
Tract-trained, TEST held out: inside each stratum of the strata run (county x stratum people of v5.7 kept), score =
v5.7 cell people x exp(beta_s . z), beta_s fitted on TRAIN-county tracts with backward feature selection per stratum
on fold CV; kept only if >= 0.5 % below v5.7 in CV. Reported on TEST-county tracts next to v5.7 and strata3's 2010
set. Not adopted (Stefan to confirm the principle). No new data; every earlier output unchanged.

| Step | Job | What | Estimate |
|---|---|---|---|
| pre-check | login node | config (`CONFIG OK`), v5.7 maps + cutout feature layers (BUI / BUPL / BUPR / BUA / Land_Use / DEM / NOBUILT / PLURAL; 2010 NTL / NTLV2) of the three years, strata3's 2010 score maps, tracts, tracked tables; `run --check` (`CHECK OK`) | seconds |
| stratum_scores_1940 / _1980 / _2010 | 32 cores, 8:00 each, in parallel | strip pass with cell features (~5 min), checks (MATCH), per stratum standardisation, backward selection (fits in a worker pool), 0.5 % rule, refit, allocation, report rows | ~1-3 h each |
| stratum_scores_report | 1 core, 0:20, after the three | gathers `by_year/` -> tables, PNG, README | seconds |

4 jobs; overrides `SCORES_TASKS`, `SCORES_TIME`.

Block 0: no download (all inputs exist).

Block 1, pull + config check (login node):

```bash
cd /projects/jaju1407/HPC
git pull
git log --oneline -1
mkdir -p logs
module load miniforge 2>/dev/null; source sbatch/cluster_env.sh && activate_env hisdac
python -u src/validation/stratum_scores.py config 2>&1 | grep -E "CONFIG OK|CONFIG DIFFERS|ERROR" | cut -c1-250
echo "== end of block 1 (success = one CONFIG OK line)"
```

Block 2, submit (login node):

```bash
cd /projects/jaju1407/HPC
bash sbatch/submit_conus.sh stratumscores
squeue -u $USER
echo "== end of block 2 (success = CONFIG OK, PRECHECK: 0 missing, CHECK OK, 3 'stratum_scores_<year> N' lines + 1 report line)"
```

`MISSING ...` / `CONFIG DIFFERS ...` + `ERROR: nothing submitted`: send the output to Claude.

Block 2b, progress (login node, any time; the greps never wait on an empty file list):

```bash
cd /projects/jaju1407/HPC
ids=$(grep -oE '[0-9]{6,}' logs/conus_stratumscores_jobs.txt 2>/dev/null | sort -u | paste -sd,)
if [[ -n $ids ]]; then sacct -j "$ids" -X --format=JobID,JobName%24,State,Elapsed,ReqCPUS; else echo "no job ids yet"; fi
for y in 1940 1980 2010; do
  f=$(ls -t logs/stratum_scores_$y.*.out 2>/dev/null | head -1)
  if [[ -n $f ]]; then echo "== $f"; grep -hE "=====|MATCH|GRADIENT|  FIT |CELLS|TEST MdAPE|ERROR" "$f" | cut -c1-200 | tail -14; else echo "no stratum_scores_$y log yet"; fi
done
echo "== end of block 2b (success = PENDING / RUNNING / COMPLETED, no FAILED)"
```

Per year: `===== <year> =====`, `MATCH` lines (4 in 1940 / 1980, 5 in 2010), one `GRADIENT` line, up to nine `FIT`
lines (one per stratum, `KEPT` or `beta = 0`), `CELLS`, `TEST MdAPE`. A `FAILED` job: send the log to Claude.

Block 3, close the loop (after all four jobs left `squeue`):

```bash
cd /projects/jaju1407/HPC
squeue -u $USER
ids=$(grep -oE '[0-9]{6,}' logs/conus_stratumscores_jobs.txt | sort -u | paste -sd,)
sacct -j "$ids" --format=JobID,JobName%24,State,Elapsed,MaxRSS,ReqCPUS,TotalCPU > logs/conus_stratumscores_sacct.txt
for j in ${ids//,/ }; do seff "$j"; echo; done > logs/conus_stratumscores_seff.txt
grep -E "^[0-9]+ " logs/conus_stratumscores_sacct.txt | awk '{print $3}' | sort | uniq -c
for y in 1940 1980 2010; do
  f=$(ls -t logs/stratum_scores_$y.*.out 2>/dev/null | head -1)
  if [[ -n $f ]]; then echo "== $f"; grep -hE "MATCH|GRADIENT|  FIT |CELLS|WARNING|DONE|ERROR" "$f" | cut -c1-220; else echo "no stratum_scores_$y log"; fi
done
f=$(ls -t logs/stratum_scores_report.*.out 2>/dev/null | head -1)
if [[ -n $f ]]; then grep -hE "REPORT|DONE|ERROR" "$f" | cut -c1-220; else echo "no stratum_scores_report log"; fi
ls results/validation/conus/stratum_scores/ results/validation/conus/stratum_scores/by_year/
git add logs/ results/
git commit -m "run: within-stratum scores, tract-trained, 1940 / 1980 / 2010 (logs + results)"
git pull --rebase
git push
git log --oneline -1
echo "== end of block 3 (success = 4 COMPLETED, MATCH x13, GRADIENT x3, FIT per stratum, CELLS x3, DONE x4, 9 entries, push main -> main)"
```

Good: four `COMPLETED`; 13 `MATCH` lines, three `GRADIENT` lines, one `FIT` line per stratum and year (`WARNING ...
at the bound` lines are allowed: send them along), three `CELLS` lines, `DONE` in all four logs, `REPORT wrote ...`;
`README.txt`, `chosen.csv`, `features_used.csv`, `known_counties.csv`, `selection_path.csv`, `stratum_scores.png`,
`test_metrics.csv`, `train_metrics.csv`, `by_year/` (1940 1980 2010); `git push` ends with `main -> main`. A failed
job: commit anyway (same block) and tell Claude.

## If it fails

| Symptom | Fix |
|---|---|
| `counties_std_2010.gpkg not found` | run `Checking_Std_Counties.md` first |
| `--years [...] not in the config years` | the config on the cluster is old: `git pull` |
| `CANCELLED ... DUE TO TIME LIMIT` | rerun with a longer wall: `WATER_TIME=03:00:00 bash sbatch/submit_conus.sh pilot` (also `CUTOUT_TIME`, `PLACE_TIME`, `FEATURES_TIME`, `TRAIN_TIME`, `PREDICT_TIME`, `VALIDATE_TIME`; v3v4 also `BUI_TIME`, `MAPS_TIME`; bui also `FIX_TIME`, `CHECK_TIME`) and send Claude the log |
| v3v4: `bui_qa` failed | nothing else depends on it; send the log. Rerun alone: `sbatch --export=ALL,CONFIG=configs/conus_study_area.yaml sbatch/bui_qa.sh` |
| v3v4: `county_maps` failed (e.g. a plotting error) | rerun alone after fixing: `sbatch sbatch/county_maps.sh --counties G5300070 G2001550 G0800430 G1701170 --versions Dasy_CONUS_RF_v1 Dasy_CONUS_RF_v2 Dasy_CONUS_RF_v4` |
| bui: `bui_fix` failed | the model jobs never start (`DependencyNeverSatisfied`): `scancel` them, send the log. A rerun is safe: it reads `layers/BUI_raw/` and writes `layers/BUI/` again |
| bui: `has no bui_cap block` | the config on the cluster is old (`git pull`), or the Massachusetts config was given without `--check` (intended: it is never changed) |
| bui: Massachusetts `--check` failed | nothing depends on it; rerun alone: `sbatch --export=ALL,CONFIG=configs/study_area.yaml sbatch/bui_fix.sh --check --cap 3e7 --hisdac-dir "$HISDAC_DIR" --window-json results/cutout/massachusetts/window.json` |
| bui: `county_maps` failed | rerun alone: `sbatch sbatch/county_maps.sh --counties G5300070 G2001550 G0800430 G1701170 --versions Dasy_CONUS_RF_v1_bui Dasy_CONUS_RF_v2 Dasy_CONUS_RF_v3_bui Dasy_CONUS_RF_v4` |
| models: `CatBoostRegressor object has no attribute __sklearn_tags__` | catboost older than 1.2.8 in the env: block 0 was not run or the update failed; rerun block 0 |
| models: `ModuleNotFoundError: xgboost` / `catboost` | the env was not updated (block 0) |
| models: train `CANCELLED ... DUE TO TIME LIMIT` | boosting slower than estimated: resubmit only that model's train / predict / validate with `TRAIN_TIME=04:00:00` (send Claude the log first) |
| models: `compare_with Dasy_CONUS_RF_v3_bui: its folds differ` | the split table changed: never regenerate it; send Claude the log |
| all: `MISSING .../processed/census/counties_{YEAR}.gpkg` | see block 0 of section 5: rebuild it with `census_prepare.sh --years <YEAR>` (do not go on without the NHGIS fill) |
| all: `grid_cutout` or `bui_fix` failed | the later jobs never start: `scancel` them, send the log. Both reruns are safe: `--years` touches only the new years; `bui_fix` reads `layers/BUI_raw/` |
| all: `water_frac` `OUT_OF_MEMORY` | 12 yearly layers in memory (~11 GB) + the workers: resubmit the chain from water_frac with more cores (send Claude `seff` first) |
| all: train `CANCELLED ... DUE TO TIME LIMIT` | `TRAIN_TIME=08:00:00`; or train only the eras not done yet with `--years` (send Claude the log first: `cv_summary.csv` is written at the end of the job) |
| y2020: `PRECHECK FAILED` / a Land_Use class `IDENTICAL to 2015` | do not submit; send `logs/y2020_precheck.txt` to Claude (the Land_Use rule for 2020 is the user's decision, `docs/conus_plan.md` "2020") |
| y2020: a job failed | the later ones never start (`DependencyNeverSatisfied`): `scancel` them, send the log. Reruns are safe: `--years 2020` touches only 2020 (the other years' rows of the QA / summary CSVs are kept), water and validation are deterministic |
| y2020: `REPRO DIFFERS` | commit anyway and tell Claude: something changed an old year's file (the run itself only adds 2020) |
| uncertainty: download `ERROR` (403, md5) | send `logs/hisdac_extra_download.txt`; a rerun resumes the archive download (`curl -C -`) and skips a checked tif |
| uncfilter: `train` stops with `exclude_counties ... not found` | the `uncertainty_filter` job failed or wrote elsewhere: send its log; rerun the chain after the fix (the features jobs can stay) |
| uncfilter: `filter_compare` stops with `... counties missing` or `excluded counties in its TEST predictions` | a version's results are incomplete or old (e.g. a train run before the sets changed): send the log; nothing is chosen |
| plural: `MISSING .../index3_<YEAR>_900_US.tif` | the PLURAL grid is not where the config says: send `ls -lR /projects/jaju1407/data/raw/plural/siqiao_2026/` |
| plural: features `nodata cells inside the used counties` (`.../PLURAL/...`) | the warped grid does not cover a county cell: send the features and cutout logs |
| plural: predict `plural breaks [...] differ from .../plural_breaks.csv` | the cutout layer or the county selection changed between features and predict: send the log; rerun that variant's chain from features |
| plural: `plural_compare` stops with `TEST counties differ` | a version ran with another split or exclusion set (an old config?): send the log |
| plural: `v5.6 OLD YEARS` not 0 | commit anyway and tell Claude: something changed an old year's file (the run only adds 1940 / 1980) |
| v56all: `MISSING .../cutouts/conus/...` or `.../Dasy_CONUS_RF_v3_all/Y<year>/...` | scratch files purged (90 days) or never made: send the list; nothing was submitted |
| v56all: a job failed overnight | the later ones stay `PENDING (DependencyNeverSatisfied)`: `scancel` them, send the log. Reruns are safe: `--years` touches only the 7 new years; validation and the summaries are deterministic |
| aggdiag: `recomputed county means differ from .../county_features.csv` | the cells differ from the features job (cutout, water mask or code changed since): the job stops; send the log |
| aggdiag: `missing inputs` / `MISSING .../predictions/pop_<YEAR>.tif` | v5.6's scratch outputs were purged (90 days) or never made: send the list (rerunning v5.6 predict for those years is a separate request) |
| builtcell: features `feature built_local needs ...` / `aggregation needs ...` | the config on the cluster is old or edited: `git pull`; send the log |
| builtcell: a job failed | the later ones of that variant (and `builtcell_compare`) stay `PENDING (DependencyNeverSatisfied)`: `scancel` them, send the log. A rerun of one variant's chain is safe (its own outputs only) |
| builtcell: `builtcell_compare` stops with `TEST counties differ` | a variant ran with another split or exclusion set: send the log |
| aggdiag: `OUT_OF_MEMORY` | resubmit with more cores: `AGG_TASKS=16 bash sbatch/submit_conus.sh aggdiag`; send `seff` |
| v56all: `v5.6 OLD YEARS` not 0 | commit anyway and tell Claude: something changed an old year's file (the run only adds 7 years) |
| uncertainty: log ends `DONE (NobuiltYear value distribution only)` | not a failure: NobuiltYear is a 0/1 flag and contemp is missing, so no ratio exists; commit as block 3 and tell Claude (the next step waits for contemp from Stefan) |
| all: `repro ... -> DIFFERENT` in the summary log | 1920 / 1960 / 2010 should equal v3_n60 (same seed, features, folds): send Claude the log; nothing is rerun automatically |
| ntl: `ntl_qa` `FAILED` with `no cell with DN >= 60 in the box` | the fixed DN rule (known since Massachusetts 2026-10-06, change on hold); nothing waits for it: send the log with the others |
| ntl: `ntl_qa` `OUT_OF_MEMORY` | nothing waits for it; rerun alone with more cores: `sbatch --ntasks=16 --time=00:45:00 --export=ALL,CONFIG=configs/conus_study_area.yaml sbatch/ntl_qa.sh` |
| ntl: features `nodata cells inside the used counties` (`.../NTL/..._NTL.tif`) | the NTL raster does not cover a used county cell: the job stops on purpose (no silent 0); send Claude the log and the `ntl_qa` log (`zone cells with nodata`) |
| ntl: `compare_with Dasy_CONUS_RF_v3_all skipped: missing ...` | v3_all's scratch outputs were purged: send the log (the comparison table still reads the result files in git) |
| ntlv: `ntlv_download.sh` `curl: (6)` / `(7)` / `(28)` | no route to Dataverse from the login node: the laptop route in section 7, block 0 |
| ntlv: `ERROR: <label> md5 ..., expected ...` | a broken download: run block 0 again (the `.part` file is replaced); twice in a row: send the log |
| ntlv: `WARNING: <label> md5 changed since 2026-10-28` | the file was replaced on Dataverse: the new md5 is used; send the log before going on (record it in `docs/data_sources.md`) |
| ntlv: `WARNING: <year> has N .tif files` | the zip holds more than one raster: send the listing to Claude (the config expects one per year folder) |
| ntlv: `ntlv_check` `ERROR: VIIRS-like check failed` | CRS, coverage or negative values: do not submit block 1; send the check log |
| ntlv: features `nodata cells inside the used counties` (`.../NTLV/..._NTLV.tif`) | nodata left after `nodata_to` (should not happen): send the features and cutout logs |
| ntlv: `ntl_qa` `FAILED` with `NTL 2010: no cell with DN >= 60` only | the known DMSP rule; nothing waits for it. Any `NTLV ...` line in the error (negative values): send the log |
| external: `ModuleNotFoundError: exactextract` / `py7zr` / `openpyxl`, or `MISSING exactextract ...` | block 1a (env update) was not run or failed |
| external: `gpw4` / `grump1` `ERROR: ... download failed (Earthdata login ...)` or `not a valid zip (a login page?)` | `.netrc` missing or wrong, or the Earthdata account has not authorized the data app yet: log in once at https://urs.earthdata.nasa.gov, open one GPW file link in the browser and accept; then block 1b again (only the missing files are fetched). Or leave them out: the rest runs without them |
| external: `curl: (6)` / `(7)` / `(28)` for GHS-POP or WorldPop | no route from the login node: send the log; the files can come from the laptop through `dtn.rc.colorado.edu` (as section 7) into `/projects/jaju1407/data/raw/external/<product>/` with the same names (the script then only checks sizes) |
| external: `WARNING: ... size changed since 2026-10-28` | the file was replaced at the source: the new size is used; send the log (record it in `docs/data_sources.md`) |
| external: inventory `MISSING: N matches for ...` | the zip / archive holds more files than the config path expects: send the inventory log (fix in `configs/external_grids.yaml`) |
| external: an extract job `CANCELLED ... DUE TO TIME LIMIT` / `OUT_OF_MEMORY` | that product is `missing` in the table; send `seff` + log. Rerun it alone, then evaluate again: `sbatch --ntasks=16 --time=10:00:00 --job-name=external_ghs_pop sbatch/external_compare.sh extract --product ghs_pop`, then `sbatch --ntasks=2 --time=00:30:00 --job-name=external_evaluate sbatch/external_compare.sh evaluate` |
| externalv56: `MISSING .../external/conus/sums/<product>_<year>.csv` | the tract sums on scratch were purged (90 days): nothing was submitted; send the list (redoing the extract is a separate request: section 8 block 2 would rerun every product) |
| externalv56: evaluate `the evaluated tracts of ... differ` / `evaluated tracts are not in` | a tract validation file changed since the sums were made: send the log |
| externalv56: `CHECK` lists `MISSING .../predictions/pop_<YEAR>.tif` or `.../BUI/<YEAR>_BUI.tif` | v5.6 or cutout files purged from scratch: send the list (nothing was submitted) |
| citymeeting: `ERROR: scatter blocks differ from the Spearman blocks` | a code bug (must not happen): send the log |
| citymeeting: `ERROR: <column> differs from <previous csv>` | a number changed with the display rerun (must not happen): nothing was written; send the line and the log |
| citymeeting: `several NobuiltYear files in .../layers/NobuiltYear` | more than one tif in that cutout folder: send its `ls` |
| externalv56: city maps `OUT_OF_MEMORY` / `TIMEOUT` | resubmit alone: `sbatch --ntasks=4 --time=02:00:00 sbatch/external_city_maps.sh`; send `seff` |
| external: evaluate `ERROR: .../tract_errors_<YEAR>.csv not found` | the v5.4 tract validation files are missing on the cluster: `git pull` |
| v54nby: `ERROR: <column> differs from .../nobuilt_cells.csv` / `nobuilt_city_gaps.csv` | v5.6 or v5.6 + nby on scratch is not what the NobuiltYear test read (rerun or purge?): nothing was written; send the log |
| v54nby: `all TEST counties of ... differ` | a version ran with another split: send the log |
| v54nby: `undated_age_diag` `... FBUY.tif not found` | `$HISDAC_DIR/FBUY/` changed: send `ls $HISDAC_DIR/FBUY/`; nothing else depends on it |
| `oom-kill` / `OUT_OF_MEMORY` in `sacct` | send the log + `seff`; the stage needs more `--ntasks` in `submit_conus.sh` |
| `N study-county cells have no JRC coverage; missing tiles [...]` | a JRC tile is missing in `jrc_occurrence/`; download it (`docs/data_sources.md`) |
| `counties not in the split table` | a county of the census input is not in `configs/conus_split.csv`: send Claude the list (never regenerate the split) |
| `used counties skipped` / `counties with no unmasked cell skipped` (warnings) | expected for a few tiny or all-water counties; send the list with the logs |
| later jobs `DependencyNeverSatisfied` | an earlier job failed: `scancel` them, fix it, resubmit the chain |
| v57nbya: `FACTORS DIFFER` / `nby_age factors ... differ` in `v57_nbya_factors` | the new factors are not the NobuiltYear test's (cutout BUPR or `county_record_uncertainty.csv` changed since 2026-11-03): nothing trained; `scancel` the rest, send the log |
| v57nbya: `county feature <col> differs from v5.7` | more than nby -> nby_age changed (cutout / water / zones since v5.7 ran): nothing trained; `scancel` the rest, send the log |
| v57nbya compare: `ERROR: ... differs from .../v54_nby_*.csv` or `nobuilt_*.csv` | an earlier version's numbers changed (results or predictions overwritten): nothing written; send the log |
| strata: `CONFIG DIFFERS ...` | a new config is not v5.7's Y2010 + its additions (edited on the cluster?): `git pull`; send the line |
| strata: `MISSING .../NTL/2010_NTL.tif` / `NTLV` / `PLURAL` | the cutout layer was purged or never made (scratch backup of 2026-11-25 in `/projects/jaju1407/data/scratch_backup/hisdac`): nothing submitted; send the list |
| strata: `ERROR: <year>: tract ...: score v57 ..., v5.7 file ...` or `score v57 everywhere != v5.7 cells` | v5.7's prediction on scratch is not the one of its tract file: nothing written; send the log |
| strata: `ERROR: ... tracts whose part differs from configs/conus_split.csv` | the tract file was made with another split: send the log |
| strata: `OUT_OF_MEMORY` | resubmit alone with more cores: `sbatch --ntasks=24 --time=04:00:00 sbatch/strata.sh`; send `seff` |
| strata2: `NTLV 2020 source ... 0 files` / `MISSING .../v2/2020/*.tif` | block 0 not run (or unpacked elsewhere): run block 0 of section 33 |
| strata2: `ntlv_check` `ERROR: VIIRS-like check failed` (2020) | Version2 2020 differs from what the cut expects (CRS, coverage, negative values): the chain stops before the cut; send the log |
| strata2: `CONFIG DIFFERS ... Y2000` / `Y2020` | a new era is not v5.7's era of that year + the feature (edited on the cluster?): `git pull`; send the line |
| strata2: `KEPT YEARS DIFFERS` | a 2010 era of + ntl / + ntlv or an NTL / NTLV 2000 / 2010 cut file changed: strata2 does not start (it waits for the check); send both `kept_years_check` logs |
| strata2: `ERROR: 2010: the strata run's TEST numbers not reproduced` / `strata cells ... != strata run` | the v5.7 or score maps on scratch are not the ones of section 32: nothing written; send the log |
| strata2: `OUT_OF_MEMORY` | resubmit alone with more cores: `sbatch --ntasks=24 --time=02:00:00 sbatch/strata2.sh`; send `seff` |
| strata3: `MISSING .../v2/2000/*.tif: 0 files` (or 2010) | block 0 of section 34 not run (or unpacked elsewhere): run it |
| strata3: `ntl_qa` `FAILED` with `NTLV2 2020 != NTLV 2020` | the two 2020 cut files differ although they come from one source: nothing after it runs (`scancel` the rest); send the `ntl_qa` and cutout logs |
| strata3: `KEPT YEARS DIFFERS` | an NTL / NTLV cut file changed while NTLV2 was cut: strata3 does not start; send the `kept_years_check` and cutout logs |
| strata3: `TWIN FEATURES DIFFER Y2020` | `_ntlv2`'s 2020 county features are not `_ntlv`'s (cutout, water or zones changed since strata2?): train never starts; `scancel` the rest of that chain, send the log |
| strata3: `MODEL DIFFERS Y2020` in the twin models log | not a failure: the same county features gave another fitted model (training not deterministic); tell Claude |
| strata3: `ERROR: <year>: strata2's TEST numbers not reproduced` | the strata2 score maps or v5.7 on scratch are not the ones strata2 read: nothing written; send the log |
| strata3: `OUT_OF_MEMORY` | resubmit alone with more cores: `sbatch --ntasks=24 --time=02:00:00 sbatch/strata3.sh strata3`; send `seff` |
| classscreen: train `screened set [...] differs from .../class_candidates.csv` | the recomputed OLS screening is not the cls run's (county features or code changed since cls?): nothing after train runs (`scancel` the rest); send the log |
| classscreen: tracts `the model does not give .../test_predictions.csv` | a cls / clss candidate on scratch is not the trained one (overwritten or purged?): nothing written; send the log |
| classscreen: tracts `tract sums differ from ...tract_errors_<Y>.csv pop_model` | the cells here are not those of predict (cutout / water mask changed?): nothing written; send the log |
| classscreen: tracts `CANCELLED ... DUE TO TIME LIMIT` / `OUT_OF_MEMORY` | resubmit tracts + compare alone: `jt=$(sbatch --parsable --ntasks=32 --time=10:00:00 sbatch/class_screen.sh tracts); sbatch --dependency=afterok:$jt sbatch/class_screen.sh compare`; send `seff` |
| classscreen: compare `... here, ... in .../class_comparison.csv` | a v5.7 / ct / cls number changed: nothing written; send the log |

## Notes

- The trial writes no prediction raster (`--measure`), so the pilot redoes 1960 completely.
- `results/cutout/conus/zones/zones_{YEAR}.csv` are the zone tables (zone_id = row of the 2010 polygon file).
