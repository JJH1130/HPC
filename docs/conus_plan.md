# CONUS plan: Dasy_CONUS_RF_v1

The Massachusetts pilot (v1-v4.1) is closed; the pipeline now moves to the conterminous US (48 states + DC).
This file is the plan for the first CONUS runs. Decisions are also in `docs/open_items.md` (decision log).

Last updated: 2026-10-30 (uncertainty filter code: exclusion sets t = 0.9 / 0.7 / 0.5 + fixed rules, u090 / u070 / u050, comparison + fixed selection rule); 2026-10-30 (record uncertainty without BUPR_contemp: ratio_A_nby from NobuiltYear); 2026-10-30 (metrics over time: county MdAPE + fixed tract sets, result 1900-2010; 2020 code; HISDAC record uncertainty code; map label fix); 2026-10-28 (external comparison code: GHS-POP, WorldPop, GPW v4.11, GRUMP v1, Fang & Jawitz vs v5.4 on tracts); 2026-10-28 (VIIRS-like NTL test code)

Run steps: `docs/runbooks/Running_CONUS.md`. Configs: `configs/conus_study_area.yaml`, `configs/conus_rf_v1.yaml`,
`configs/conus_rf_v2.yaml`, `configs/conus_rf_v3.yaml`, `configs/conus_rf_v4.yaml`, `configs/conus_rf_v1_bui.yaml`,
`configs/conus_rf_v3_bui.yaml`, `configs/conus_{rf,lgbm,xgb,cat}_v3_n60.yaml`, `configs/conus_rf_v3_all.yaml`,
`configs/conus_rf_v3_ntl.yaml`, `configs/conus_rf_v3_ntlv.yaml`, split `configs/conus_split.csv`.

## Version summary (for meetings; updated 2026-11-18)

Naming: CONUS = v5 series on HISDAC-US v2 (v6 = HISDAC-US v3, later). One RF per census year, county split 80 / 20 by
state (fixed), 60-candidate random search on county CV only. Tract MdAPE = all tracts of the year.

| Version | Folder | What | Tract MdAPE 1960 / 2010 | Status |
|---|---|---|---|---|
| v5 | `Dasy_CONUS_RF_v1` | MA v3.4 features (bui, bldg_size, mu_ratio, dist_built; res_share, rent_share from 1940) | 38.4 / 29.8 % | reference |
| v5.1 | `Dasy_CONUS_RF_v2` | + PLURAL-1 distances | 41.6 / 40.2 % | dropped |
| v5.2 | `Dasy_CONUS_RF_v3` | + elevation, slope | 38.3 / 29.2 % | kept |
| v5.3 | `Dasy_CONUS_RF_v4` | + distances + terrain | 40.3 / 39.8 % | dropped |
| v5.4 | `Dasy_CONUS_RF_v3_all` | v5.2 on BUI-fixed input, RF (vs LightGBM / XGBoost / CatBoost), 60 candidates, 1900-2020 | 37.9 / 26.6 % (2020: 26.1) | base |
| v5.5 | `Dasy_CONUS_RF_v3_ntl` / `_ntlv` | + night lights (DMSP / VIIRS-like), 2000 / 2010 | 2010: 31.0 / 36.2 % | dropped (helps only gap counties) |
| v5.6 | `Dasy_CONUS_RF_v3_u070` | v5.4 trained / tested without counties with >= 70 % records lacking a built year (+ record / area rules), those imputed | 36.0 / 23.8 % (2020: 23.7) | previous choice; all 13 years 1900-2020 |
| (test) | `Dasy_CONUS_RF_v3_u070_{plc,plcc,pq3,pq5,pe3,pe5}` | v5.6 + Siqiao's 900 m PLURAL grid (continuous / 3 or 5 classes), 1940 / 1980 / 2010 | 2010: 24.1-28.2 % (v5.6 23.8) | worse on tracts; dropped |
| (test) | `Dasy_CONUS_RF_v3_u070_bc{3,5,9}` | v5.6 + built-cell aggregation, 1960 / 2010 | see "Built-cell aggregation test result" | dropped (v5.6 kept) |
| (test) | `Dasy_CONUS_RF_v3_u070_{nby,nbya}` | v5.6 + NobuiltYear (records without a built year) / its age-scaled form, 1910-2010 | 34.4 / 24.7 % | superseded by v5.7 |
| v5.7 | `Dasy_CONUS_RF_v3_all_nby` | v5.4 (no filter, all counties) + nby | 34.0 / 24.9 %; all-TEST county R2 0.898 / 0.917 (v5.4 0.861 / 0.878, v5.6 0.823 / 0.522) | **chosen 2026-11-04 (user)**, best on all TEST counties every year; 5 years run, all 13 years requested (`docs/handoff/v57_all_years_request.md`), code ready ("v5.7 all years", runbook section 21) |
| (test) | `Dasy_CONUS_RF_v3_all_nbya` | v5.7 with nby -> nby_age (NobuiltYear scaled to the year by the county's BUPR_year / BUPR_2015; Stefan 2026-11-17), 1910-2010 | 36.4 / 26.4 % | worse county CV in all 5 years (+6 %); v5.7 kept |

County metrics of v5.6 on **all** TEST counties (kept + 199 excluded, imputed; computed 2026-11-03 from
`test_predictions.csv` + `excluded_predictions.csv`): TEST R2 1960 / 2010 = 0.823 / 0.522 (v5.4 0.861 / 0.878), MdAPE
33.9 / 32.7 % (v5.4 30.5 / 28.4 %); excluded TEST counties alone R2 0.529 / -0.663, MdAPE 48.9 / 62.8 %. The v5.6
county numbers elsewhere (419-423 kept TEST counties) flatter it; report the all-counties numbers too. Tracts are on
all counties: v5.6 better (2010 26.6 -> 23.8 %, excluded counties' tracts 55.7 -> 51.2 %) because county totals come
from the census and the product is the within-county allocation.

Next (2026-10-30): PLURAL grid test done (section "PLURAL grid test result"): no variant beats v5.6 on tracts; PLURAL
dropped. v5.6 run for all census years 1900-2020 (section "v5.6 all years result"). Next: Stefan item 5 (county
feature aggregation). Item 5 closed 2026-11-03 (v5.6 kept). Next (2026-11-03): external comparison with v5.6 +
city maps (section "External comparison with v5.6", code written, not run). Run 2026-11-02 (section "External
comparison with v5.6: result"). Next (2026-11-03): meeting city maps 2010 (section "Meeting city maps", run 2026-11-03);
display fixes + 1980 maps written as code, not run (same section).
Supporting results: model family (RF best on tracts), external comparison (v5.4 beats Fang & Jawitz in every year;
GHS-POP / WorldPop use sub-tract inputs), county TEST MdAPE 27-33 % in every year, fixed tract sets, record uncertainty
(gap counties = counties without built years).

## Uncertainty filter result (jobs in `logs/conus_uncfilter_jobs.txt`, run 2026-10-30)

All jobs COMPLETED. Excluded counties (fixed set for all years): t = 0.9 / 0.7 / 0.5 -> 538 / 1,020 / 1,776 (ratio rule
519 / 1,011 / 1,772; records rule 3; area rule 36); population kept 2010: 94 / 91 / 80 %; all 416 gap counties
excluded at 0.7 and 0.5 (415 at 0.9). `results/validation/conus/uncertainty_filter/`.

Tract MdAPE (%):

| Year | v5.4 (no filter) | t = 0.9 | t = 0.7 | t = 0.5 | Areal weighting |
|---|---|---|---|---|---|
| 1920 | 53.3 | 52.6 | 52.4 | 52.9 | 79.2 |
| 1960 | 37.9 | 37.8 | 36.0 | 34.9 | 82.7 |
| 2010 | 26.6 | 26.1 | 23.8 | 23.7 | 74.5 |
| 2020 | 26.1 | 25.8 | 23.7 | 23.8 | 74.5 |

2010 split by the t = 0.7 sets: kept counties 25.0 -> 22.4 %, excluded (imputed) counties 55.7 -> 51.2 %; gap-county
tracts 72.0 -> 77.5 % (areal weighting 75.6 %).

- County level: common TEST counties slightly better with filters (2010 23.8 -> 22.6 % at 0.7); county totals of the
  excluded counties much worse (51 -> 89-94 %): the filtered model reads their thin records as few people. Allocation
  uses only relative weights inside a county and the census sets the total, so this does not reach the product.
- The pre-set rule (mean of (a) and (b)) picked v5.4; it was ill-posed because (b) scores county totals before
  allocation. **Decision 2026-10-30: t = 0.7** (tracts ~ t = 0.5, keeps 91 % vs 80 % of the population), chosen on
  tract validation among 4 candidates, stated openly; all thresholds reported as a sensitivity.
- Next: u070 for all years 1900-2020 (= v5.6).

## Decisions (2026-10-23)

| Topic | Decision |
|---|---|
| Name | `Dasy_CONUS_RF_v1` (study, model and version in one name). Later feature sets or models get new names (`..._v2`, `Dasy_CONUS_LGBM_v1`) |
| Model | Random Forest, the search space of `configs/model.yaml` |
| Years | 1900-2010 census years (12). 2020 added later from NHGIS (the CSV has no 2020; its 2015 value is an estimate, not a census) |
| Census input | Stefan's county CSV on 2010 county polygons (`data/census_std/`, `counties_std_2010.gpkg` from `std_county_check`), as agreed with Stefan 2026-10-23; known errors accepted for now (below) |
| Models | One model per census year (~3,000 counties per year), not pooled eras |
| Train / test | Counties split at random 80:20 within each state (stratified by state, fixed seed), once, before any tuning, and the same split in every year. Every state is in both parts, so the model sees each state's land-use coding (assessor practice differs by state). Test counties (~600) are never used for training or tuning; their county totals are still used for allocation. Within the train counties, 5-fold CV grouped by county picks hyperparameters; then the model is refit on all train counties and scored once on the test counties. Neighbouring train counties make the county test score somewhat optimistic; tract validation (tract counts are never used in training) is the independent check. The split (2010 FIPS -> train/test) and the 5 CV folds are written once to tracked files and reused for every year and every version, so versions are compared on the same counties; a county without a value in a year is simply absent that year |
| Trial years first | 1920, 1960, 2010 (one per former era). Run the rest only after the trial shows time and memory |

## Feature sets to compare

| Name | Features | From MA | Status (2026-10-27) |
|---|---|---|---|
| `Dasy_CONUS_RF_v1` | bui, bldg_size, mu_ratio, dist_built, (+ res_share, rent_share from 1940) | v3.4 set, yearly GDW water mask | run 1920/1960/2010; reference |
| `Dasy_CONUS_RF_v2` | v1 + d_10k, d_20k, d_50k, d_100k, d_250k (from 1940) | v4.1 | run 1960/2010; **dropped** (worse on tracts) |
| `Dasy_CONUS_RF_v3` | v1 + elev, slope | v4 terrain | run 1960/2010; **CONUS base** (best on tracts) |
| `Dasy_CONUS_RF_v4` | v1 + d_10k ... d_250k + elev, slope | v4 + v4.1 | run 1960/2010; dropped (~ v2) |
| `Dasy_CONUS_RF_v3_ntl` | v3 + ntl (2000 / 2010 only) | v3 (E3), dropped in v3.2 on 14 counties | run 2026-10-28 ("NTL test result") |
| `Dasy_CONUS_RF_v3_ntlv` | v3 + ntlv (VIIRS-like NTL, 2000 / 2010 only) | - | code 2026-10-28 ("VIIRS-like NTL test") |

`year` is constant within a per-year model and is dropped. In 1920 v1 and v2 are identical (distances start in 1940,
`place_dist.first_year`), so 1920 runs v1 only.

## Known input errors (accepted for now)

From `std_county_check` (job 33505541) and `docs/open_items.md`:

- 2010 counties with no CSV value (people placed elsewhere or missing): 291 in 1900 (13.5 % of the area, 55 in
  Oklahoma: Indian Territory), 166 in 1910, 51 in 1920, 20 or fewer from 1930. These counties need a status that
  excludes them from training and allocation (NoData, not zero people; implemented 2026-10-23 as status
  `no_value`); their population is either in a neighbouring code (Yuma/La Paz) or absent.
- 2010 polygons without a CSV row (`results/census_std/std_vs_2010_unmatched.csv`): Miami-Dade (2.5 M people in
  2010), Shannon SD, Broomfield, Bedford city. The CSV has no row for them under any code (12025/12086, 46113/46102
  checked), so a FIPS remap can't fix them. **Fixed 2026-10-24:** `conus_counties.py` takes their pop from that
  year's NHGIS nominal county (`counties_{YEAR}.gpkg`, same GISJOIN; Miami-Dade as Dade County G1200250 where NHGIS
  uses the old code), logged with the NHGIS / 2010 area ratio (`results/census_conus/counties_conus_filled.csv`).
  Years without an NHGIS county (Broomfield before 2010, Bedford city before it became independent) stay `no_value`.
  **Training (2026-10-24, user decision):** the four counties were appended to `configs/conus_split.csv` as train
  (existing rows unchanged; `make_split.py --append-train`: each to the fold with the fewest train counties,
  ties to the lowest fold: Broomfield 3, Miami-Dade 4, Shannon 0, Bedford city 1; folds now 498/498/497/497/497).
  Per county-year, status `filled_nhgis` if the NHGIS / 2010 area ratio is within 0.95-1.05 (allocated and trained on), else `filled_nhgis_alloc` (allocated only); `use_status: [ok, filled_nhgis,
  filled_nhgis_alloc]`, `train_status: [ok, filled_nhgis]`.
- Counties whose area differs from the 2010 polygon: 15.5 % of the population in 1900, 5.5 % in 1930, under 5 %
  after; part of this is drawing differences between NHGIS and 2010 polygons (Norfolk MA).
- The alternative (each year's NHGIS polygons, then sum the 250 m output to 2010 counties) stays available if
  the errors matter in the results.

## Validation

- County: 5-fold grouped CV inside the train counties (tuning), and the single test-county score.
- Tract (`src/validation/tract_validate.py`, extend to CONUS): NHGIS tracts cover 14 counties (~9.7 M people) in
  1920, 302 counties (~103 M) in 1960 and all counties in 2010 (`results/tract/coverage_by_county.csv`). Report
  train and test counties separately.
- Areal-weighting baseline and totals QA as in Massachusetts.

## Scale checks (code review 2026-10-23)

Grid: the HISDAC-US raster is 18459 x 11615 = **214.4 M cells** (250 m, ESRI:102039; from the cutout logs), 44 times
the Massachusetts window (1711 x 2842 = 4.9 M). The 2010 counties cover about 8.1 M km² = **~130 M cells** (the
rest is ocean, Canada, Mexico). One whole-window layer is 0.43 GB as uint16 (zones), 0.86 GB as int32/float32 and
1.7 GB as float64 (the HISDAC BUI rasters are float64 on disk).

Estimates are scaled from the Massachusetts v4 / v4.1 logs (jobs 34662977-34785501); the **trial run** (runbook
`docs/runbooks/Running_CONUS.md`, step 0) measures the real values (`seff`, `MEASURE` line) before the pilot.

| Stage | Whole-window arrays / slow parts found in the code | Change (2026-10-23) | Peak memory | Time (3 trial years) | Scratch disk | Job (`submit_conus.sh`) | Measured (trial, 1960 v1: elapsed / MaxRSS / cores) |
|---|---|---|---|---|---|---| ---|
| Census input | none | new `src/census/conus_counties.py` | < 2 GB | minutes | 3 GPKG of 2010 polygons | 2 cores, 30 min | 1:14 / 1.8 GB / 2 (3 years) |
| Cutout (`make_cutout.py`) | each layer-year read whole (float64 BUI 1.7 GB) + nodata mask + copy of valid values + cast: ~4 x the layer; zone rasterize 0.43 GB | `window: full`; otherwise none (fits in memory) | ~6-7 GB | 28 rasters + 3 zone grids; MA: ~0.6 s per raster at 4.9 M cells -> ~0.5-1.5 min each: **15-45 min** | ~1-2 GB | 4 cores (15 GB), 3-6 h wall | 1:59 / 8.0 GB / 4 (1 year: 12 rasters, 6-8 s each) |
| Water (`water_frac.py`) | one float32 window per year (0.86 GB) + no-data share; per 256 x 256 block ~8 M JRC pixels in float64 arrays (~1 GB); MA: 5.2 s per block in one process | blocks in `SLURM_CPUS_ON_NODE` processes (same result, tested); `only_zone_blocks: true` skips blocks without a county cell; `--years` | main ~3.5 GB (12 years: ~11 GB) + ~1 GB per worker | 3,358 blocks, ~2,100 with county cells x 5 s = 3 h in one process -> **~15-20 min with 16** | float32 per year, mostly 0: ~0.1-0.3 GB each | 16 cores (60 GB), 4 h | 14:32 / 16.0 GB / 16 (2,102 blocks) |
| Distances (`place_dist.py`) | one float32 layer at a time (0.86 GB); KD-tree queries already in 128-row blocks, `SLURM_CPUS_ON_NODE` workers; MA: 220 M queries in 58 s on 4 workers | none | ~2-3 GB | 5 classes x 214 M = 1.07 B queries per year -> **~3-5 min per year** on 8 workers (1960, 2010) | smooth float32 compresses poorly: ~0.3-0.5 GB per layer, 10 layers: **3-5 GB** | 8 cores, 1-2 h | 2:54 / 3.1 GB / 8 (1 year) |
| Features (`county_features.py`) | every layer read as whole-window float64 and its masked cells cached: ~16 layers x 1 GB + 11 feature columns x 1 GB ≈ **30 GB for v2**; `np.isin` on 214 M cells; `dist_built` = exact distance transform of the whole window | strips of `block_rows: 512` window rows (9.5 M cells) with per-county sums (strips = whole window, tested); lookup-table mask; `dist_built` computed once per year and sliced (float64 1.7 GB kept, ~4 GB inside scipy, in-place km scaling) | ~8 GB | MA: ~1.9 µs per cell-year -> **~7 min per year and version** (v2 reads 5 more layers) | CSV only | 4 cores (15 GB), 2-4 h | 1:03 / 10.0 GB / 4 (23 strips in 43 s) |
| Train (`train.py`) | none: ~2,500 train rows per year | `split:` table (test counties held out, folds from the table, test score once); `--years` | < 4 GB | 20 x 5 fits + refit + SHAP on ~2,500 rows: **~5-15 min per year** | CSV/PNG | 16 cores, 1-2 h | 3:35 / 4.1 GB / 16 (SHAP 2.3 min) |
| Predict (`predict.py`) | whole-window features as above + X for ~130 M cells (6 features float64 6 GB, v2 11 features 11 GB, + a float32 copy inside sklearn) + one RF call; the heaviest step | strips of 512 rows, only cells of used counties, RF threads over trees (`--n-jobs` = cores), weights kept (1 GB) and scaled to county totals in a second pass (strips = whole window, tested); `--measure N` times N strips and writes nothing; maps at 1 km | ~8-12 GB | MA: 336 k cells x 1,000 trees in ~15 s on 8 threads ≈ 2.8 M cell-trees/s per thread; CONUS trees are deeper (~2,000 vs 126 training rows), assume ~1 M/s: 130 M cells x 1,000 trees ≈ 36 core-hours -> **~1-1.5 h per year on 32 threads** (half for 500 trees). v1 3 years + v2 2 years ≈ 5-8 h | float32 pop ~0.5 GB per year: ~2.5 GB | 32 cores, 8 h per version (set from the trial) | 0:45 / 9.7 GB / 32 (3 strips; whole 1960 pass 1 ≈ 3.6 min; dist_built 15.6 s) |
| Validate (`tract_validate.py`) | whole-window float64 arrays (prediction, model cells, baseline: 1.7 GB each), tract ids int32 0.86 GB, `np.unique` of (tract, zone) pairs over ~130 M cells | `--state-prefix ''` (all states), `--split` (train / test parts), coverage QA optional | ~12 GB | 2010: ~73 k tracts; **~5-10 min per year** | CSV only | 8 cores, 2 h | not run in the trial |

Compute cost of the pilot (3 years, v1 + v2): about 300 SU (prediction ~240), against 450,000 SU.
Outputs: `$HISDAC_SCRATCH/cutouts/conus` (~5-10 GB), `$HISDAC_SCRATCH/dasymetric/conus/Dasy_CONUS_RF_v{1,2}`
(~3 GB). Scratch is purged after 90 days: small results are copied to `results/`.

For all 12 years (later): cutout and water scale with the years (~2-3 h, ~11 GB of yearly water arrays in the
water job), prediction ~12-18 h per version (one job per few years, or raise the wall time).

## Trial result (1960, v1; jobs 34814376-34814382, code 563641b, run 2026-10-23)

Measured with `sacct` (`logs/conus_trial_sacct.txt`, `logs/conus_trial_seff.txt`). All seven jobs COMPLETED.

| Stage | Cores | Elapsed | Peak memory (MaxRSS) | vs the estimate above |
|---|---|---|---|---|
| census_conus (3 years) | 2 | 1 min | 1.8 GB | as expected; each `counties_{YEAR}.gpkg` is 196 MB |
| grid_cutout (1960: 12 rasters + zones) | 4 | 2 min | 8.0 GB | faster (sparse rasters, 6-8 s each); memory as estimated |
| water_frac (1960) | 16 | 15 min | 16.0 GB | as estimated (2,102 of 3,358 blocks) |
| place_dist (1960) | 8 | 3 min | 3.1 GB | as estimated |
| features v1 (1960) | 4 | 1 min | 10.0 GB | much faster (43 s for 23 strips); memory near the 15 GB of 4 cores |
| train v1 (1960) | 16 | 3.5 min | 4.1 GB | as estimated (search 18 s, SHAP 2.3 min) |
| predict v1 (1960, 3 strips, `--measure`) | 32 | 45 s | 9.7 GB | **~20x faster**: dist_built 15.6 s; RF 5.4 s for 5.0 M cells x 1,000 trees (max_depth 10) -> 1960 pass 1 ≈ 3.6 min |

Why the prediction estimate was far off: the chosen trees are shallow (`max_depth` 10) and 32 threads scale well
(~30 M cell-trees/s per thread, not ~1 M). Deeper trees (max_depth 20 / None) in other years can be several times
slower, still well under an hour per year.

Pilot resources set from this (`sbatch/submit_conus.sh`, 2026-10-24): wall times ~3-4x the measured time scaled to
3 years (cutout 30 min, water 1 h, distances 30 min, features 20 min on **6** cores (v2 reads 5 more layers), train
45 min, predict 1 h per version, validate 1.5 h: not measured yet); cores otherwise as in the trial.

Results of the trial (1960, v1; not the pilot): 3,109 zones, 3,093 used (16 `no_value`: 4 polygons without a CSV row,
La Paz, Cibola, Menominee, 9 Virginia independent cities), no county with 0 cells (cell-centre area ratio 0.98-1.02).
124.0 M cells in used counties, water mask 0.52 % of them. Split in 1960: 2,475 train / 618 test counties. CV RMSE
0.801 (R² 0.719), **test RMSE 0.778 (R² 0.738)**, best `n_estimators` 1000, `max_depth` 10, `min_samples_leaf` 2,
`max_features` 0.5. SHAP: Building 0.79 (bui 0.45, bldg_size 0.32), Land use, dist_built smaller. County-level
|rho| > 0.8 for most pairs (mu_ratio - res_share 0.985). Water QA: Quabbin and Lake Mead water in 1960, Lake Powell dry
in 1960 (ok). JRC no data = 2.0 % of the covered JRC pixels in the computed blocks (study-cell share is logged from
the pilot on: `study_jrc_nodata_mean`, `study_cells_jrc_nodata_gt50`).

## Pilot result (1920, 1960, 2010; v1 + v2; jobs 34918220-34918231, code b9b3dfa, run 2026-10-26)

All 12 jobs completed (first submission 34820550-34820561 failed at the cutout: BUI 2010 does not fit int32, now
float32). Wall time 3-19 min per job, peak memory 17 GB (water); mass check 0 fail in every county-year. JRC no data
inside study cells: 0 (no county), so `nodata_as_water` is safe on CONUS. Filled counties: Miami-Dade (all three
years), Shannon (1960, 2010; 1920 area ratio 0.46, allocation only), Broomfield and Bedford city (2010 only).

| | v1 1920 | v1 1960 | v2 1960 | v1 2010 | v2 2010 |
|---|---|---|---|---|---|
| County CV R2 (train) | 0.637 | 0.719 | 0.860 | 0.756 | 0.894 |
| County TEST R2 (622 counties) | 0.683 | 0.740 | 0.874 | 0.775 | 0.902 |
| Tract MdAPE, all (areal weighting) | 55.7 % (79.2) | **38.4 %** (82.7) | 41.6 % | **29.8 %** (74.5) | 40.2 % |
| Tract R2 of log density, all | -0.12 | 0.65 | 0.68 | **0.85** | 0.83 |
| Tract MdAPE, test counties | 67.3 % | 35.6 % | 39.9 % | 30.3 % | 41.0 % |

Tracts: 2,197 (1920, 9 % of the population), 22,042 (1960, 56 %), 72,243 (2010, all).

- v1 works on CONUS: tract error less than half of areal weighting in 1960 and 2010, and test counties score like
  train counties (no sign of overfitting with ~2,500 counties per year).
- v2 (PLURAL-1 distances) fits the county target much better (TEST R2 0.77 -> 0.90 in 2010) but allocates worse
  inside counties (tract MdAPE 29.8 -> 40.2 % in 2010). Distances explain how dense a county is (regional
  urbanisation), not where people live inside it; at cell level their smooth gradient pulls weight away from the
  buildings. Same direction as in Massachusetts (v4.1), now with enough counties to rule out overfitting.
- Consequence: county CV / TEST is not the criterion for choosing features; tract validation is. v1 is the CONUS
  base; distances are not used for allocation.
- SHAP (v1): bui > bldg_size > mu_ratio > rent_share > res_share / dist_built; in v2, d_10k and d_20k come second
  and fourth.
- 1920: tracts only in 14 large counties (9 % of the population) and R2 of log density below 0, so 1920 is weakly
  validated.

## v3 and v4: terrain (request 2026-10-27; run steps `docs/runbooks/Running_CONUS.md`, section 2)

| Topic | Decision |
|---|---|
| Versions | `Dasy_CONUS_RF_v3` = v1 + `elev`, `slope`; `Dasy_CONUS_RF_v4` = v1 + the five distances + `elev`, `slope`. 1960 and 2010 (as v2), same split and folds, `compare_with: Dasy_CONUS_RF_v1`. SHAP groups `Elevation`, `Slope` (separate, 2026-10-20) |
| Elevation | absolute (m). Elevation relative to the county mean is not used: its county mean is 0 for every county, so the county-level model can't learn anything from it |
| DEM layer | GMTED2010 `mn75_grd` (as Massachusetts v4), `resampling: average` onto the HISDAC grid, float32, cut into the pilot cutout with `grid_cutout.sh --layers DEM` (`layers/DEM/DEM.tif`; entry in `configs/conus_study_area.yaml`) |
| Sea / nodata | set to 0 m (as Massachusetts `common.py`), before the slope |
| Slope in strips | `common.terrain`: each `block_rows` strip is read with one extra row above and below, so `numpy.gradient` uses the same neighbours as on the whole window; the window's own first / last rows stay one-sided. Strips = whole window exactly (`tests/test_conus_dasymetric.py`, strips of 1, 7 and 512 rows); no whole-window DEM array in memory |
| Reused | pilot cutout, water (`{YEAR}_water_frac.tif`) and distances (`PLACEDIST`); nothing recomputed |

## v5.7 all years: result (jobs 35245777-35245785, run 2026-11-03 MT, commit a77668b)

All nine jobs COMPLETED (~1.5 h). `KEPT YEARS OK: 120 items` (the five earlier years unchanged); summaries MATCH
`v54_nby_comparison.csv`; v5.6 meeting-map numbers reproduced.

| year | county R2 all TEST: v5.4 / v5.6 / **v5.7** | county MdAPE all TEST: v5.4 / v5.6 / **v5.7** | tract MdAPE all: v5.4 / v5.6 / **v5.7** |
|---|---|---|---|
| 1900 | 0.845 / 0.762 / **0.892** | 32.3 / 35.7 / **27.2** | - |
| 1910 | 0.822 / 0.774 / **0.861** | 30.4 / 32.7 / **27.6** | 53.2 / 53.1 / **51.8** |
| 1920 | 0.834 / 0.758 / **0.875** | 31.5 / 32.9 / **27.4** | 53.3 / **52.4** / 54.3 |
| 1930 | 0.839 / 0.809 / **0.876** | 32.8 / 32.9 / **28.9** | **49.7** / 50.2 / 51.6 |
| 1940 | 0.858 / 0.830 / **0.886** | 31.1 / 31.0 / **25.3** | 42.6 / 42.2 / **40.1** |
| 1950 | 0.856 / 0.808 / **0.886** | 30.1 / 34.4 / **25.3** | 41.8 / 41.9 / **40.6** |
| 1960 | 0.861 / 0.823 / **0.898** | 30.5 / 33.9 / **27.7** | 37.9 / 36.0 / **34.0** |
| 1970 | 0.863 / 0.830 / **0.904** | 30.4 / 31.3 / **25.9** | 34.0 / **31.7** / 32.0 |
| 1980 | 0.861 / 0.755 / **0.908** | 29.6 / 33.2 / **26.4** | 32.3 / **26.8** / 26.9 |
| 1990 | 0.876 / 0.537 / **0.916** | 27.2 / 31.9 / **25.6** | 28.5 / **24.5** / 28.0 |
| 2000 | 0.875 / 0.544 / **0.916** | 27.2 / 31.5 / **25.6** | 27.2 / 26.4 / **25.5** |
| 2010 | 0.878 / 0.522 / **0.917** | 28.4 / 32.7 / **25.0** | 26.6 / **23.8** / 24.9 |
| 2020 | 0.868 / 0.520 / **0.910** | 27.5 / 32.8 / **26.3** | 26.1 / **23.7** / 25.5 |

- County (the selection criterion): v5.7 is the best in all 13 years, on all TEST counties and on the kept / excluded
  parts (excluded TEST counties R2 0.797-0.834 vs v5.6 down to -0.66).
- Tracts: v5.7 best in 1910 / 1940-1960 / 2000; v5.6 better in 1970-1990 and 2010-2020 (1990 by 3.5 pp, 2010 1.1, 2020
  1.8; on kept counties: 1990 26.7 vs 23.0). Excluded counties' tracts: v5.7 far better (1990 46.2 vs 55.0, 2020 37.9
  vs 54.7). v5.7 vs v5.4: better in 10 of 12 tract years (worse 1920 / 1930, 8 / 24 counties).
- Fixed tract sets (v5.7 minus v5.4): all tracts better, but the long-tracted counties are worse (1910+ set, 6 big
  cities: +1.1 to +3.8 pp every year; 1940+ set worse from 1990; 1960+ worse from 1990): in dense, well-recorded urban
  counties nby moves people toward cells with undated records only.
- External (tract MdAPE): v5.7 beats F&J M5 every year (2010 24.5 vs 38.2). GHS-POP / WorldPop (block input): 1980
  23.8 vs v5.7 26.9. Meeting maps v5.7: 1 km Spearman vs GHS-POP / WorldPop same or higher than v5.6 (Chicago 2010
  0.849 -> 0.885, Denver 1980 0.796 -> 0.816, Boston 0.94 -> 0.94); gap blocks a few fewer.
- Kept as chosen (user, 2026-11-04). Open: the recent-year urban tract cost (not tuned on tracts; for after the meeting:
  e.g. a feature that separates cells with only undated records from mixed cells, chosen by county CV).

## v5.7 with nby_age instead of nby: result (jobs 35861168-35861173, run 2026-11-18 MT, commit 6072402)

All six jobs COMPLETED (~1.5 h); FACTORS OK (factors = the v5.6 + nby_age test's on the common counties); v5.4 / v5.6 /
v5.7 / v5.6 + nby_age rows matched the earlier tables.

| year | county CV RMSE v5.7 / nby_age (same folds) | all-TEST county R2 v5.7 / nby_age | tract MdAPE all v5.7 / nby_age | tract, excluded t070 counties |
|---|---|---|---|---|
| 1910 | **0.506** / 0.539 | **0.861** / 0.846 | **51.8** / 52.1 | - |
| 1940 | **0.486** / 0.534 | **0.886** / 0.882 | **40.1** / 42.6 | - |
| 1960 | **0.505** / 0.546 | **0.898** / 0.894 | **34.0** / 36.4 | **79.4** / 85.6 |
| 1980 | **0.495** / 0.524 | **0.908** / 0.904 | **26.9** / 31.9 | **59.6** / 71.0 |
| 2010 | **0.506** / 0.506 | 0.917 / **0.921** | **24.9** / 26.4 | **37.4** / 40.3 |

- Rule (county CV RMSE, fixed before): v5.7 lower in 5 of 5 years (nby_age +6-10 % in 1910-1980, equal in 2010).
  Tracts agree: nby_age worse in every year, most in 1980 (+5.0 pp) and in the excluded counties.
- Why: the factor is small in early years (median f_c 0.045 in 1910, 0.17 in 1940; 1,527 of 2,940 counties < 0.05
  in 1910), so nby_age is close to 0 there and loses the record-quality signal that raw nby carries.
- v5.7 (raw nby) kept as the base. Same result as on v5.6 (2026-11-04).

## PLURAL at county level only: result (jobs 35925934-35925939, run 2026-11-20 MT, commit 43f7ff4)

All six jobs COMPLETED (~45 min); reused models reproduce their TEST predictions (max |diff| 4e-15); v5.7 / pq5 / plc rows
matched. Rule fixed before (cell_level if Pcm within 0.5 pp of v5.7, county_level if within 0.5 pp of P):

| tract MdAPE (all) | v5.7 | pq5 | pq5cm | plc | plccm | verdict |
|---|---|---|---|---|---|---|
| 1940 | 40.1 | 41.7 | 41.4 | 40.9 | 41.8 | pq5 county_level; plc not judged (< 1 pp) |
| 1980 | 26.9 | 31.1 | 30.8 | 33.0 | 35.5 | county_level / further |
| 2010 | 24.9 | 27.5 | 28.8 | 27.9 | 30.2 | further / further |

- Taking PLURAL's cell values out does not bring the tracts back (plc: worse). So the cell-level PLURAL values are not
  the cause; the loss comes from the model trained with PLURAL itself.
- Variance split (study cells): PLURAL varies mostly between counties (continuous 56-58 % between, pq5 classes 87-91 %);
  BUI 82-84 %, nby 93 %, bldg_size 95 % within counties. As expected.
- Built contrast (per-county median of people per km2 on built cells / on BUI = 0 cells): v5.7 38 / 45 / 45 (1940 / 1980
  / 2010); pq5 23 / 24 / 26; pq5cm 23 / 25 / 24. Versus BUI = 0 cells without any record: v5.7 67 / 153 / 149, pq5 24 / 37 /
  50. The PLURAL-trained model flattens the built vs unbuilt contrast whether or not cells carry their own PLURAL value:
  it leans on PLURAL for the county level and less on the cell features (SHAP: nby / BUI / dist_built lose weight), and
  that learned relation is what spreads people within counties. County gain and tract loss come from the same model.
- Decision unchanged: v5.7 without PLURAL (user, 2026-11-19). PLURAL as a county-only covariate would need a different
  model design (e.g. county-level adjustment kept out of the cell weights), not a prediction-time switch.

## City boxes by density class: result (job 35916297, run 2026-11-18 MT, commit d99e0fc)

COMPLETED (1.5 min); v5.7 whole boxes and the meeting gap-block shares matched. Boston / Denver / Chicago 40 x 40 km,
classes by GHS-POP 1 km block density (rural < 100, peri-urban 100-1,000, urban >= 1,000 per km2), the 3 cities pooled.

People on each cell type, share of the class's people (`cell_type_shares.csv`):

| year, class | BUI > 0: GHS / WorldPop / v5.7 / pq5 | BUI = 0, undated records only | BUI = 0, no record |
|---|---|---|---|
| 1980 rural | 57 / - / 90 / 73 % | 32 / - / 9 / 13 % | 11 / - / 1 / 14 % |
| 1980 peri-urban | 81 / - / 99 / 97 % | 17 / - / 1 / 2 % | 2 / - / 0 / 1 % |
| 1980 urban | 95 / - / 100 / 100 % | 5 / - / 0 / 0 % | 0 / - / 0 / 0 % |
| 2010 rural | 76 / 58 / 94 / 86 % | 17 / 20 / 6 / 10 % | 7 / 22 / 1 / 5 % |
| 2010 peri-urban | 94 / 92 / 99 / 98 % | 5 / 7 / 1 / 2 % | 1 / 2 / 0 / 0 % |
| 2010 urban | 98 / 98 / 100 / 100 % | 2 / 2 / 0 / 0 % | 0 / 0 / 0 / 0 % |

Block level (`density_class_summary.csv`, means over the 3 cities; ours / GHS-POP):

| year, class | total ratio v5.7 / pq5 | blocks > 4x above v5.7 / pq5 | Spearman v5.7 / pq5 |
|---|---|---|---|
| 1980 rural | 3.2 / 4.3 | 52 / 64 % | 0.61 / 0.56 |
| 1980 peri-urban | 1.3 / 1.3 | 1 / 1 % | 0.65 / 0.65 |
| 1980 urban | 1.0 / 1.0 | 0 / 0 % | 0.65 / 0.66 |
| 2010 rural | 4.4 / 5.3 | 56 / 64 % | 0.63 / 0.62 |
| 2010 peri-urban | 1.3 / 1.4 | 1 / 2 % | 0.72 / 0.72 |
| 2010 urban | 0.89 / 0.87 | 0 / 0 % | 0.74 / 0.74 |

- Cells without a dated building do hold people by both block-input products (user's point): in rural blocks 24-43 %
  of GHS-POP's people (2010 WorldPop 42 %), but only 6-10 % in v5.7. PLURAL moves the mix toward the products (rural
  2010 no-record cells 1 -> 5 %, GHS 7 %, WorldPop 22 %).
- Correction (2026-11-19): the class totals depend on whose density defines the class. Classes by GHS-POP density:
  rural blocks get 3.6 / 5.5 x GHS-POP's people (1980 / 2010; pq5 more). Classes by our density: 0.18 / 0.87 x. The first
  is mostly a selection effect (blocks picked because GHS-POP is low there), so it does NOT show a rural over-allocation;
  and rural blocks hold only ~0.2 % of the boxes' people. The tract loss of PLURAL is not explained by these boxes.
- Urban / peri-urban: v5.7 and pq5 agree with the products about as well (Spearman 0.65-0.74).
- Scope: 3 city boxes only (rural = the fringe of a metro area); for meetings with the "agreement, not accuracy" note.

## DEGURBA boxes: result (select + run, rerun 36045150 with the flexurba gap fill / smoothing, 2026-11-20 MT, commits 6528565 / 4619fc8)

Boxes chosen by the fixed rule (GHS-SMOD 2010 classes of the 2010 counties, median density per Census region):
rural = Tioga PA (NE, 2nd candidate), Turner SD (MW), Henry AL (S), Toole MT (W); peri-urban = Genesee NY, Hocking OH,
Victoria TX, Douglas WA. The peri-urban boxes are still mostly rural SMOD blocks (6,316 of 6,400). City checks matched.
Classes A = GHS-SMOD; B (own density) moved by up to 0.27 in the class total ratios with the flexurba rules (the
conclusions below use A).

People share by cell type, boxes pooled per type, class A (GHS-POP / WorldPop / v5.7 / v5.7 + PLURAL pq5):

| boxes, year | building in HISDAC | undated records only | no record |
|---|---|---|---|
| rural boxes 1980 | 70 / - / 76 / 72 % | 18 / - / 17 / 15 % | 12 / - / 7 / 13 % |
| rural boxes 2010 | 80 / 62 / 80 / 74 % | 13 / 12 / 15 / 16 % | 7 / 26 / 6 / 11 % |
| peri-urban boxes 2010 | 86 / 74 / 91 / 85 % | 10 / 12 / 7 / 8 % | 3 / 14 / 2 / 7 % |
| city boxes, rural blocks 2010 | 88 / 82 / 97 / 93 % | 10 / 12 / 3 / 5 % | 2 / 7 / 0 / 3 % |

- Whole-box totals (ours / GHS-POP): rural 1.05 / 0.97, peri-urban 0.97 / 0.99, city 1.08 / 0.94 (1980 / 2010); the box
  totals agree, so no over- or under-allocation between box types.
- In true rural boxes v5.7 already gives about as many people to unbuilt cells as GHS-POP (2010: 20 % vs 20 %); PLURAL
  goes beyond (26 %). Only at the metro fringe (city boxes) does v5.7 give unbuilt cells far fewer people than the
  products (3 % vs 12 %). This fits the tract result: PLURAL hurts most in rural tracts, where v5.7 is already right.
- Spearman of 1 km blocks vs GHS-POP 2010: city 0.89-0.93, peri-urban 0.88-0.90 (Douglas WA 0.49), rural Tioga 0.92 /
  Henry 0.84 / Turner 0.59 / Toole 0.40 (very sparse; ranks of near-empty blocks are noise). PLURAL equal or lower.
- About half of the rural blocks are > 4 x GHS-POP (v5.7 0.51, pq5 0.53; 2010), with the box totals equal: we spread the
  same people more evenly over blocks, GHS-POP concentrates them.

## Unbuilt-cell overlap: result (job 36045900, run 2026-11-20 MT, commit 989f48c)

COMPLETED (5 min); group sums matched `cell_type_shares.csv`. 250 m cells of the 11 DEGURBA boxes, pooled per box type,
2010, distribution overlap sum min(a_i / A, b_i / B) (1 = same cells in the same shares), with an even-spread baseline:

| box type, cell group | v5.7 vs GHS-POP | pq5 vs GHS-POP | even spread vs GHS-POP | GHS-POP vs WorldPop |
|---|---|---|---|---|
| rural, unbuilt | 0.28 | 0.25 | 0.11 | 0.33 (even 0.37) |
| rural, built | 0.68 | 0.69 | 0.44 | 0.75 |
| peri-urban, unbuilt | 0.32 | 0.28 | 0.15 | 0.43 |
| city, unbuilt | 0.30 | 0.28 | 0.17 | 0.77 |
| city fringe (rural blocks), unbuilt | 0.30 | 0.25 | 0.15 | 0.55 |

- The same share (rural 20 % vs 20 %) is not the same cells: on unbuilt cells v5.7 overlaps GHS-POP 0.28, about 2.5 x the
  even-spread baseline but far below built cells (0.68). Cells without any record: 0.11-0.14, near the baseline (no
  location information there).
- PLURAL lowers the unbuilt overlap in every box type (0.25-0.28): the people it adds to unbuilt cells go to the wrong
  cells. Built cells unchanged.
- The two references disagree on rural unbuilt cells as much as an even spread (GHS-POP vs WorldPop 0.33, even 0.37), but
  agree in cities (0.77). In rural areas there is no cell-level reference for unbuilt cells; v5.7's 0.28 is close to the
  references' own agreement.

## BUI outliers (request 2026-10-27): look first, decide after

Pilot BUI maxima in one 250 m cell (62,500 m2): 306,635,538 (1920), 709,978,539 (1960), 5,447,140,510 (2010). Even a
cell built over 20 times its land area holds ~1.25e6 m2 (~1.35e7 sq ft), so the maxima are impossible in m2 or sq ft.
`src/grid/bui_qa.py` (`sbatch/bui_qa.sh`, in the v3v4 submission, nothing depends on it) writes per year
`results/cutout/conus/bui_quantiles.csv` (p50, p99, p99.9, p99.99, max over BUI > 0 cells; cells above 1e7, 3e7, 1e8)
and `bui_top.csv` (top 50 cells: lon/lat, county, state, BUI, BUPL, BUPR, bldg_size, BUI / median of the 8 neighbours,
county pop rank and density) and logs whether the top cells sit in the 50 most populous counties or elsewhere, and
how many are isolated spikes (> 100 x the neighbour median). It also prints the README / metadata files under
`$HISDAC_DIR` for the BUI unit (`docs/data_sources.md`). No treatment (cap, neighbour value) until the results are
reviewed.

## Tract density classes (request 2026-10-27)

`tract_validate.py` adds, per year and part, the subsets `dens_0_50`, `dens_50_500`, `dens_500_2000`,
`dens_2000_plus` (observed pop / (n_cells x 0.0625 km2), people per km2) to `metrics_by_year.csv`, with `area_share`
(tract area / evaluated tract area of the part); `n`, `pop_share`, `mae`, `mdape` as for the other subsets. The v1 and
v2 pilot validation is rerun to get them. Claude's check from the pilot `tract_errors_2010.csv` (MdAPE, tracts with
observed > 0): v1 / v2 = 35.2 / 49.8 % (< 50, 13,060 tracts), 29.2 / 39.4 % (50-500, 16,261), 25.4 / 35.6 %
(500-2000, 24,660), 34.2 / 43.8 % (2000+, 18,036): v1 better in every class, v2 worst in the rural class.

## County maps (request 2026-10-27)

`src/validation/county_maps.py` (`sbatch/county_maps.sh`, after v4): 2010, v1 / v2 / v4 people per cell, the tract
error of each and v2 - v1, v4 - v1, on BUI with county and tract boundaries and an arrow to the nearest PLURAL place
of 250k+ people; `county_maps.csv` gives per county and version the share of people on BUI = 0 cells and the
people-weighted distance to that place (lower in v2 = people moved towards the metro). Counties (picked by Claude
from the pilot `tract_errors_2010.csv`, 2026-10-27): county density < 25 people/km2, >= 4 tracts under 50 people/km2,
county mean `d_250k` (v2 `county_features.csv`) 60-150 km, largest rise of the median rural tract error v1 -> v2, one
per state: Chelan WA (`G5300070`, 7 rural tracts, 12 -> 106 %, 141 km), Reno KS (`G2001550`, 6, 67 -> 161 %, 73 km),
Fremont CO (`G0800430`, 5, 26 -> 105 %, 76 km), Macoupin IL (`G1701170`, 9, 42 -> 85 %, 76 km).

## v3 / v4 result (1960, 2010; jobs 34921582-34921594, code 84a2927, run 2026-10-26)

All jobs completed except `county_maps` (bug: `place_points` calls `crs.name` on a rasterio CRS).

Tract MdAPE (%), all tracts and by observed tract density (people / km2), and county TEST R2:

| Version | Year | All | <50 | 50-500 | 500-2000 | 2000+ | MAE | County TEST R2 |
|---|---|---|---|---|---|---|---|---|
| v1 base | 1960 | 38.4 | 119.6 | 55.4 | 31.0 | 36.3 | 2,167 | 0.740 |
| v2 + distances | 1960 | 41.6 | 178.0 | 56.8 | 34.5 | 39.8 | 2,368 | 0.874 |
| v3 + terrain | 1960 | **38.3** | 125.1 | 56.4 | **30.2** | **36.1** | **2,151** | 0.859 |
| v4 + both | 1960 | 40.3 | 167.2 | 55.6 | 33.3 | 38.2 | 2,292 | 0.892 |
| v1 base | 2010 | 29.8 | 35.2 | 29.2 | 25.4 | 34.2 | 1,693 | 0.775 |
| v2 + distances | 2010 | 40.2 | 49.8 | 39.4 | 35.6 | 43.8 | 2,249 | 0.902 |
| v3 + terrain | 2010 | **29.2** | **34.6** | **28.7** | **24.9** | **33.2** | **1,613** | 0.875 |
| v4 + both | 2010 | 39.8 | 49.6 | 39.5 | 35.4 | 42.9 | 2,186 | 0.913 |

- Terrain helps on CONUS: v3 is best on tracts in 2010 in every density class (MAE -5 %) and ties v1 in 1960,
  while raising county TEST R2 0.775 -> 0.875. `elev` is the second feature in SHAP (0.34 in 2010). In
  Massachusetts (14-22 counties) terrain overfit; with ~2,500 counties it does not.
- Distances keep hurting allocation with or without terrain (v4 ~ v2): the non-linear model does not turn them
  into a within-county signal. v1 + distances is dropped; v3 becomes the CONUS base, pending the BUI fix.
- 1960 tracts below 50 people / km2 are few and have very large errors in every version (120-178 %).
- County TEST R2 rises with every added feature while tract error does not follow it: features are chosen on tracts.

## Version comparison v1-v4 and likely reasons (summary, 2026-10-27)

| Version | County TEST R2 1960 / 2010 | Tract MdAPE 1960 / 2010 | Tract MAE 2010 | Verdict |
|---|---|---|---|---|
| v1 base | 0.740 / 0.775 | 38.4 / 29.8 % | 1,693 | reference |
| v2 + distances | 0.874 / 0.902 | 41.6 / 40.2 % | 2,249 | dropped |
| v3 + terrain | 0.859 / 0.875 | 38.3 / **29.2 %** | **1,613** | **CONUS base** |
| v4 + both | 0.892 / 0.913 | 40.3 / 39.8 % | 2,186 | dropped |

Areal weighting: 82.7 / 74.5 % (1960 / 2010). Density classes in "v3 / v4 result" above.

Likely reasons (interpretation, not tested separately):

1. **The model learns between counties and is applied within them.** Training rows are county means and the
   county total is known, so a feature helps only if its county-level relationship also holds inside a county.
   The county TEST R2 measures the first part only; the tract error measures what matters for allocation.
2. **Distances (v2, v4).** Distance to places explains how dense a county is (regional urbanisation), hence
   the large R2 gain. Inside a county the distance surface is smooth (rings around the nearest small places), so
   weight spreads onto empty land around them (confirmed by the county maps, "BUI fix + v1_bui / v3_bui result"). The largest losses are in
   rural tracts (2010 < 50 people / km2: 35.2 -> 49.8 %); single rural counties lose most (Chelan WA rural tracts
   12 -> 106 %, Reno KS 67 -> 161 %, Fremont CO 26 -> 105 %, Macoupin IL 42 -> 85 %). Adding terrain (v4) does not
   remove the effect, so the non-linear model does not turn distance into a within-county signal. The county maps
   meant to show this failed on a bug and are rerun. A relative distance (cell minus county mean) cannot be used:
   its county mean is always 0, so nothing can be learned at county level.
3. **Terrain (v3).** Elevation and slope vary strongly inside counties (valley floors vs hills and mountains) in the
   same direction as between counties (people live low and flat), so the county relationship transfers to cells.
   It improves every 2010 density class a little (MAE -5 %). In Massachusetts it overfit with 14-22 counties; with
   about 2,500 counties per year it does not (TEST R2 close to CV R2).
4. **Validation coverage.** 1960 tracts cover metropolitan areas only (22,042 tracts, 56 % of the population), and
   1920 only 8 large counties; rural allocation is checked only in 2010. The 1960 rural class (< 50 / km2) is small
   and has very large errors in every version.
5. **BUI outliers** (below) were in every version's input; their effect on these comparisons is unknown but the same
   for all versions. The base runs are repeated after the fix.

## BUI fix + v1_bui / v3_bui result (jobs 34926193-34926203, code fe4804c, run 2026-10-26)

All 11 jobs completed. BUI cap 3e7 sq ft: 10 / 119 / 298 cells replaced (1920 / 1960 / 2010; 2 / 10 / 74 of them set
to 0 because all neighbours were 0); they held 2.6 / 9.0 / 10.6 % of all BUI. Massachusetts: 0 cells above the cap.

| Version | Tract MdAPE 1920 / 1960 / 2010 | MAE 2010 | 2010 test counties | County TEST R2 2010 |
|---|---|---|---|---|
| v1 | 55.7 / 38.4 / 29.8 % | 1,693 | 30.3 % | 0.775 |
| v1_bui | 55.1 / 38.3 / 29.7 % | 1,683 | 30.4 % | 0.776 |
| v3 | - / 38.3 / 29.2 % | 1,613 | 29.4 % | 0.875 |
| **v3_bui** | **53.7 / 38.2 / 25.2 %** | **1,464** | **26.0 %** | 0.875 |

2010 by tract density (people / km2), MdAPE: v3_bui 28.2 (<50), 23.7 (50-500), 21.5 (500-2000), 30.4 (2000+) vs v1
35.2 / 29.2 / 25.4 / 34.2.

- The BUI fix alone changes little: v1 -> v1_bui and v3 -> v3_bui in 1960 move by 0.1 point (same hyperparameters).
- **The 2010 gain of v3_bui (29.2 -> 25.2 %) comes with a different hyperparameter choice**: the search picked
  `max_features: 1.0` (v3 picked 0.5), a CV difference of 0.0007 RMSE (0.8647 vs 0.8644 R2), essentially a tie on
  county CV. With 1.0, SHAP puts `bui` far ahead (0.98) and `bldg_size` drops (0.25 -> 0.07). So the gain is real on
  tracts (train and test counties alike: 25.0 / 26.0 %) but was not chosen for it: county CV cannot tell these
  settings apart, while tract error differs by 4 points (expected: different scale; tracts are not used for tuning,
  `docs/open_items.md`).
- v3_bui is the CONUS base (best in every year and density class).

County maps (2010; `results/validation/conus/county_maps/`), share of the county population put on cells with BUI = 0:

| County | v1_bui | v2 | v3_bui | v4 |
|---|---|---|---|---|
| Chelan WA | 44 % | 68 % | 18 % | 56 % |
| Fremont CO | 45 % | 68 % | 4 % | 48 % |
| Reno KS | 25 % | 51 % | 6 % | 42 % |
| Macoupin IL | 95 % | 99 % | 96 % | 99 % |

- Distances spread people onto empty cells: v2 puts 51-68 % of the population on cells without buildings, against
  25-45 % for v1. The maps show smooth rings around the nearest small places (d_10k, d_20k lead the v2 SHAP), not a
  shift toward the large metro (population-weighted distance to it changes by 1-8 km). The earlier reading ("toward the
  city") is replaced by this one.
- Terrain does the opposite: v3_bui follows valley floors and rivers and puts only 4-18 % on empty cells.
- v1 itself puts 25-45 % on empty cells: exp(y_hat) is positive everywhere, and in large rural counties the many
  empty cells add up. Terrain is what limits this.
- Macoupin IL: 95-99 % on empty cells in every version, so its BUI is nearly empty: a likely gap in the source
  records (ZTRAX coverage) for that county. Counted 2026-10-27: 416 counties (4.7 % of the population) in
  2010 have BUI per person below 5 % of the median (`docs/open_items.md`).

## All census years (request 2026-10-27; run steps `docs/runbooks/Running_CONUS.md`, section 5)

The model chosen by the family comparison (RF, v3 features, 60 candidates; "Model family result") for every census
year of Stefan's CSV. Request: `docs/handoff/conus_all_years_request.md`.

| Topic | Decision |
|---|---|
| Version | `Dasy_CONUS_RF_v3_all` (`configs/conus_rf_v3_all.yaml`): `conus_rf_v3_n60.yaml` with years 1900-2010 (12), one era per year (own search + fit). 1900-1930 without res_share / rent_share (Land_Use from 1940), as Y1920. 2020 later: the CSV ends in 2010, so 2020 needs another county input |
| Study area | `configs/conus_study_area.yaml` years `{start: 1900, stop: 2010, step: 10}`. Configs with their own `years:` keep theirs; `conus_rf_v1.yaml` / `conus_rf_v1_bui.yaml` got `years: [1920, 1960, 2010]` (they had none). The `pilot` mode of `submit_conus.sh` would now cut / water all 12 years (history only) |
| Inputs | census input for all 12 years (cheap; 1920 / 1960 / 2010 rewritten the same). Cutout and BUI fix only for the 9 new years (`--years`; the fixed 1920 / 1960 / 2010 BUI is never re-cut; `cutout_qa.csv` / `bui_fix_summary.csv` keep the other years' rows; a static layer already in the cutout, DEM, is kept). Water for all 12 years: the QA points are for 1920 / 1960 / 2010 and stay as they are, and the GDW layers are deterministic, so the 3 old ones come out the same. No place_dist (v3 has no distances) |
| Features / train / predict | recomputed for all 12 years in the new version (the 3 old years too: they are the reproducibility check). One job per stage (simplest), longer wall times: features 1 h, train 5 h, predict 3 h, validate 2 h |
| Reproducibility | `compare_with: Dasy_CONUS_RF_v3_n60`: train.py compares 1920 / 1960 / 2010 on the same folds (eras that v3_n60 lacks are skipped with a log line). `compare_models.py --repro-with Dasy_CONUS_RF_v3_n60` logs one line per shared year: hyperparameters, CV RMSE, tract MdAPE the same or not (column `repro_Dasy_CONUS_RF_v3_n60`). Same seed, features and folds -> they must be the same; a difference is investigated, not ignored |
| Validation | tracts 1910-2010 (none in 1900): split parts, density classes, `--gap-share 0.05`, areal weighting |
| Summary | `results/validation/conus/Dasy_CONUS_RF_v3_all/summary_by_year.csv` (`compare_models.py`, one version x 12 years: CV RMSE / R2, TEST R2, chosen hyperparameters, tract count and counties with tracts (`tract_counties`), MdAPE all / test / no_gap / density classes, baseline MdAPE, gap counties, mass check per year `mass_fail`) and `mdape_by_year.png` (tract MdAPE by year: model, model without gap counties, areal weighting; below: counties with tracts). Population maps per year from predict (`maps.years` = all 12) |
| Mass check | predict logs `mass check by year`; the summary repeats it per year from `reallocation_qa.csv` |

## Model family result (jobs 34932548-34932563, code 7abfaf6, run 2026-10-27)

All 16 jobs COMPLETED. v3_bui features, same split and folds, RandomizedSearchCV with 60 candidates per model and
continuous ranges (`configs/conus_{rf,lgbm,xgb,cat}_v3_n60.yaml`); `RF_v3_bui` = the earlier RF with 20 candidates.
Table: `results/validation/conus/model_comparison.csv`.

| Year | Version | CV RMSE | TEST R2 | Tract MdAPE all | train / test part | no gap counties | dens < 50 | dens 2000+ |
|---|---|---|---|---|---|---|---|---|
| 1920 | RF n60 | 0.576 | 0.834 | **53.3** | 53.1 / 65.4 | 53.3 | 141 | 50.1 |
| 1920 | RF 20 | 0.576 | 0.837 | 53.7 | 53.2 / 65.7 | 53.7 | 156 | 50.4 |
| 1920 | XGB | 0.583 | 0.836 | 55.1 | 54.4 / 72.0 | 55.1 | 211 | 51.0 |
| 1920 | LGBM | 0.588 | 0.828 | 56.9 | 56.4 / 70.0 | 56.9 | 299 | 52.6 |
| 1920 | CatBoost | 0.578 | 0.836 | 54.3 | 53.6 / 74.1 | 54.3 | 364 | 50.9 |
| 1960 | RF n60 | 0.600 | 0.861 | **37.9** | 38.8 / 34.6 | 37.1 | 127 | 35.8 |
| 1960 | RF 20 | 0.601 | 0.861 | 38.2 | 39.1 / 34.9 | 37.4 | 128 | 36.1 |
| 1960 | XGB | 0.600 | 0.855 | 38.1 | 39.0 / 34.7 | 37.3 | 116 | 36.9 |
| 1960 | LGBM | 0.610 | 0.854 | 39.0 | 39.5 / 37.0 | 38.2 | 95 | 38.3 |
| 1960 | CatBoost | 0.594 | 0.856 | 38.7 | 39.6 / 34.9 | 38.0 | 128 | 37.1 |
| 2010 | RF n60 | 0.626 | 0.878 | 26.6 | 26.4 / 27.4 | 25.6 | 30.7 | 31.7 |
| 2010 | RF 20 | 0.630 | 0.875 | **25.2** | 25.0 / 26.0 | 24.1 | 28.2 | 30.4 |
| 2010 | XGB | 0.625 | 0.879 | 27.2 | 27.0 / 28.0 | 26.1 | 31.0 | 32.8 |
| 2010 | LGBM | 0.618 | 0.877 | 28.1 | 27.9 / 28.7 | 27.0 | 30.4 | 35.0 |
| 2010 | CatBoost | 0.612 | 0.882 | 35.6 | 35.5 / 36.3 | 34.6 | 43.1 | 39.2 |

Areal-weighting baseline: 79.2 / 82.7 / 74.5 %. Tracts in gap counties: ~90 % (1960) and ~72 % (2010) for every model.

- **County level the four are a tie** (CV RMSE within 0.01-0.02, TEST R2 within 0.01). **On tracts RF is best or tied
  in every year**; the boosting models lose most in 2010 and in sparse tracts (1920 density < 50: RF 141 %, CatBoost
  364 %).
- 2010: lower county CV RMSE goes with *higher* tract error (CatBoost 0.612 -> 35.6 %, LGBM 0.618 -> 28.1 %, XGB 0.625
  -> 27.2 %, RF 0.626 -> 26.6 %, RF 20 0.630 -> 25.2 %). Likely reason (not tested): the model is fit on county means
  and applied to cells, whose feature values are far more extreme; finer county-level fits (boosting, deeper RF)
  transfer worse to cells (change of support). RF averages bounded leaf means and extrapolates least.
- 1920 tracts cover 10 counties only (New York City boroughs, Chicago, Detroit, Pittsburgh, Cleveland, Milwaukee, ...;
  4 more with 1 tract), so 1920 compares big cities; the test part is a few counties.
- Ranges: chosen values mostly inside the ranges; near an edge: learning rate near the lower bound 0.01 (XGB 2010
  0.011), XGB 2010 `reg_lambda` 7.1 (upper 10), RF `min_samples_leaf` 1 (lower bound) and `max_depth` none / 30.
  `tract r2_log` (log1p of tract counts) is negative for all and not informative (tracts have similar populations);
  MdAPE and density classes are used.
- **Decision: RF** (see `docs/open_items.md`). Hyperparameters stay those chosen by county CV with 60 candidates
  (`RF_v3_n60`); the 20-candidate run is better on 2010 tracts but choosing it for that would tune on tracts.

## All census years result (jobs 34939345-34939353, run 2026-10-27)

`Dasy_CONUS_RF_v3_all`: RF, v3 features, 60 candidates, one model per year (12 models), same split and folds. All 9
jobs COMPLETED; wall time ~3.6 h (train 1:37, predict 0:47, features 0:16, water 0:14, validate 0:12, cutout 0:10).
1920 / 1960 / 2010 reproduce `RF_v3_n60` exactly (same hyperparameters, CV RMSE, tract MdAPE); mass check: 0
county-years fail. Table `results/validation/conus/Dasy_CONUS_RF_v3_all/summary_by_year.csv`, figure `mdape_by_year.png`.

| Year | Train counties | CV R2 | TEST R2 | Tract counties | Tracts | MdAPE all | test part | no gap | areal weighting |
|---|---|---|---|---|---|---|---|---|---|
| 1900 | 2,238 | 0.815 | 0.845 | 0 | - | - | - | - | - |
| 1910 | 2,344 | 0.812 | 0.822 | 10 | 1,897 | 53.2 | 72.1 | 53.2 | 82.9 |
| 1920 | 2,443 | 0.823 | 0.834 | 8 | 2,197 | 53.3 | 65.4 | 53.3 | 79.2 |
| 1930 | 2,471 | 0.815 | 0.839 | 24 | 6,362 | 49.7 | 50.5 | 49.7 | 81.5 |
| 1940 | 2,471 | 0.827 | 0.858 | 74 | 7,350 | 42.6 | 39.8 | 42.6 | 86.9 |
| 1950 | 2,474 | 0.832 | 0.856 | 114 | 12,300 | 41.8 | 37.4 | 41.5 | 83.1 |
| 1960 | 2,477 | 0.843 | 0.861 | 295 | 22,042 | 37.9 | 34.6 | 37.1 | 82.7 |
| 1970 | 2,483 | 0.853 | 0.863 | 607 | 33,298 | 34.0 | 32.9 | 33.2 | 81.3 |
| 1980 | 2,484 | 0.857 | 0.861 | 1,772 | 44,586 | 32.3 | 31.4 | 31.2 | 79.9 |
| 1990 | 2,486 | 0.860 | 0.876 | 3,016 | 57,338 | 28.5 | 28.3 | 27.3 | 76.9 |
| 2000 | 2,486 | 0.863 | 0.875 | 3,007 | 62,380 | 27.2 | 27.4 | 26.1 | 75.9 |
| 2010 | 2,487 | 0.866 | 0.878 | 3,109 | 72,243 | 26.6 | 27.4 | 25.6 | 74.5 |

- Every year beats areal weighting by 30-50 points. Tract error falls over time, but the tract set changes (big
  cities only before 1940, nationwide from 1990), so years are not directly comparable; 1910-1930 are a few big
  cities and their test part is a handful of counties.
- No tracts in gap counties before 1950; from 1950 the gap-county tracts stay near or above areal weighting (72-90 %).
- Density class < 50 people/km2 is not meaningful before ~1980: it is mostly tiny tracts (median 3-9 cells) with
  population 0 or near 0 (1910: 22 tracts, MdAPE 9,228 %).
- Hyperparameters repeat across years (same 60 candidates every year, random_state 42): `max_features` 0.5 / 0.75,
  `min_samples_leaf` 1-2, depth 20 / 30 / none.

## NTL test (request 2026-10-28; run steps `docs/runbooks/Running_CONUS.md`, section 6)

Massachusetts dropped `ntl` in v3.2 with 14 counties per year: too few to see an effect (tract error unchanged, county
CV slightly worse; `docs/dasymetric_v3_2.md`). CONUS has ~2,500 counties per year. Features stay era-specific (the
original plan: before 1940 no Land_Use, from 2000 NTL; harmonized DMSP/VIIRS exists from 1992), so NTL can only
enter 2000 / 2010 (2020 with the 2020 step). Request: `docs/handoff/conus_ntl_request.md`.

| Topic | Decision |
|---|---|
| Layer | `NTL` in `configs/conus_study_area.yaml` = the Massachusetts definition (`Harmonized_DN_NTL_{YEAR}_*.tif`, 30 arc-seconds, DN 0-63, nearest, int16), years [2000, 2010]. Cut into the existing cutout with `grid_cutout.sh --layers NTL` (nothing else re-cut; the window must match `window.json`) |
| Version | `Dasy_CONUS_RF_v3_ntl` (`configs/conus_rf_v3_ntl.yaml`): v3_all's model, search space, 60 candidates, split, statuses, water mask, `block_rows`; eras Y2000 / Y2010 = v3_all's features + `ntl`; feature group `Night lights: [ntl]`; `compare_with: Dasy_CONUS_RF_v3_all` (same split -> same folds, CV and TEST on the same rows). `tests/test_conus_dasymetric.py` checks that the config differs from v3_all only by `ntl` and the years |
| Feature | `ntl` = mean DN over the county's unmasked cells (as Massachusetts v3). NTL nodata inside a used county stops the job (`read_layer`, no silent 0); outside the used counties it is ignored. The CONUS window lies inside the global NTL raster, so none is expected; `ntl_qa` counts zone cells with nodata |
| QA | `src/grid/ntl_qa.py` on the CONUS cutout (`CONFIG=` override of `sbatch/ntl_qa.sh`): DN range, Boston box (the fixed DN >= 60 rule, unchanged; its 2010 failure is a known rule artifact, change on hold), NTL-BUI Spearman, plus new edge lines (logged only): lit / bright cells outside every county (sea, Canada, Mexico), "glow" cells (BUI = 0, DN >= 30) within 5 km of the county edge (coast, border, Great Lakes) vs the interior, mean DN on BUI = 0 cells, top 15 counties by edge glow (`ntl_glow_counties.csv`). The box now uses row / column ranges (no whole-window coordinate grids; same cells). Nothing waits for the QA job |
| Validation | tracts 2000 / 2010: split parts, density classes, `--gap-share 0.05` (as v3_all) |
| Comparison | `compare_models.py --versions Dasy_CONUS_RF_v3_all Dasy_CONUS_RF_v3_ntl --years 2000 2010 --rank-features ntl` -> `results/validation/conus/ntl_comparison.csv`: CV RMSE, TEST R2, tract MdAPE all / test / no_gap / density classes, chosen hyperparameters, and ntl's rank (1 = first) by permutation importance and mean abs SHAP with the values (`ntl_perm_rank`, `ntl_shap_rank`, `n_features`) |
| County maps | 2010, Chelan WA / Reno KS / Fremont CO / Macoupin IL, v3_all vs v3_ntl -> `results/validation/conus/county_maps_ntl/` (own folder: the model family maps stay); `county_maps.csv` has the share of people on BUI = 0 cells |
| Decision rule | not fixed in advance; read with the user: tract MdAPE (all, test, no_gap, density classes) first, county TEST R2 second, as for the model family |

## NTL test result (jobs 34956826-34956833, run 2026-10-28)

All jobs COMPLETED except `ntl_qa` (fails only on the DN >= 60 box rule, on hold since 2026-10-06). NTL in study
counties: no nodata; Spearman ntl ~ bui 0.40 (2010); glow (BUI = 0, DN >= 30) on 9.9 % of cells within 5 km of the
coast / border vs 2.8 % inland. Same hyperparameters as v3_all in both years. `results/validation/conus/ntl_comparison.csv`.

| Year | Version | CV R2 | TEST R2 | Tract MdAPE all | test part | < 50 | 50-500 | 500-2000 | 2000+ |
|---|---|---|---|---|---|---|---|---|---|
| 2000 | v3_all | 0.863 | 0.875 | **27.2** | 27.4 | 29.4 | 27.4 | 23.1 | 31.2 |
| 2000 | v3_ntl | 0.963 | 0.955 | 32.8 | 32.4 | 27.4 | 38.0 | 27.5 | 39.6 |
| 2010 | v3_all | 0.866 | 0.878 | **26.6** | 27.4 | 30.7 | 25.4 | 22.5 | 31.7 |
| 2010 | v3_ntl | 0.958 | 0.952 | 31.0 | 31.1 | 27.7 | 33.6 | 26.1 | 38.2 |

Share of the county population on BUI = 0 cells (2010, `county_maps_ntl/`): Chelan 15 -> 41 %, Reno 7 -> 21 %,
Fremont 5 -> 36 %, Macoupin 96 -> 99 %.

- ntl is the top feature (permutation and SHAP rank 1) and explains county density very well (CV R2 +0.10), but
  allocation inside counties gets worse except in the sparsest tracts: the same pattern as the PLURAL distances (v2).
- Likely reason: the lights are ~1 km and bloom over unbuilt land around towns, so within a county the weight spreads
  onto empty cells; between counties total brightness tracks total population, hence the county gain.
- **Split by BUI gap counties it reverses** (tract MdAPE): gap counties 75.7 -> 39.0 % (2000) and 72.0 -> 35.1 % (2010),
  other counties 26.1 -> 32.5 % and 25.6 -> 30.8 %. Where HISDAC records are missing, the lights show the settlements
  (the user's reading: lit cells without BUI point to missing / not surviving records, not to empty land); where the
  records are complete, the DMSP glow spreads people onto empty land.
- Decision (2026-10-28, with the user): ntl not dropped. Test a less-blooming NTL product: VIIRS-like NTL (Chen et al.
  2021, 2000-2018, 15 arc-sec) for 2000 / 2010 (`docs/handoff/conus_ntl_viirs_request.md`); EOG VIIRS for 2020 later.

## VIIRS-like NTL test (request 2026-10-28; run steps `docs/runbooks/Running_CONUS.md`, section 7)

Does a less blooming night-light product keep the gain in BUI gap counties (DMSP `ntl`, 2010: 72.0 -> 35.1 %) and
lose less elsewhere (25.6 -> 30.8 %)? Request: `docs/handoff/conus_ntl_viirs_request.md`. Data: Chen et al. (2021),
NPP-VIIRS-like NTL (`docs/data_sources.md`).

| Topic | Decision |
|---|---|
| Product version | **Version1** (the 2021 paper, as requested). The Dataverse record now also has a Version2 (Chen et al. 2026, 1992-2025, super-resolution, updated 12/2025); not used here, can be tested the same way (`VERSION=2 bash sbatch/ntlv_download.sh` -> `viirs_like/v2/`) |
| Download | `sbatch/ntlv_download.sh` (login node): file ids + md5 from the Dataverse API (fallback: the values recorded 2026-10-28), md5 checked, unpacked flat into `$DATA_ROOT/raw/ntl/viirs_like/v1/{2000,2010}/` (exactly one `.tif` each). Laptop + OnDemand / `scp` to `dtn.rc.colorado.edu` if the cluster cannot reach Dataverse |
| Check before the cutout | `src/grid/ntlv_check.py` (`sbatch/ntlv_check.sh`): CRS, cell size, dtype, nodata tag, bounds, coverage of the CONUS window (as a lon/lat box from `window.json`), over that box nodata / negative / zero / lit counts and lit quantiles, values at fixed sea / lake / dark / city points (how the sea mask is stored) -> `results/cutout/conus/ntlv_check.csv`. Fails on a non-geographic CRS, missing coverage, negative values or no light |
| Layer | `NTLV` in `configs/conus_study_area.yaml`: `viirs_like/v1/{YEAR}/*.tif`, years [2000, 2010], float32 (radiance), **nearest** as NTL: the 250 m cells are smaller than the ~460 x 350 m source pixels, so each takes the pixel it lies in; `average` would give nearly the same, `bilinear` would smear light onto neighbouring cells, against the point of the test |
| Sea mask | `nodata_to: 0` (new `make_cutout.py` key): the producers removed the sea with a land mask; if it is stored as nodata, a coastal county cell whose centre falls on a masked pixel would stop the features (NTL rule: nodata in a used county stops the job). Masked sea = no light, so it is written as 0, counted in the cutout log (cells inside the counties). NTL (DMSP) keeps the stop rule |
| Version | `Dasy_CONUS_RF_v3_ntlv` (`configs/conus_rf_v3_ntlv.yaml`) = `conus_rf_v3_ntl.yaml` with `ntlv` (layer NTLV) instead of `ntl`; same split / folds / search space / 60 candidates; `compare_with: Dasy_CONUS_RF_v3_all`. The test checks that only the feature differs |
| QA | `ntl_qa.py --layer NTL NTLV` (one job): per layer `ntl_qa.csv` / `ntlv_qa.csv` + glow counties, and `ntl_edges_compare.csv` side by side. DMSP keeps its rules (DN 0-63, DN >= 60 box, on hold). VIIRS-like (radiance, no 0-63 scale): fails only on negative values; box "bright" = p99 of the lit zone cells (warning if none); glow = BUI 0 and >= 10 nW (logged only, not calibrated to DN 30). Scale-free edge lines for both: lit share of BUI = 0 cells (edge 5 km vs interior) and mean value on BUI = 0 cells / mean on built cells |
| Comparison | `compare_models.py --versions Dasy_CONUS_RF_v3_all Dasy_CONUS_RF_v3_ntl Dasy_CONUS_RF_v3_ntlv --years 2000 2010 --rank-features ntl ntlv` -> `results/validation/conus/ntl_viirs_comparison.csv`; the log adds a table of tract MdAPE all / test / no_gap / gap / density classes side by side |
| County maps | 2010, Chelan WA, Reno KS, Fremont CO, Macoupin IL (BUI gap), DuPage IL (BUI gap, G1700430); v3_all / v3_ntl / v3_ntlv -> `results/validation/conus/county_maps_ntlv/` (own folder) with the share of people on BUI = 0 cells |
| Decision rule | not fixed in advance: gap vs no_gap tract MdAPE first (does ntlv keep the gap gain and lose less elsewhere?), density classes, county TEST R2 second |

## VIIRS-like NTL test result (jobs 34961482-34961489, run 2026-10-28)

`Dasy_CONUS_RF_v3_ntlv` = v3_all + `ntlv` (VIIRS-like NTL, Chen et al. 2021, 16 arc-sec, sea -> 0), 2000 / 2010. All
jobs COMPLETED except `ntl_qa` (DMSP box rule). Far less glow than DMSP: lit share of BUI = 0 cells within 5 km of the
coast / border 0.11-0.12 vs 0.58-0.59 (DMSP); 96-97 % of window cells are 0. Table `ntl_viirs_comparison.csv`.

| Year | Version | Tract MdAPE all | gap counties | other counties | < 50 | 50-500 | 500-2000 | 2000+ |
|---|---|---|---|---|---|---|---|---|
| 2000 | v3_all | **27.2** | 75.7 | **26.1** | 29.4 | **27.4** | **23.1** | **31.2** |
| 2000 | + DMSP ntl | 32.8 | **39.0** | 32.5 | **27.4** | 38.0 | 27.5 | 39.6 |
| 2000 | + VIIRS-like ntlv | 35.0 | 40.4 | 34.8 | 33.9 | 42.9 | 30.2 | 37.0 |
| 2010 | v3_all | **26.6** | 72.0 | **25.6** | 30.7 | **25.4** | **22.5** | **31.7** |
| 2010 | + DMSP ntl | 31.0 | **35.1** | 30.8 | **27.7** | 33.6 | 26.1 | 38.2 |
| 2010 | + VIIRS-like ntlv | 36.2 | 38.6 | 36.0 | 35.3 | 44.1 | 31.6 | 37.8 |

Share on BUI = 0 cells (2010): Chelan 15 / 41 / 29 %, Reno 7 / 21 / 16 %, Fremont 5 / 36 / 37 % (v3 / DMSP / VIIRS-like).

- Less glow did not help: VIIRS-like is worse than DMSP outside gap counties and slightly worse inside them. So the
  loss is not (only) blooming: night light is the top feature for county density (rank 1), and inside a county its
  coarse, peaked pattern (lit cores, zero elsewhere) concentrates people in lit cells and empty land near them.
- Night light helps only where HISDAC records are missing (gap counties 72 -> 35-39 %).
- Rejected (2026-10-28, user): using the night-light model only in gap counties. That model learned its relationships
  mostly from complete counties, so applying it to one group of counties picks a model by region after the fact.
- Mean APE (tracts >= 10 people, 2010): v3 54.0 %, + DMSP 79.7 %, + VIIRS-like 87.0 % (areal weighting 273.5 %); gap
  counties 94.1 / 49.3 / 55.0 %, others 51.8 / 81.4 / 88.8 %. Night light raises the mean much more than the median
  (a few tracts get very large overestimates), while the 90th percentile APE drops a little with DMSP (83.1 -> 77.2 %).

## External comparison (request 2026-10-28; run steps `docs/runbooks/Running_CONUS.md`, section 8)

Where does v5.4 (= `Dasy_CONUS_RF_v3_all`: RF, v3 features, 60 candidates) stand next to published population grids,
on the same tracts and with the same metrics? Request: `docs/handoff/external_grids_request.md`. Version names: CONUS =
v5 series (`docs/open_items.md`, 2026-10-28). Products, years and paths: `configs/external_grids.yaml`; sources,
licenses, US input units: `docs/data_sources.md` ("External gridded population products").

| Product | Years (with US tracts) | Grid / CRS | US input unit (Details in data_sources.md) |
|---|---|---|---|
| GHS-POP R2023A | 1980, 1990, 2000, 2010 | 100 m, Mollweide | GPWv4.11 units (US level unverified); 1980 / 1990 extrapolated, not that year's census |
| WorldPop USA, unconstrained | 2000, 2010 | 3 arc-sec, WGS84 | unverified (CIESIN / GPWv4 units) |
| GPW v4.11 count | 2000, 2010 | 30 arc-sec, WGS84 | unverified (2010-round units; printed by the inventory once the country summary is downloaded) |
| GRUMP v1 count | 1990, 2000 | 30 arc-sec, WGS84 | unverified (GPWv3 units) |
| Fang & Jawitz 2018, M3 and M5 | 1910-2010 without 1960 | 1 km, ESRI:102003 | **county** (as ours); M3-M5 also use 2000 tracts (low-population mask, calibration) |

| Topic | Decision |
|---|---|
| Aggregation | each product's pixel population is summed per tract **in the product's own CRS**: the tract polygons are reprojected (vector only), the raster is not reprojected or resampled. exactextract: each pixel x the share of its area inside the tract (partial pixels exact; tested against a brute-force polygon intersection). Our own numbers are not recomputed this way: v5.4 and areal weighting come from `tract_errors_{YEAR}.csv` (250 m cells by cell centre, as in every tract validation so far) |
| Tracts | the tracts evaluated for v5.4 that year (`flag == ok` in its `tract_errors_{YEAR}.csv`: same tract files, same filter), of those only the tracts the product covers completely without nodata: tract inside the raster (pixel coverage = tract area), no nodata pixel touched (`--max-nodata-share 0`, as requested), no negative pixel. Coastal tracts that reach over a sea masked as nodata drop out; the log gives how many and their population share. Allowing some nodata share needs only `evaluate` again (the sums keep the nodata coverage) |
| Fair subsets | per product and year, v5.4 and areal weighting are recomputed on exactly that product's tracts (three rows: product, `Dasy_CONUS_RF_v3_all`, `areal_weighting`); rows `all_tracts` = v5.4 and areal weighting on all evaluated tracts (the usual numbers) |
| Metrics | MdAPE (tracts with observed pop > 0, as `tract_validate.py`), MAPE (tracts >= 10 people), p90 APE, total ratio (sum predicted / sum observed), MdAPE per observed density class (people per km2 over the tract's 250 m cells, the same 4 classes), MdAPE in / outside BUI gap counties (the `gap` column of v5.4), tract count, share of the evaluated tracts and of their population, tracts left out (outside / nodata) |
| Outputs | `results/validation/conus/external/external_comparison.csv` (year x product x method, with `input_unit` + its source URL), `external_mdape_by_year.png` (v5.4 and areal weighting on all tracts as lines, each product on its tracts), `external_inventory.csv` (files, CRS, cell size, nodata). Tract sums on scratch only (`$HISDAC_SCRATCH/external/conus/sums/`) |
| Download | `sbatch/external_download.sh` (login node, as `ntlv_download.sh`): GHS-POP from JRC's AWS bucket (the JRC FTP did not answer 2026-10-28; same R2023A V1-0 files, uncompressed GeoTIFF), 100 m Mollweide (preferred over 3 arc-sec: half the size); size checks from the listings of 2026-10-28; F&J md5 from figshare; GPW / GRUMP with a NASA Earthdata login (`~/.netrc`), zip integrity; without the login those two are skipped |
| Chain | `bash sbatch/submit_conus.sh external`: one `extract` job per product whose files are all there (no dependencies between them), `evaluate` with `afterany` on all of them: a failed or missing product becomes `missing` rows, the rest is still evaluated |
| Interpretation | products with input units finer than tracts (likely GPW / GHS-POP / WorldPop in 2000 / 2010, if US blocks or block groups) start from near-correct tract totals; only Fang & Jawitz has county input like v5.4. Read the table by input unit, and F&J 2000 as not independent (their M3-M5 used 2000 tracts) |
| Env | `exactextract`, `py7zr` (the F&J archive; no 7z on Alpine, and `p7zip` has no Windows build for the laptop env), `openpyxl` (GPW country summary) added to `envs/hisdac/environment.yml` |

## External comparison result (jobs 35052315-35052319, run 2026-10-30)

All 5 jobs COMPLETED (minutes each). GPW v4.11 and GRUMP v1 skipped (Earthdata login failed; `missing` rows).
`results/validation/conus/external/external_comparison.csv`, figure `external_mdape_by_year.png`. Each product is
compared with v5.4 and areal weighting on the tracts it covers without nodata.

Tract MdAPE (%), product vs v5.4 on the same tracts:

| Year | GHS-POP | WorldPop | Fang & Jawitz M3 / M5 | v5.4 (same tracts as F&J) | Areal weighting |
|---|---|---|---|---|---|
| 1910 | - | - | 84.5 / 81.3 | 52.7 / 53.1 | 83.3 |
| 1930 | - | - | 84.7 / 83.6 | 48.0 / 47.8 | 81.1 |
| 1950 | - | - | 76.8 / 75.2 | 41.0 / 40.8 | 83.1 |
| 1970 | - | - | 61.5 / 60.2 | 33.8 / 33.8 | 81.3 |
| 1980 | 23.8 | - | 52.8 / 51.8 | 32.1 / 32.1 | 79.9 |
| 1990 | 15.2 | - | 46.6 / 46.2 | 28.2 / 28.2 | 76.9 |
| 2000 | 7.9 | 8.7 | (2000 tracts used by F&J) | 27.1 | 75.9 |
| 2010 | 1.0 | 0.8 | 38.6 / 38.2 | 26.3 / 26.3 | 74.6 |

- **GHS-POP and WorldPop are near-exact in 2000 / 2010 (MdAPE about 1 %)**: in the US they are built from census
  units finer than tracts (blocks), so tract validation measures their input, not their method. Not a fair
  benchmark for a county-input model; report them as such. Their 1980 / 1990 values are GPWv4 counts carried back
  from 2000+ units, hence 24 / 15 % (still finer input than counties).
- **Against the only county-input product (Fang & Jawitz 2018), v5.4 is better in every year** by 12-33 points
  (2010: 26.3 vs 38.2 %; 1910: 53 vs 81-85 %), on the same tracts. F&J M3 and M5 hardly differ.
- In BUI gap counties F&J is better (2010: 31-32 % vs 73 %): it does not depend on HISDAC records.
- Coverage: WorldPop leaves out 32 % of the population (tracts with nodata pixels, coast); F&J 6-13 %.

## External comparison with v5.6 (request 2026-11-03; run steps `docs/runbooks/Running_CONUS.md`, section 17)

Request: `docs/handoff/external_v56_request.md`. Stefan wants a GHS comparison. v5.6 (`Dasy_CONUS_RF_v3_u070`) is the
best version so far (not declared final). No new download and no new extract: the tract sums of the 2026-10-30
extract are reused (they were made on v5.4's evaluated tracts, which are the same set as v5.6's in every year 1910-2010,
same observed pop; checked 2026-11-03, and `evaluate` stops if not).

**Part 1, tract numbers** (`src/validation/external_compare.py evaluate`, config `configs/external_grids.yaml`):

| Topic | Decision |
|---|---|
| Versions | `reference: Dasy_CONUS_RF_v3_u070` (v5.6), `compare_versions: {Dasy_CONUS_RF_v3_all: v5.4}`: both scored on each product's tracts and on all tracts, from their tracked `tract_errors_{YEAR}.csv` |
| Products | the downloaded ones: GHS-POP, WorldPop, F&J M3 / M5 (`--products`; GPW / GRUMP were never fetched) |
| Metrics | tract MdAPE and MAPE (tracts >= 10 people; Noi et al. use MAPE) for product / v5.6 / v5.4 / areal weighting on the tracts each product covers without nodata; the other columns as before |
| Input class | column `input_unit_class`: block (GHS-POP, WorldPop, GPW: finer census input than tracts in the US) / county (F&J, v5.6, v5.4, areal weighting) / unverified (GRUMP). Block products are a **reference line, not a competitor**: dashed in the figure, legend "finer input (blocks): reference, not a competitor" |
| Sums | `--strict-sums`: a missing sums file or an evaluated tract not in the sums stops the run (scratch purge would show here) |
| Outputs | `results/validation/conus/external/external_comparison_v56.csv`, `external_mdape_by_year_v56.png` (two panels: MdAPE, MAPE). The v5.4 files of 2026-10-30 stay as they are |

**Part 2, city maps** (`src/validation/external_city_maps.py`, `city_maps` block of the same config; Noi et al.
draft, Figure 10). Qualitative: **the numbers are agreement with v5.6, not accuracy** (said in the CSV `note` column
and on every figure).

| Topic | Decision |
|---|---|
| Cities | Denver CO, Salt Lake City UT (as Noi et al.), Chicago IL, Boston MA; centre lon / lat in the config |
| Box | 40 x 40 km around the centre on our grid (ESRI:102039 Albers equal area, the v5.6 prediction grid; 160 x 160 cells of 250 m, snapped to whole cells) |
| Years / panels | 1980: v5.6, GHS-POP, F&J M5; 2010: + WorldPop |
| To our grid | each product pixel split into k x k sub-points (k = pixel size / 25 m rounded up: 4 for the 100 m / 3 arc-sec grids, 40 for F&J 1 km), each with 1 / k^2 of the pixel's people, projected to our CRS and binned into our cells: population kept, area-weighted sum for 100 m, area-proportional split for 1 km (exact when grids nest; tested). Nodata / negative pixels = 0 people |
| Display | people per km2, one log colour range per city x year shared by all panels (2nd-99.9th percentile of the positive cells); cells outside our mask (no v5.6 prediction: water, no used county) grey on every panel, not 0 |
| Numbers per map (title + CSV) | people in the box per product (+ share on our masked cells); Spearman of the 1 km block density (4 x 4 cells, blocks fully inside the mask) of each product vs v5.6 (rank based, = log density); share of people on BUI = 0 cells (asked for v5.6, given for all) |
| Outputs | `results/validation/conus/external/city_maps/{city}_{year}.png` + `city_maps_summary.csv` (moved to `city_maps_internal_with_fj/` 2026-11-03) |

Run: `bash sbatch/submit_conus.sh externalv56` (pre-check of sums, tract errors and map inputs; then two jobs side
by side: evaluate, city maps). Tests: `tests/test_external_compare.py` (compare version + MAPE by hand, strict sums),
`tests/test_external_city_maps.py` (population kept, nested grids exact, 1 km blocks / Spearman / shares by hand, mask
grey, end to end). Not run yet.

**For the meeting only (not run):** a fair quantitative GHS test = the same county-input dasymetric with GHS-BUILT
(1975-2020) as the ancillary layer instead of HISDAC, compared on tracts 1980-2020 (`docs/open_items.md`).

## Metrics over time (request 2026-10-30, part A; run steps `docs/runbooks/Running_CONUS.md`, section 9)

Stefan (meeting 2026-10-28): report R2 and MdAPE together, county MdAPE for the TEST counties, and tract error on a
fixed set next to all tracts. Request: `docs/handoff/validation_2020_uncertainty_request.md`, part A. No retraining:
`src/validation/metrics_over_time.py` reads the tracked result files of v5.4 (= `Dasy_CONUS_RF_v3_all`) only.

| Topic | Decision |
|---|---|
| County MdAPE (A1) | per year, TEST counties (`test_predictions.csv`: the model's log density before the mass-preserving allocation) and CV (`oof_predictions.csv`, train counties): predicted pop = exp(y_hat) x `area_km2` of `county_features.csv` (the target's own area: 0.0625 km2 x unmasked cells, water mask), observed = census pop. The script stops if exp(y) x area_km2 does not give the census pop back. Metrics: counties, MdAPE, MAPE (every county has >= 10 people), R2 of log density, checked against the reported TEST R2 / pooled OOF R2 |
| Fixed tract set (A2) | the 2010 county of each evaluated tract (`zone_gisjoin` of `tract_errors_{YEAR}.csv`, flag ok); set = the counties with evaluated tracts in every tract year from the start year on, each year scored on its own tracts in those counties (decided 2026-10-28). Start years 1910, 1920, 1940, 1960 (1910+ has very few counties). Metrics: MdAPE (observed > 0), MAPE (tracts >= 10 people), areal weighting on the same tracts; the all-tracts set next to them (its MdAPE is checked against `metrics_by_year.csv`) |
| Outputs | `results/validation/conus/Dasy_CONUS_RF_v3_all/`: `county_metrics_by_year.csv`, `fixed_tract_metrics.csv`, `fixed_tract_counties.csv` (the members of each set), `mdape_over_time.png` (MdAPE by year: all tracts, fixed sets, county TEST; dashed = areal weighting). Rerun in the 2020 chain (`metrics_over_time.sh`) so 2020 is added |

### Result, 1900-2010 (computed locally from the tracked files, 2026-10-30)

County level (model before allocation vs census). The recomputed R2 equals the reported TEST R2 / pooled OOF R2 in all
24 rows, so the area definition is the target's.

| Year | TEST counties | TEST MdAPE | TEST MAPE | TEST R2 | CV counties | CV MdAPE | CV MAPE |
|---|---|---|---|---|---|---|---|
| 1900 | 576 | 32.3 | 61.3 | 0.845 | 2,238 | 29.3 | 57.6 |
| 1910 | 595 | 30.4 | 51.2 | 0.822 | 2,344 | 29.3 | 48.2 |
| 1920 | 612 | 31.5 | 47.6 | 0.834 | 2,443 | 29.5 | 49.9 |
| 1930 | 615 | 32.8 | 48.3 | 0.839 | 2,471 | 29.4 | 49.9 |
| 1940 | 615 | 31.1 | 44.2 | 0.858 | 2,471 | 29.2 | 47.6 |
| 1950 | 617 | 30.1 | 46.3 | 0.856 | 2,474 | 29.5 | 49.6 |
| 1960 | 618 | 30.5 | 48.5 | 0.861 | 2,477 | 29.5 | 50.1 |
| 1970 | 620 | 30.4 | 49.8 | 0.863 | 2,483 | 29.9 | 52.1 |
| 1980 | 622 | 29.6 | 51.0 | 0.861 | 2,484 | 29.3 | 52.5 |
| 1990 | 622 | 27.2 | 47.7 | 0.876 | 2,486 | 28.7 | 54.4 |
| 2000 | 622 | 27.2 | 50.7 | 0.875 | 2,486 | 28.5 | 56.9 |
| 2010 | 622 | 28.4 | 51.3 | 0.878 | 2,487 | 29.4 | 57.8 |

- County MdAPE is flat at 27-33 % over 110 years, while R2 rises from 0.82-0.85 to 0.88: R2 grows with the spread of
  county densities, the typical county error does not. MAPE (44-61 %) is pulled up by a few counties with large
  over-predictions.

Fixed tract sets (MdAPE %, model / areal weighting; tracts in the set that year):

| Year | all tracts | 1910+ (6 counties) | 1920+ (8) | 1940+ (73) | 1960+ (295) |
|---|---|---|---|---|---|
| 1910 | 53.2 / 82.9 | 48.6 / 82.3 (1,199) | | | |
| 1920 | 53.3 / 79.2 | 52.3 / 77.9 (1,838) | 53.3 / 79.2 (2,197) | | |
| 1930 | 49.7 / 81.5 | 51.0 / 77.1 (4,027) | 52.0 / 78.8 (4,680) | | |
| 1940 | 42.6 / 86.9 | 40.9 / 81.5 (1,521) | 40.6 / 81.4 (1,739) | 42.6 / 86.9 (7,349) | |
| 1950 | 41.8 / 83.1 | 42.0 / 65.7 (3,385) | 43.6 / 68.4 (4,051) | 41.9 / 81.4 (10,628) | |
| 1960 | 37.9 / 82.7 | 34.5 / 58.3 (3,240) | 35.5 / 59.9 (3,860) | 35.6 / 75.9 (13,011) | 37.9 / 82.7 (22,042) |
| 1970 | 34.0 / 81.3 | 31.3 / 55.6 | 32.2 / 56.4 | 31.7 / 72.2 | 33.8 / 79.5 |
| 1980 | 32.3 / 79.9 | 30.9 / 54.1 | 31.7 / 54.4 | 29.8 / 69.1 | 31.2 / 76.3 |
| 1990 | 28.5 / 76.9 | 33.0 / 52.9 | 33.3 / 53.3 | 29.1 / 66.4 | 28.8 / 74.0 |
| 2000 | 27.2 / 75.9 | 31.4 / 52.5 | 31.6 / 53.0 | 28.5 / 64.8 | 28.2 / 73.1 |
| 2010 | 26.6 / 74.5 | 29.5 / 49.5 | 29.6 / 50.2 | 27.9 / 62.9 | 27.7 / 71.6 |

- 1910+: Cook IL, Cuyahoga OH and the four NYC boroughs Kings, New York, Queens, Richmond (Bronx has no evaluated 1910
  tract); 1920+ adds Bronx and Milwaukee. 1940+ = 73 counties, 1960+ = 295 (lists in `fixed_tract_counties.csv`).
- On the fixed sets the model error still falls over time (1910+: 49-52 % before 1940, 31-34 % from 1960 on), so the
  fall in the all-tracts curve is not only the changing tract set. In the same big-city counties areal weighting also
  improves (82 -> 49 %): tracts there get more uniform in density, so part of the gain is the easier target, not only
  better input data. On the 1910+ set the model beats areal weighting by 26-41 points in 1910-1940 and by 20-24 points
  from 1950 on.
- From 1990 the 1910+ / 1920+ sets (dense NYC tracts) are 3-5 points worse than all tracts: big cities are harder than
  the national mix in recent years, so the early all-tracts numbers (big cities only) are not pessimistic by
  construction.
- 1940 has fewer evaluated tracts in the 1910+ counties (1,521) than 1930 (4,028): not the flags (38 tracts flagged),
  the 1940 tract input itself has few NYC tracts (Kings 118, Queens 60, New York 93 vs 929 / 1,367 / 275 in 1930;
  Cook and Cuyahoga unchanged). The 1940 point of the fixed sets is mostly Cook + Cuyahoga; check the NHGIS 1940 NYC
  tracts (`results/tract/`) if this year matters.
- MAPE (tracts >= 10 people) is 54-326 % for the model and dominated by small tracts with large relative errors; MdAPE
  is the stable one.

## 2020 (request 2026-10-30, part B; run steps `docs/runbooks/Running_CONUS.md`, section 10)

| Topic | Decision |
|---|---|
| Version | 2020 is added to `Dasy_CONUS_RF_v3_all` (= v5.4) as era `Y2020` (same features, split, folds, search space, 60 candidates, seed), not a new version. Run with `--years 2020` only: the 1900-2010 eras are not recomputed. `train.py` / `predict.py` / `county_features.py` keep the other years' rows of `cv_summary.csv` / `reallocation_qa.csv` / `water_mask_by_year.csv` with `--years` (read back with round-trip floats, so the kept rows are unchanged byte for byte; tested) |
| Study area | `configs/conus_study_area.yaml` years 1900-2020. Every CONUS model config has its own `years:`, so only v3_all gains a year |
| County input | `conus_counties.py --years 2020`: NHGIS 2020 nominal counties (`$DATA_ROOT/processed/census/counties_2020.gpkg` from `prepare_census.py`, extract nhgis0001: 3,108 CONUS counties, pop 329,260,619 per `results/census/qa_report.csv`) on the 3,109 2010 polygons by GISJOIN. Changes 2010-2020: Shannon SD -> Oglala Lakota (G4601130 -> G4601020, 2015, same unit: remapped); Bedford city VA merged into Bedford County (2013): Bedford city `no_value` (its cells NoData, its people in Bedford County), Bedford County `filled_nhgis_alloc` (allocation only: its 2020 pop includes the former city); Connecticut: planning regions only from 2022, the 2020 census has the 8 counties (the log lists the CT units; 3,108 = 3,109 - Bedford city fits); Alaska / Hawaii / Puerto Rico are in neither file. Status rules as for the filled polygons: `ok` = same unit with NHGIS / 2010 area ratio 0.95-1.05, else `filled_nhgis_alloc`; `zero_pop`; `no_value`. Every decision: `results/census_conus/counties_2020_nhgis_match.csv` (one row per polygon + NHGIS units no polygon takes) |
| Cutout | `grid_cutout --years 2020`: BUI, BUPL, BUPR, BUA (HISDAC has 2020 files, inventory 2026-10-28) and Land_Use 2020 (`Count_2020_{CLASS}.tif`: in the config since Massachusetts, whose v3.4 used it; the LU README says 1940-2015, so `y2020_precheck.sh` compares each class file with 2015 by md5); BUI fix `--years 2020`; DEM static, kept. Water: all 13 years again (one QA file with the 1920 / 1960 / 2010 QA points; GDW yearly layers are deterministic) |
| Land_Use 2020 | to decide from the pre-check: if the 2020 files exist and differ from 2015, use them (as Massachusetts did). If they are missing, or identical to 2015, the options are (a) 2015 for 2020 (counts are cumulative to mid-decade: 2015 = records up to 2019, the closest state; written in the config as a `year_map`, recorded) or (b) Y2020 without res_share / rent_share (as the pre-1940 eras); the user decides |
| Validation | tract validation rerun for 1910-2020 (`metrics_by_year.csv` holds all years; the old `tract_errors_{YEAR}.csv` must come out byte-identical: checked with `git diff` after the run), `summary_by_year.csv` / `mdape_by_year.png` 1900-2020 (`compare_models.py`, repro with v3_n60 as before), `metrics_over_time.py` with 2020 |
| Maps | the 2020 map is drawn with the fixed colour-bar label (below) |

### Map label fix (A4, 2026-10-30)

`predict.py` draws CONUS maps as sums over 4 x 4 cells (the 250 m array is too big for matplotlib): the title said
"Population per 1 km cell" (right: the drawn value is people per 1 km block), the colour bar said "people per 250 m
cell" (wrong). `plots.pop_maps` now takes the cell label from `predict.py` and uses it for both. Old PNGs are **not
redrawn**: the values and the colour scale are right, only the colour-bar text is wrong, and redrawing needs the
prediction step of every year again (~47 min for v3_all). New maps (2020 and later versions) carry the right label.

## HISDAC record uncertainty (request 2026-10-30, part C; run steps `docs/runbooks/Running_CONUS.md`, section 11)

Meeting item 4 (2026-10-28): the share of records without a built year per county, as a basis for leaving unreliable
counties out of training and testing (imputation by the model trained on the others). This step only measures it;
thresholds and the selection rule are decided by the user from the tables, then requested separately.

| Topic | Decision |
|---|---|
| Data | `BUPR_contemp.tif` (all ZTRAX records with or without a built year, ~2016) from Dataverse doi:10.7910/DVN/45B8IU (`docs/data_sources.md`), `sbatch/hisdac_extra_download.sh` (login node, tmux): only that file if Dataverse has it on its own, else the BUPR archive to scratch and only that member unpacked, into `$DATA_ROOT/raw/hisdac_extra/` |
| C2 checks | CRS / grid of contemp, BUPR_2015 and NobuiltYear vs the zone grid (= the HISDAC grid): read directly when equal, else through a WarpedVRT with nearest onto the zones (exact for a whole-cell shift; logged). NobuiltYear count or 0/1 flag from its values (`nobuilt_values.csv`). Per cell with any record: d = contemp - BUPR_2015 vs NobuiltYear (equal / larger / smaller, d < 0): the README says contemp is ZTRAX only, the yearly layers ZTRAX + Parcel Atlas + Open City Model, so they may differ |
| C3 ratios | per 2010 county (sums over its cells on the 2010 zones): A = (contemp - BUPR_2015) / contemp (fixed; negative -> 0, counted; contemp = 0 -> undefined); B_year = NobuiltYear / (BUPR_year + NobuiltYear) per census year (upper bound, as the records without a year may be old or new; only if NobuiltYear is a count). `results/hisdac_uncertainty/county_record_uncertainty.csv` |
| C4 gap counties | BUI gap counties (floor area per person < 5 % of the year's median, as `tract_validate.py`; 416 in 2010) vs A: overlap per threshold, A quantiles gap vs other, Spearman A vs floor area per person, by state |
| C5 thresholds | 0.1 ... 0.9: counties kept (ratio <= t; undefined kept and counted), their share of the year's pop (used counties of v3_all's `county_features.csv`), train / test kept (`configs/conus_split.csv`), gap counties kept, by state; A with the pop of every census year, B_year for its own year. Figure `threshold_counties.png` (counties / pop kept vs threshold: A 2010, B 1920 / 1960 / 2010 / 2020) |
| Chain | `bash sbatch/submit_conus.sh uncertainty` (one job, `record_uncertainty.sh`), independent of `y2020`; uses Y2020 pop only if that run finished first |
| Without contemp (request 2026-10-30, `docs/handoff/record_uncertainty_fallback_request.md`) | `BUPR_contemp.tif` is not in the Dataverse BUPR.tar (v2; `results/hisdac_uncertainty/BUPR.tar_members.txt`); asked of Stefan. contemp is optional: without it the A share is `ratio_A_nby = NobuiltYear / (BUPR_2015 + NobuiltYear)` (contemp = records with a year + records without one; 2015 = the series year nearest the ZTRAX collection ~2016), with `ratio_A_nby_2020` (BUPR_2020) beside it and the 2015 - 2020 difference logged. `ratio_B_<year>` as before. Column names say the definition: `ratio_A_contemp` (with contemp), `ratio_A_nby`, `ratio_B_<year>`; C4 and C5 run for every ratio that exists (column `measure`: A_contemp, A_nby, B). Both A ratios -> `a_compare.csv` + `a_compare_thresholds.csv` (county) and the per-cell difference in `cell_check.csv` (`cells_a_*`; d == NobuiltYear = equal A in that cell). No contemp and a 0/1 NobuiltYear: no ratio can be computed; the run writes the value distribution and `outcome` in `cell_check.csv` and ends with exit 0 |

## HISDAC record uncertainty: diagnosis (job 35056349, run 2026-10-29 MT)

`BUPR_contemp.tif` not available (not in the Dataverse BUPR.tar); ratios from `NobuiltYear.tif`, which is a **count**
(max 24,246, 0 fractional cells). Results `results/hisdac_uncertainty/`.

- **Nationally 39 % of all records have no built year**: 109.4 M without vs 168.5 M with a year (BUPR 2015). Of the 26.2 M
  study cells with any record, **54 % (14.2 M) hold only records without a year**: they are BUI = BUA = 0 in every year of
  the time series although buildings stand there.
- County ratio A = NobuiltYear / (BUPR_2015 + NobuiltYear): median 0.55 (all counties), 0.50 outside the gap counties;
  Spearman with BUI floor area per person -0.72.
- **The BUI gap counties are the counties without built years**: their ratio median 1.000 (10th percentile 0.974);
  all 416 are above 0.3, 412 above 0.5. Same states (IL, WI, ND, MI, SD, LA, VT ~0.98-1.00 median).
- Counties kept below each threshold (2010; 3,109 counties):

  | Ratio A below | Counties | Population | Train / test | Gap counties kept |
  |---|---|---|---|---|
  | 0.3 | 515 | 55 % | 414 / 101 | 0 |
  | 0.5 | 1,337 | 80 % | 1,076 / 261 | 4 |
  | 0.6 | 1,745 | 87 % | 1,391 / 354 | 5 |
  | 0.7 | 2,098 | 91 % | 1,671 / 427 | 9 |
  | 0.8 | 2,403 | 94 % | 1,916 / 487 | 13 |
  | 0.9 | 2,590 | 95 % | 2,062 / 528 | 20 |

  Ratio B (per year, NobuiltYear / (BUPR_year + NobuiltYear)) is an upper bound that grows backwards: in 1920 only 62
  counties are below 0.5. 2015 vs 2020 reference: nearly the same counts.
- Caveat: NobuiltYear values are far more often even than odd (1: 8.3 M cells, 2: 5.3 M, 3: 1.6 M, 4: 1.8 M, 5: 0.7 M, 6:
  0.9 M, ...): possibly records counted twice (e.g. the same building from two sources). If so the ratios are too high.
  To ask Stefan, together with where `BUPR_contemp` is.

## Uncertainty filter (request 2026-10-30, `docs/handoff/uncertainty_filter_request.md`; run steps `docs/runbooks/Running_CONUS.md`, section 12)

Meeting 2026-10-28 item 4 (Stefan): counties with unreliable records are left out of training and testing; the model
of the clean counties allocates their population (imputation). The threshold is chosen by a sensitivity run on
county sets, not on tracts.

| Topic | Decision |
|---|---|
| County sets | One fixed set per threshold on the 2010 polygons, the same for every year (`src/grid/uncertainty_filter.py`, job `uncertainty_filter.sh`). Excluded if any of: **ratio** `ratio_A_nby >= t` (t = 0.9 / 0.7 / 0.5; `county_record_uncertainty.csv`); **records** (BUPR_2015 + NobuiltYear) / pop_2010 < 5 % of the national median (median over counties with 2010 pop; ~1.37 per person by eye from the 2010 features, ~3 counties, e.g. DuPage IL, Otero); **area** BUI_2015 / BUPR_2015 (county sums) < 5 % of the median (~1,600 sq ft per dated record by eye; ~37 counties, e.g. Tehama CA, Codington SD). The two fixed rules are not tuned and apply at every t. No 2010 pop / no BUPR_2015 -> no value for that rule (counted). BUI_2015 = raw HISDAC layer summed on the 2010 zones (the cutout has census years only); cells above the BUI cap (3e7) are counted, not changed (an outlier raises BUI per record and cannot exclude a county) |
| Outputs | `results/hisdac_uncertainty/excluded_counties_t{090,070,050}.csv` (GISJOIN, state, name, split part, the three values, `reason_ratio` / `_records` / `_area`, `reasons`, pop_2010, gap_2010), `county_filter_inputs.csv`, `filter_summary.csv` (per t: excluded by reason, fixed rules only, kept, pop share kept 1920 / 1960 / 2010 / 2020, train / test excluded and kept, gap counties excluded), `filter_by_state.csv`. Sets are nested (logged) |
| NobuiltYear even / odd | Far more even than odd values (possible double counting): logged as one NOTE line, used as it is (not corrected) |
| Models | `Dasy_CONUS_RF_v3_u090`, `_u070`, `_u050` (`configs/conus_rf_v3_u*.yaml`): v5.4's features, RF, search space, 60 candidates, split table and folds; `exclude_counties: <csv>` (read by `train.py` only) drops those rows from the search, the refit and the TEST score in every era (the other rows keep their split part and fold); hyperparameters searched again per year. `excluded_predictions.csv` per era = the model's y_hat for the excluded rows (+ split part). `predict.py` allocates every county as before (excluded = imputation), mass preserved. Years 1920 / 1960 / 2010 / 2020; the chosen t is run for all years later. `compare_with: Dasy_CONUS_RF_v3_all` (CV / TEST of v5.4 on the same rows) |
| No filter | v5.4 (`Dasy_CONUS_RF_v3_all`) as it is, not rerun |
| Evaluation | `src/validation/filter_compare.py` (job `filter_compare.sh`, also runs locally) -> `results/validation/conus/uncertainty_filter/filter_comparison.csv` (version x year x set), `filter_selection.csv`, `filter_comparison.png`. County level before allocation (exp(y_hat) x the target's area_km2 vs census, as `metrics_over_time.py`; MdAPE, MAPE over pop >= 10, R2 of log density, counties): **(a) common TEST** = v5.4's TEST counties not excluded at t = 0.5 (every model scored them as TEST); **(b) imputed TEST** = TEST counties excluded at t = 0.9 (no model trained on them; v5.4 from `test_predictions.csv`, the filtered models from `excluded_predictions.csv`); each filtered model's own excluded set (sets differ; shown, not compared). Tract level (not used for the choice): all, gap / no_gap, kept / excluded tracts of each t (by `zone_gisjoin`), areal weighting |
| **Selection rule (fixed 2026-10-30, before any result)** | Per model the mean over 1920 / 1960 / 2010 / 2020 of (MdAPE (a) + MdAPE (b)) / 2; the lowest wins; models within 1 percentage point of it count as equal and the one keeping more counties wins (no filter > 0.9 > 0.7 > 0.5). Every year needed. Logged as one `RULE RESULT` line; **the final decision is the user's** |
| Chain | `bash sbatch/submit_conus.sh uncfilter`: pre-check of the inputs, `uncertainty_filter` + the three features jobs at once, then per version train (after its features and the sets) -> predict -> validate (1920 / 1960 / 2010 / 2020, `--gap-share 0.05`), the three versions side by side; `filter_compare` after the three validations |
| Tests | `tests/test_uncertainty_filter.py` (sets, rules, summary; common / imputed sets, metrics, rule with the tie, a leak stops the run), `tests/test_conus_dasymetric.py` `test_exclude_counties` (out of search / fit / TEST, folds kept, excluded predictions = the model, allocated with mass preserved) |

## PLURAL grid test (request 2026-10-30, `docs/handoff/plural_grid_request.md`; run steps `docs/runbooks/Running_CONUS.md`, section 13)

Meeting 2026-10-28 item 3 (Stefan): Siqiao's 900 m PLURAL grid (`index3`, 0 = urban ... 1 = remote; three years
1940 / 1980 / 2010) resampled to 250 m and tried as a feature, continuous and in a few classes (number of classes and
breaks = sensitivity). If it helps, PLURAL values for 1900-2020 are made and every year is run; if not, v5.6 goes on
to all years. What index3 is (PLURAL-1 / -2, population weighting) is still unknown: if it is built from population,
the same year's census population enters as a feature (`docs/data_sources.md` "PLURAL").

| Topic | Decision |
|---|---|
| Layers | `configs/conus_study_area.yaml`: `PLURAL` (bilinear, main) and `PLURALC` (cubic, sensitivity; `clip: [0, 1]` in `make_cutout.py`, clipped cells below / above, all and inside the zones, in the cutout log), float32, years 1940 / 1980 / 2010, cut with `grid_cutout.sh --layers PLURAL PLURALC`. Cells outside the source extent would be nodata (the features stop on a nodata cell inside a used county) |
| Fill check | `src/grid/plural_qa.py` (`sbatch/plural_qa.sh`, nothing waits for it) -> `results/cutout/conus/plural_qa.csv`, `plural_points.csv`. 0 outside the US is also the urban value, so the leak is measured by weight, not value: out_w = the indicator "900 m pixel centre outside every county" (zones sampled at the pixel centres) warped with the layer's own method; the warp is linear, so value = (1 - out_w) x the US-only value; deficit = value / (1 - out_w) - value. Edge (<= 5 km of a non-county cell) vs interior distributions; points New York, Boston, Chicago, Denver, Pittsfield, Ely NV, Miami, San Diego (900 m pixel vs 250 m cells). If the edge is pulled down a lot, options (user decides): nearest on cells with out_w > 0, or the renormalized value value / (1 - out_w) there |
| Base | v5.6 = `Dasy_CONUS_RF_v3_u070` gets eras Y1940 / Y1980 (v5.4's features of those years), run with `--years 1940 1980` (its other eras and the other rows of `cv_summary.csv` / `reallocation_qa.csv` / `water_mask_by_year.csv` are kept); validated again on all six years (the old `tract_errors_{YEAR}.csv` must come out the same: deterministic) |
| Variants | `configs/conus_rf_v3_u070_{plc,plcc,pq3,pq5,pe3,pe5}.yaml` = v5.6 + `plural` (same split, folds, excluded counties, statuses, water mask, search space, 60 candidates), 1940 / 1980 / 2010, `compare_with` v5.6. Block `plural: {layer, classes, breaks}`: plc = PLURAL continuous, plcc = PLURALC continuous, pq3 / pq5 = 3 / 5 classes with quantile breaks, pe3 / pe5 = equal intervals of 0-1 (classes from the bilinear layer). Quantile breaks = the 1/k ... (k-1)/k quantiles (numpy linear) of the layer over all cells of the used counties that year (water-masked cells included); class = 1 + number of breaks <= value (1 = most urban); `<era>/features/plural_breaks.csv` (breaks + cell share per class), and `predict.py` stops if its recomputed breaks differ. Cell feature = value or class number; county feature = mean over the unmasked cells (as every feature) |
| Evaluation | `src/validation/plural_compare.py` (in `sbatch/plural_compare.sh`; also runs locally) -> `results/validation/conus/plural_grid/plural_comparison.csv` + `.png`: tract MdAPE and MAPE (tracts >= 10 people) on the tracts evaluated in every version, sets all / kept_t070 / excluded_t070 / no_gap / gap / dens_0_50 ... dens_2000_plus, areal weighting; county TEST MdAPE / MAPE before allocation, CV RMSE / R2, TEST RMSE / R2; plural permutation / SHAP rank and value; d_mdape = minus v5.6 |
| **Best classed variant (rule fixed 2026-10-30, before any result)** | The lowest mean over the three years of tract MdAPE (all tracts) among pq3 / pq5 / pe3 / pe5 (`plural_best.txt`, `RULE RESULT` line). Only picks what is drawn in the maps; whether PLURAL is kept is the user's decision |
| Maps | Same job: `county_maps.py`, 2010, Chelan WA, Reno KS, Fremont CO, Macoupin IL, v5.6 / plc / best classed -> `plural_grid/county_maps/` (+ `county_maps.csv`: share of people on BUI = 0 cells: does plural spread people onto empty land, as the distances / night lights did?) |
| Chain | `bash sbatch/submit_conus.sh plural`: pre-check, cutout (`--layers`) -> plural_qa; v5.6 features / train / predict `--years 1940 1980` -> validate (6 years); per variant features (after the cutout) -> train (after its features and v5.6's train) -> predict -> validate; `plural_compare.sh` after every validation |
| Tests | `tests/test_plural.py` (configs; resampling of a linear LAEA field = the field at the cell centres; cubic clip; plural_qa deficit = the fill's pull; breaks, classes, strips; predict breaks check; a new era via `--years` leaves the old era byte for byte; plural_compare by hand + figure) |

## PLURAL grid test result (jobs 35084995-35085025, code 288a921, run 2026-10-29 MT)

All 31 jobs COMPLETED (about 50 min wall). Same tracts (1940: 7,350, 1980: 44,586, 2010: 72,243), same split / folds /
excluded counties / search space as v5.6. Files: `results/validation/conus/plural_grid/plural_comparison.csv`, `.png`,
`county_maps/`.

Tract MdAPE (all tracts, %):

| Year | Areal weighting | v5.6 | plc | plcc | pq3 | pq5 | pe3 | pe5 |
|---|---|---|---|---|---|---|---|---|
| 1940 | 86.9 | 42.2 | 43.3 | 43.4 | 42.1 | 41.5 | 42.4 | 42.2 |
| 1980 | 79.9 | **26.8** | 29.6 | 29.7 | 28.2 | 28.1 | 32.3 | 33.2 |
| 2010 | 74.5 | **23.8** | 25.4 | 25.3 | 24.1 | 24.2 | 28.2 | 25.8 |

- Fixed rule (best classed variant for the maps): pq5, 3-year mean 31.25 % vs v5.6 30.93 % (plc 32.76 %).
- Every variant is worse than v5.6 in 1980 and 2010 (continuous +1.6 to +2.9 pp, equal-interval classes up to +6.4 pp);
  1940 within -0.7 / +1.2 pp. Kept / excluded / gap / density parts show the same; only gap counties move slightly
  (2010: 77.5 -> 76.0-77.8 %, areal weighting 75.6 %).
- County level is the opposite: CV R2 rises by about 0.005-0.01 in every year, TEST R2 about equal, TEST MdAPE mixed
  (2010: 23.0 -> 21.5-24.4 %). plural ranks 2nd-4th of 9 features (permutation and SHAP; pe3 1940: 9th).
- Maps (2010): population on BUI = 0 cells rises (Chelan 3.7 -> 6.5 % plc / 5.1 % pq5, Reno 2.1 -> 3.9 / 3.0, Fremont
  3.8 -> 6.1 / 5.0, Macoupin 55.3 -> 65.3 / 61.9). PLURAL spreads people into empty land, as the PLURAL distances (v5.1)
  and night lights (v5.5) did: it describes county-scale remoteness, which helps the county mean and hurts the
  within-county shape.
- `plural_qa`: interior cells untouched; 2.2 % of county cells are edge cells (<= 5 km of a non-county cell), of
  which 17.6 % (bilinear) / 18.8 % (cubic) use outside-US pixels and about 8 % are exactly 0 (fill). Real leak at
  coasts / borders, but it does not change the conclusion. Cubic clipping and bilinear give the same tract results.
- Reading: PLURAL adds no within-county information beyond BUI / bldg_size / dist_built; with no gain in its three
  years there is no case for building 1900-2020 PLURAL values. Proposed: drop PLURAL; run v5.6 for all years.

## v5.6 all years (request 2026-10-30, `docs/handoff/v56_all_years_request.md`; run steps `docs/runbooks/Running_CONUS.md`, section 14)

v5.6 (`Dasy_CONUS_RF_v3_u070`) is the final version and is run for every census year, next to v5.4, for Stefan's
meeting items (tract MdAPE every decade, county TEST MdAPE, fixed tract sets).

| Topic | Decision |
|---|---|
| Eras | `configs/conus_rf_v3_u070.yaml`: 13 eras 1900-2020, one per year; each era's features = the same year's era of `conus_rf_v3_all.yaml` (no Land_Use before 1940). Split, folds, `exclude_counties` (t = 0.7 set, the same counties every year), statuses, water mask, search space, 60 candidates unchanged |
| Run | `bash sbatch/submit_conus.sh v56all`: one dependency chain (submitted once): features / train / predict `--years 1900 1910 1930 1950 1970 1990 2000` (the six eras run before are not recomputed; the other years' rows of `cv_summary.csv` / `reallocation_qa.csv` / `water_mask_by_year.csv` are kept) -> tract validation of every year with a tract file (1910-2020; 1900 has none, logged as SKIP in the pre-check) -> `compare_models.sh` and `metrics_over_time.sh` side by side. The old years' files must come out byte for byte (`OLD YEARS 0 / 0` line of runbook block 3; validation is deterministic) |
| Summaries | `results/validation/conus/Dasy_CONUS_RF_v3_u070/` with v5.4's file names: `summary_by_year.csv` + `mdape_by_year.png` (`compare_models.py --versions v5.6 v5.4 --exclusions .../excluded_counties_t070.csv`: rows of both versions; new columns `tract_kept_t070_*` / `tract_excluded_t070_*` from `tract_errors_{YEAR}.csv`; the figure draws v5.6 with v5.4's all-tracts MdAPE dotted; no `--repro-with`: v5.6 is not expected to equal v5.4), `county_metrics_by_year.csv`, `fixed_tract_metrics.csv`, `fixed_tract_counties.csv`, `mdape_over_time.png` (`metrics_over_time.py --compare-with v5.4`: v5.4's sets dotted in the same colours; the differences v5.6 minus v5.4 are logged) |
| Caution when reading | v5.6's TEST counties = the TEST counties not excluded at t = 0.7; v5.4's = all TEST counties: the county TEST MdAPE and TEST R2 of the two are on different sets (the uncertainty filter comparison has the common sets). CV R2 likewise. Tracts are the same in both |
| Tests | `tests/test_plural.py`: `test_configs` (13 eras = v5.4's features), `test_plural_feature` (a new era via `--years` leaves the old era byte for byte), `test_v56all` (kept / excluded t070 tract MdAPE by hand, both versions in the summary, figures, `--compare-with` writes nothing of v5.4) |

## v5.6 all years result (jobs 35090242-35090247, code 4eca76d, run 2026-10-30)

All 6 jobs COMPLETED (features 7 min, train 28, predict 29, validate 16). The six earlier years unchanged (no line of
their files changed in the run commit f581b11). Files: `results/validation/conus/Dasy_CONUS_RF_v3_u070/`
(`summary_by_year.csv`, `mdape_by_year.png`, `county_metrics_by_year.csv`, `fixed_tract_metrics.csv`,
`mdape_over_time.png`).

Tract MdAPE, all tracts of the year (%; same tracts for all three):

| Year | Tracts | Areal weighting | v5.4 | v5.6 | v5.6 kept / excluded t070 | gap counties v5.4 / v5.6 |
|---|---|---|---|---|---|---|
| 1910 | 1,897 | 82.9 | 53.2 | 53.1 | 53.1 / - | - |
| 1920 | 2,197 | 79.2 | 53.3 | 52.4 | 52.4 / - | - |
| 1930 | 6,362 | 81.5 | 49.7 | 50.2 | 50.2 / - | - |
| 1940 | 7,350 | 86.9 | 42.6 | 42.2 | 42.2 / - | - |
| 1950 | 12,300 | 83.1 | 41.8 | 41.9 | 41.5 / 87.5 | 86.2 / 86.6 |
| 1960 | 22,042 | 82.7 | 37.9 | **36.0** | 35.1 / 88.4 | 89.9 / 90.5 |
| 1970 | 33,298 | 81.3 | 34.0 | **31.7** | 30.8 / 82.4 | 87.9 / 88.8 |
| 1980 | 44,586 | 79.9 | 32.3 | **26.8** | 25.5 / 79.3 | 89.5 / 89.4 |
| 1990 | 57,338 | 76.9 | 28.5 | **24.5** | 22.9 / 55.0 | 78.7 / 79.0 |
| 2000 | 62,380 | 75.9 | 27.2 | 26.4 | 25.0 / 53.5 | 75.7 / 78.3 |
| 2010 | 72,243 | 74.5 | 26.6 | **23.8** | 22.4 / 51.2 | 72.0 / 77.5 |
| 2020 | 78,200 | 74.5 | 26.1 | **23.7** | 22.4 / 54.7 | 74.0 / 78.9 |

- Before 1950 the tracts are big cities only (8-74 counties, none excluded at t = 0.7): v5.6 = v5.4 within 1 pp, as
  expected. From 1960 v5.6 is better every year (-0.8 to -5.5 pp; largest 1980). Tracts in excluded counties improve
  from 1990 (2010: 55.7 -> 51.2 %); gap-county tracts get 0-5 pp worse (2010: 72.0 -> 77.5 %, areal weighting 75.6 %),
  the known cost of the filter.
- Fixed tract sets (v5.6 / areal weighting, first -> last year): 1910+ (6 counties) 49.2 -> 31.0 % / 82.3 -> 49.2 %;
  1940+ (73) 42.2 -> 28.2 % / 86.9 -> 62.2 %; 1960+ (295) 36.0 -> 27.4 % / 82.7 -> 70.9 %. The model improves over time
  on the same counties too, and its gap to areal weighting stays 18-45 pp.
- County TEST MdAPE (before allocation): 22-29 % every year, CV and TEST alike. **Same-set comparison** (the 398-423
  TEST counties not excluded, v5.4 predictions from `test_predictions.csv`): MdAPE v5.4 / v5.6 within -3.6 / +1.2 pp
  (e.g. 2010 24.1 / 23.0 %), TEST R2 -0.005 (1900) to +0.014 (2020), 2010 0.910 / 0.919. The dotted v5.4 county line in
  `mdape_over_time.png` is on v5.4's full TEST set (excluded counties included), so its 3-5 pp gap there overstates the
  difference.

## County feature aggregation: diagnosis (request 2026-10-30, `docs/handoff/aggregation_diagnosis_request.md`; run steps `docs/runbooks/Running_CONUS.md`, section 15)

Stefan item 5 (meeting 2026-10-28). County features are the mean over all unmasked cells of a county, empty cells (0)
included, so `bui`, `bldg_size` and `mu_ratio` mostly measure the built share (county Spearman 0.97-0.99). The model
learns on county means and is applied to cells (change of support), so cell values are likely outside the range it
learned from. **Diagnosis only** (no training, no prediction); the alternative aggregations to test are chosen from
its results (Claude + user).

| Topic | Decision |
|---|---|
| Version, years | v5.6 (`Dasy_CONUS_RF_v3_u070`), 1960 and 2010; the era's features (bui, bldg_size, mu_ratio, dist_built, res_share, rent_share, elev, slope) |
| Cells | exactly the cells of `county_features.py`: used counties, yearly water mask (masked cells left out), strips of `block_rows`, `common.cell_features` unchanged. Built cell = BUI > 0, empty cell = BUI = 0 |
| County sets | `train` / `test` (split table), `excluded` (t = 0.7 set), `not_trained` (status outside `train_status`, i.e. `filled_nhgis_alloc`), in `train.py`'s order. Training counties (ranges, Spearman) = `train` |
| 1. Extrapolation | range per feature = min / max of the training county means (also p01 / p99). Per feature: share of cells below / above and share of v5.6's allocated people on them (`predictions/pop_{YEAR}.tif` on scratch; the job stops without it); share of cells / people with every feature inside, for all / built / empty cells; quantiles p01 p10 p50 p90 p99 max of cells (all / built / empty) and training county means, with the zero share. Cells outside a range are counted per county too (`oor_cell_share`, `oor_pop_share`; `oor_p_*` for p01 / p99) |
| 2. Aggregates | `mean_<f>` (current mean; must equal `county_features.csv` within 1e-9 relative, else the job stops), `built_share`, `bmean_<f>` / `bmed_<f>` (built cells; bui, bldg_size, mu_ratio, res_share, rent_share, elev, slope; dist_built is 0 on built cells), `med_<f>` (all cells; the log counts counties with median 0), `top10_share` (share of the county BUI on its top ceil(n_built / 10) built cells), `gini_bui` (Gini of BUI over built cells). Medians / quantiles from float32 cell values, means from float64 sums |
| 3. Summaries | Spearman over training counties: every aggregate with y and every pair of aggregates (`aggregate_correlations.csv`). Tract MdAPE per county (v5.6 `tract_errors_{YEAR}.csv`, evaluated tracts by their 2010 county, >= 5 tracts; tracts with observed 0 left out of the MdAPE as everywhere; set `not_used` = a county without a used row that year) against top10_share / gini_bui / built_share / out-of-range shares (Spearman) and by quartile of top10_share and gini_bui (counties, tracts, median county MdAPE, pooled tract MdAPE, areal weighting). Figure: built cells vs training county means per feature, 2010, log x (dist_built: all cells; values <= 0 left out, their share in the panel title) |
| Outputs | `results/aggregation/conus/`: `county_aggregates_{1960,2010}.csv`, `extrapolation.csv`, `cell_vs_county_quantiles.csv`, `aggregate_correlations.csv`, `tract_error_by_county_{1960,2010}.csv`, `aggregate_vs_tract_error.csv`, `cell_vs_county_2010.png` |
| Code | `src/validation/aggregation_diag.py`, `sbatch/aggregation_diag.sh` (8 cores, 1:30; all kept cells held as float32, ~5 GB), `bash sbatch/submit_conus.sh aggdiag` (pre-check + one job). Test `tests/test_aggregation_diag.py` (synthetic cutout through features / train / predict: aggregates, ranges, shares, quantiles, Spearman, tract table = brute force; strips = whole window; a changed `county_features.csv` or a missing prediction stops it) |
| Not decided | the alternative aggregation(s) and how a model would use them (e.g. built-cell mean as county feature with built_share as its own feature, a concentration index, the populated part only): after the results |

## County feature aggregation: diagnosis result (job 35099133, run 2026-10-31)

v5.6, 1960 / 2010, no training. Files: `results/aggregation/conus/`. Ranges = min-max of the training county means.

- **Empty cells (BUI = 0; 96 % of cells 1960, 91 % 2010)** have bui = 0, below every training county mean: all of them
  are extrapolated. They receive 21.1 % (1960) / 5.0 % (2010) of the allocated population (1960: incomplete HISDAC).
- **Built cells:** bui / bldg_size inside the min-max range (99 % of their population) but shifted right of the county
  means (cells several times denser; 28 % of the 2010 population above p99 of the county bui means). mu_ratio: cells
  sit at 1-3 (records per location), county means at 0.01-1 (mostly the built share): the same name measures two
  different things. res_share: cells near 1, county means at most 0.79 -> 63 % (1960 68 %) of the built-cell
  population above the county max. rent_share likewise (21 % above p99). elev / slope match.
- **Means = built share:** Spearman of the county means of bui / bldg_size / mu_ratio with built_share 0.86-0.95; of
  the built-cell means 0.28-0.39, so built-cell means carry other information (with y: bui 0.50 / 0.63, bldg_size
  0.36 / 0.51, 1960 / 2010). The all-cell median is 0 in 2,931-3,055 of ~3,100 counties (useless); only a built-cell
  median is meaningful (it behaves like the built-cell mean, rho with y 0.42 / 0.63).
- **Tract error per county (>= 5 tracts):** 2010 share of out-of-range cells rho +0.35 and built_share -0.35 with the
  county's tract MdAPE (more extrapolation, worse tracts). Concentration (top 10 % BUI share, Gini) changes sign between
  years (1960 +0.20, 2010 -0.21) and follows urbanness: no direct lead.
- Reading: the change of support is real and sits mainly in two places: (1) empty vs built (built share at county,
  0 / 1 at cell); (2) mu_ratio and res_share / rent_share meaning different things at the two scales. Proposed next
  (user decides): variant "built-cell aggregation" = county features as built_share + built-cell means of bui /
  bldg_size / mu_ratio / res_share / rent_share (+ dist_built, elev, slope as now); the cell keeps its own values (the
  same quantity as a built-cell mean) and a local built share (share of built cells in a small window, e.g. 5 x 5 =
  1.25 km) in place of the county built share. 1960 / 2010 first, against v5.6 on the same tracts.

## Built-cell aggregation test (request 2026-10-31, `docs/handoff/builtcell_aggregation_request.md`; run steps `docs/runbooks/Running_CONUS.md`, section 16)

From the diagnosis above: the county means of bui / bldg_size / mu_ratio / res_share / rent_share are mostly the built
share (Spearman 0.86-0.95) and mean something else than the cell value (county 1,000, cell 10,000). This variant splits
the two parts: built-cell means for those features + a new feature built_local. Definitions agreed with the user;
every feature keeps "county value = mean of a cell value" where the rule allows it.

| Topic | Decision |
|---|---|
| built_local (new) | cell value = share of built cells (BUI > 0) among the study cells in the k x k window around the cell; study cell = the cells county_features uses that year (used counties, yearly water mask). Cells outside them (sea, outside the US, masked water, unused counties) count neither in the numerator nor the denominator; study cells of the neighbouring county count. County value = mean of the cell values over the county's study cells (not built cells / cells). Exact counts by a summed-area table (`common.box_sum`); strips read (k - 1) / 2 halo rows each side (strips = whole window); the same function in county_features, predict and aggregation_diag. A cell with no study cell in its window (only possible for a masked cell itself) gets 0 |
| bui, bldg_size, mu_ratio, res_share, rent_share | cell value unchanged; county value = mean over the built cells (BUI > 0) only; a county without a built cell gets 0 (kept in training; the count is logged per year) |
| dist_built, elev, slope | unchanged (mean over all unmasked cells) |
| Empty cells (BUI = 0) | not changed (left to the model); the share of people allocated to them is reported next to v5.6 |
| Config | `aggregation:` block of the model config, `{<feature>: mean | built_mean, built_local: {window: k}}` (k odd >= 3; `common.check_aggregation`); without it every feature is the all-cell mean and the outputs are byte for byte as before (tested). Feature group `Built local` |
| Versions | `Dasy_CONUS_RF_v3_u070_bc3` / `_bc5` / `_bc9` (`configs/conus_rf_v3_u070_bc{3,5,9}.yaml`): v5.6's features (same names) + built_local, 1960 / 2010; split, folds, t = 0.7 exclusions, statuses, water mask, search space, 60 candidates as v5.6; `compare_with` v5.6 |
| Window choice (fixed 2026-10-31, before the results) | the k with the lowest mean county CV RMSE over 1960 + 2010; any k within 0.005 of it -> the smallest such k. Tracts are not used for the choice (all three are in the table). `builtcell_choice.txt`, `RULE RESULT` line in the log |
| Gap counties | the tract gap parts use v5.6's gap counties (`tract_validate.py --gap-version`): the floor area per person is computed from the all-cell mean of bui, which the variants no longer have |
| Evaluation | `src/validation/builtcell_compare.py` (reuses `plural_compare.py`'s tract / county rows and figure): tract MdAPE / MAPE (>= 10 people) for all, kept / excluded t070, gap / no_gap, the four density classes, areal weighting (same tracts); county CV RMSE / R2, TEST MdAPE (before allocation) / R2 on the same TEST counties (checked); built_local rank by permutation / SHAP + all ranks (`builtcell_feature_ranks.csv`); from `aggregation_diag.py` run per version (v5.6 again, so the new `pop_share_of_total` column exists): people on empty cells (`pop_on_empty`), people on built cells outside the min-max range of each feature's training county values (`built_oor_<f>`) and inside on every feature (`built_inside_all`); county maps 2010 of Chelan WA, Reno KS, Fremont CO, Macoupin IL, v5.6 vs the chosen k |
| Outputs | `results/validation/conus/builtcell/`: `builtcell_comparison.csv`, `builtcell_comparison.png`, `builtcell_feature_ranks.csv`, `builtcell_choice.txt`, `county_maps/`, `diag/{base,bc3,bc5,bc9}/` (aggregation_diag files) |
| Run | `bash sbatch/submit_conus.sh builtcell`: pre-check; aggregation_diag of v5.6; per k features -> train -> predict -> validate + aggregation_diag (three chains side by side) -> `builtcell_compare.sh` |
| Tests | `tests/test_builtcell.py` (built_local by hand: corner, edge, other / unused county, outside, masked water, water with BUI; strips = whole window; default aggregation byte for byte; county built_local = mean of cell values and built-cell means by hand; train + predict mass preserved; aggregation_diag on the variant; compare rows + rule) |

## Built-cell aggregation test result (jobs 35100909-35100925, code 268a383, run 2026-11-02 MT)

All 17 jobs COMPLETED. Files: `results/validation/conus/builtcell/`. Same tracts / split / folds / excluded counties as v5.6.

| | v5.6 | bc3 | bc5 | bc9 |
|---|---|---|---|---|
| County CV RMSE 1960 / 2010 | 0.482 / 0.415 | 0.437 / 0.368 | 0.437 / 0.366 | 0.437 / 0.365 |
| County TEST R2 1960 / 2010 | 0.908 / 0.919 | 0.925 / 0.951 | 0.928 / 0.951 | 0.928 / 0.951 |
| County TEST MdAPE 1960 / 2010 (%) | 28.0 / 23.0 | 22.7 / 22.2 | 23.2 / 20.9 | 23.3 / 20.7 |
| Tract MdAPE all 1960 / 2010 (%) | **36.0 / 23.8** | 43.9 / 28.9 | 40.9 / 28.2 | 40.3 / 28.3 |
| Population on BUI = 0 cells 1960 / 2010 | 21.1 / 5.0 % | 32.4 / 16.5 % | 36.1 / 19.3 % | 39.3 / 21.9 % |
| Built-cell people outside the res_share range 1960 / 2010 | 69.7 / 67.9 % | 45.7 / 50.0 % | 43.0 / 49.2 % | 42.3 / 48.9 % |

- Fixed rule: k = 3 (CV RMSE within 0.005 of the best, smallest k). Tracts not used for the choice.
- **County level clearly better** (CV RMSE -0.045, TEST R2 +0.02-0.03): the split into built share and built-cell
  intensity helps the county model. built_local is the first feature (permutation and SHAP) in every variant.
- **Tracts clearly worse** (+4-8 pp all tracts, every density class; gap counties mixed). Cause: the population on
  empty cells (BUI = 0) triples to quadruples (2010: 5 -> 17-22 %; maps: Chelan 3.7 -> 23.4 %, Reno 2.1 -> 26.4 %,
  Fremont 3.8 -> 32.4 %, Macoupin 55 -> 96 %). built_local is non-zero on empty cells next to buildings, and the model
  never saw bui = 0 at county level (built-cell means are always > 0), so an empty cell in a built-up window looks like a
  built county. In v5.6 the all-cell means taught the model "low bui -> low density", which kept empty cells low.
- The fix worked for the built cells (res_share out-of-range people 68 -> 49 %) but the empty-cell problem (named in
  the design as open) dominates. Not adopted as is. Options (user decides): (a) allocate only to built cells where a
  county has records (empty cells 0; gap / no-record counties keep v5.6), a predict-time rule, no retraining; (b) keep
  v5.6.
- **Decision (user, 2026-11-03): keep v5.6.** Item 5 closed for now; NobuiltYear (per-cell undated records) noted for
  the meeting as the likely next lever (`docs/open_items.md`).

## External comparison with v5.6: result (jobs 35194158-35194159, code 699c891, run 2026-11-02 MT)

Both jobs COMPLETED. `results/validation/conus/external/external_comparison_v56.csv` + `external_mdape_by_year_v56.png`,
`city_maps/` (8 maps + `city_maps_summary.csv`; now `city_maps_internal_with_fj/`, internal only). Reused tract sums of 2026-10-30 (same tracts for v5.4 / v5.6).

Tract MdAPE / MAPE (>= 10 people), %, on each product's tracts:

| Year | GHS-POP (block input, reference) | WorldPop (block) | F&J M5 (county) | v5.6 | v5.4 | Areal weighting |
|---|---|---|---|---|---|---|
| 1910 | - | - | 81.3 / 360 | 52.9 / 360 | 53.1 / 361 | 83.4 |
| 1940 | - | - | 81.1 / 192 | 41.9 / 86 | 42.3 / 87 | 87.1 |
| 1970 | - | - | 60.2 / 121 | 31.5 / 64 | 33.8 / 67 | 81.4 |
| 1980 | 23.8 / 46 | - | 51.8 / 100 | 26.5-26.8 / 53-60 | 32.1-32.3 | 79.9 |
| 1990 | 15.2 / 30 | - | 46.2 / 84 | 24.1-24.5 / 49-55 | 28.2-28.5 | 76.9 |
| 2000 | 7.9 / 19 | 8.7 / 20 | 39.0 / 68 | 26.1-27.4 / 51-56 | 26.9-27.2 | 75.9 |
| 2010 | 1.0 / 2.5 | 0.8 / 2.4 | 38.2 / 88 | 23.5-24.9 / 44-47 | 26.2-26.6 | 74.6 |

- v5.6 beats the only county-input product (F&J) in every year by 14-38 pp MdAPE and halves its MAPE from 1940 on.
- GHS-POP 1980 (23.8 %) is only 3 pp better than v5.6 (26.8 %) on the same tracts, although GHS uses finer (block-based,
  back-extrapolated GPWv4) input; the gap widens as GHS's input approaches the census year (1990 9 pp, 2010 23 pp).
- City maps (agreement with v5.6, not accuracy): 1 km Spearman with GHS-POP 0.79-0.94 (Boston 0.94, Chicago 0.85-0.87,
  Denver / Salt Lake City 0.79-0.89), WorldPop 0.75-0.93; F&J 0.63-0.80, Chicago 0.02-0.05 (F&J near-uniform there).
  Population on HISDAC BUI = 0 cells: v5.6 0-0.2 %, GHS-POP 1.6-20 % (Denver / Salt Lake City 1980 ~20 %), F&J 17-29 %.
  Chicago box total: v5.6 2.9 M vs GHS 3.5 M. The reading "v5.6 leaves parts of Chicago almost empty where HISDAC
  has no records" is **unconfirmed**: the 2026-11-02 PNGs drew zero-population cells inside the mask grey like masked
  cells (display bug, fixed 6d9e3b0; numbers unaffected). Settled by the meeting maps (2026-11-02 run, `city_maps_meeting/`):
  only 17 of 856 Chicago 1 km blocks are gap blocks (v5.6 / GHS < 0.25, GHS >= 1,000 per km2; GHS 143 k people, v5.6
  18 k), mostly downtown (Loop). There 57 % of cells have BUI > 0 (dense non-gap blocks 91 %) and 39 % have BUI = 0
  but NobuiltYear > 0 (non-gap 6 %): buildings in HISDAC without a built year, missed by the 2010 time-series layers.
  NobuiltYear > 0 alone (95 % vs 96 %) does not separate them. Same fixed rule for all cities / years (2026-11-03,
  `gap_blocks.csv`): gap blocks Boston 6 / 4, Denver 8 / 64, Chicago 17 / 15 (2010 / 1980); share of their cells with
  undated records only (BUI = 0, NobuiltYear > 0) 24-77 % vs 4-10 % in the other dense blocks, every city and year
  (Denver 1980: 64 blocks, 77 % vs 10 %, GHS 96 k vs v5.6 8 k people). So the v5.6 << GHS blocks are mainly HISDAC
  buildings without a built year, not GHS back-casting. 2010 1 km Spearman with GHS-POP / WorldPop: Boston
  0.94 / 0.93, Denver 0.89 / 0.89, Chicago 0.85 / 0.85.
- Display bug found 2026-11-03 (fixed in `external_city_maps.for_imshow`; the PNGs of this run are not redrawn): the
  LogNorm masked cells with 0 people, so 0-people cells inside our mask were drawn grey like masked cells (water, no
  county) instead of white. The numbers are not affected; "almost empty" parts of Chicago in v5.6 may be grey 0 cells.

## Meeting city maps (request 2026-11-03, `docs/handoff/city_maps_meeting_request.md`; runbook section 18)

One figure per city, 2010, Boston / Denver / Chicago: v5.6 | GHS-POP | WorldPop (no F&J for this meeting) + 1 km block
scatter plots with Spearman rho (blocks = the 1 km Spearman blocks of the city maps; same box, move, mask) and, for
Chicago, the HISDAC state of the blocks where v5.6 is far below GHS-POP (rule fixed before the run: v5.6 / GHS < 0.25,
GHS >= 1,000 people per km2; share of cells with BUI > 0 and NobuiltYear > 0, vs the other dense blocks) ->
`results/validation/conus/external/city_maps_meeting/` (`src/validation/external_city_meeting.py`,
`bash sbatch/submit_conus.sh citymeeting`). Message: block-input products are not a fair tract-level contest; compare
spatial patterns instead (rank agreement, not accuracy). Code written 2026-11-03, run 2026-11-03.
Display fixes + 1980 (request `docs/handoff/city_maps_meeting_fix_request.md`, runbook section 18b, code written, not
run): readable scale bar, equal map spacing, log ticks 0.01 / 0.1 / 1 ..., Chicago panel gap vs other dense blocks side
by side, 1980 maps v5.6 | GHS-POP; the run checks that rho / totals / gap table equal the earlier outputs. Fix 3
(runbook 18c, code written, not run): one square scatter range 0.01 - 30,000 per km2 with fixed ticks in all six
figures (0 < v < 0.01 as edge triangles, counted), gap blocks for every city and year (`gap_blocks.csv`, Chicago
2010 rows = the older `chicago_gap_blocks.csv`), one figure size and layout with a fixed white margin. The F&J city
maps of section "External comparison with v5.6: result" moved to `results/validation/conus/external/city_maps_internal_with_fj/` (internal,
not for the meeting; drawn before the display fix).

## NobuiltYear feature test (request 2026-11-04, `docs/handoff/nobuiltyear_feature_request.md`; runbook section 19)

Why: the city gap blocks (v5.6 << GHS-POP) have 4-9 x more cells with BUI = 0 but NobuiltYear > 0 than the other dense
blocks (Denver 1980 77 % vs 10 %; section "External comparison with v5.6: result"). Idea: give the model the count of
records without a built year as a cell feature, so it can tell "BUI = 0 but undated buildings" cells from empty ones.
One change only: v5.6 + one feature. Code written 2026-11-04, not run.

- Layer: `NOBUILT` = `$HISDAC_DIR/FBUY/NobuiltYear.tif` (static, ~2016, records without a built year per cell; on the
  HISDAC grid per `results/hisdac_uncertainty/grid_check.csv`; whole counts 0-24,246, no nodata -> int32), added to the
  CONUS cutout with `grid_cutout.sh --layers NOBUILT` (`layers/NOBUILT/NOBUILT.tif`, like DEM).
- Two variants (each = v5.6's era features + one; county value = mean over the unmasked cells, as every feature):
  - `nby` (`Dasy_CONUS_RF_v3_u070_nby`): the cell's NobuiltYear, the same value in every year.
  - `nby_age` (`Dasy_CONUS_RF_v3_u070_nbya`): NobuiltYear x f_c(year), f_c = sum of the cutout's BUPR_year over the
    cell's 2010 county / that county's BUPR_2015 sum (raw HISDAC; the 2010-zone sums of `record_uncertainty.py` in
    `results/hisdac_uncertainty/county_record_uncertainty.csv`, the table the uncertainty filter uses), clipped to 0-1,
    f_c = 1 where BUPR_2015 = 0. Assumption: a county's undated records have the age distribution of its dated ones
    (the filter ratio's assumption). `common.nby_age_setup`; f_c per county-year -> `<era>/features/nby_age_factor.csv`,
    recomputed in `predict.py` and compared (|diff| > 1e-12 or another county set stops the job). The cutout BUPR_year
    sums are also compared with the table's `bupr_<year>` (logged only).
- Same split / folds / t070 exclusions / search space / 60 candidates as v5.6; years 1910 / 1940 / 1960 / 1980 / 2010
  (user 2026-11-04: early years included, where undated records matter most; 1910 = v5.6's era without Land_Use; its
  tract check covers 10 counties, for reference only). v5.6 itself is not rerun.
- Evaluation (`src/validation/nobuilt_compare.py`, same tracts / counties as v5.6; tract and county rows by the
  `plural_compare.py` functions): TEST counties left after the filter (the same set in all three, checked) R2 / MdAPE,
  CV RMSE; tract MdAPE / MAPE for all, kept / excluded t070, gap / no_gap, the four density classes, areal weighting;
  people on BUI = 0 cells (all cells with a prediction) and, of those, on NobuiltYear > 0 cells; rank of nby / nby_age by
  permutation and mean |SHAP|; city gap blocks re-measured with the meeting rule unchanged (v5.6 / GHS-POP < 0.25,
  GHS-POP >= 1,000 per km2, 1 km blocks in v5.6's mask), Boston / Denver / Chicago 1980 / 2010 (GHS from 1975): per
  version its own gap blocks and, on v5.6's gap blocks, version people / GHS people; v5.6's own must equal
  `city_maps_meeting/gap_blocks.csv` (else stop). No figure. -> `results/validation/conus/nobuilt/`
  (`nobuilt_comparison.csv`, `nobuilt_cells.csv`, `nobuilt_city_gaps.csv`, `nobuilt_feature_ranks.csv`; summary tables
  in the job log, lines `SUMMARY`).
- No selection rule: both variants are reported and the user decides; tracts are not used for tuning.
- Watch: like ntl / PLURAL / built_local, a feature that is non-zero on BUI = 0 cells can move people onto empty cells;
  the cell rows show whether that happens and whether those people land on cells with undated records.

## NobuiltYear feature test result (jobs 35233305-35233314, code 42812c1, run 2026-11-03 MT)

All 10 jobs COMPLETED. `results/validation/conus/nobuilt/`. nby = cell NobuiltYear; nbya = NobuiltYear x county
BUPR_year / BUPR_2015. Same tracts / split / folds / t070 exclusions as v5.6.

| Tract MdAPE (all) | 1910 | 1940 | 1960 | 1980 | 2010 |
|---|---|---|---|---|---|
| v5.6 | 53.1 | 42.2 | 36.0 | **26.8** | **23.8** |
| + nby | **50.5** | **40.4** | **34.4** | 27.6 | 24.7 |
| + nby_age | 52.4 | 41.5 | 34.9 | 28.8 | 24.7 |

- County TEST on **all** TEST counties (kept + excluded, the reporting rule from 2026-11-04), R2 / MdAPE: v5.4 1940 0.858 /
  31.1 %, 1980 0.861 / 29.6 %, 2010 0.878 / 28.4 %; v5.6 0.830 / 31.0, 0.755 / 33.2, 0.522 / 32.7; + nby 0.866 / 26.6,
  0.858 / 29.4, 0.600 / 30.2; + nby_age 0.841 / 29.0, 0.770 / 29.0, 0.599 / 30.3 (1910: 0.822 / 0.774 / 0.813 / 0.780).
  nby brings v5.6's all-county fit back to v5.4's level up to 1980 and beats v5.4's MdAPE 1940-1980; 2010 stays low.
- County TEST (kept counties) better every year for both (2010 MdAPE 23.0 -> 20.9 / 20.0 %, R2 0.919 -> 0.932);
  nby ranks 2nd-4th (permutation).
- nby helps tracts in the early years (-1.6 to -2.6 pp, 1910-1960) and strongly in counties with poor records:
  excluded t070 1980 79.3 -> 69.1 %, gap counties 1980 89.4 -> 81.9 %, 1960 90.5 -> 84.8 %. It hurts kept counties
  in 1980 / 2010 (+0.8-1.0 pp).
- People on BUI = 0 cells with NobuiltYear > 0 rise (nby 1960 6.1 -> 13.1 %), but the city gap blocks barely move
  (Denver 1980 v5.6 / GHS 0.085 -> 0.092; Chicago 1980 0.100 -> 0.129): the extra people go to undated-record cells
  across the county, not mainly to the dense gap blocks.
- nby_age (age-scaled) is not better than nby on tracts. Not adopted yet; user decides (e.g. nby only where records
  are poor, or for early years).

## v5.4 + NobuiltYear (no filter)

Request `docs/handoff/v54_nby_request.md` (2026-11-04), after the NobuiltYear test result above: v5.6 + nby improved the
county CV in all five years and brought the all-TEST-county R2 back to v5.4's level (1980 0.858 vs 0.861). Question: if
nby carries the record uncertainty as a feature, is the t070 filter (1,020 counties out of search, fit and TEST) still
needed? Code written 2026-11-04, not run (runbook section 20, `bash sbatch/submit_conus.sh v54nby`).

- **Model:** `configs/conus_rf_v3_all_nby.yaml` (`Dasy_CONUS_RF_v3_all_nby`) = v5.4 (`Dasy_CONUS_RF_v3_all`: split,
  folds, statuses, water mask, strips, search space, 60 candidates; no `exclude_counties`) + `nby` (the NOBUILT cutout
  layer and cell definition of the NobuiltYear test). One change: every era = v5.4's era of the year + nby. 1910 /
  1940 / 1960 / 1980 / 2010; compare_with v5.4. Tract validation with v5.6's gap counties (`--gap-version`).
- **Comparison** (`src/validation/v54_nby_compare.py`, `sbatch/v54_nby_compare.sh`): v5.4, v5.4 + nby, v5.6, v5.6 + nby
  on the same years, tracts, TEST counties and cells.
  - County, before allocation (exp(y_hat) x area_km2 vs census, as `metrics_over_time.py`): MdAPE, MAPE, R2 of log
    density on **all TEST counties** (set `test_all`: the split's TEST counties; filter versions = `test_predictions.csv`
    + the TEST part of `excluded_predictions.csv`; the same set in every version, checked) = the main table
    (reporting rule, `docs/open_items.md`); beside it, labelled, `test_kept_t070` / `test_excluded_t070`. The R2 of the
    model's own TEST set is checked against `metrics.json`.
  - County CV RMSE / R2 only in columns named by the CV county set (`cv_*_train_all` without the filter,
    `cv_*_train_kept_t070` with it; `cv_counties`): the filter versions have no excluded county in their CV, so the two
    are not comparable; not a selection criterion (CSV column `cv_note`, log).
  - Tracts as the NobuiltYear test (all, kept / excluded t070, gap / no-gap from v5.6, density classes, areal
    weighting); `d_mdape` = against v5.4.
  - People on BUI = 0 cells and of those on NobuiltYear > 0 cells, and the city gap blocks (Boston / Denver / Chicago,
    1980 / 2010, rule of `external_city_meeting.py`, blocks inside v5.6's mask): the v5.6 / v5.6 + nby rows must equal
    `nobuilt_cells.csv` / `nobuilt_city_gaps.csv`, else the run stops (v5.6's own gap blocks = `gap_blocks.csv` as
    before). A v5.4 mask that differs from v5.6's in a city box is logged and counted (`mask_diff_cells`), not stopped.
  - Rank of nby (permutation / mean |SHAP|).
  - Output `results/validation/conus/nobuilt/v54_nby_{comparison,cells,city_gaps,feature_ranks}.csv`; the `nobuilt_*`
    files stay. No selection rule (the user decides); tracts not used for tuning.
  - Checked locally on the tracked results before the run: v5.4 / v5.6 / v5.6 + nby all-TEST numbers equal the ones
    above (1980 R2 0.861 / 0.755 / 0.858, MdAPE 29.6 / 33.2 / 29.4 %).
- **Diagnosis, no model** (`src/grid/undated_age_diag.py`, `sbatch/undated_age_diag.sh`): nby_age did worse than nby, so
  "undated records have the age distribution of the county's dated records" may be wrong. Cells: over the built study
  cells (BUPR_2015 > 0 or NobuiltYear > 0), the HISDAC FBUY (first built-up year) of cells with NobuiltYear > 0 vs = 0
  (and > 0 with dated records), quantiles, decade shares, share <= 1940; cells with NobuiltYear > 0 and BUPR_2015 = 0
  counted apart. Counties: Spearman(ratio_A_nby, BUPR_1940 / BUPR_2015) + the median early share per ratio_A_nby band.
  -> `results/hisdac_uncertainty/undated_age_diag.csv`. Nothing goes into a feature or a config. County part already
  computable from git (local run 2026-11-04: Spearman 0.021 over 3,003 counties with BUPR_2015 > 0, i.e. no link
  between the undated share and the early share of the dated records at county level; the cell part needs the run).
- **Timing:** CURC maintenance 2026-11-04 06:30-18:30 MT; the pre-check prints the minutes left, the chain estimate
  (~1.5 h, from the NobuiltYear test's sacct) and which jobs would only start after the window.

## v5.4 + NobuiltYear (no filter): result (jobs 35240999-35241004, run 2026-11-03 MT, commit 291e789)

All six jobs COMPLETED (features 5 min, train 21 min, predict 14 min, validate 4 min, compare 4 min, diagnosis 25 s).
v5.6 / v5.6 + nby rows reproduced the `nobuilt_*.csv`.

County, before allocation, **all TEST counties** (595-622 per year; R2 of log density / MdAPE %):

| year | v5.4 | v5.4 + nby | v5.6 | v5.6 + nby |
|---|---|---|---|---|
| 1910 | 0.822 / 30.4 | **0.861 / 27.6** | 0.774 / 32.7 | 0.813 / 30.5 |
| 1940 | 0.858 / 31.1 | **0.886 / 25.3** | 0.830 / 31.0 | 0.866 / 26.6 |
| 1960 | 0.861 / 30.5 | **0.898 / 27.7** | 0.823 / 33.9 | 0.869 / 29.5 |
| 1980 | 0.861 / 29.6 | **0.908 / 26.4** | 0.755 / 33.2 | 0.858 / 29.4 |
| 2010 | 0.878 / 28.4 | **0.917 / 25.0** | 0.522 / 32.7 | 0.600 / 30.2 |

Labelled, kept t070 TEST counties: v5.4 + nby 0.875 / 0.894 / 0.914 / 0.927 / 0.930 vs v5.6 + nby 0.872 / 0.898 / 0.917 /
0.924 / 0.932 (tie); excluded t070 TEST counties: v5.4 + nby 0.797 / 0.825 / 0.809 / 0.814 / 0.833 vs v5.4 0.727-0.742,
v5.6 + nby 0.628-0.740 and -0.388 in 2010. County CV RMSE (own CV sets, not comparable across filter / no filter):
v5.4 -> v5.4 + nby 0.566 -> 0.506, 0.572 -> 0.486, 0.600 -> 0.505, 0.603 -> 0.495, 0.626 -> 0.506 (10-21 %); nby
permutation rank 2 in every year.

Tract MdAPE (%):

| year | set | v5.4 | v5.4 + nby | v5.6 | v5.6 + nby | AW |
|---|---|---|---|---|---|---|
| 1910 | all | 53.2 | 51.8 | 53.1 | **50.5** | 82.9 |
| 1940 | all | 42.6 | **40.1** | 42.2 | 40.4 | 86.9 |
| 1960 | all | 37.9 | **34.0** | 36.0 | 34.4 | 82.7 |
| 1980 | all | 32.3 | 26.9 | **26.8** | 27.6 | 79.9 |
| 2010 | all | 26.6 | 24.9 | **23.8** | 24.7 | 74.5 |
| 1980 | kept t070 | 30.9 | 25.8 | **25.5** | 26.3 | 79.1 |
| 1980 | excluded t070 | 78.6 | **59.6** | 79.3 | 69.1 | 91.4 |
| 2010 | kept t070 | 25.0 | 23.9 | **22.4** | 23.4 | 74.6 |
| 2010 | excluded t070 | 55.7 | **37.4** | 51.2 | 49.4 | 73.1 |

- v5.4 + nby is the best on all TEST counties in every year, and on kept counties it ties v5.6 + nby: the filter is not
  needed for the county model once nby is in. Excluded counties gain most (1980 tract 79.3 -> 59.6 vs v5.6).
- Tracts: best or within 0.4 pp of the best in 1910-1980; 2010 +1.1 pp vs v5.6 (kept counties 23.9 vs 22.4).
- People on BUI = 0 cells with NobuiltYear > 0: v5.4 + nby 2010 7.9 % of all people (v5.6 1.5 %); 79 % of the BUI = 0
  people go to such cells (v5.6 29 %). City gap blocks barely move (Denver 1980 61 blocks vs v5.6 64).
- Diagnosis: 22.2 M of 26.2 M built cells have NobuiltYear > 0, 14.1 M of them with no dated record (NobuiltYear only,
  BUPR_2015 = 0, FBUY none). Cells with both: FBUY median 1970, 26 % <= 1940; cells without undated records: median
  1976, 22 % <= 1940. County Spearman(ratio_A_nby, BUPR_1940 / BUPR_2015) = 0.021. -> At most a slight lean to older
  stock; the age of the undated records themselves cannot be read from HISDAC. Not a reason for nby_age.
- Not decided (user): v5.4 + nby (no filter) vs v5.6 for the next base; if chosen, run it for all 13 years.
  -> Decided 2026-11-04 (user): v5.7 = v5.4 + nby, the next base; all 13 years ("v5.7 all years").

## v5.7 all years (request 2026-11-04, `docs/handoff/v57_all_years_request.md`; runbook section 21)

v5.7 (`Dasy_CONUS_RF_v3_all_nby` = v5.4, no filter, + nby) is the next base version (user, 2026-11-04: best on all TEST
counties every year). Its five years (1910 / 1940 / 1960 / 1980 / 2010) get the other eight census years, as v5.6 did
("v5.6 all years"). Reporting rule (open_items): county numbers on all TEST counties; kept / excluded t070 labelled.

| Topic | Decision |
|---|---|
| Eras | `configs/conus_rf_v3_all_nby.yaml`: 13 eras 1900-2020 = v5.4's era of the year + nby (1900-1930 without Land_Use, as v5.4; 2020 = NHGIS 2020 on the 2010 polygons, as v5.4's Y2020). The five eras run before are byte for byte as run (`tests/test_v57all.py`). Split, folds, statuses, water mask, search space, 60 candidates, no `exclude_counties` unchanged |
| Run | `bash sbatch/submit_conus.sh v57all`, one submit: features / train / predict `--years 1900 1920 1930 1950 1970 1990 2000 2020` (the old eras and the other years' rows of `cv_summary.csv` / `water_mask_by_year.csv` / `reallocation_qa.csv` stay) -> tract validation of every tract year 1910-2020 (gap counties from v5.6, `--gap-version`, as nobuilt / v54nby) -> summaries; meeting maps after predict and external evaluate after validate, side by side |
| Kept years | Before submitting, `src/dasymetric/kept_years_check.py snapshot` records for the five years: sha256 of the era's `metrics.json` / `county_features.csv` (scratch) and every `*.json` / `*.csv` of `results/dasymetric/.../Y<year>/`, size + mtime of the model `*.joblib` and `pop_<year>.tif`, the year's rows of the three QA / summary CSVs (scratch), `tract_errors_<year>.csv` and the year's `metrics_by_year.csv` rows (canonical CSV form: an added column or int -> float is not a change) -> `logs/conus_v57all_kept_years.json`; the job `kept_years_check` (after validate) prints `MATCH` / `DIFFERS` per item and `KEPT YEARS OK` (exit 1 on a difference; nothing waits for it) |
| County numbers | `metrics_over_time.all_test_predictions`: every TEST county of the split = `test_predictions.csv` + the TEST part of `excluded_predictions.csv` (the definition of `v54_nby_compare.py`; v5.7 / v5.4 have no excluded file, so all TEST = their TEST). `compare_models.py` adds `test_all_n / _r2 / _mdape / _mape` (main county columns) and, with `--exclusions`, `test_kept_t070_*` / `test_excluded_t070_*`; `test_r2` stays the model's own reported TEST (v5.6: kept only). `metrics_over_time.py` adds the sets `test_all`, `test_kept_t070`, `test_excluded_t070` (the figure's county line = all TEST) and takes several `--compare-with` versions (dotted, dash-dot) |
| Stop rule | `--check-against results/validation/conus/nobuilt/v54_nby_comparison.csv` in both summaries: the county (all / kept / excluded TEST: MdAPE, MAPE, R2) and all-tracts MdAPE of v5.4 / v5.6 / v5.7 in the five shared years must equal that table (1e-9), else stop before writing (v5.7 1980: all-TEST R2 0.908, tract MdAPE 26.9 %). Checked locally on the tracked files 2026-11-04 (`test_real_numbers`) |
| Summaries | `results/validation/conus/Dasy_CONUS_RF_v3_all_nby/`: `summary_by_year.csv` + `mdape_by_year.png` (`compare_models.py --versions v5.7 v5.4 v5.6 --exclusions .../excluded_counties_t070.csv`), `county_metrics_by_year.csv`, `fixed_tract_metrics.csv`, `fixed_tract_counties.csv`, `mdape_over_time.png` (`metrics_over_time.py --compare-with v5.4 v5.6 --exclusions ...`; fixed sets from 1910 / 1920 / 1940 / 1960) |
| Meeting maps v5.7 | `external_city_meeting.py --version Dasy_CONUS_RF_v3_all_nby --version-label v5.7 --base-dir .../city_maps_meeting` (env `MEET_VERSION` / `MEET_LABEL` / `MEET_OUT` of `sbatch/external_city_meeting.sh`): same cities / years / boxes / fixed scatter range / gap rule; mask and gap blocks = v5.7's cells; gap column `pop_v57` -> `results/validation/conus/external/city_maps_meeting_v57/`. v5.6 computed again without figures: its summary and gap rows must equal `city_maps_meeting/` (every row, else stop); `meeting_summary_v56_v57.csv` = both side by side (city, year, table summary / gap, item (`model` = the version), measure, v5.6, v5.7, diff). `city_maps_meeting/` is not written |
| External v5.7 | `external_compare.py evaluate --reference v5.7 --compare-versions v5.6 v5.4` (CLI overrides of the config, evaluate only; the 2026-10-30 sums of v5.6's tracts reused, `--strict-sums`; v5.7's evaluated tracts must be the same set, else stop) `--check-with external_comparison_v56.csv` (shared rows: n_tracts / MdAPE / MAPE equal, else stop) -> `external_comparison_v57.csv` + `external_mdape_by_year_v57.png` (env `EXT_TAG=v57`); the v56 files stay. Needs v5.7's tract errors, so it runs after validate (not right after predict) |
| Tests | `tests/test_v57all.py` (config; `--years` + snapshot on the synthetic pipeline, DIFFERS cases; all-TEST / kept / excluded by hand in both summaries, `--check-against`; the tracked numbers), `tests/test_external_city_meeting.py` `test_version_option`, `tests/test_external_compare.py` (overrides + `--check-with`) |

## v5.7 with nby_age instead of nby (request 2026-11-18, `docs/handoff/v57_nbya_request.md`; runbook section 22)

Stefan 2026-11-17 item 1 (`docs/open_items.md`): do not give every year the same NobuiltYear count; scale it to the
year by the county's growth of dated records (BUPR). That is the `nby_age` feature of the NobuiltYear test
(`common.nby_age_setup`: NobuiltYear x f_c(year), f_c = 2010-county sum of BUPR_year / BUPR_2015, clipped 0-1, 1 where
BUPR_2015 = 0), which on v5.6 (with the filter) was worse than nby (tract 1980 28.8 vs 27.6 %, all-TEST county R2 1980
0.770 vs 0.858). Now on v5.7 (no filter), one change. Code written 2026-11-18, not run (`bash sbatch/submit_conus.sh
v57nbya`).

| Topic | Decision |
|---|---|
| Model | `configs/conus_rf_v3_all_nbya.yaml` (`Dasy_CONUS_RF_v3_all_nbya`): v5.7's eras of 1910 / 1940 / 1960 / 1980 / 2010 with `nby` -> `nby_age` (same list position; feature group `Undated records: [nby_age]`), the `nby_age:` block of `conus_rf_v3_u070_nbya.yaml` (`bupr_ref` = `county_record_uncertainty.csv`, reference year 2015). Split, folds, statuses, water mask, strips, search space, 60 candidates as v5.7; no `exclude_counties`; `compare_with` v5.7. Tract validation with v5.6's gap counties (`--gap-version`, as before) |
| Config check | `v57_nbya_compare.py config` (pre-check on the login node, `tests/test_v57nbya.py`): eras = v5.7's with nby -> nby_age, every other setting = v5.7's, nby_age block = the NobuiltYear test's; `CONFIG OK` or nothing is submitted |
| Factor check | Job `v57_nbya_factors` between features and train (`v57_nbya_compare.py factors`): per year the new `nby_age_factor.csv` against `Dasy_CONUS_RF_v3_u070_nbya`'s (tracked results copy): common counties' factors equal (<= 1e-12; a different county set is logged, a different factor stops); the new `county_features.csv` against v5.7's: same counties, every other column equal, nby_age = nby x factor (rtol 1e-6). `FACTORS OK` or exit 1 (train never starts) -> `v57_nbya_factor_check.csv` |
| f_c summary | Per version and year: counties, f_c 10 / 50 / 90 % quantiles, mean, counties with f_c < 0.05 / < 0.10, clipped to 1, BUPR_2015 = 0, and `nby_kept_share` = sum nby x area x f_c / sum nby x area over v5.7's county-feature rows (the share of v5.7's undated records nby_age keeps) -> `v57_nbya_factor_summary.csv` + log. From the NobuiltYear test's factors (same as expected here): median f_c 1910 0.045 (1,527 of 2,940 counties < 0.05), 1940 0.17, 1960 0.34, 1980 0.62, 2010 0.98; `nby_kept_share` 0.13 / 0.23 / 0.38 / 0.59 / 0.97; 99-106 counties with BUPR_2015 = 0 (f_c = 1), none clipped |
| Comparison | `src/validation/v57_nbya_compare.py compare` (`sbatch/v57_nbya_compare.sh compare`), the definitions of `v54_nby_compare.py` (its `county_rows`, now with a `rank_features` argument; default unchanged): v5.4, v5.6, v5.7, v5.7 + nby_age and, as a reference column, v5.6 + nby_age on the same years, tracts, TEST counties and cells. County before allocation: MdAPE / MAPE / R2 on ALL TEST counties (main), kept / excluded t070 labelled; CV RMSE / R2 by CV set (v5.7 and the new version share one: directly comparable); tract MdAPE (all, kept / excluded t070, gap / no-gap, four density classes, areal weighting), `d_mdape` vs v5.7; people on BUI = 0 cells and of those on NobuiltYear > 0; city gap blocks (Boston / Denver / Chicago, 1980 / 2010); ranks of nby / nby_age |
| Stop rule | Before writing: v5.4 / v5.6 / v5.7 rows (county, tract, cells, city_gap) = `v54_nby_comparison.csv`, `v54_nby_cells.csv`, `v54_nby_city_gaps.csv`; v5.6 + nby_age rows = `nobuilt_comparison.csv` (tracts; county: its TEST = our `test_kept_t070`, CV, nby_age ranks), `nobuilt_cells.csv`, `nobuilt_city_gaps.csv` (1e-9; a missing / extra row also stops). Checked locally on the tracked files 2026-11-18: 225 + 45 + 5 rows MATCH (v5.7 1980 all-TEST R2 0.908, v5.6 + nby_age 0.770) |
| Selection | Fixed before the results: county CV RMSE only, on v5.7's CV counties (`folds.csv` equal, else stop) -> `v57_nbya_cv_rule.csv` + a `RULE` log line (years where the new version is lower, mean change). The user decides; tracts reported, not used for tuning |
| Output | `results/validation/conus/nobuilt/v57_nbya_{comparison,cells,city_gaps,feature_ranks,factor_summary,factor_check,cv_rule}.csv`; `nobuilt_*` / `v54_nby_*` read only |
| Tests | `tests/test_v57nbya.py`: config + mutations; factor check (summary by hand, a changed factor / feature / nby_age stops); compare on a synthetic world whose earlier tables are written by `v54_nby_compare.py` / `nobuilt_compare.py` themselves (all-TEST metrics, d_mdape, ranks, CV rule by hand; changed rows / other folds stop); the tracked numbers |

## PLURAL on v5.7 (request 2026-11-19, `docs/handoff/v57_plural_density_request.md` part A; runbook section 23)

Stefan 2026-11-17 item 2 (`docs/open_items.md`): PLURAL may compensate where records are missing (spread people where
there is no record, damp over-allocation), and may work better in a model that has NobuiltYear. The six variants of
the v5.6 test ("PLURAL grid test") again, on v5.7 (item 1 kept v5.7). Code written 2026-11-19, not run (`bash
sbatch/submit_conus.sh v57plural`).

| Topic | Decision |
|---|---|
| Models | `configs/conus_rf_v3_all_nby_{plc,plcc,pq3,pq5,pe3,pe5}.yaml` (`Dasy_CONUS_RF_v3_all_nby_<variant>`): v5.7's eras of 1940 / 1980 / 2010 (the PLURAL grid's years) + `plural` appended, feature group `PLURAL: [plural]`; the `plural:` block of `conus_rf_v3_u070_<variant>.yaml` (plc = PLURAL bilinear, plcc = PLURALC cubic, continuous; pq3 / pq5 = 3 / 5 classes by quantile breaks of the year's study cells; pe3 / pe5 = equal breaks). Split, folds, statuses, water mask, strips, search space, 60 candidates as v5.7; no `exclude_counties`; `compare_with` v5.7. Cutout layers PLURAL / PLURALC exist since the v5.6 test (not made again; the pre-check only looks for them). Tract validation with v5.6's gap counties (`--gap-version`, as before) |
| Config check | `v57_plural_compare.py config` (login-node pre-check, `tests/test_v57plural.py`): eras = v5.7's + plural, plural block = the v5.6 test's, every other setting = v5.7's; `CONFIG OK` or nothing is submitted |
| Features check | Job `v57_plural_features` after the six features jobs, before train (`v57_plural_compare.py features`): per variant and year the new `county_features.csv` (results copy) = v5.7's (same counties, every v5.7 column equal, rtol 1e-12) + one column `plural`; `plural` = the v5.6 test's county plural on the common counties (rtol 1e-9; a different county set is logged); classed variants: `plural_breaks.csv` = the v5.6 test's (layer, breaks, classes, study cells, breaks, class shares; <= 1e-12). Same cutout + same study cells (exclude_counties does not change the features) = same breaks. `FEATURES OK` or exit 1 (train never starts) -> `plural_v57_features_check.csv`. (The request called it a pre-check; the breaks exist only after the features job, so it runs as the job between features and train, as the nby_age factor check) |
| Comparison | `src/validation/v57_plural_compare.py compare` (`sbatch/v57_plural_compare.sh compare`), the definitions of `v54_nby_compare.county_rows` / `plural_compare.tract_rows` / `nobuilt_compare.cell_sums`: v5.7 + the six variants; reference columns v5.6 and v5.6 + the six (earlier results, recomputed). County before allocation: R2 / MdAPE / MAPE on ALL TEST counties (main), kept / excluded t070 labelled; CV RMSE / R2 by CV set (v5.7 and its variants share one: directly comparable; v5.6's set is another). Tract MdAPE / MAPE: all, kept / excluded t070, no_gap / gap, four density classes, areal weighting; `d_mdape` vs v5.7 and `d_mdape_own` vs the version's own base (v5.7 or v5.6). Cells: people on BUI = 0 cells and of those on NobuiltYear > 0 cells (Stefan's compensation question: does plural move people onto or off cells without a dated record?); a v5.6 + plural prediction purged from scratch only drops its cell rows (logged). Ranks of plural / nby (permutation, mean |SHAP|). No figure |
| Stop rule | Before writing: v5.6 / v5.7 / areal weighting rows (county, tract, cells) = `nobuilt/v54_nby_comparison.csv`, `v54_nby_cells.csv`; v5.6 and v5.6 + plural rows = `plural_grid/plural_comparison.csv` (tracts; county: its TEST = our `test_kept_t070`, MdAPE / MAPE / test R2, CV, plural ranks) (1e-9; a missing / extra row also stops). Checked locally on the tracked files 2026-11-19: 99 + 216 + 21 rows MATCH (v5.7 1980 all-TEST R2 0.908 on 622 counties) |
| Selection | Fixed 2026-11-19 before the results: per variant the number of years (of 3) with a county CV RMSE below v5.7's (`folds.csv` equal, else stop) and the mean change (absolute, relative) -> `plural_v57_cv_rule.csv` + `RULE` log lines. Not by tracts: the v5.6 test's "best classed variant" tract rule only picked the county maps and is not used here. The user decides; the version for items 3 / 4 follows |
| Output | `results/validation/conus/plural_grid_v57/plural_v57_{comparison,cells,feature_ranks,cv_rule,features_check}.csv`; `plural_grid/` and `nobuilt/` read only |
| Tests | `tests/test_v57plural.py`: six configs + mutations, exit codes; features check on synthetic files (a changed v5.7 column, plural value, break or study cells stops); compare on a synthetic world whose earlier tables are written by `v54_nby_compare.py` / `plural_compare.py` themselves (all-TEST metrics, d_mdape / d_mdape_own, ranks, cells, CV rule by hand; changed / missing rows and other folds stop); the tracked numbers |

## PLURAL on v5.7: result (26 jobs, run 2026-11-18 MT, commit 0396102)

All jobs COMPLETED; FEATURES OK (plural / breaks = the v5.6 test's); v5.6 / v5.7 / v5.6 + plural rows matched.

| variant | county CV RMSE vs v5.7 (1940 / 1980 / 2010) | all-TEST county R2 1980 / 2010 | tract MdAPE all 1940 / 1980 / 2010 | people on BUI = 0 cells 1980 / 2010 |
|---|---|---|---|---|
| v5.7 | 0.486 / 0.495 / 0.506 | 0.908 / 0.917 | **40.1** / **26.9** / **24.9** | 14.3 / 10.0 % |
| plc (bilinear) | -2.7 / -4.4 / -4.4 % | 0.909 / 0.920 | 40.9 / 33.0 / 27.9 | 17.5 / 12.5 % |
| plcc (cubic) | -2.7 / -4.4 / -4.3 % | 0.913 / 0.920 | 41.3 / 30.7 / 27.8 | 19.2 / 12.6 % |
| pq3 | -4.0 / -3.6 / -4.3 % | 0.911 / 0.923 | 41.0 / 29.1 / 27.3 | 16.4 / 12.7 % |
| pq5 | -5.0 / -4.5 / -4.7 % | 0.916 / 0.924 | 41.7 / 31.1 / 27.5 | 20.9 / 13.4 % |
| pe3 | -0.6 / -4.7 / -4.9 % | 0.912 / 0.923 | **39.9** / 31.3 / 30.9 | 15.7 / 11.2 % |
| pe5 | -6.3 / -3.2 / -3.1 % | 0.912 / 0.921 | 41.8 / 30.2 / 29.4 | 16.6 / 12.3 % |

- County CV (the fixed rule): every variant beats v5.7 in all 3 years (mean -3.4 to -4.8 %, best pq5); all-TEST county
  R2 a little higher too.
- Tracts: every variant worse in 1980 / 2010 (+2.2 to +6.1 pp; kept and excluded counties alike), worst in rural tracts
  (1980 tracts < 50 per km2: 30.2 % -> 51-53 % for plc / pq5). 1940 about equal.
- Stefan's compensation idea: PLURAL moves more people onto cells without buildings (2010: 10.0 % -> 11.2-13.4 %), not
  fewer; the BUI = 0 / NobuiltYear > 0 part stays about the same. Same pattern as on v5.6.
- Conflict: the county rule says PLURAL, the tracts (the product's within-county pattern; county totals are fixed by the
  census in the output) say no. Not decided (user). Note: county CV judges the county prediction, which the output does
  not use directly (mass preserved), so a county gain need not show in the map.

## City boxes by density class (request 2026-11-19, `docs/handoff/v57_plural_density_request.md` part B; runbook section 24)

Stefan 2026-11-17 item 4: the meeting boxes compare whole 40 x 40 km boxes only; split them into rural / peri-urban /
urban, above all to see how close we are to GHS-POP / WorldPop in rural areas. Code + tests only (2026-11-19); run
later for the version chosen after item 2 (`bash sbatch/submit_conus.sh citydensity [VERSION LABEL]`).

| Topic | Decision |
|---|---|
| Boxes / blocks | As `external_city_meeting.py` (its functions): Boston / Denver / Chicago, 40 x 40 km, products moved to our 250 m cells (population kept), mask = cells with a prediction of the version, 1 km blocks (4 x 4 cells) fully inside the mask (= the Spearman blocks); 2010 GHS-POP + WorldPop, 1980 GHS-POP |
| Classes | Fixed 2026-11-19 before any result (`city_density:` block of `configs/external_grids.yaml`): block density of GHS-POP of the same year, rural < 100, peri_urban 100 - 1,000, urban >= 1,000 people per km2; on a break = the upper class (100 -> peri_urban, 1,000 -> urban). WorldPop on the GHS-POP classes (the same blocks). Check basis: the same breaks on our version's block density (`basis = version`), since product-only classes can lean towards the product |
| Numbers | Per city x year x product x basis x class (+ `all`): blocks, Spearman (NaN below 3 blocks), people ours / product and their ratio, block ratio ours / product (blocks with product > 0) 10 / 50 / 90 %, blocks with ours 0 / product 0 / both 0, share of the not-both-0 blocks with ours > 4 x product (above; product 0 and ours > 0 included) / ours < product / 4 (below; ours 0 included) |
| Check | The classes add up to `all` (blocks, people); `all` = the meeting maps of the same version: Spearman / blocks / people in the box per product and blocks / people of the version = `city_maps_meeting_v57/meeting_summary_v56_v57.csv`, column `v5.7` (another version: its own side-by-side table via `DENS_CHECK_WITH`, or `none` = not checked, logged). A difference stops before writing |
| Figure | Per city and year one PNG (one size): class map (blocks by GHS-POP class, grey = outside the mask) + text panel; per product row three class scatter plots on the fixed meeting axes (0.01 - 30,000 per km2, zero band, edge triangles) with 1:1 and x4 / / 4 lines; 1980 keeps an empty WorldPop row |
| Version | `--version` / `--version-label`, default v5.7 (`Dasy_CONUS_RF_v3_all_nby`) -> `results/validation/conus/external/city_density_classes_<label>/` (`density_class_summary.csv` + PNGs); the meeting map folders are not touched |
| Tests | `tests/test_external_city_density.py`: class split on the breaks and the metrics by hand; end to end on the synthetic city world of the meeting test (meeting maps of a v5.7 first): class rows by hand (blocks, people, scipy Spearman), classes add up, `all` = the meeting numbers, one PNG size, a changed meeting number stops with nothing written, a missing label column stops, `--check`; the real config block |

### Run request 2026-11-19: v5.7 + v5.7 pq5, cell types (`docs/handoff/city_density_run_request.md`; runbook section 24)

Background ("PLURAL on v5.7: result"): PLURAL improves county CV but worsens tracts, and its extra people go mostly to
BUI = 0 cells without any HISDAC record. Cells without a record can still hold buildings / people (also uncertain), so
the city boxes count how many people GHS-POP / WorldPop (block-level census input; a reference, not truth) put on
such cells, next to v5.7 and v5.7 + PLURAL pq5 (the variant with the best county CV). Same job as item 4. Code
2026-11-19, not run.

| Topic | Decision |
|---|---|
| Versions | One run: v5.7 (`Dasy_CONUS_RF_v3_all_nby`, label v5.7, main: figures, whole-box check as above) + `--extra-version Dasy_CONUS_RF_v3_all_nby_pq5=v5.7_pq5` (1980 / 2010 = the PLURAL years with GHS-POP; on the main version's grid, else stop). The extra version's class rows (column `version`) use its own mask; its whole box is NOT checked (no earlier numbers; logged). Output stays `city_density_classes_v57/` |
| Cell types | The 250 m cells of the full 1 km blocks inside v5.7's mask (= the class blocks; cells of partial blocks left out so that classes add up to the box): `bui_gt0` (BUI of the year > 0), `bui0_nobuilt_gt0` (BUI = 0, NobuiltYear > 0: undated records only), `bui0_no_record` (BUI = 0, NobuiltYear = 0). BUI = cutout `layers/BUI/{YEAR}_BUI.tif`; NobuiltYear = the meeting maps' source (cutout `layers/NobuiltYear/`, else `$HISDAC_DIR/FBUY/NobuiltYear.tif`; the meeting v5.7 run used HISDAC), else the cutout `NOBUILT/NOBUILT.tif`, read the same way (nodata = 0). Class of a cell = GHS-POP class of its block |
| Numbers | `cell_type_shares.csv`: city, year, class (rural / peri_urban / urban / all), cell_type, n_cells, `share_<p>` = people of p on the cells / p's people on all these cells of the box, then `share_class_<p>` (within the class), `pop_<p>`; p = ghs_pop, worldpop (2010; NaN in 1980), v57, v57pq5. pq5 people outside v5.7's mask are left out (logged if any) |
| Checks | The three types of `all` add up to 1 per product; the classes add up to `all`; cells of a class = 16 x its blocks; v5.7's meeting gap / dense_not_gap blocks recomputed: their cells and cell shares (BUI > 0, undated only, no record) = `city_maps_meeting_v57/gap_blocks.csv` (checks the BUI / NobuiltYear reads). A difference stops before writing |
| Figure | The class figures for v5.7 only (unchanged) + per city and year `<city>_<year>_cell_types.png` (one size): panels whole box / rural / peri-urban / urban, one stacked bar per GHS-POP / WorldPop / v5.7 / v5.7_pq5 = the three type shares within the class (same 0-100 % axis), the class's share of the box people above the bar; 1980 keeps an empty WorldPop slot |
| Tests | `tests/test_external_city_density.py`: `test_cell_types` (split and shares by hand); end to end with a synthetic pq5 (its class rows, cell types and shares by hand for both versions and the products, sums, a changed gap share stops, `--no-check-with`, one bar PNG size) |

## DEGURBA boxes (request 2026-11-21, `docs/handoff/rural_boxes_request.md`; runbook section 26)

Background ("City boxes by density class: result"): the three city boxes hold only metro fringe as "rural", and the
100 / 1,000 breaks had no basis. User decision 2026-11-21: classes by the EU / UN Degree of Urbanisation (DEGURBA), and
new real rural / peri-urban boxes chosen by the same standard. Code + tests 2026-11-21, not run (`bash
sbatch/submit_conus.sh degurbaboxes`). Earlier `city_density_classes_v57/` kept unchanged.

| Topic | Decision |
|---|---|
| Data | GHS-SMOD R2023A V2-0, 1 km Mollweide, 1980 / 2010 (`docs/data_sources.md`; `PRODUCTS=ghs_smod bash sbatch/external_download.sh`, login node, size + sha256). Class codes from the config's table (30 / 23-21 / 13-11 / 10), printed from the Data Package at download; the run logs the codes in every box and stops on an unknown one |
| Cells / blocks | A 250 m cell = the SMOD cell its centre falls in (pyproj to Mollweide, floor index: nearest); a 1 km block (4 x 4 cells, the meeting blocks: fully inside the v5.7 mask) = its most frequent code, a tie -> the higher (more urban) code |
| Scheme A (main) | urban = 30, peri_urban = 21-23, rural = 11-13; water (10) / nodata -> class `excluded` (rows kept so the classes add up to `all`); SMOD of the same year (1980 / 2010) |
| Scheme B (check) | The stage I rules on v5.7's block people of the year: urban centre = 4-connected blocks >= 1,500 per km2 with >= 50,000 people; urban cluster = 8-connected blocks >= 300 per km2 with >= 5,000 people, minus the centres; rest rural. Order: centres (density / 4-connectivity / 50,000), then gap filling, then edge smoothing (request addendum 2026-11-21; the DEGURBA manual as implemented by the R package flexurba, `DoU_classify_grid_urban_centres` defaults): a group of non-centre blocks (8-connected, so a diagonal leak to the outside is not enclosed; a group at the window edge is not enclosed) whose 8-neighbours all belong to one centre and with < 15 km2 (< 15 blocks) joins it; then a block with >= 5 of its 8 neighbours in one centre joins it, repeated until none is added. The built-up share condition (>= 20 / 50 %) is not used (no GHS-BUILT); logged (`RULE B`; per box `gap blocks filled`, `blocks added by smoothing (passes)`). (First version f5a1889: four-side holes only, no smoothing; replaced before any run.) Computed on the box + 20 km on every side (masked cells = 0 people, outside the raster = 0), then cut to the box |
| Box choice (fixed 2026-11-21 before any result) | `degurba_boxes.py select`, once: 2010 counties (`counties_2010.gpkg`, train_status ok / filled_nhgis) with their SMOD 2010 cells (cell centre in the polygon, SMOD grid); rural = no 21-23 / 30 cell, peri_urban = a 21-23 cell and no 30 cell; a county without a land cell (11-30) is no candidate. Per Census region (state FIPS lists in the config; 48 states + DC) and type the candidate with the median 2010 density (pop / area_km2; sorted by density then GISJOIN; even count -> lower middle; same density -> smaller GISJOIN); refused -> next by \|density - median\| (tie -> lower density, then GISJOIN). Refused: centre < 50 km from a city box centre or an earlier chosen box (order: Northeast, Midwest, South, West; rural before peri_urban), or > 0.1 % of the box outside the union of the 2010 counties (= outside CONUS). Box = 40 x 40 km around the polygon centroid (ESRI:102039) snapped to our grid, as the city boxes |
| Recorded | Written into `rural_boxes.boxes` of `configs/external_grids.yaml` (centre x / y, county, state, density, box_type) + `boxes_selected.csv` (candidates, order, SMOD code shares in the box, v5.7 people 1980 / 2010, share of box cells outside the mask). Later runs read them; `select` refuses while they are filled. Commit both after the select job |
| Numbers | 8 new + Boston / Denver / Chicago; v5.7 (main) + v5.7 pq5 (on v5.7's blocks; people outside v5.7's mask left out, logged); 1980 GHS-POP, 2010 GHS-POP + WorldPop. Per box x year x scheme x version x product x class (+ all): `class_metrics` of `external_city_density.py`; pooled rows per box_type (`all_city` / `all_peri_urban` / `all_rural`: blocks of the boxes together). Cell types (BUI > 0 / BUI = 0 and NobuiltYear > 0 / no record) per class and scheme, per box and pooled. `totals_side_by_side.csv`: our / product people per A class, per B class, over all full blocks and over the whole box (`SUMMARY totals` in the log) |
| Checks | Classes add up to all; cell-type shares of a box add up to 1, classes to all, cells = 16 x blocks; city boxes: v5.7 whole-box blocks / people / Spearman = `city_maps_meeting_v57/meeting_summary_v56_v57.csv`. A difference stops before writing |
| Figures | New boxes: `<box>_<year>.png` in the meeting-map form (v5.7 \| GHS-POP \| WorldPop, shared log colour scale, scale bar, grey mask, fixed scatter axes; no gap blocks; text panel with A / B block counts); every box: `<box>_<year>_cell_types.png` (scheme A classes) |
| Output | `results/validation/conus/external/degurba_boxes_v57/`: `density_class_summary.csv`, `cell_type_shares.csv`, `totals_side_by_side.csv`, `box_classes.csv`, `boxes_selected.csv`, PNGs |
| Tests | `tests/test_degurba_boxes.py`: SMOD code per cell (aligned, shifted, Mollweide) and block majority with ties by hand; scheme B by hand (4- / 8-connectivity, 50,000 / 5,000, gaps: 14 blocks filled / 15 not, open to the edge / diagonal leak / two centres not filled, 5-of-8 smoothing repeated (a block added only in pass 2), margin keeps a centre at the box edge, margin 0 cuts it); candidate order (median, even, tie); select on synthetic counties (no_value / no land cell left out, 50 km from a city and a chosen box, box outside the counties, numbers in the box by hand, config written once, unknown code stops); run end to end on the meeting test's city world (A / B rows by hand, pooled rows, totals, cell types, city check stops on a change, PNGs); the real config. `test_external_city_density.py` unchanged and passing |

## Unbuilt-cell overlap (request 2026-11-21, `docs/handoff/unbuilt_overlap_request.md`; runbook section 27)

Background ("DEGURBA boxes: result"): in the rural boxes v5.7 gives unbuilt cells (BUI = 0) the same people share as
GHS-POP (2010 20 % vs 20 %), but the same share need not be the same cells (user). Check at 250 m cells. No new data
or boxes: the 11 boxes of `rural_boxes` (config, not chosen again) and the cell values of `degurba_boxes.py run`
(`run_box`: products on our cells, mask, BUI / NobuiltYear reads unchanged). Code + tests 2026-11-21, not run (`bash
sbatch/submit_conus.sh unbuiltoverlap`).

| Topic | Decision |
|---|---|
| Cells | The 250 m cells of the full 1 km blocks (as the cell types: blocks fully inside the v5.7 mask); groups unbuilt = BUI of the year = 0 (= undated, NobuiltYear > 0, + no_record), undated, no_record, and built (BUI > 0) as the comparison. Subsets: `all` and `rural_A` (cells of the scheme A rural blocks only: in the city boxes = the metro fringe) |
| Pairs | (v5.7, GHS-POP), (pq5, GHS-POP), (v5.7, WorldPop), (pq5, WorldPop), and the reference (GHS-POP, WorldPop) = the two products' own agreement (`reference = True`); 1980 GHS-POP pairs only |
| Numbers | Per box and per box type (cells of its boxes pooled, not a mean of boxes): `overlap_dist` = sum min(a_i / A, b_i / B) (0-1; 1 = same cells, same shares), `overlap_amount` = sum min(a_i, b_i) / B (of the product's people in the group, the share we also put on the same cells), `overlap_random` = overlap_dist of an even spread of the group's people over its cells vs the product (the baseline), Spearman over all cells and over the cells not 0 in both, cells / cells not 0 per map / both, people of both maps |
| Checks | Group people (and cells) = the run's `cell_type_shares.csv` (scheme A, class all / rural, the group's cell types added; boxes and box types), overlaps within 0-1; a difference stops before writing |
| Output | `results/validation/conus/external/degurba_boxes_v57/unbuilt_overlap.csv` + `unbuilt_overlap.png` (box types, cells of all full blocks: panel per year x group, bar per pair = overlap_dist, dashed = random baseline); `SUMMARY box types` in the log. The run's tables are not rewritten |
| Tests | `tests/test_degurba_boxes.py`: `test_overlap_metrics` (all numbers by hand, a map with itself = 1, no shared cell = 0, the pairs); `test_run` runs `overlap` on the synthetic world: per group / subset / pair by hand for the rural box and the pooled city boxes (independent SMOD majority), the run's tables untouched, a changed `cell_type_shares.csv` sum stops |

## 1980 missed cells (request 2026-11-25, `docs/handoff/missed_cells_1980_request.md`; runbook section 28)

Background: Stefan 2026-11-25 (`docs/open_items.md` "Meeting with Stefan, 2026-11-25", next steps 1 + 2): cells
populated in GHS-POP 1980 but unbuilt in HISDAC (BUI_1980 = 0); where, how many people, what v5.7 gives them, and
whether PLURAL / remoteness picks them. Diagnosis only (no model, training or prediction change), 1980, CONUS. Code +
tests 2026-11-25, not run (`bash sbatch/submit_conus.sh missed1980` after the GHS-BUILT-S download).

| Topic | Decision |
|---|---|
| No threshold | "Missed cells" are not cut at GHS-POP > x: GHS-POP people on unbuilt cells are a continuous mass (shares of people, overlap, capture of people). The only classes are DEGURBA's (GHS-SMOD 1980) |
| Data | GHS-POP R2023A 1980, GHS-SMOD R2023A 1980 (had), GHS-BUILT-S R2023A 1980 (new, `docs/data_sources.md`; `PRODUCTS=ghs_built bash sbatch/external_download.sh`, login node, size + sha256), config block `missed_cells:` of `configs/external_grids.yaml` (GHS-BUILT is not a `products` entry: the tract comparison does not read it) |
| Cells | Mask = v5.7 `pop_1980.tif` not nodata (used 2010 counties after the water mask; `use_status` of `configs/conus_rf_v3_all_nby.yaml`, column `train` = train_status). GHS-POP and GHS-BUILT moved to our 250 m cells with `external_city_maps.to_grid` (k x k sub-points of 25 m, kept), CONUS in strips of `block_rows` (512) rows and column tiles of `tile_cols` (2048) cells; a cell's value does not depend on the strip / tile (test). GHS people outside the mask logged apart: used county cells outside the mask (water / masked), counties not used, outside every county (sea / outside CONUS) |
| Groups | built = BUI_1980 > 0; unbuilt = BUI = 0 = undated (NobuiltYear > 0) + no_record; BUI nodata counts unbuilt (as degurba_boxes; count logged). NobuiltYear from the same source as the DEGURBA boxes (`$HISDAC_DIR/FBUY/NobuiltYear.tif`) |
| Cell class | GHS-SMOD 1980 per cell centre (`degurba_boxes.smod_on_cells`), 1 km block majority (4 x 4 cells from the grid origin; tie -> more urban) = scheme A: urban 30 / peri_urban 21-23 / rural 11-13 / excluded (10, nodata); a cell takes its block's class. (The DEGURBA boxes' blocks start at the box corner; only the box check uses those, and it does not use classes) |
| County class | DEGURBA level 1 (2021 manual) on GHS-POP 1980 of the mask cells: >= 50 % on urban centre cells -> city; else >= 50 % on rural cells -> rural; else town_suburb; no GHS people -> no_ghs. Not the box-selection rule ("no cluster") |
| Maps | GHS-POP, v5.7 (main, mask), v5.7 + PLURAL pq5, v5.4; versions read on the v5.7 mask (their people outside it and mask cells without a value logged) |
| County table | `county_missed_1980.csv`: census 1980, class, cells per group, per map county people + unbuilt / undated / no_record shares (of the map's own county people), `gap` = GHS - v5.7 unbuilt share, GHS / census (GHS-POP 1980 is a back-cast: reference), GHS outside the mask, GHS-BUILT surface + its shares on unbuilt / undated / no_record cells, overlap v5.7 vs GHS-POP on the county's unbuilt cells (`degurba_boxes.overlap_metrics`: sum min of shares / of people, even-spread baseline, Spearman) |
| Summary | `by_class_1980.csv`: county class x cell class (+ all), cells pooled (not county means): people, unbuilt shares (GHS / v5.7 / pq5 / v5.4), GHS-BUILT unbuilt share, overlaps (v5.7, pq5 vs GHS-POP); on the cell-class `all` rows the county gap median / 10 % / 90 %. City counties' rural / peri_urban rows = metro fringe |
| Capture | `plural_capture_1980.csv`: unbuilt cells ranked by a score inside each county (allocation is within county); share of the GHS people on unbuilt cells held by the top k % of the cells (k = 1 / 2 / 5 / 10 / 20 / 50 %, k x n_c cells per county, a tie run at the boundary counted in part = expected value of a random tie order; NaN scores last), summed over the counties of a subset (all / city / town_suburb / rural); one CONUS-wide ranking for all. Scores: ghs (upper bound), plural_inv = 1 - PLURAL (bilinear cutout layer), v57, pq5, nobuilt, neg_d_* (only if the cutout has all five PLACEDIST 1980 layers; else logged, no new layer), random = k. Spearman with GHS-POP over the subset's unbuilt cells and the median of the per-county Spearman. Figure `capture_1980.png` (all + three county classes) |
| Map | `county_gap_1980.png`: CONUS counties by gap, diverging blue / white / red, 0 = white, range +/- the 98th percentile of \|gap\|, grey = no v5.7 prediction |
| Checks | v5.7 county sums = census 1980 (\|d\| / pop < 1e-6); for each of the 11 DEGURBA boxes the built / undated / no_record people of GHS-POP, v5.7 and pq5 (and cell counts) on its full-block cells = `degurba_boxes_v57/cell_type_shares.csv` (1980, A, all); GHS score >= every other at every k, random = k. A difference stops before writing |
| Output | `results/validation/conus/missed_cells_1980/` (3 CSV + 2 PNG); log `SUMMARY` tables (unbuilt shares and gap by county class, county x cell class, capture k = 5 / 10 / 20 %, Spearman). Numbers only; reading after the pull |
| Tests | `tests/test_missed_cells.py`: strips x tiles = whole window and mass kept; cell groups, block classes (tie, padding), 50 % rule at the bounds; capture / Spearman by hand and an independent loop, upper bound, random = k; end to end on the DEGURBA test world (county / class / capture rows by hand, box MATCH, strips = one strip, a changed box or census number stops); the real config |

### 1980 missed cells: result (job 36294511, 27 min, 17 GB; read 2026-11-25)

Checks passed: v5.7 county sums = census (3,106 counties), the 11 DEGURBA boxes = `cell_type_shares.csv` (99 sums),
the GHS upper bound >= every score. No PLACEDIST for 1980 in the cutout: PLURAL only. GHS-POP county totals / census:
median 0.95 (10-90 %: 0.79-1.18); GHS-POP 1980 is a modelled back-cast, so its cell pattern is a reference, not a count.

| People on HISDAC-unbuilt cells (BUI_1980 = 0), cells pooled | GHS-POP | v5.7 | v5.7 + PLURAL pq5 | v5.4 | GHS-BUILT surface |
|---|---|---|---|---|---|
| All counties | 29.3 % | 14.3 % | 20.9 % | 17.5 % | 37.0 % |
| of which undated cells (NobuiltYear > 0) | 23.4 % | 11.3 % | 9.4 % | | 28.8 % |
| of which no-record cells | 5.9 % | 3.0 % | 11.5 % | | 8.2 % |
| City counties (43) | 9.6 % | 2.0 % | 3.7 % | 2.1 % | 15.3 % |
| Town / suburb counties (563) | 29.1 % | 9.9 % | 16.9 % | 11.9 % | 30.7 % |
| Rural counties (2,500) | 43.7 % | 30.5 % | 40.0 % | 37.8 % | 50.8 % |
| Peri-urban cells (SMOD 21-23), any county | 27.5 % | 4.0 % | 4.7 % | 2.1 % | 22.0 % |
| Rural cells in city counties (metro fringe) | 39.9 % | 17.8 % | 42.4 % | 27.7 % | 51.9 % |

- The gap (GHS - v5.7 unbuilt share) is positive in 71 % of counties (median 0.079); its county pattern equals the
  GHS-BUILT one (Spearman 0.85 of the county gaps), so it is not only GHS-POP's own model. Red (GHS more): the East,
  South-east, Florida, California; blue (v5.7 more): the Plains, Mountain West and south Texas.
- Where: most of the missed people are on undated cells (records without a built year, so BUI_1980 = 0); v5.7 gives
  them half of GHS's share. The largest systematic gap is the peri-urban cells (27.5 % vs 4.0 %, 86 M GHS people),
  i.e. towns and suburbs everywhere, not only the three metro boxes.
- PLURAL raises the unbuilt share but on the wrong cells: pq5 adds people to no-record cells (11.5 % vs GHS 5.9 %) and
  not to undated cells (9.4 % vs 23.4 %).
- Capture (within county, share of GHS unbuilt people in the top 10 % of a county's unbuilt cells; random 10 %, GHS
  itself 84 %): v5.7 56 %, NobuiltYear 56 %, pq5 49 %, 1 - PLURAL 37 %; same order in every county class.
  County-median Spearman with GHS on unbuilt cells: NobuiltYear 0.44, v5.7 0.36, pq5 0.23, 1 - PLURAL 0.12. PLURAL
  does not locate the missed people within counties; NobuiltYear does best of the scores.

## Cap allocation 1980 (request 2026-11-25, `docs/handoff/cap_allocation_1980_request.md`; runbook section 29)

Background: "1980 missed cells: result" above: inside a county v5.7 splits people between built / undated / no-record
cells differently from GHS-POP (too few on undated cells near towns, too many on no-record cells in very rural areas).
Test: fix each county's people per cell group first (a cap), then spread each cap over the group's cells by a cell
score. 1980, CONUS, no new dasymetric training (one small cap model), scored on the 1980 tracts. Code + tests
2026-11-25, not run (`bash sbatch/submit_conus.sh cap1980`).

| Topic | Decision |
|---|---|
| Cells | = `missed_cells.py` (its strip reads, groups, SMOD classes, county class); the county table here must equal `county_missed_1980.csv`, else stop |
| Allocation | cell = P_c x s_cg x score_i / sum of the group's scores (P_c = census 1980); a group without cells: cap 0, the others scaled up; scores summing to 0: even inside the group (both counted in the log); county sums = P_c (rtol 1e-9), else stop |
| Caps | v57 (v5.7's own group shares, = `county_missed_1980.csv`), ghs (GHS-POP 1980 group shares; reference upper bound, unavailable before 1975; no GHS people -> v57 cap, counted), model, model_noplural |
| Cap model | two `RandomForestRegressor` (y1 = log(s_undated / s_built), y2 = log(s_no_record / s_built) of GHS-POP; a 0 share -> eps = 1e-4), fixed before any result: 500 trees, min_samples_leaf 5, max_features 0.5, random_state 42, no tuning; softmax back to three shares (a group without cells -> 0). Features: v5.7 county features 1980 (bui, bldg_size, mu_ratio, dist_built, res_share, rent_share, elev, slope, nby), plural (county mean of `Dasy_CONUS_RF_v3_all_nby_plc` Y1980), the county's cell shares per group (HISDAC). Nothing derived from GHS: the DEGURBA level 1 county class is not a feature (user 2026-11-25: it is built on the county's own GHS-POP, so it leaks the target, and there is no GHS before 1975 for the next steps); it only splits the result tables. A GHS-derived feature name stops the run (`cap_allocation.ghs_derived`). model_noplural = the same without plural |
| Out of fold | folds of `configs/conus_split.csv`: a train county is predicted by the models fit on the other four folds; TEST counties (and any county outside the split) by the models fit on all train counties; no county's own target is ever fit (test). Performance = county CV, not tracts: OOF / TEST RMSE of y1 / y2, share MAE per group (also of the v57 cap vs GHS), permutation importance on the held-out folds (10 repeats, RMSE increase) -> `cap_model_1980.csv` |
| Scores | v57 (v5.7 cell people), pq5, mixed (built / undated v57, no_record pq5), even, plural_inv (1 - PLURAL on the unbuilt groups, v57 on built; PLURAL nodata -> 0); 4 caps x 5 scores = 20 combinations |
| Identity check | cap v57 + score v57 = v5.7: every cell = v5.7 x P_c / (its v5.7 county sum) at rtol 1e-9, and within 1e-6 of v5.7 itself (the v5.7 county sums differ from the census by up to 6.8e-9, missed_cells log, so 1e-9 against the raw v5.7 cells cannot hold with P_c = census); its tract sums = `pop_model` of v5.7's `tract_errors_1980.csv` x the same county factor (rtol 1e-9); else stop |
| Tracts | `tract_validate.py` code (`read_tracts`, `tract_ids` - the rasterization, moved into a function, output unchanged - and `metrics`); the evaluated tracts and their parts = flag ok rows of v5.7's `tract_errors_1980.csv` (cells per tract checked). Per combination and part: MdAPE, MAPE (tracts >= 10 people), R2 log, RMSE, MAE, d_* vs v5.7; parts all, train / test, dens_*, kept / excluded t070, no_gap / gap (v5.6 gap counties, the file's column), city / town_suburb / rural. Tract counts and counties per part in the table and log (1980 tracts cover mostly metro areas). Reported only: no selection rule (selection by county CV; the user decides) |
| Diagnosis | `group_capture_1980.csv`: within-county capture (as missed_cells) of the GHS people on undated / no_record cells by v57, pq5, plural_inv, nobuilt (undated only), even (= k), GHS = upper bound, k = 5 / 10 / 20 %; `group_shares_1980.csv`: pooled group shares per combination and county class (fixed by the cap, not the score) + the county gap median (GHS - combination) |
| Output | `results/validation/conus/cap_allocation_1980/`: `cap_model_1980.csv`, `caps_1980.csv` (county x cap, the three shares + the model's y1 / y2 and pred_from), `group_shares_1980.csv`, `tract_metrics_1980.csv`, `tract_pop_1980.csv.gz` (one row per evaluated tract, every combination: one long table instead of 20 files), `group_capture_1980.csv`, `tract_mdape_1980.png`; no rasters |
| Resources | one job, 12 cores (45 GB), 3 h (estimate; `CAP_TASKS`, `CAP_TIME`) |
| Tests | `tests/test_cap_allocation.py`: allocation by hand (cap x score share, county sums, empty group rescaled, zero scores even), log ratios / softmax sum 1, OOF never sees a county's own target, no GHS-derived feature (a GHS-derived name stops), group capture = an independent loop; end to end on the missed-cells test world with `missed_cells` and `tract_validate` run first (county table = missed table, cap v57 + v57 = v5.7 cells and tract file, a combination's tracts / metrics by hand, a changed missed number / tract pop_model stops); the real config |

### Cap allocation 1980: result (job 36298987, 10 min, 23 GB; read 2026-11-26)

Checks passed: county table = `county_missed_1980.csv`; cap v57 + score v57 = v5.7 cells and its 1980 tract sums; every
combination keeps the census county sums; no county rescaled or spread evenly. Tracts: v5.7's 44,586 evaluated 1980
tracts in 1,772 counties (DEGURBA county class: city 11,939 tracts / 43 counties, town_suburb 24,279 / 541, rural 8,368 / 1,188).

| Tract MdAPE 1980 (%) | all | dens 0-50 | rural counties | town / suburb | city | gap counties | excluded t070 |
|---|---|---|---|---|---|---|---|
| v5.7 | **26.9** | **30.2** | **20.5** | **28.2** | 28.8 | 71.7 | 59.6 |
| cap v5.7, score pq5 | 27.8 | 35.1 | 22.9 | 29.4 | 28.3 | 69.6 | 58.1 |
| cap v5.7, score 1 - PLURAL (unbuilt groups) | 27.1 | 31.4 | 21.0 | 28.4 | 28.9 | 79.7 | 66.6 |
| cap GHS-POP, score v5.7 | 32.5 | 51.0 | 29.3 | 35.3 | 29.3 | **68.6** | **57.8** |
| cap model (OOF), score v5.7 | 32.5 | 52.3 | 29.7 | 34.8 | 29.5 | 72.2 | 60.6 |
| cap model without plural, score v5.7 | 32.5 | 52.3 | 29.7 | 34.8 | 29.5 | 72.3 | 60.9 |
| any cap, score even | 57-61 | 98-112 | 66-71 | 61-66 | 42-45 | 80-83 | 73-75 |

- Giving unbuilt cells GHS-POP's 1980 share makes tracts worse, even with GHS's own caps: +5.6 pp overall, +21 pp in
  the sparsest tracts, +9 pp in rural counties. Only the HISDAC-poor counties gain a little (gap counties -3.1 pp,
  excluded t070 -1.8 pp). In 1980 the census tracts side with v5.7's split between built and unbuilt cells, not with
  GHS-POP's; GHS-POP 1980 on unbuilt cells is not a hard fact (a modelled back-cast; many undated records may also be
  buildings built after 1980).
- The cap model reproduces GHS's shares well (share MAE 0.06-0.07 vs v5.7's 0.13; county CV), so its tract loss is the
  same as GHS's. PLURAL adds nothing to it (OOF RMSE with / without plural 0.684 / 0.686 and 0.754 / 0.752; importance
  the smallest; BUI and the built-cell share dominate).
- Within a group, v5.7's weights are best for tracts; pq5 and 1 - PLURAL are worse; mixed (no_record by pq5) = v5.7.
  On no-record cells 1 - PLURAL picks GHS's people best (top 10 %: 31 % vs v5.7 25 %), but that does not help tracts.
- Stefan's 1980-anchor idea in this form (GHS-POP 1980 as the unbuilt-cell constraint, PLURAL as the compensator) does
  not improve 1980 tracts. Left open: a targeted use only in HISDAC-poor counties (gap / excluded), where the GHS cap
  helps slightly.

## Cap transfer (learn 2010, apply 1940-1980) (request 2026-11-26, `docs/handoff/cap_transfer_request.md`; runbook section 30)

Background: "Cap allocation 1980: result" above. GHS-POP 1980 is the 2010 census input moved back along a trend
(JRC144209, `docs/data_sources.md` GHS-POP), so it is a poor reference for 1980. Here the relation "county features ->
group shares" is learned where GHS is close to its sources (2010) and applied to earlier years with each year's own
features, so the shares change from year to year (Stefan 2026-11-25, "progression"); scored on each year's tracts.
`cap_allocation.py transfer` (an extension; the `run` mode and its 1980 results unchanged, `tests/test_cap_allocation.py`
passes). Code + tests 2026-11-26, not run (`bash sbatch/submit_conus.sh captransfer`).

| Topic | Decision |
|---|---|
| Groups | as the 1980 run: built (BUI_year > 0) / undated (BUI_year = 0, NobuiltYear > 0) / no_record, on the v5.7 cells of the year (pop_{YEAR}.tif not nodata, used counties); P_c = census of the year (v5.7 county sums = census, else stop) |
| Target P (main) | GHS-POP 2010 group shares per county, HISDAC groups of 2010. GHS-POP 2010 = GPWv4.11 polygon counts of the 2010 census round: circular with the 2010 tracts (column `circular` on the 2010 P rows) |
| Target B (alternative) | GHS-BUILT-S residential surface = total - NRES (a negative cell after the move -> 0, logged) group shares, HISDAC groups of 2010. Epoch **2015**, not 2014: R2023A has 5-year epochs only (bucket listing 2026-11-26), 2015 is interpolated between the 2014 Landsat and 2018 Sentinel-2 observations (JRC144209 section 2.1); NRES 2015 exists (`ghs-built-s-nres`), downloaded with the total. Satellite surface, no census: not circular with tracts |
| Cap models | per target two `RandomForestRegressor` on y1 = log(s_undated / s_built), y2 = log(s_no_record / s_built), eps 1e-4, 500 trees, min_samples_leaf 5, max_features 0.5, random_state 42 (the 1980 settings, no tuning). Features = the v5.7 county features common to the model config's eras Y1940 / Y1960 / Y1980 / Y2010 and present in each year's `county_features.csv` (computed and logged; on the tracked files all nine: bui, bldg_size, mu_ratio, dist_built, res_share, rent_share, elev, slope, nby - res_share / rent_share exist from 1940 on, so nothing is dropped) + the year's cell shares per group. No PLURAL, nothing from GHS (the 1980 run's name check) |
| Fit / apply | 2010: out of fold on the folds of `configs/conus_split.csv` for train counties, TEST and other counties by the model fit on all train counties with a target; 1940 / 1960 / 1980: the all-train models on that year's features + cell shares (`pred_from` = `model_2010`). County CV of 2010 (RMSE of y1 / y2, share MAE per group, also of v5.7's own shares, permutation importance) -> `cap_model.csv` |
| Methods | v57 (own shares; identity check), P_transfer / B_transfer (softmax of the model; a group without cells -> 0), P_scaled / B_scaled (undated share x f_c(year), f_c = clip(bupr_year / bupr_2015, 0, 1), 1 where bupr_2015 = 0, from `county_record_uncertainty.csv` = the nby_age definition; the removed share to built / no_record in proportion to their shares, sum 1; a county with only undated cells keeps its shares, counted), 2010 only P_direct / B_direct (the target shares; a county without target -> v57, logged) |
| Scores (user 2026-11-26) | PLURAL inside the groups, not in the cap model: v57 (all groups, main), plural_inv (built v57, unbuilt 1 - PLURAL), mixed (built + undated v57, no_record pq5), pq5_unbuilt (built v57, undated / no_record pq5). PLURAL grid and pq5 exist for 1940 / 1980 / 2010 only: 1960 = score v57 only (`plural_grid` = "no PLURAL grid"). Combinations = method x score |
| Checks | every combination keeps the census county sums (rtol 1e-9); method v57 + score v57 = v5.7 cells x P_c / county sum and the year's `tract_errors_{YEAR}.csv` tract sums; v5.7 county sums = census; else stop before writing |
| Tracts | per year the evaluated tracts of v5.7's `tract_errors_{YEAR}.csv` (cells per tract checked); parts all, train / test, dens_*, kept / excluded t070, no_gap / gap, city / town_suburb / rural = the **fixed** DEGURBA level 1 labels of `county_missed_1980.csv` (1980 GHS) for every year (column `county_class_1980`; counties without a label in no class); tracts / counties per part; d_mdape = combination - v5.7. Reported only, no selection rule, no interpretation in the tables |
| Diagnosis | `group_shares.csv`: year x method x county class pooled group shares of the allocation (score v57; the cap fixes them) + the 2010 product rows (GHS-POP 2010, GHS-BUILT-S res 2015) = the progression; `fc_summary.csv`: f_c per year (p10 / median / p90, clipped, bupr_2015 = 0). Tracked f_c medians: 1940 0.17, 1960 0.34, 1980 0.62, 2010 0.98 |
| Output | `results/validation/conus/cap_transfer/`: `cap_model.csv`, `caps.csv` (year x county x method: cells, shares, f_c, y1 / y2, pred_from), `group_shares.csv`, `fc_summary.csv`, `tract_metrics.csv` (year x combination x part), `tract_pop.csv.gz` (one row per year and evaluated tract), `tract_mdape.png` (a panel per year: methods x scores, v5.7 line) |
| Resources | one job, 12 cores, 4 h (estimate; `TRANSFER_TASKS`, `TRANSFER_TIME`) |
| Tests | `tests/test_cap_transfer.py`: scaled shares by hand, f_c rules, common feature list + GHS-name stop, pq5_unbuilt; end to end on a 16-county two-year world (1980 + 2010 learn, PLURAL only 2010): targets by hand (products moved to the cells, NRES above total clipped), the forests refit by hand = the 1980 y1 / y2 (2010 models on 1980 features: other shares) and the 2010 TEST rows, scaled / direct by hand, v57 = v5.7, a 2010 combination's tract sums and MdAPE by hand, 1980 score v57 only, circular column; a changed tract `pop_model` / missing bupr county stops with nothing written; the real config |

### Cap transfer: result (job 36340702, 16 min, 24 GB; read 2026-11-26)

GHS-BUILT-S used at 2015 (R2023A has no 2014 file; 2015 = interpolated between the 2014 Landsat and 2018 Sentinel-2
epochs), residential = total - NRES. Unbuilt (undated + no-record) share of people, all counties pooled, 2010: GHS-POP
13.5 %, v5.7 10.0 %, GHS-BUILT residential surface 23.2 % (vs GHS-POP 1980 29 %: the 1980 back-cast spreads far more).
Cap models (2010 county CV): share MAE 0.016-0.049 vs v5.7's own shares 0.074-0.082; driven by BUI and the built-cell
share, then building size and nby.

| Tract MdAPE (%), score v5.7 | 1940 | 1960 | 1980 | 2010 |
|---|---|---|---|---|
| v5.7 | **40.1** | **34.0** | **26.9** | 24.9 |
| P_transfer (GHS-POP 2010 relation, that year's features) | 41.4 | 35.6 | 27.7 | 25.3 * |
| P_scaled (+ undated x f_c) | 40.2 | **34.0** | **26.8** | 25.3 * |
| B_transfer (GHS-BUILT residential) | 43.9 | 38.4 | 30.5 | 27.2 |
| B_scaled | 40.8 | 35.3 | 28.6 | 27.1 |
| P_direct (GHS-POP 2010 shares) | | | | **24.7** * |
| B_direct | | | | 26.7 |

\* circular: GHS-POP 2010 uses the 2010 census.

- Even with GHS-POP 2010's own shares (block-census based, circular) 2010 tracts improve by only 0.2 pp (rural
  18.2 -> 18.1, city 30.8 -> 30.0, sparsest tracts 20.7 -> 21.5). v5.7's split between built / undated / no-record
  cells is already close to what the census implies; the remaining tract error is not in that split.
- Transferred back in time the relation adds people to undated cells and loses (+0.8 to +1.6 pp); with the f_c
  scaling it equals v5.7 (1940 +0.1, 1960 0.0, 1980 -0.1). Only 1960 rural counties gain (36.2 -> 33.2) and 1980 rural
  (20.5 -> 19.9); 1940 rural loses (34.6 -> 35.5). GHS-BUILT targets are worse in every year.
- Within-group scores: 1 - PLURAL is worse in every year (gap counties +6 to +9 pp); pq5 on the unbuilt groups is
  within 0.1 pp overall and slightly better in gap counties (-2 pp); mixed = v5.7.
- Conclusion: setting group caps (from GHS, by year) does not improve tracts beyond v5.7, and PLURAL inside the caps
  does not either. The county-level "compensation" Stefan described is already done implicitly by v5.7's weights.

## Unit ratios (request 2026-11-26, `docs/handoff/unit_ratios_request.md`; runbook section 31)

Stefan 2026-11-25 points 4 + 6 (`docs/open_items.md` next step 3): people per building record, per built cell and
records per person by county, area type and year, as a calibration / sanity reference and as a check on the past where
tracts cover only cities. Descriptive only: no model change, no selection, no interpretation in the tables.
`src/validation/unit_ratios.py` (`local` = part A, tracked files, run on the laptop 2026-11-26; `job` = part B, v5.7
rasters, `bash sbatch/submit_conus.sh unitratios`, not run).

| Topic | Decision |
|---|---|
| Counties / people | the counties of v5.7's `county_features.csv` of each year (used counties), `pop` = the census number of the year; 13 census years 1900-2020 |
| Records | `county_record_uncertainty.csv`: `bupr_<year>` = dated records built <= year summed over the 2010 county (all cells), `nobuilt` = NobuiltYear records (static) |
| Ratios (part A) | ratio_dated = pop / BUPR_year; ratio_lower = pop / (BUPR_year + NobuiltYear) (every undated record assumed to exist); records_per_capita = BUPR_year / pop; pop_per_built_cell = pop / built cells for 1940 / 1960 / 1980 / 2010 from the tracked `cap_transfer/caps.csv` (method v57 rows: v5.7 cells with BUI_year > 0). A zero denominator -> no ratio (counted) |
| Groups | all; county class = the fixed DEGURBA level 1 labels of `county_missed_1980.csv` (1980 GHS) for every year (`county_class_1980`; counties without a label = none, e.g. counties first used after 1980); Census region by state FIPS (`rural_boxes.select.regions`) |
| Summary | per year x group x measure: counties, counties with a ratio, median, p10 / p90, pooled = sum numerator / sum denominator over the counties with a ratio -> `ratio_summary.csv` |
| Reference | US average population per household, Census Bureau HH-6 (`configs/household_size_hh6.csv`, `docs/data_sources.md`): 1940 census, 1950-2020 CPS March; 1900-1930 empty (not in HH-6) |
| Flags | per year x class, ratio_dated and ratio_lower outside the 1-99 % quantiles of the class (low / high) + counties with people and no dated record (no_records); listed with ratio_A_nby and the t070 exclusion flag -> `ratio_flags.csv`; per measure / year / side: share excluded at t070 and median ratio_A_nby, flagged vs all -> `ratio_flag_summary.csv` |
| Part B (job) | 1940 / 1960 / 1980 / 2010, v5.7 cells (mask, groups as missed_cells: built BUI_year > 0, undated BUI = 0 and NobuiltYear > 0): per county people on built cells / BUPR_year on those cells and / built cells; people on undated cells / NobuiltYear on those cells and / undated cells; v5.7 county sums = census, else stop. County tract MdAPE from v5.7's `tract_errors_<year>.csv` (evaluated tracts, counties with >= 5); Spearman of \|log(ratio / median of the class and year)\| vs county MdAPE by class and all, + the median MdAPE above / below the median deviation -> `allocated_ratios.csv`, `ratio_vs_tract.csv`, `ratio_vs_tract.png` |
| Output | `results/validation/conus/unit_ratios/`: part A `county_ratios.csv`, `ratio_summary.csv`, `ratio_flags.csv`, `ratio_flag_summary.csv`, `ratio_by_year.png` (log `logs/unit_ratios_local.log`); part B the three files above |
| Tests | `tests/test_unit_ratios.py`: part A ratios / summaries / pooled / flags / flag summary by hand on a synthetic table, a county missing in the bupr table stops, local end to end; part B on the cap-transfer test world + BUPR layers: allocated ratios by hand, county tract MdAPE by hand, Spearman = scipy, a census difference stops; the real config |

### Unit ratios part A: numbers (laptop run 2026-11-26, `logs/unit_ratios_local.log`)

| Year | 1900 | 1920 | 1940 | 1960 | 1980 | 2000 | 2010 | 2020 |
|---|---|---|---|---|---|---|---|---|
| People per dated record, pooled, all | 9.87 | 6.33 | 4.37 | 3.00 | 2.31 | 1.95 | 1.88 | 1.91 |
| same, city / town_suburb / rural (pooled) | 14.2 / 7.6 / 10.7 | 6.8 / 5.1 / 7.3 | 4.5 / 3.7 / 5.1 | 3.4 / 2.7 / 3.1 | 2.8 / 2.2 / 2.2 | 2.8 / 1.9 / 1.7 | 2.6 / 1.9 / 1.6 | 2.7 / 1.9 / 1.6 |
| same, county median, all | 25.5 | 13.0 | 7.0 | 3.5 | 2.2 | 1.8 | 1.7 | 1.6 |
| People per record incl. undated, pooled, all | 0.68 | 0.85 | 0.95 | 1.06 | 1.09 | 1.11 | 1.13 | 1.17 |
| US people per household (HH-6) | | | 3.67 | 3.33 | 2.76 | 2.62 | 2.59 | 2.53 |
| Counties with people and no dated record | 286 | 258 | 202 | 161 | 131 | 112 | 107 | 105 |

People per built cell (v5.7 cells, pooled, all / city / town_suburb / rural): 1940 46.4 / 212.1 / 48.5 / 29.7; 1960
39.5 / 189.2 / 48.8 / 19.9; 1980 31.4 / 164.1 / 43.9 / 15.0; 2010 27.9 / 160.5 / 43.8 / 13.0.

Flags (1-99 % of class and year, ratio_dated): high side 27-33 counties per year, 96-100 % of them excluded at t070
(median ratio_A_nby 1.0); low side 0-3 % excluded (median ratio_A_nby 0.36-0.51); no-record counties 96-100 % excluded;
all counties 32-33 % excluded (median ratio_A_nby 0.55). ratio_lower: low side 47-91 % excluded, high side 13-42 %.

### Unit ratios part B: result (job 36354515, 2 min; read 2026-11-26)

Checks passed (v5.7 county sums = census, every BUPR record of the county table on a v5.7 cell). v5.7's allocated
people per unit, county median by fixed 1980 class (city / town_suburb / rural):

| Year | per dated record on built cells | per built cell | per undated record | US people per household |
|---|---|---|---|---|
| 1940 | 3.96 / 2.97 / 3.44 | 136 / 27 / 12 | 0.19 / 0.27 / 0.28 | 3.67 |
| 1960 | 2.97 / 2.35 / 2.42 | 161 / 33 / 10 | 0.26 / 0.28 / 0.23 | 3.33 |
| 1980 | 2.31 / 1.91 / 1.72 | 155 / 31 / 8 | 0.45 / 0.41 / 0.30 | 2.76 |
| 2010 | 2.02 / 1.59 / 1.32 | 146 / 29 / 7 | 0.54 / 0.45 / 0.33 | 2.59 |

Spearman of |log(county ratio / its class-year median)| vs the county's tract MdAPE (counties with >= 5 tracts; 1980
996-1005 counties, 2010 1952-2009): people per undated cell 0.35 / 0.38 (all; rural 0.38 / 0.41), people per dated
record on built cells 0.25 / 0.26 (rural 0.30 / 0.31), per built cell 0.16 / 0.20. 1940 / 1960 have few counties
(70 / 275; rural 1 / 27).

- v5.7's people per dated record fall over time like the household size (city 3.96 -> 2.02; US 3.67 -> 2.59), but sit
  below it (records include non-residential and multi-unit buildings count as one).
- Undated records get 0.2-0.5 people each, far less than dated ones.
- Counties whose allocated ratios are far from their class median have larger tract errors (moderate, 0.2-0.4), most
  for people per undated cell in rural counties: a usable flag for error-prone counties (Stefan's calibration idea), not
  yet a correction.

Scratch backup (job 36354478, 2026-11-25, ~1 h): the whole `$HISDAC_SCRATCH` (68.7 GB) copied by rsync to
`/projects/jaju1407/data/scratch_backup/hisdac/` (78 G on disk). A snapshot: later outputs on scratch are not in it.

## Strata (PLURAL area type x cell group) (request 2026-11-26, `docs/handoff/strata_request.md`; runbook section 32)

Background: Stefan 2026-11-25 point 5 (strata; the design left to us) + the user's ideas of 2026-11-26 (strata by PLURAL
x cell group; NTL as a within-group score), `docs/open_items.md`. "Cap transfer: result" above: v5.7's split of people
between the cell groups is about right; the remaining tract error is WHICH cells inside a group get people. Test:
keep v5.7's people per (county, area type, cell group) and change only the order inside each stratum with another
model's cell weights. No change to v5.7 itself. `src/validation/strata.py` (`config` = login-node check of the new
configs, `run` = one job), `bash sbatch/submit_conus.sh strata`. Code + tests 2026-11-26, not run.

| Topic | Decision |
|---|---|
| New versions (2010 only) | `Dasy_CONUS_RF_v3_all_nby_{ntl,ntlv,pq5ntl,pq5ntlv}` = v5.7's era Y2010 + `ntl` (DMSP, cutout layer NTL, as `Dasy_CONUS_RF_v3_ntl`) / `ntlv` (VIIRS-like, layer NTLV, as `Dasy_CONUS_RF_v3_ntlv`) / `ntl` + `plural` / `ntlv` + `plural` (the pq5 plural block of `conus_rf_v3_all_nby_pq5.yaml`: PLURAL, 5 quantile classes); same search / split / folds / statuses / water mask, compare_with v5.7. 2010 only: the PLURAL grid has 1940 / 1980 / 2010, NTL starts in 1992. `strata.py config` checks every config against v5.7 (era = v5.7's Y2010 + the additions in that order, every other key equal except version / years / eras / compare_with / feature_groups / plural, the plural block = pq5's, the layers in the study area with 2010; else `CONFIG DIFFERS`, nothing submitted). Normal features / train / predict / validate chain (gap counties from v5.6); their full-version numbers (county CV / all TEST, tracts) next to v5.7 and pq5 by `compare_models.py --years 2010 --rank-features ntl ntlv plural` -> `strata/model_comparison_2010.csv` (reference rows) |
| Cells, groups | as `cap_allocation` (`year_pass`): v5.7 pop_Y.tif not nodata, used counties; built (BUI_Y > 0) / undated (BUI_Y = 0, NobuiltYear > 0) / no_record |
| Area type | PLURAL_Y (cutout layer PLURAL, bilinear; 0 urban, 1 rural): urban PLURAL <= t1, peri_urban t1 < PLURAL <= t2, rural PLURAL > t2; PLURAL nodata -> type none (never swapped, counted). The breaks are fixed ONCE from 2010 and used for every year (PLURAL is computed per year from that year's places, so the same breaks give era-specific classes) |
| Breaks rule (fixed before results) | over the 2010 study cells (v5.7 mask) with a GHS-SMOD 2010 class and a PLURAL value: SMOD class per 250 m cell = scheme A of the DEGURBA boxes on the SMOD cell its centre falls in (urban 30 / peri_urban 21-23 / rural 11-13; water 10 and nodata left out); t1 = the smallest PLURAL value with share(PLURAL <= t1) >= the SMOD urban cell share, t2 the same with the urban + peri_urban share (quantile matching on cell counts; numpy `inverted_cdf`, so with ties the reached share can be above the target: both logged). Logged and written: t1, t2, target and reached shares, the confusion matrix PLURAL type x SMOD class (cells) + agreement, the type shares per year. GHS-SMOD enters only these two numbers; no GHS cell value (and no GHS-POP) is used anywhere else |
| Strata | 3 types x 3 groups = 9 per year (+ none). `strata_cells.csv`: cells, counties with cells, v5.7 people and share per stratum and year |
| Allocation | cap = v5.7's own people per (county, stratum). Inside a county stratum: cell = cap x score_i / sum(score), score = that model's cell people (its pop_Y.tif on v5.7's mask; nodata -> 0). A county stratum with people and score sum 0 keeps v5.7 (counted per stratum and score). Checks (else stop, nothing written): score v57 everywhere = v5.7 cells (rtol 1e-9) and the `pop_model` of `tract_errors_Y.csv` (rtol 1e-9); every swap keeps the county x stratum sums; combined county sums = census (rtol 1e-6, as v5.7) |
| Candidate scores | 1940 / 1980: v57, pq5. 2010: v57, pq5, ntl, ntlv, pq5ntl, pq5ntlv |
| Selection (fixed before results) | per year and stratum: only that stratum's score swapped (all others v57), tract MdAPE on the evaluated tracts of TRAIN counties (part of `configs/conus_split.csv`; must equal the tract file's part, else stop); the score with the lowest MdAPE is chosen if it beats v57 by more than 0.1 pp (float tolerance 1e-9), else v57; a tie between scores -> the first in the config order. Then one combined allocation with every stratum's chosen score. TEST tracts never enter the choice (test: changed TEST observations leave `chosen.csv` unchanged) |
| Report | TEST-county tracts only: v5.7 (file), combined, each single full model (`full_pq5`, 2010 also `full_ntl` / `full_ntlv` / `full_pq5ntl` / `full_pq5ntlv`: the model's own cells summed on v5.7's evaluated tracts) -> MdAPE / MAPE (tracts >= 10 people) / R2 log / RMSE / MAE by part: all, dens_*, gap / no_gap, kept / excluded t070, fixed 1980 county class, tract area type (`type_*` = the type of most of its cells; a tie -> the more urban); d_* vs v5.7. Per-stratum table: TRAIN MdAPE of every score, chosen score, TEST d_mdape of that single swap. No further selection, no interpretation in the tables |
| Output | `results/validation/conus/strata/`: `breaks.csv`, `strata_cells.csv`, `stratum_scores.csv`, `chosen.csv`, `test_metrics.csv`, `strata_mdape.png`, `model_comparison_2010.csv`; the new versions' usual result files (`results/dasymetric/conus/<version>/`, `results/validation/conus/<version>/`) |
| Resources | 4 chains side by side (as v57plural, one year) + strata 12 cores 3 h + compare_models (estimates; `STRATA_TIME`, `STRATA_TASKS`) |
| Tests | `tests/test_strata.py`: quantile-matched breaks by hand (left-out cells, ties), types, confusion; swap by hand (cap x score / sum, a zero score sum kept) and the rule (0.1 pp not more than, tie -> first); the four real configs = v5.7 Y2010 + one addition, mutations reported; end to end on the cap-transfer test world (1980 + 2010, SMOD 2010, PLURAL with nodata, scores pq5 / ntl): breaks / strata cells by hand, v57 = v5.7, a single swap's TRAIN / TEST MdAPE by hand with people moved only inside its county x type x group, chosen = the rule on the TRAIN numbers, combined / full models by hand, county sums, changed TEST observations leave the choice, a changed pop_model stops |

### Strata: result (54 jobs COMPLETED; read 2026-12-02)

Breaks from 2010 (quantile matching to GHS-SMOD 2010 cell shares): t1 = 0.619, t2 = 0.672; agreement with SMOD 0.972.
PLURAL urban / peri-urban cells are few (2010: 0.65 % / 1.7 % of cells, but 15 % / 30 % of v5.7's people); rural = 98 %
of cells (45 % of people on its built cells, 7 % on undated, 2 % on no-record). Checks passed (v57 everywhere = v5.7 cells
and tract sums for 1940 / 1980 / 2010; county sums = census).

New 2010 full models (county CV RMSE / all-TEST MdAPE / tract MdAPE): v5.7 0.506 / 25.0 / 24.9; + NTL 0.341 / 19.1 /
27.7; + NTLV 0.344 / 18.5 / 32.2; + PLURAL + NTL 0.333 / 18.6 / 28.3; + PLURAL + NTLV 0.334 / 17.6 / 37.4 (NTL / NTLV
rank 1 by SHAP). As before: lights fit counties much better and allocate worse as a whole model.

Chosen on TRAIN-county tracts (> 0.1 pp): 2010 peri-urban built -> NTL (TRAIN -0.19 pp), rural undated -> NTL (-1.34),
rural no-record -> PLURAL + NTLV (-0.51); everything else v5.7. 1940 / 1980: nothing chosen (pq5 never beats v5.7 by
0.1 pp; rural built pq5 +0.5 / +0.7 pp worse) -> combined = v5.7.

TEST-county tracts, 2010 (14,792 tracts, 622 counties):

| Tract MdAPE (%) | all | dens 0-50 | gap counties | excluded t070 | city / town / rural counties |
|---|---|---|---|---|---|
| v5.7 | 25.3 | 20.3 | 44.2 | 33.8 | 31.2 / 27.6 / 17.7 |
| combined (strata) | **23.8** | **15.9** | **28.4** | **21.9** | **29.7 / 26.7 / 15.1** |
| full + NTL | 27.3 | 24.1 | 32.3 | 26.6 | 28.3 / 29.6 / 23.1 |
| full + PLURAL (pq5) | 27.6 | 25.9 | 47.7 | 35.6 | 29.8 / 29.9 / 21.7 |

Single swaps on TEST agree with TRAIN (rural undated NTL -1.17 pp, rural no-record PLURAL + NTLV -0.63, peri-urban built
NTL -0.33). The gap counties are 686 TEST tracts in 82 counties.

- Night lights help when used only to order people inside the uncertain (undated / no-record) cells of rural areas and
  the built cells of peri-urban areas, while v5.7 keeps each county stratum's total: all TEST tracts -1.5 pp, HISDAC-poor
  counties -12 to -16 pp, no part worse. As a whole-model feature the same lights make tracts worse.
- PLURAL alone never helps (not chosen in any year); with NTLV it helps only in rural no-record cells.
- The gain needs NTL (1992+): 2000 / 2010 / 2020 only. Before 1990 nothing beat v5.7.

## Strata 2 (search + 2000 / 2020) (request 2026-12-02, `docs/handoff/strata2_request.md`; runbook section 33)

Background: "Strata: result" above (2010: three strata swapped, TEST tracts 25.3 -> 23.8 %, gap counties 44.2 ->
28.4 %; 1940 / 1980 nothing chosen) and `docs/open_items.md` "Strata follow-ups". Two steps, one submit
(`bash sbatch/submit_conus.sh strata2`, `src/validation/strata.py search`, `strata2:` block of
`configs/external_grids.yaml`). No change to v5.7; statistics (bootstrap, TRAIN / TEST role swap) stay deferred. Code +
tests 2026-12-02, not run.

| Topic | Decision |
|---|---|
| Start (2010) | the strata run's chosen set (`strata/chosen.csv`: peri_urban built -> ntl, rural undated -> ntl, rural no_record -> pq5ntlv, else v57) and its breaks (`strata/breaks.csv`, read exactly: `float_precision="round_trip"`, cells lie on t1). First the 2010 strata cells / v5.7 people (= `strata_cells.csv`, rtol 1e-9) and the v5.7 + start set TEST rows (= the run's `v5.7` / `combined` rows of `test_metrics.csv`, every part, n / counties / rmse / mae / mdape / r2_log / r2_logdens / mape / mape_n, rtol 1e-9) are reproduced, else stop |
| Coordinate search (fixed before results) | strata in the fixed order urban built, urban undated, urban no_record, peri_urban built ... rural no_record; for the stratum every candidate (2010: v57, pq5, ntl, ntlv, pq5ntl, pq5ntlv) with the other 8 at their CURRENT choice (changes earlier in the same pass included); switch to the best other score if it beats the current by more than 0.1 pp TRAIN MdAPE (the `choose` code of the strata run: float tolerance 1e-9, a tie -> the first candidate), else keep. Passes until one changes nothing, at most 5 (`converged False` + the set after pass 5 otherwise); every step logged and written |
| Computation | strata are disjoint, so the tract sums of any set = v5.7's + the sum over strata of that stratum's change (one swap per stratum and score, computed once); the search runs on these tract vectors. Every reported set is then rebuilt from the cells (as the strata run's combined) and its tract sums must equal the vector sums (rtol 1e-9), county x stratum sums = v5.7, county sums = census, else stop |
| New eras | `Dasy_CONUS_RF_v3_all_nby_ntl` + Y2000, `Dasy_CONUS_RF_v3_all_nby_ntlv` + Y2000 / Y2020 (v5.7's era of the year + the feature; `--years`; `strata.py config` checks them via `strata2.new_eras`). Their Y2010 (strata run) and the NTL / NTLV 2000 / 2010 cut files stay as they are: `kept_years_check.py snapshot --years 2010` (+ `--files` = sha256 of the four cut files) before, `check` after the validation; strata2 waits for both checks. Validation of every year of the version (gap counties from v5.6). No PLURAL versions (no PLURAL grid for 2000 / 2020) |
| NTL data (checked 2026-12-02) | DMSP NTL (Li et al. 2020, layer NTL) is cut for 2000 / 2010; 2020 has no ntl candidate (the request: DMSP ends 2013). Note: the Li et al. release on the cluster also has `Harmonized_DN_NTL_2020_simVIIRS.tif` (VIIRS converted to DMSP-like DN, used by the Massachusetts config); not used here, as requested. VIIRS-like NTL (Chen et al., Dataverse doi:10.7910/DVN/YGIVCD, dataset version 10.1 of 2026-07-19): Version1 has plain files 2000-2018 and `HasMask` files 2013-2024 (no plain 2020; the meaning of HasMask is not documented in the record); **Version2** (Chen et al. 2026, deep-learning super-resolution, 1992-2025) has `2020_Version2.zip` (file id 13295279, 82,415,922 bytes, md5 df9db7e3f1b8a5909744d3c0d2b8cd06). Used: Version2 for 2020 (the later version that covers 2020), Version1 for 2000 / 2010 as before; the 2018 fallback (`NTLV_2018_for_2020`) is not needed. Layer `NTLV` years [2000, 2010, 2020] with `path_by_year: {2020: viirs_like/v2/{YEAR}/*.tif}` (new `make_cutout.py` layer option); cut with `--layers NTLV --years 2020` only. Logged / written as `layer_source` |
| Area type 2000 / 2020 | PLURAL 2010 (cutout layer) with the same t1 / t2 (no PLURAL grid for these years; logged `AREA TYPE <year>: PLURAL 2010 ...`) |
| (a) Rule transfer (main result) | the FINAL 2010 set by feature: v57 -> v57, ntl -> ntl, ntlv -> ntlv, pq5 -> v57, pq5ntl -> ntl, pq5ntlv -> ntlv; a mapped score that is not a candidate of the year -> `transfer_fallback` (2020: ntl -> ntlv). No 2000 / 2020 tract enters (a) |
| (b) Per-year selection (comparison) | the strata rule (single swaps from v57 on that year's TRAIN tracts, > 0.1 pp) and then the coordinate search from that set, candidates 2000: v57, ntl, ntlv; 2020: v57, ntlv |
| Report | TEST-county tracts of each year, the parts of the strata run (all, dens_*, kept / excluded t070, no_gap / gap, the fixed 1980 county class, tract area type), d_* vs v5.7: 2010 `v5.7`, `start`, `search`, `full_<score>` x 5; 2000 / 2020 `v5.7`, `transfer`, `per_year`, `full_ntl` / `full_ntlv`. TEST tracts never enter a choice (test: changed TEST observations leave the path and the sets) |
| Output | `results/validation/conus/strata2/`: `search_path.csv` (every step: year, selection search_2010 / per_year_single / per_year, pass, stratum, current, best, new, TRAIN MdAPE of every candidate, gain), `final_set.csv`, `transfer_rules.csv`, `chosen_by_year.csv` (year x set start / search / transfer / per_year_single / per_year x stratum: score, cells, v5.7 people, county strata kept at v5.7, TRAIN MdAPE of the set), `test_metrics.csv`, `strata2_mdape.png` (TEST MdAPE all / gap per method and year), `model_comparison_2000_2020.csv` (`compare_models.py`: v5.7 / + ntl / + ntlv, 2000 / 2020, ranks of ntl / ntlv); the new eras' usual result files |
| Resources | ntlv_check 2 cores 20 min; cut 4 cores 1 h; chains as section 32; strata2 12 cores 1:30 h (the strata run took 6 min); estimates |
| Tests | `tests/test_strata.py`: coordinate search by hand (two passes in the fixed order, stops when a pass changes nothing, max passes, 0.1 pp not more, tie -> first, the current choice is the base); the real transfer mapping by hand + strata2 mutations; `path_by_year` (`--years 2020` cuts one file); config check with the new eras (+ mutations of Y2000 / Y2020 / Y2010, ntl in 2020 has no layer); end to end on the strata world with 1980 as the other year (start reproduced, every step of the path replayed by hand on TRAIN tracts, transfer with fallback / per-year sets by hand, 1980 strata from PLURAL 2010, TEST changes leave the path, a changed strata-run number stops). `tests/test_v57all.py`: `kept_years_check --files` |

### Strata 2: result (14 jobs COMPLETED, job 36706954 for strata2; read 2026-12-03)

Checks passed: NTLV 2020 Version2 md5 ok; `KEPT YEARS OK` x 2 (the new eras' Y2010 and the four NTL / NTLV 2000 / 2010
cut files unchanged); the strata run's strata cells and v5.7 / combined TEST rows reproduced (`MATCH 2010`); score v57
everywhere = v5.7 cells and tract file in 2000 / 2010 / 2020; county sums = census (max 7.7e-09). The job log says
`DIRTY tree` (the working copy on the cluster had uncommitted files at submit; code = d34c38b).

- **2010 coordinate search: converged in pass 1 with no change.** The strata run's set (peri-urban built -> NTL, rural
  undated -> NTL, rural no-record -> PLURAL + NTLV, else v5.7) is already a local optimum on TRAIN tracts (23.25 %).
- **2000 / 2020 full models** (county all-TEST MdAPE / tract TEST MdAPE): 2000 v5.7 25.6 / 25.0, + NTL 17.7 / 31.5,
  + NTLV 19.5 / 39.5; 2020 v5.7 26.3 / 26.1, + NTLV (Version2) 18.4 / 29.0 (lights rank 1 by SHAP). Same pattern as
  2010: much better counties, worse tracts as a whole model.
- **Per-year selection** agrees with the transferred rule in 2020 (same set: peri-urban built / rural undated / rural
  no-record -> NTLV). In 2000 the single swaps also chose urban built -> NTL, and the search then put peri-urban built
  back to v5.7 (TRAIN gain 0.106 pp, just above the 0.1 pp tolerance).

TEST-county tracts (2000: 12,908 tracts / 602 counties, gap 552 / 78; 2020: 15,940 / 591, gap 647 / 70):

| Tract MdAPE (%) | all | dens 0-50 | gap counties | excluded t070 | rural counties |
|---|---|---|---|---|---|
| 2000 v5.7 | 25.0 | 20.2 | 49.7 | 36.8 | 17.5 |
| 2000 transfer (a) | **24.1** | **16.6** | **30.3** | **25.1** | **15.8** |
| 2000 per year (b) | 24.1 | 17.1 | 31.0 | 25.5 | 15.7 |
| 2000 full + NTL | 31.5 | 27.5 | 35.2 | 33.2 | 27.2 |
| 2010 v5.7 | 25.3 | 20.3 | 44.2 | 33.8 | 17.7 |
| 2010 strata = search | **23.8** | **15.9** | **28.4** | **21.9** | **15.1** |
| 2020 v5.7 | 26.1 | 21.1 | 44.3 | 34.1 | 18.4 |
| 2020 transfer (a) = per year (b) | **24.6** | **18.0** | **33.2** | **26.5** | **16.5** |
| 2020 full + NTLV | 29.0 | 37.7 | 30.2 | 31.1 | 31.6 |

- The 2010 rule, carried over by feature without using any 2000 / 2020 tract, gives -1.0 pp (2000) and -1.5 pp (2020) on
  all TEST tracts and -19 / -11 pp in the HISDAC gap counties; the per-year choice is not better than the transfer.
  Small losses: 2000 dens 50-500 +0.1 pp, dens 2000+ +0.7 pp; 2020 MAPE 47.2 -> 48.6 % (MdAPE and r2_log better).
- 2020 uses NTLV Version2 (a different product version from 2000 / 2010's Version1); the rule still transfers.
- Not done: county-cluster bootstrap / TRAIN-TEST role swap (deferred, `docs/open_items.md` "Strata follow-ups").

## Strata 3 (NTLV Version2 for every year) (request 2026-12-03, `docs/handoff/strata3_ntlv2_request.md`; runbook section 34)

Background: "Strata 2: result" above. 2000 / 2010 used NTLV **Version1** (Chen et al. 2021), 2020 **Version2** (Chen
et al. 2026), so the product changed between the years. User decision 2026-12-03: **NTLV on Version2 in every year**
(2000 / 2010 / 2020) and the strata selection + transfer redone. The Version1 results (`strata/`, `strata2/`,
`Dasy_CONUS_RF_v3_all_nby_ntlv` / `_pq5ntlv`) stay as the record, not overwritten; v5.7 unchanged. One submit
(`bash sbatch/submit_conus.sh strata3`, `src/validation/strata.py strata3` / `twin`, `strata3:` block of
`configs/external_grids.yaml`). Code + tests 2026-12-03, not run.

| Topic | Decision |
|---|---|
| Data (checked 2026-12-03) | Dataverse doi:10.7910/DVN/YGIVCD, dataset version 11.0 (released 2026-12-02): `2000_Version2.zip` file id 13295261, 89,367,977 bytes, md5 573fb3dc1b22744c83292fd4eca4a84d; `2010_Version2.zip` 13295266, 157,229,152 bytes, md5 c68bcd57d2fff2e5afca2c351f037d9f; `2020_Version2.zip` unchanged (13295279, 82,415,922 bytes, md5 df9db7e3f1b8a5909744d3c0d2b8cd06). Version1 ids / md5 unchanged too. `VERSION=2 YEARS="2000 2010" bash sbatch/ntlv_download.sh` (login node) -> `viirs_like/v2/{2000,2010}/` |
| Layer | New cutout layer `NTLV2` (`v2/{YEAR}/*.tif`, 2000 / 2010 / 2020, nearest, float32, `nodata_to: 0` = NTLV's settings), cut with `--layers NTLV2`. `NTLV` stays byte for byte: snapshot of the NTL 2000 / 2010 and NTLV 2000 / 2010 / 2020 cut files before (`kept_years_check.py snapshot --files` alone, new: a files-only snapshot), `check` after the cut; strata3 waits for it. `ntlv_check.py --layer NTLV2` checks the three sources first |
| NTLV2 2020 = NTLV 2020 | Same source file (`v2/2020/`). `ntl_qa.py --layer NTLV2 --pair NTLV NTLV2 --pair-equal-years 2020`: values and nodata identical in 2020, else the job fails and nothing after it runs. The pair table (2000 / 2010 = Version1 vs Version2 on our cells: Pearson of values and of log(1 + v), Spearman, totals and V2 / V1, lit shares, cells lit in one only, lit share of BUI = 0 cells, mean on BUI = 0 / built cells, max difference, sha256 of both files) is logged only -> `strata3/ntlv_v1_v2.csv` |
| New versions (feature `ntlv2` = ntlv with layer NTLV2) | `Dasy_CONUS_RF_v3_all_nby_ntlv2` = v5.7's eras Y2000 / Y2010 / Y2020 + ntlv2; `Dasy_CONUS_RF_v3_all_nby_pq5ntlv2` = v5.7's Y2010 + ntlv2 + plural (pq5 block), as `_pq5ntlv`. Checked by `strata.py config` (`strata3.new_versions` / `new_eras`; every other setting = v5.7's). Normal features / train / predict / validate (gap counties from v5.6); then `compare_models` 2000 / 2010 / 2020: v5.7, + ntl, + ntlv (V1 2000 / 2010, V2 2020), + ntlv2, + pq5ntlv2, ranks of ntl / ntlv / ntlv2 -> `strata3/model_comparison_ntlv2.csv` |
| Twin check (Y2020) | `_ntlv2` Y2020 uses the same layer values as `_ntlv` Y2020. `strata.py twin --step features` (between features and train): `county_features.csv` equal after ntlv -> ntlv2 (exact, every column), else `TWIN FEATURES DIFFER` + exit 1 (train never starts). `--step models` (after predict, report only): sha256 of both model files (they always differ: the stored feature name / version), the fitted models field by field apart from the feature name (the tree node records have padding bytes, so a byte hash of identical trees can differ), best_params, test / out-of-fold predictions, `pop_2020.tif` -> `SAME MODEL` (training deterministic: same seed, same data) or `MODEL DIFFERS` (training not deterministic) -> `strata3/twin_2020.csv` |
| Strata 3 rules | Same breaks (`strata/breaks.csv`), 9 strata, tolerance (0.1 pp TRAIN MdAPE, float tolerance 1e-9, a tie -> the first candidate), checks (score v57 everywhere = v5.7 cells + tract file; every set rebuilt from the cells: county x stratum sums = v5.7, county sums = census, tract sums = the vector sums) as strata2; 2010 strata cells / v5.7 people = `strata/strata_cells.csv` |
| Selection (fixed 2026-12-03 before the results) | 2010 from scratch, candidates v57, pq5, ntl, ntlv2, pq5ntl, pq5ntlv2: single swaps from v57 (the strata rule) = set `single`, then the coordinate search of strata2 from it (max 5 passes) = `search` (final). 2000 / 2020 (area type from PLURAL 2010, same breaks): (a) `transfer` of the final 2010 set by feature: v57 -> v57, ntl -> ntl (2020: ntlv2), ntlv2 -> ntlv2, pq5 -> v57, pq5ntl -> ntl (2020: ntlv2), pq5ntlv2 -> ntlv2; (b) `per_year` = single swaps + search, candidates 2000: v57, ntl, ntlv2; 2020: v57, ntlv2. TEST tracts never enter a choice |
| Version1 reference rows | strata2's sets of each year (2010 `start` / `search`, 2000 / 2020 `transfer` / `per_year`, from `strata2/chosen_by_year.csv`) and its full models are recomputed with strata2's score maps (2010 + ntlv / + pq5ntlv, 2000 + ntlv V1, 2020 + ntlv V2) as `s2_*` rows and must equal `strata2/test_metrics.csv` (every part, the metric columns, rtol 1e-9), else stop. 2020 is recomputed and checked too (its strata2 maps exist). Never chosen from; `final_set.csv` shows the strata2 final 2010 set and its TRAIN MdAPE next to the new one |
| Report | TEST-county tracts, every part of strata2's `test_metrics.csv`, d_* vs v5.7: 2010 `v5.7`, `s2_start`, `s2_search`, `s2_full_*`, `single`, `search`, `full_*` (pq5, ntl, ntlv2, pq5ntl, pq5ntlv2); 2000 / 2020 `v5.7`, `s2_transfer`, `s2_per_year`, `s2_full_*`, `transfer`, `per_year`, `full_*`. `strata3_mdape.png` = strata2's figure with the s2 rows (light) next to the new ones (an s2 full model that is also a new candidate drawn once) |
| Output | `results/validation/conus/strata3/`: `search_path.csv` (selections `single_2010`, `search_2010`, `per_year_single`, `per_year`), `final_set.csv`, `transfer_rules.csv`, `chosen_by_year.csv` (+ the `s2_*` sets), `test_metrics.csv`, `strata3_mdape.png`, `model_comparison_ntlv2.csv`, `ntlv_v1_v2.csv`, `twin_2020.csv`; `results/cutout/conus/ntlv2_check.csv`, `ntlv2_qa.csv`, `ntlv_ntlv2_pair.csv` |
| Resources | ntlv_check 2 cores 20 min; cut 4 cores 1 h; ntl_qa 8 cores 45 min; ntlv2 chain features 40 min / train 2:30 / predict 1:30 / validate 45 min; pq5ntlv2 the same walls; twin 4 cores 30 min each; strata3 12 cores 1:30 h; estimates |
| Tests | `tests/test_strata.py`: `test_s3_configs` (NTLV2 = NTLV's settings, one 2020 source; ntlv2 / pq5ntlv2 configs = v5.7 eras + one addition and = the ntlv configs apart from names; config and strata3-block mutations; the real transfer with ntlv2), `test_ntlv_pair` (pair numbers by hand, identical 2020, a changed NTLV2 2020 cell fails after writing; files-only snapshot + a changed file -> DIFFERS), `test_twin` (features equal / a changed value stops; same seed = SAME MODEL incl. a pickle round trip, another seed or other trees = MODEL DIFFERS), `test_strata3_run` (strata world + a new 2010 score: single swaps and every search step by hand, strata2 rows recomputed = its file, transfer with fallback / per year by hand; a changed strata2 TEST number or set score stops, nothing written) |


### Strata 3: result (16 jobs COMPLETED, strata3 job 36729364; read 2026-12-04)

Checks passed: `PAIR MATCH 2020` (NTLV2 2020 = NTLV 2020, same sha256); `KEPT YEARS OK` (NTL / NTLV cut files unchanged);
`TWIN FEATURES OK` and `SAME MODEL Y2020` (`_ntlv2` Y2020 = `_ntlv` Y2020: training is deterministic); every strata2
row recomputed = strata2's `test_metrics.csv` (2000 / 2010 / 2020); v57 everywhere = v5.7; county sums = census.

NTLV Version1 vs Version2 on our cells (`ntlv_v1_v2.csv`): 2000 Pearson 0.83 / Spearman 0.75, total V2 / V1 1.32, lit
cells 6.4 % -> 11.3 %; 2010 Pearson 0.79 / Spearman 0.63, total 1.60, lit cells 6.4 % -> 16.8 % (lit BUI = 0 cells 3.4 %
-> 12.3 %). Version2 lights many more dim cells.

Full models (county CV RMSE / all-TEST county MdAPE / TEST tract MdAPE): + NTLV2 2000 0.296 / 16.7 / 32.2 (V1 0.321 /
19.5 / 39.5); 2010 0.321 / 17.0 / 31.4 (V1 0.344 / 18.5 / 31.1); + PLURAL + NTLV2 2010 0.313 / 16.5 / 31.4. Version2 fits
counties better; as a whole model it still allocates worse than v5.7.

Selection (fresh from v5.7, TRAIN tracts): 2010 single swaps = search (1 pass, no change): peri-urban built -> NTL,
rural undated -> NTL, **rural no-record -> NTLV2** (PLURAL + NTLV2 not chosen; with V1 it was PLURAL + NTLV). The 2010
rule therefore no longer uses PLURAL. 2000 per year: + urban built -> NTL; 2020 per year = transfer (all three -> NTLV2).

| TEST tract MdAPE (%) | all | dens 0-50 | gap | excluded t070 | rural counties |
|---|---|---|---|---|---|
| 2000 v5.7 / V1 transfer / **V2 transfer** | 25.0 / 24.1 / **24.0** | 20.2 / 16.6 / **16.4** | 49.7 / 30.3 / **30.6** | 36.8 / 25.1 / **24.6** | 17.5 / 15.8 / **15.8** |
| 2010 v5.7 / V1 set / **V2 set** | 25.3 / 23.8 / **23.8** | 20.3 / 15.9 / **15.8** | 44.2 / 28.4 / **28.8** | 33.8 / 21.9 / **22.2** | 17.7 / 15.1 / **15.2** |
| 2020 v5.7 / transfer (same data) | 26.1 / 24.6 | 21.1 / 18.0 | 44.3 / 33.2 | 34.1 / 26.5 | 18.4 / 16.5 |

- Unifying on Version2 leaves the conclusion unchanged (differences within 0.4 pp): ordering people with night lights
  inside rural uncertain cells and peri-urban built cells, under v5.7's county stratum totals, gives -1.0 to -1.5 pp on
  all TEST tracts and -11 to -19 pp in the HISDAC gap counties in 2000 / 2010 / 2020.
- With Version2 the rule needs no PLURAL: NTL (DMSP) for peri-urban built and rural undated, NTLV2 for rural no-record
  (2020: NTLV2 everywhere, no DMSP).
- Final rule for the paper: the Version2 set (one product version for every year).

## County type models (Stefan point 5, second half) (request 2026-12-05, `docs/handoff/county_type_request.md`; runbook section 35)

Background: Stefan 2026-11-25 point 5 ("classify whole counties and model them separately, or partition at fine
granularity"). The fine partition was the strata runs; this tests the other half: **separate models by county type**
(user decision 2026-12-05). v5.7 unchanged, nothing earlier overwritten. Expectation stated before the run: low (2010
TEST tract MdAPE is highest in city counties, 31 %, lowest in rural counties, 18 %); the run tells. One submit (`bash
sbatch/submit_conus.sh countytype`, `src/validation/county_type.py config|classify|strata`, `county_type:` block of
`configs/external_grids.yaml`). Code + tests 2026-12-05, not run.

| Topic | Decision |
|---|---|
| County PLURAL | Column `plural` of `Dasy_CONUS_RF_v3_all_nby_plc`'s `<era>/features/county_features.csv` (county mean of the bilinear PLURAL grid over the study cells), 1940 / 1980 / 2010 |
| Threshold (fixed before any model result) | 2010 only: DEGURBA level 1 class of each 2010 county from GHS-POP 2010 + GHS-SMOD 2010 with the `missed_cells.py` rule and cell handling (v5.7's 2010 mask cells, GHS-POP moved with `to_grid` per column tile, SMOD scheme A per 1 km block; >= 50 % of the county's GHS people on urban-centre cells -> city, >= 50 % on rural cells -> rural, else town_suburb; no GHS people -> no_ghs, left out). s = share of city + town_suburb among the used counties of v5.7's 2010 era; t = smallest county PLURAL with share(<= t) >= s (numpy inverted_cdf, as `strata.quantile_breaks`). Type `urban` = plural <= t, `rural` otherwise; the same t for 1940 / 1980 / 2010 (2010 GHS classes enter only t). 2 x 2 agreement PLURAL type vs DEGURBA logged and written |
| Guard | Each type needs >= 300 TRAIN counties (split part train, status in train_status) in every year, else `classify` exits 1 with the counts (tables written, the chain stops); train.py checks the same with the config's `min_train`. No silent fallback |
| Caveat (logged) | What Siqiao's `index3` is (PLURAL-1 / -2, scaling across years) is unknown; one t across years assumes PLURAL-1 scaled across years |
| Model-config block | `county_type: {source, column, threshold_file, types_file, mode: separate | feature, min_train}` (`common.check_county_type`; types recomputed from the source's county features and t, must equal `county_type.csv`, else stop). No block = byte for byte as before (tested against 396b482) |
| `Dasy_CONUS_RF_v3_all_nby_ct` (mode separate) | v5.7's eras 1940 / 1980 / 2010, split, folds, statuses, search space, 60 candidates; two models per year (search + CV inside each type on v5.7's folds, `<era>/model/type_<urban|rural>/` = the usual files). Combined in `<era>/model/`: OOF of both type models = one CV RMSE / R2 per year on the same counties and folds as v5.7 (+ `compare_<v5.7>.json`), TEST predictions by the county's type model, `rf.joblib` with both models + t + the types; predict.py gives each county's cells its type model's weights (mass preservation, water mask, NoData unchanged; the types checked against the stored ones) |
| `Dasy_CONUS_RF_v3_all_nby_ctf` (mode feature, control) | One model per year = v5.7's features + 0 / 1 feature `ctype` (1 = urban; constant in a county) |
| Chain | features / train / predict / validate of both (gap counties from v5.6), `compare_models.py --years 1940 1980 2010 --county-types county_type.csv` (v5.7, ct, ctf; county TEST and tract MdAPE by county type: `test_ctype_*`, `tract_ctype_*`) -> `county_type/model_comparison.csv` |
| Six strata | County type (per county and year) x cell group (built / undated / no_record); v5.7's people per county and stratum kept, inside a stratum cap x score / sum (0 score sum keeps v5.7); counties without a type kept at v5.7. Candidates 1940 / 1980: v57, ct, ctf; 2010: + ntl, ntlv2 (strata3 versions). Selection as strata3 (fixed): single swaps from v57 on TRAIN-county tracts (> 0.1 pp) = `six_single`, then the coordinate search (max 5 passes) = `six_search`; TEST tracts never enter |
| Report | TEST-county tracts, the parts of `strata3/test_metrics.csv` + `ctype_urban` / `ctype_rural`: v5.7, `full_ct`, `full_ctf` (2010 + `full_ntl`, `full_ntlv2`), `six_single`, `six_search`; 2010 also strata3's nine-strata sets `s3_single` / `s3_search` and its full models `s3_full_*`, recomputed from strata3's maps and = `strata3/test_metrics.csv` (else stop). Checks as strata: v57 everywhere = v5.7 cells and tract file, county sums = census, county x stratum sums = v5.7 |
| Output | `results/validation/conus/county_type/`: `county_type.csv`, `threshold.csv`, `model_comparison.csv`, `search_path.csv`, `chosen_by_year.csv`, `test_metrics.csv`, `county_type_mdape.png`; the new versions' usual result files (ct: + `type_*/` per era) |
| Kept files | snapshot (`kept_years_check.py snapshot --files`) of the v5.7 maps 1940 / 1980 / 2010, the plc county features and the strata3 2010 maps before the run, checked before the strata job |
| Resources | classify 8 cores 1:30; ct / ctf features 40 min, train 2:30, predict 1:30, validate 45 min; strata 12 cores 1:30; estimates |
| Tests | `tests/test_county_type.py`: threshold / guard by hand, config checks + mutations, default byte for byte (git show 396b482), ct (type rows, combined OOF / CV by hand, cells by the type model, mass), ctf feature, classify on the strata world (GHS / class by hand, strips), six strata end to end (TRAIN-only selection by hand, TEST changes leave the choice, s3 rows checked, a changed strata3 number stops) |


### County type models: result (run 2026-12-08, 12 jobs COMPLETED; read 2026-12-08)

First submit (job 36826523) stopped at the guard: 1940 urban 299 TRAIN counties; `min_train` 300 -> 250 (user, before any
model result; `docs/open_items.md` 2026-12-08). Rerun: `GUARD OK`, `KEPT YEARS OK` (11 items), `MATCH` v57 = v5.7 cells
and tract files (1940 / 1980 / 2010), strata3's 2010 rows recomputed = its file, `DONE`.

Classification: s = 0.242 (752 of 3,109 counties city / town_suburb in 2010 DEGURBA), t = 0.729 (plc county PLURAL);
urban counties 373 / 535 / 752 (1940 / 1980 / 2010); PLURAL type vs DEGURBA agreement 0.80.

| | county CV RMSE 1940 / 1980 / 2010 | TEST tract MdAPE 1940 / 1980 / 2010 (%) |
|---|---|---|
| v5.7 | 0.486 / 0.495 / 0.506 | 40.9 / 26.7 / 25.3 |
| ct (two models per year) | 0.487 / **0.480** / **0.504** | 44.8 / 35.2 / 32.2 |
| ctf (one model + type feature) | **0.485** / 0.487 / **0.503** | 40.9 / 31.1 / 25.2 |

- Separate models fit counties no worse (1980 slightly better) but allocate much worse inside counties: +3.9 / +8.5 /
  +6.9 pp on TEST tracts, worst in tracts of PLURAL-rural counties (2010 43.7 vs 19.7 %). The county CV rule would
  pick ct in 1980 / 2010; tracts disagree (the NTL / PLURAL pattern again).
- Six strata (county type x cell group, TRAIN-tract selection): 1940 nothing chosen; 1980 urban built -> ct
  (TEST 26.7 -> 26.5 %, city counties 26.4 -> 25.3, sparsest tracts 28.5 -> 29.7); 2010 urban built -> ct, urban undated
  -> NTLV2, rural undated -> NTL, rural no-record -> NTLV2: TEST 23.65 % vs nine strata 23.76 % (uncertain counties
  25.3 vs 28.8 %, sparsest tracts 16.4 vs 15.8 %).
- 1940 TEST tracts: 1,610 in 12 counties (cities only); no 1940 conclusion on rural counties is possible.
- Reading: modelling county types separately does not help; as a within-stratum score the urban-built ct model adds at
  most a few tenths of a pp. Before 1990 the gain is 0.24 pp (1980) / none (1940).

## County residuals by region (diagnosis, 2026-12-09; Stefan meeting 2026-12-08 point 4)

`src/validation/region_residuals.py` (local, tracked files): v5.7 county residuals r = prediction - census (log
density) of CV (out of fold) and TEST counties by Census region and by the 1980 DEGURBA county class, 13 years ->
`results/validation/conus/region_residuals/region_residuals.csv` + `region_bias.png`. No model, no selection.

- Region: small biases next to RMSE 0.42-0.77. CV: West +0.11 to +0.14 in 1900-1940 (t 2.3-4.2) falling to -0.04 in
  2020; South -0.03 to -0.08 (t up to -4.9 in 1930-1940); Midwest +0.01 to +0.05; Northeast -0.06 to 0.00 (|t| <= 1.5).
  TEST West +0.18 (1900) -> -0.14 (2020). CV RMSE is highest in the West (0.55-0.77) and, before 1960, the Northeast.
- County class (1980 GHS): city -0.35 to -0.73, town_suburb -0.08 to -0.25, rural +0.03 to +0.09 in every year. Not a
  clean model bias: the class is built from GHS population, so it sorts counties by density, and grouping by a
  density-related label shows the shrinkage of any regression towards the mean (dense groups under, sparse over).
  Region is not density-derived, so its pattern is the cleaner signal.
- County bias does not reach the final cells: the allocation rescales every county to its census total; it matters
  for model quality and for which cells get weight only through the cell predictions.
- Reading: a regional pattern exists but is small and mostly the West drifting from over- to underprediction; a region
  feature (no loss of TRAIN counties) is the first option to try if a regional split is pursued.

## Accuracy by county class over time (2026-12-17; Stefan meeting 2026-12-08, point 3)

**Not valid as it stands (found 2026-12-17, same day):** (1) counties without a place point were set rural, but in 1940 that includes New York / Kings / Bronx counties and DC (multi-county places such as New York city have one point, in one county); (2) the simple mean of place values is pulled to rural by many small places (Hennepin 1940 = 0.681 with Minneapolis 0.29 and 22 small places), so 18 of the 74 tracted counties of 1940 came out rural. (3) Tracts got their county's class, not their own. The numbers and the reading below are kept only as a record; to be redone.

**Redo (2026-12-17, after the user's questions; the files in `county_plural/` are the redo):**

- Tracts get their OWN class from observed density = pop_obs / (n_cells x 0.0625 km2), with the two tract density
  thresholds of the 2010 / 2020 Census urban area delineation (Census Bureau 2022 blog "Redefining urban areas following
  the 2020 Census"; 2010 UA criteria, 76 FR 53030): urban >= 1,000 people per sq mi (386.1 per km2), peri_urban >= 500
  (193.1 per km2), rural below. Density only (no contiguity, no minimum population). DEGURBA's 1,500 / 300 thresholds are
  for 1 km grid cells with cluster-size rules, so they were not used on tracts; a cell majority vote was rejected (area
  based, mostly rural).
- Counties: place-population-weighted mean of place PLURAL-1 metro-centric; no place point -> class none (not rural).
  Breaks from the 2010 DEGURBA county shares: t_urban 0.3028, t_peri 0.6045; 2010 agreement 0.877; Spearman with the
  grid county mean 0.821 / 0.840 / 0.845.
- Sanity checks: 2010 Cook, Hennepin, King (WA), Harris, Shelby (TN), Los Angeles, Denver, Suffolk (MA), Wayne, Queens,
  DC = urban; New York / Kings / Bronx = none in every year (New York city's point lies in Queens), DC none in 1940.
  1940: Cook, LA, Suffolk, Wayne, Queens urban, but Hennepin, Harris, Shelby, Denver peri_urban (PLURAL 0.32-0.34 vs
  t_urban 0.30: the 2010 breaks on the across-years scale put mid-size 1940 metros below urban).

Tracts per own class (urban / peri / rural; share urban): 1910 1,883 / 33 / 63 (95 %), 1940 6,743 / 217 / 505 (90 %),
1980 31,804 / 3,339 / 10,780 (69 %), 2010 45,340 / 5,617 / 21,314 (63 %). In 1940 the 505 rural-density tracts lie in
urban (364) and peri (140) counties, none in rural counties (rural counties had 7 tracts in 1940).

v5.7 tract MdAPE (%) by own class: urban 51.9 (1910) / 37.5 (1940) / 26.7 (1980) / 26.7 (2010); rural 249 / 143 / 28.8 /
20.8; peri 118 / 97 / 25.0 / 23.1 (past rural / peri = low-density tracts inside cities, few, small denominators).
County CV MdAPE by county class: rural 25.4 (1900) / 24.8 (1940) / 25.7 (1980) / 27.1 (2010) on ~1,900-2,100 counties;
peri 29.4 / 29.4 / 24.9 / 23.9; urban 58.0 / 29.3 / 31.0 / 27.0 (27-82 counties).

Reading:
- Stefan's point holds: past tracts are city tracts (90-95 % urban-density before 1950); there are no rural-county
  tracts before 1950, so tract metrics say nothing about rural areas in the past.
- Inside cities the model also gets worse going back (urban tracts 26.7 -> 37.5 -> 51.9 %), so the past tract loss is
  not only sample composition (1940 all tracts 40.4 vs urban tracts 37.5).
- The county model for rural counties is flat (~25 %) from 1900 to 2020; county numbers are the only evidence for rural
  areas in the past, and they say the county model holds; the within-county allocation in rural areas before 1950
  cannot be checked with tracts.
- User decision 2026-12-17 (meeting doc): the county class for reporting = the 2010 DEGURBA class held fixed (one sourced rule); county CV MdAPE of rural counties 24.3 / 24.4 / 24.7 / 25.5 / 26.2 % (1900 / 1910 / 1940 / 1980 / 2010; city 40.2 / 40.0 / 33.5 / 29.6 / 32.3), the same reading as the PLURAL classes, which stay as a check only.
- Direction (predicted / observed tract population, median; share over-predicted), own density class: urban 0.73 (35 %) / 0.82 (36 %) / 0.87 (35 %) / 0.88 (37 %) in 1910 / 1940 / 1980 / 2010; peri 2.18 (76 %) / 1.97 (88 %) / 1.05 / 1.05; rural 3.49 (89 %) / 2.43 (92 %) / 1.23 (76 %) / 1.11 (66 %). In the past the model spreads people too evenly inside cities (dense tracts under, low-density city-edge tracts 2-3 x over). Hypothesis, not tested: demolished core buildings are missing from HISDAC, so past core / edge BUI contrast is too weak; to check with the HISDAC completeness item.
- Correction 2026-12-17: the tract numbers above used every row of `tract_errors_<year>.csv`; the evaluated tracts are flag ok only (as tract_validate / metrics_over_time). Rerun on flag ok: tracts urban / peri / rural 1910 1,824 / 24 / 49 (96 % urban), 1940 6,669 / 215 / 466 (91 %), 1980 31,548 / 3,225 / 9,813 (71 %), 2010 45,314 / 5,617 / 21,312 (63 %); MdAPE urban 50.7 / 37.4 / 26.7 / 26.7, peri 184.0 / 97.8 / 24.9 / 23.1, rural 276.8 / 153.9 / 28.6 / 20.8, all 51.8 / 40.1 / 26.9 / 24.9 (= metrics_by_year.csv); predicted / observed urban 0.74 / 0.82 / 0.87 / 0.88, peri 2.84 / 1.98 / 1.05 / 1.05, rural 3.77 / 2.54 / 1.22 / 1.11. Reading unchanged.

`src/validation/county_plural.py` (local; the place CSV `place_level_remoteness_all_scaled_across_years.csv` of the
PLURAL 2023 release is an input, not tracked). County PLURAL = simple mean of the place PLURAL-1 metro-centric index
(scaled across years) over the county's places with population > 0, as Uhl et al. (2023, section 3.3: "average place
value per county"); metro-centric = the most robust scheme in their sensitivity analysis. PLURAL years 1930-2010, 2018;
1900-1920 use 1930, 2020 uses 2018; counties without a place = rural. Breaks fixed once in 2010 on the DEGURBA level 1
county shares of `county_type.csv` (city 3.0 %, town_suburb 21.0 % of 3,099 counties): t_urban = 0.4627, t_peri =
0.6661, the same in every year. Checks: 2010 agreement with the DEGURBA class 0.823; Spearman with the county mean of
Siqiao's grid (`_plc`) 0.869 / 0.908 / 0.927 (1940 / 1980 / 2010; population-weighted place means gave 0.82-0.85,
equal weights 0.80-0.87). Urban / peri / rural counties: 32 / 228 / 2,555 (1900) -> 93 / 653 / 2,363 (2010).
-> `results/validation/conus/county_plural/` (county_plural / breaks / agreement_2010 / grid_check /
accuracy_by_class CSV + `accuracy_by_class.png`). Report use only (place population is in the index).

v5.7 MdAPE (%) by class:

| | rural county TEST | rural county CV | peri county CV | urban county CV | rural tracts | peri tracts | urban tracts | all tracts |
|---|---|---|---|---|---|---|---|---|
| 1910 | 26.6 | 25.9 | 30.9 | 43.4 | 57.8 (631) | 50.4 | 52.6 | 53.6 |
| 1940 | 25.2 | 25.2 | 29.4 | 37.6 | 43.4 (948) | 42.2 | 36.1 | 40.4 |
| 1980 | 26.6 | 25.8 | 24.9 | 30.9 | 25.4 (9,801) | 27.0 | 28.2 | 27.0 |
| 2010 | 28.3 | 27.1 | 22.4 | 27.7 | 20.5 (18,336) | 24.1 | 29.4 | 24.9 |

(tract counts in brackets; TEST urban counties are only 5-12 per year, so the urban county lines use CV.)

- County model: rural counties flat at 25-28 % in every year 1900-2020 (TEST and CV); peri-urban improves towards the
  present (CV 29-31 -> 22-23 %); urban counties are worst before 1950 (CV 38-63 %), as the GHS-class residuals showed
  (density shrinkage). So the county model does not get worse in the past for rural counties.
- Tracts: every class falls going back (rural 20.5 -> 43.4 -> 57.8 %, urban 29.4 -> 36.1 -> 52.6 %). The loss in the
  past is in the allocation inside counties, in every class, not only in rural or sample-biased tracts; past rural
  tracts are few (948 in 1940) and sit in the rural-class counties that had tracts.
- Reading: the past problem is where people sit inside a county (HISDAC in the past), not the county totals; the
  county model is not the part to change for the past. Fits the HISDAC completeness and past-trend items next.

## HISDAC completeness by tract (2026-12-17)

Hypothesis from the tract-class result above: past people are spread too evenly inside cities because HISDAC misses demolished core buildings. `src/validation/hisdac_completeness.py` (`sbatch/hisdac_completeness.sh`; test `tests/test_hisdac_completeness.py`; NHGIS extract nhgis0003, `docs/data_sources.md`):

- Per evaluated v5.7 tract of Y (1940-2010, flag ok): rel = (BUPR_Y records / census housing units of Y) / (records per housing unit of 2010 on the same cells). The 2010 reference puts each 2010 tract's housing units on its cells in proportion to BUPR_2010; Y = 2010 must give rel = 1 (else stop).
- Chosen over the raw records / units ratio (user, 2026-12-17): dividing by the same place's 2010 ratio removes the local record / unit structure (apartments = one record); densification since Y lowers the reference and raises rel, so the bias works against the hypothesis. A census-only survival split (ACS year built) is kept as a later aid.
- Reported by the tract's own density class (Census tract thresholds, as above) + Spearman of rel vs v5.7's predicted / observed. 1910-1930: no census housing counts outside NYC, not covered.
- Housing units: 1940 BU1001, 1950 B0S001 (dwelling units), 1960 CA5001 else B62001, 1970-2020 A41 (nominal).

**Result (job 37858254, 2026-12-16):** 2010 rel = 1 for all 69,365 usable tracts (check passed); 1940 / 1950 / 1960 kept 7,194 / 11,506 / 21,514 tracts (`tract_counts.csv`). Median rel all tracts 0.81 / 0.93 / 0.90 / 0.97 / 0.95 / 0.97 / 0.99 (1940-2000). 1940 by density quartile (lowest -> densest) rel 1.01 / 0.86 / 0.75 / 0.63 with v5.7 predicted / observed 1.60 / 0.96 / 0.75 / 0.58; 1950 1.11 / 0.95 / 0.86 / 0.78 (pred 1.50 / 0.96 / 0.79 / 0.62); 1960 0.96 / 0.96 / 0.89 / 0.75 (pred 1.46 / 0.93 / 0.80 / 0.69). By own class 1940: urban 0.80, peri 1.09, rural 0.97 (rel < 0.5: 27 / 8 / 22 %). Spearman rel vs predicted / observed: 0.58 / 0.52 / 0.39 / 0.24 / 0.11 (1940-1980). Sanity (1940 county medians): Wayne (Detroit) 0.53, New York 0.70, Cook 0.80, Suffolk MA 0.94, Middlesex MA 1.13; DuPage 1960 0.43 on 18 tracts (unexplained). 1960: CA5001 (NTSUP3) and B62001 (NBT41) differ on most tracts (equal 704 of 22,387, median |diff| 74), CA5001 used. Reading: the past within-city flattening is explained to a large part by housing missing from HISDAC in dense old cores (demolition vs undated records not separated yet).

## Tract classes from 2020 DEGURBA + completeness ref 2020 (2026-12-20; run, result below)

Request `docs/handoff/tract_classes_2020_request.md` (Stefan meeting 2026-12-18, points 4 and 6; `docs/open_items.md`
2026-12-19 rows); runbook section 36, `bash sbatch/submit_conus.sh tractclass2020` after `PRODUCTS=ghs_2020 bash
sbatch/external_download.sh` (login node). Code `src/validation/tract_classes_2020.py`, `sbatch/tract_classes_2020.sh`,
`hisdac_completeness.py --ref-year / --breaks`; test `tests/test_tract_classes_2020.py`.

Why: the tract classes of "Accuracy by county class over time" use the Census tract thresholds (1,000 / 500 people per
sq mi), which put 96 % of the 1910 evaluated tracts in urban. Fixed density thresholds stay (same rule in every year),
but they are set on 2020 from an independent class (DEGURBA on GHS 2020), as the strata PLURAL breaks were set on the
2010 GHS-SMOD shares; breaks from "2020 urban tracts" of the old thresholds would be circular. The middle class is
`intermediate` in the new outputs (decision 2026-12-19); old outputs / columns (`peri_urban`) unchanged.

Part A (tract classes):
- A1-A2 (`ghs` job): GHS-POP R2023A 2020 moved to our 250 m cells with population kept (`missed_cells.product_rows`),
  GHS-SMOD R2023A 2020 code per cell centre (`degurba_boxes.smod_on_cells`, scheme A per cell, no block majority), whole
  window in strips. Per 2020 tract (cells by centre, every cell, no v5.7 mask; cell count = `n_cells` of v5.7's
  `tract_errors_2020.csv`, else stop): GHS people in total / on urban-centre cells (30) / on rural cells (11-13). Class =
  DEGURBA level 1 adapted to tracts (our adaptation of stage 2): >= 50 % on urban-centre cells -> urban, else >= 50 % on
  rural cells -> rural, else intermediate; no GHS people -> no_ghs (left out, counted).
- A3 (`breaks`, tracked files only): density = pop_obs / (n_cells x 0.0625 km2) of the evaluated 2020 tracts with a
  class; u / r = urban / rural tract shares; t_urban = inverted-cdf density quantile at 1 - u, t_rural at r (urban >=
  t_urban, intermediate >= t_rural, else rural). Breaks per km2 and per sq mi next to the Census 1,000 / 500; 3 x 3
  agreement with the A2 classes (new and old thresholds).
- A4: the two breaks on v5.7's evaluated tracts of every year 1910-2020: counts per class (new / old side by side),
  MdAPE, median predicted / observed, share over-predicted per class, for all tracts and the fixed county sets of
  `metrics_over_time.py` (from 1910 / 1920 / 1940 / 1960), to separate the threshold effect from the sample effect.
- Sanity (log + `sanity_2020.csv`, read before any conclusion): New York County -> urban, DuPage -> urban /
  intermediate, Cherry County NE -> rural (>= 90 % of the county's 2020 tracts), 2020 population share per A2 class,
  breaks vs the Census thresholds.
- Outputs `results/validation/conus/tract_classes_2020/`: `tract_degurba_2020.csv`, `breaks.csv`, `agreement_2020.csv`,
  `tract_classes.csv.gz`, `class_counts.csv`, `accuracy_by_class.csv`, `accuracy_by_class.png`, `sanity_2020.csv`.

Part B (HISDAC completeness, reference 2020): `hisdac_completeness.py --ref-year 2020 --years 1940 ... 2020 --breaks
tract_classes_2020/breaks.csv` -> `results/validation/conus/hisdac_completeness_ref2020/` (rel = 1 for every 2020 tract,
else stop; summary by the old class and by `class_new`, same figure for each). Default `--ref-year 2010` without
`--breaks` = the 2026-12-17 outputs byte for byte (tested against `git show HEAD`); the 2010-reference results stay.

Implementation choices: the `breaks` step runs inside the chain right after `ghs` (tracked files + the ghs CSV only;
also runs locally), so the completeness job gets `--breaks` in the same submit. GHS 2020 paths only in the
`tract_classes_2020:` block of `configs/external_grids.yaml` (not in `products` / `rural_boxes.smod` years, which drive
the external comparison, city maps and DEGURBA boxes; `tract_classes_2020.py config` stops if 2020 is added there).
County classes, v5.7 and strata outputs unchanged; no retraining.

### Tract classes 2020 + completeness ref 2020: result (jobs 38013667-69 COMPLETED 2026-12-19 MT; read 2026-12-20)

Checks: `MATCH` cells per evaluated tract = v5.7 `n_cells` (78,200 tracts); 2020 rel = 1 for every 2020 tract.
2020 DEGURBA tract classes (evaluated, 32 no_ghs left out): urban 40.2 %, intermediate 35.7 %, rural 24.1 % of tracts
(40 / 38 / 22 % of the 2020 population). Breaks by quantile matching: **urban >= 1,306 per km2 (3,383 per sq mi)**,
**intermediate >= 159 per km2 (411 per sq mi)** (Census 1,000 / 500 per sq mi). Agreement with the DEGURBA tract classes
in 2020: new breaks 0.81, old Census thresholds 0.67. The urban break is close to the DEGURBA urban-centre cell density
(1,500 per km2).

Sanity: New York County 287 / 295 tracts urban (non-urban = Central Park, Liberty / Ellis Island and other near-empty
tracts); DuPage 126 urban / 89 intermediate; Cherry County NE 2 / 2 rural.

| Urban share of evaluated tracts (%) | 1910 | 1920 | 1940 | 1960 | 1980 | 2010 | 2020 |
|---|---|---|---|---|---|---|---|
| old (Census 1,000 / 500) | 96.2 | 97.8 | 90.7 | 82.8 | 70.8 | 62.7 | 66.3 |
| new (2020 DEGURBA breaks) | 90.1 | 93.2 | 80.1 | 66.3 | 45.6 | 37.6 | 40.2 |
| new, counties tracted every year from 1910 | 90.0 | 95.0 | 85.5 | 90.9 | 88.9 | 88.6 | 88.6 |

The high early urban share is a sample effect, not a threshold effect: in the counties tracted since 1910 the urban
share stays near 90 % in every year up to 2020.

| New classes | MdAPE urban / intermediate / rural (%) | pred / obs median urban / intermediate / rural |
|---|---|---|
| 1910 | 49.2 / 137.5 / 276.8 (1,710 / 146 / 41 tracts) | 0.71 / 2.37 / 3.77 |
| 1940 | 35.9 / 64.7 / 158.1 (5,884 / 1,042 / 424) | 0.76 / 1.55 / 2.58 |
| 1960 | 31.1 / 33.0 / 75.0 | 0.78 / 1.13 / 1.72 |
| 1980 | 27.9 / 24.6 / 28.8 | 0.83 / 0.96 / 1.23 |
| 2010 | 29.7 / 22.6 / 20.6 | 0.80 / 1.00 / 1.11 |
| 2020 | 30.2 / 23.3 / 20.6 | 0.80 / 1.01 / 1.10 |

Same direction as with the old classes: urban under-predicted, intermediate and rural over-predicted in the past. In
the fixed old-county sets the few "rural" tracts of later years are near-empty city tracts (parks, airports), so their
percentage errors run into the thousands; not a rural signal.

Completeness with reference 2020 (median rel, new classes; kept tracts 7,196 in 1940 ... 75,387 in 2020):

| Year | all | urban | intermediate | rural | 2010 reference, all (earlier run) |
|---|---|---|---|---|---|
| 1940 | 0.81 | 0.76 | 1.06 | 0.96 | 0.81 |
| 1950 | 0.94 | 0.89 | 1.16 | 1.04 | 0.93 |
| 1960 | 0.91 | 0.87 | 1.05 | 0.87 | 0.90 |
| 1980 | 0.96 | 0.96 | 0.97 | 0.89 | 0.95 |
| 2010 | 1.00 | 1.00 | 1.01 | 0.97 | 1 |

2010 relative to 2020 is 1.00 at the median (rural 0.97): per housing unit, HISDAC 2010 is about as complete as 2020 on
the same cells, so the reference year changes little. (A relative index cannot see a loss common to both years.)
Known counties, 1940: Wayne 0.45, New York 0.70, Cook 0.79, Suffolk MA 1.00, Middlesex MA 1.21. Spearman rel vs pred / obs:
0.56 (1940), 0.51 (1950), 0.40 (1960), 0.13 (1980). Conclusion unchanged: past urban tracts are under-covered and
under-filled; intermediate / rural over-prediction is the county-total side effect, with the model's own flattening
from 1960 on.

## HISDAC incompleteness features (+ oracle) (request 2026-12-20, `docs/handoff/incompleteness_features_request.md`; runbook section 37; code, not run)

Stefan meeting 2026-12-18 point 5: nby alone is probably not enough to tell the model how incomplete HISDAC is in a
county and year. Part A adds HISDAC-only features to v5.7, one at a time and together; Part B (oracle) would show how
much county error goes away if the model knew the completeness from the census (upper bound, not a model).

Units and values:
- **Cell** values (`src/dasymetric/common.py`, `INC_*`; a zero denominator -> 0, counted by the count step):
  - `nby_share` = NOBUILT / (BUPR_2020 + NOBUILT): share of today's records without a built year (static);
  - `undated_only` = 1 if BUI_Y = 0 and NOBUILT > 0: records on the cell, none dated by Y (year Y);
  - `bui_missing` = 1 if BUPR_Y > 0 and BUI_Y = 0: dated records without floor area (year Y);
  - `old_share` = BUPR_1940 / BUPR_2020: share of today's dated records built by 1940 (static; a county with an old
    core has a high share, so 1940 records are likely more complete there).
- **County** value = mean over the county's unmasked study cells, as every feature (so `undated_only` / `bui_missing`
  become shares of cells; `nby_share` / `old_share` cell means, not county ratios). No census input in any of them.
- **Reference year of `nby_share` / `old_share`: 2020** (fixed 2026-12-20). Reasons: (1) BUPR exists in the cutout every
  10 years 1900-2020; 2015 (the ZTRAX snapshot year used by `ratio_A_nby`) is not a cutout layer and would need a new
  cutout layer only for this; (2) 2020 is the most complete HISDAC year (Stefan 2026-12-18) and the reference of the
  completeness redo (`hisdac_completeness --ref-year 2020`), so both measures use the same reference. Records dated
  2016-2020 are few, so the 2020 share differs little from a 2015 one.
- `bui_missing` first: a count job (`incompleteness_compare.py count`) over the same study cells (used counties, after
  the water mask) per year; **fixed rule** (2026-12-20, before any result): dropped if bui_missing cells / cells with
  BUPR_Y > 0 < 0.1 % in **every** year. HISDAC BUI is built from the same records as BUPR, so the count may be ~0; then
  `bm` is not run and `inc` = `conus_rf_v3_all_nby_inc_nobm.yaml` (same version name).

Versions (v5.7 eras Y1910 / Y1940 / Y1980 / Y2010 + the change; every other setting = v5.7's; `config` = CONFIG OK):
`Dasy_CONUS_RF_v3_all_nby_ns` / `_uo` / `_bm` / `_os` (one feature each) and `_inc` (every kept feature). 1910 has no
Land_Use features (v5.7's 1910 era). Shared files: none written (new version folders only), so no kept-years snapshot.

Comparison (`incompleteness_compare.py compare`, tracked files only):
- County (decides): CV RMSE of log density from each era's `metrics.json` on v5.7's folds (`folds.csv` must equal
  v5.7's, else stop); all TEST counties MdAPE / MAPE / R2 (`v54_nby_compare.county_rows`, also kept / excluded t070).
- Tracts (validation only, never selection): tracts evaluated (flag ok) in every version; sets all / kept / excluded
  t070 / no gap / gap, the same on TEST-county tracts, and the 2020-DEGURBA tract classes (`tract_classes_2020/
  breaks.csv`: urban / intermediate / rural by the tract's observed density) with MdAPE and median predicted / observed.
- SHAP rank / mean |SHAP| / share of the total of nby and each new feature (+ permutation rank).
- v5.7 rows must equal `nobuilt/v54_nby_comparison.csv` (county test_all / kept / excluded n, MdAPE, R2, CV RMSE, nby
  SHAP; tract all / kept / excluded / gap / no_gap n, MdAPE: 88 values, checked locally 2026-12-20), else stop.
- **Selection rule (fixed in code 2026-12-20, before any result)**: a candidate is `kept_on_county_cv` if its mean
  relative county CV RMSE change against v5.7 over the four years is <= -1 % and no year is worse than +1 %. Tract
  results are reported beside it; the user decides.
- Every row has `oracle` (False for Part A).

Part B (oracle, not built): feature `hu_comp` per county and year = (county BUPR_Y / county housing units_Y) / (county
BUPR_2020 / county housing units_2020), a county-constant cell value; version `Dasy_CONUS_RF_v3_all_nby_oracle` (v5.7
eras 1940 / 1980 / 2010 + hu_comp), rows with `oracle = True`, the selection rule not applied. A county-constant
feature moves the county prediction but hardly the split inside a county, so it says little about tract errors.
**Stopped at the data step (2026-12-20):** NHGIS county housing units (1940 source table, A41 county 1980 / 2010 /
2020) are not downloaded; tables and the mapping to the 2010 polygons (GISJOIN + area ratio 0.95-1.05, 2020 remap /
merge of `conus_counties.py`, others left out and counted) are in `docs/data_sources.md` (NHGIS). No `hu_comp` code.

Run: `bash sbatch/submit_conus.sh incompletecount` (count job), push, then `bash sbatch/submit_conus.sh incomplete`
(decide -> four or five versions x features / train / predict / validate -> compare). Outputs
`results/validation/conus/incompleteness/` (`bui_missing_counts.csv`, `incompleteness_comparison.csv`,
`incompleteness_shap.csv`, `incompleteness_cv_rule.csv`).

### HISDAC incompleteness features: result (21 jobs COMPLETED; read 2026-12-22)

Checks: `MATCH` v5.7 rows = `v54_nby_comparison.csv` (88 values); count rule kept bui_missing (7.6-11.4 % of BUPR > 0 cells).

County CV RMSE change vs v5.7 (%), 1910 / 1940 / 1980 / 2010: ns +0.3 / 0.0 / 0.0 / -0.5; uo +0.8 / +2.1 / -0.1 / -1.1;
**bm -1.6 / -3.3 / -5.7 / -7.2**; os -1.4 / -0.7 / -0.1 / -0.1; **inc -2.4 / -1.6 / -5.4 / -7.5**. Fixed rule: bm and inc
`kept_on_county_cv`, ns / uo / os not kept. All-TEST county MdAPE: v5.7 27.6 / 25.3 / 26.4 / 25.0, bm 26.4 / 23.9 / 22.7 / 21.4.

Tracts do not follow (TEST-county tract MdAPE %): v5.7 64.0 / 40.9 / 26.7 / 25.3; bm 64.5 / 41.8 / 29.0 / 26.6; inc 63.8 /
53.2 / 33.9 / 30.7; ns 64.7 / 47.8 / 28.0 / 27.6; os 66.7 / 41.8 / 34.8 / 30.1; uo 67.8 / 48.1 / 27.8 / 27.3. bm is worse in
every class in 1980 / 2010 (rural 2010 23.3 vs 20.3); only the 2010 gap counties improve (38.8 vs 44.2; 1980 worse 75.8 vs
68.4). Direction check: Spearman(county bui_missing, its SHAP) = -0.86 (1940), -0.69 (2010): more records without floor
area -> lower predicted density, the opposite of "missing area makes BUI too low"; bui_missing correlates with bui
(0.74 / 0.67). So it does not act as an incompleteness correction; at cell level it lowers cells with records but no
area. Same pattern as earlier tests (county better, tracts worse): county totals are fixed to the census, so county CV
gains do not reach the cell allocation. Not adopted into the base; user to decide (open: county-level-only test as
pluralcm, or bm as a strata score).

## County-class models (request 2026-12-22, `docs/handoff/class_models_request.md`; runbook section 38; step 1 run locally, step 2 code, not run)

Stefan meeting 2026-12-18 point 3: urban / intermediate / rural models still have potential; first check that the classes
group similar counties (step 1), then give each class its own algorithm and features (step 2). PLURAL stays a candidate
per class (it may help in some classes although it did not help the pooled model). Rules: choices on county CV only,
tracts validate; the selection rule is fixed in code before any result. v5.7, ct, ctf and every earlier output unchanged.

| Topic | Decision |
|---|---|
| Unit | county, as v5.7 (target log county density; county features = means of the cell features); the chosen class model is applied to the county's cells, county totals fixed to the census |
| Class | fixed 2010 DEGURBA level 1 (decision 2026-12-17): `degurba_2010` of `county_type/county_type.csv`, city / town_suburb (written `intermediate`) / rural, the same class in every year (`common.county_classes`; a county without a class or with an unknown value stops) |
| Merge rule (fixed) | a class with < 60 TRAIN counties in a year goes into intermediate (`common.merge_classes`, logged per year, `class_merge.csv`); 1940 / 1980 / 2010: city 84 / 86 / 86 -> nothing merged |
| Years | 1940 / 1980 / 2010 (= ct / ctf) |
| Step 1 (local, tracked files) | `class_models.py step1`: v5.7's TRAIN counties (= its OOF rows, checked); OLS of y on slog1p features standardized over the year's TRAIN counties, per class and pooled, spec `v57` (v5.7 features) and `v57_plural` (+ plc county plural; plc county features = v5.7's in v5.7's columns, checked); coefficient / se / 95 % CI / p; Chow test; R2; OLS CV RMSE on v5.7's folds pooled vs per class |
| Step 2 version | `Dasy_CONUS_RF_v3_all_nby_cls` (`configs/conus_rf_v3_all_nby_cls.yaml`): v5.7 eras + plural (county features hold both), plc's plural block, `class_models: {classes_file, column, min_train: 60, merge_into: intermediate}`, models.rf = v5.7's, models.lgbm = `conus_lgbm_v3_n60.yaml`'s, every other setting = v5.7's (`class_models.py config` = CONFIG OK); v5.7 / plc / ct / ctf configs byte for byte (test against git 1f155fd) |
| Candidates per class and year | fitted on the class's TRAIN counties, CV on v5.7's folds in the class (`src/dasymetric/class_fit.py`): `ols_full`, `ols_back` (backward elimination by class CV RMSE), `rf` (v5.7 space, 60 candidates), `lgbm` (n60 space, 60 candidates), `rf_plc`, `lgbm_plc`, `ols_back_plc` (starts from v5.7 features + plural; may drop plural). OLS = slog1p of every feature + least squares (sign-preserving log1p: a county mean elevation can be negative) |
| Selection rule (fixed 2026-12-22, `class_fit.RULE`, logged before fitting) | lowest class CV RMSE (fold mean); every candidate with CV RMSE <= lowest x 1.01 ties; the simplest tie wins: ols_back < ols_full < rf < lgbm, then without plural < with plural (plural in the final features), then lower CV RMSE, then the name |
| Combination | each county's cells by its class's chosen model (OLS in log space as the trees; `predict.py` checks the classes against the stored ones), water mask / mass preservation / NoData as v5.7; county CV = combined OOF of the chosen models (same counties and folds as v5.7) |
| Report (`class_models.py compare`) | v5.7 / ct / ctf / cls: county CV (pooled over classes) + OOF RMSE per class, all-TEST county MdAPE / MAPE / R2 (+ by county class), TEST tract MdAPE all / 2020-DEGURBA tract class / county class / gap / no gap, median predicted / observed by tract class, chosen candidate per class and year with features, mean abs SHAP / standardized coefficients of the chosen models. v5.7 rows = `incompleteness_comparison.csv` (156 values) and v5.7 / ct / ctf rows = `county_type/model_comparison.csv` (108 values), else stop: both MATCH locally 2026-12-22 |
| Output | `results/validation/conus/class_models/`: `step1_coefficients.csv`, `step1_tests.csv`, `step1_coefficients.png`; `class_comparison.csv`, `class_chosen.csv`, `class_explain.csv`, `class_merge.csv`; the version's era files (+ `class_<c>/<candidate>/`) |
| Time | features 10 min, train ~1 h (per era and class 2 RF + 2 LightGBM searches of 60 candidates + SHAP; ct took 25 min for one RF per type), predict ~15 min, validate ~6 min, compare 1 min: ~1.5 h wall time without queue waits; no candidate count trimmed (estimates) |
| Tests | `tests/test_class_models.py` |

### Step 1 result (local run 2026-12-22, `results/validation/conus/class_models/step1_*`)

TRAIN counties city / intermediate / rural: 84 / 506 / 1,881 (1940), 86 / 513 / 1,885 (1980), 86 / 514 / 1,887 (2010); no merge.

| | Chow F (p) | OLS CV RMSE pooled | OLS CV RMSE per class | OLS R2 city / intermediate / rural | v5.7 RF OOF RMSE |
|---|---|---|---|---|---|
| 1940 v57 | 15.9 (1e-51) | 0.668 | 0.638 | 0.93 / 0.77 / 0.70 | 0.486 |
| 1940 + plural | 16.4 (2e-58) | 0.656 | 0.631 | 0.93 / 0.77 / 0.72 | |
| 1980 v57 | 39.8 (1e-133) | 0.686 | 0.600 | 0.89 / 0.84 / 0.76 | 0.496 |
| 1980 + plural | 35.9 (3e-131) | 0.667 | 0.591 | 0.91 / 0.85 / 0.78 | |
| 2010 v57 | 45.3 (6e-151) | 0.721 | 0.621 | 0.87 / 0.85 / 0.78 | 0.508 |
| 2010 + plural | 40.6 (2e-147) | 0.694 | 0.603 | 0.89 / 0.86 / 0.80 | |

- The classes differ: the Chow test rejects one pooled linear model in every year (p < 1e-50), and per-class OLS lowers
  OLS county CV RMSE by 4 % (1940) to 14 % (2010). The difference grows over time.
- Coefficients (2010, per sd): nby 0.35 city / 0.60 intermediate / 0.98 rural; mu_ratio +0.05 / -0.34 / -0.72; rent_share
  0.01 / 0.17 / 0.84; bldg_size 0.14 / 0.34 / 0.99; bui 0.22 / 0.24 / -0.40 (rural, given the others). City
  coefficients have wide CIs (86 counties): only nby and res_share are clearly non-zero there.
- PLURAL lowers OLS CV RMSE in every class and year (negative coefficient: more remote, lower density).
- Per class, OLS is far from v5.7's RF (2010 rural 0.635 vs RF 0.488; city 0.636 vs 0.862: city is the one class where
  class OLS beats the pooled RF on its own counties, 1980 / 2010). So step 2 lets RF / LightGBM compete per class; an
  OLS can win only where it ties a tree within 1 %.

### County-class models step 2: result (5 jobs COMPLETED; read 2026-12-22)

Checks: MATCH v5.7 (156 values) and v5.7 / ct / ctf (108); no class merged (city TRAIN 84 / 86 / 86).
Chosen per class (fixed rule): 1940 city ols_back (bui, mu_ratio, res_share, elev, nby), intermediate rf_plc, rural
lgbm_plc; 1980 city lgbm_plc, intermediate rf_plc, rural lgbm_plc; 2010 city rf_plc, intermediate lgbm_plc, rural
lgbm_plc. PLURAL is in 8 of the 9 chosen models.

| | 1940 | 1980 | 2010 |
|---|---|---|---|
| county CV RMSE v5.7 / cls | 0.486 / 0.460 | 0.495 / 0.425 | 0.506 / 0.439 |
| all-TEST county MdAPE v5.7 / cls (%) | 25.3 / 23.9 | 26.4 / 23.2 | 25.0 / 23.5 |
| TEST tract MdAPE v5.7 / ct / cls (%) | 40.9 / 44.8 / 50.8 | 26.7 / 35.2 / 41.2 | 25.3 / 32.2 / 41.3 |
| TEST urban tracts pred / obs v5.7 / cls | 0.74 / 0.62 | 0.86 / 0.64 | 0.81 / 0.55 |

The county model improves a lot (CV -5 to -14 %), tracts get much worse, more than with ct, in every tract class;
urban tracts are flattened further. The strongest case so far of county CV not measuring allocation quality: the
county-level fit is applied to cells whose feature values lie outside the county means it learned from, and the
boosted / linear candidates extrapolate worse there than v5.7's RF. Not adopted. Open (for Stefan): choose candidates
on TRAIN-county tracts (as strata does; TEST tracts stay held out) instead of county CV.

## County-class models: linear screening -> ML (request 2026-12-22, `docs/handoff/class_models_screen_request.md`; runbook section 39; code, not run)

Fix of the cls design. Stefan's point 3 meant: the class-wise linear regression shows which features matter in each
class (screening), and the ML model of that class is then fitted on the screened features only. In cls the OLS was one
candidate next to RF / LightGBM, which always got all of v5.7's features (+ plural). New version
`Dasy_CONUS_RF_v3_all_nby_clss` (`configs/conus_rf_v3_all_nby_clss.yaml` = the cls config + `class_models.screen_from:
ols_back_plc` + `screen_check: results/dasymetric/conus/Dasy_CONUS_RF_v3_all_nby_cls`); the cls version and its files
stay as they are.

- Unit: the county (TRAIN counties of the class, v5.7's 5 folds restricted to the class), as cls. Class = the fixed 2010
  DEGURBA level 1 class of the county (inherited from `county_type.csv`), the same in every year; merge rule unchanged
  (no class merged in the cls run).
- Screening per class and year = the `ols_back_plc` path (backward elimination by class CV RMSE from v5.7's features +
  plural). Recomputed in train; its kept list and CV RMSE must equal the cls run's `class_candidates.csv`, else train
  stops. The tracked lists (cls run): 1940 city `bui mu_ratio res_share elev nby` (plural dropped), intermediate `bui
  bldg_size mu_ratio dist_built res_share nby plural`, rural 8 features + plural; 1980 city `bldg_size res_share elev
  nby`; 2010 city `bui res_share elev nby`, intermediate 9 incl. plural, rural 9 incl. plural.
- Candidates: `rf_screen`, `lgbm_screen` = RF / LightGBM (same spaces, 60 candidates) on the screened set only; plural
  only if the screening kept it (so the city models of every year have no plural).
- Selection (fixed before fitting; `class_fit.SCREEN_RULE`): lower class CV RMSE on TRAIN counties; LightGBM only if RF
  is more than 1 % worse (within 1 %: RF, v5.7's family). The OLS screen is never the chosen model.
- Reported, not used to choose: both runs' candidates (incl. cls's chosen) with `cv_rmse_train`, TEST RMSE, and the
  median APE of TRAIN-county tracts (`class_screen.py tracts`: each candidate allocates the cells of its class's TRAIN
  counties, mass preserved per county, water mask as predict; tract = evaluated tracts of the cls tract file; the chosen
  candidates of cls / clss must reproduce their own tract pop_model, else stop). `tract_pick_*` = what a tract-based
  choice would have picked. TEST tracts stay untouched until the final comparison.
- Features: the cls county features are reused when the configs differ only in the screening keys and the scratch
  files have the sha256 of the tracked cls copies (`class_screen.py reuse`, login node); else the features job runs.
- Final comparison (`class_screen.py compare`): v5.7 / ct / cls / clss on TEST counties and TEST tracts, as
  `class_comparison.csv`; v5.7 / ct / cls rows must equal the tracked `class_models/class_comparison.csv`, else stop.
  Outputs `results/validation/conus/class_screen/` (`class_screen_comparison.csv`, `screen_candidates.csv`,
  `screen_chosen.csv`, `train_tract_candidates.csv`, `README.txt` with the cv_rmse_train / TEST wording).
- Expectation stated before the run: the screened RF is v5.7's family with fewer features; if tract MdAPE still drops
  far below v5.7 the county-class split itself (not the algorithm) is the cause.

### Linear screening -> ML: result (read 2026-12-23)

Checks: 9 `SCREEN =` lines equal cls's lists; chosen candidates of cls / clss reproduce their tract pop_model on the TRAIN
tracts (5,740 / 35,414 / 57,451); MATCH v5.7 / ct / cls (6,300 values). Chosen: 1940 city lgbm_screen, intermediate
rf_screen, rural lgbm_screen; 1980 city rf_screen, intermediate rf_screen, rural lgbm_screen; 2010 city rf_screen (tie),
intermediate rf_screen (tie), rural lgbm_screen.

| | 1940 | 1980 | 2010 |
|---|---|---|---|
| county CV RMSE v5.7 / cls / clss | 0.486 / 0.460 / 0.475 | 0.495 / 0.425 / 0.437 | 0.506 / 0.439 / 0.454 |
| all-TEST county MdAPE v5.7 / cls / clss (%) | 25.3 / 23.9 / 26.9 | 26.4 / 23.2 / 23.6 | 25.0 / 23.5 / 23.6 |
| TEST tract MdAPE v5.7 / cls / clss (%) | 40.9 / 50.8 / 54.9 | 26.7 / 41.2 / 45.1 | 25.3 / 41.3 / 45.0 |

TRAIN-tract MdAPE per class (reported, not used): v5.7 (pooled) vs the best of all 9 class candidates, 2010: city 30.3
vs 39.6, intermediate 25.2 vs 32.4, rural 17.3 vs 39.2; 1980 rural 19.1 vs 58.5. Even `rf` (v5.7's features and
algorithm, fitted on one class's counties) is far worse than the pooled v5.7 inside every class. So the loss comes
from splitting the training counties, not from the algorithm or the features. Likely mechanism (not yet measured): a
class's counties span a narrower range of county means; inside a county the cells range much wider (a rural county's
town cells are as dense as an intermediate county's mean), so a class model sees more cells outside its training
range and flattens them. The pooled model's training range covers more of the cells. Check: share of cells outside the
training range per class model vs pooled (as aggregation_diag did for v5.6). Not adopted.

## Stratum error decomposition (request 2026-12-23, `docs/handoff/stratum_decomp_request.md`; runbook section 40; code, not run)

Diagnosis only (no new model, nothing adopted). Question: how much of v5.7's tract error lies between strata (wrong
people per county x stratum) and how much within strata (wrong order of the cells inside a stratum)? The strata method
keeps v5.7's people per county x stratum and can only change the within part; if most of the error is between strata,
no score (cls / clss, PLURAL, NTL ...) can fix it inside the strata frame. `src/validation/stratum_decomp.py`
(`sbatch/stratum_decomp.sh`, `bash sbatch/submit_conus.sh stratumdecomp`; `stratum_decomp:` block of
`configs/external_grids.yaml`, everything else from `strata:`).

- Units: cells -> tracts / counties, 1940 / 1980 / 2010. Cells and strata exactly as the strata run
  (`strata.strata_strip` without score maps, `cap_allocation.year_pass`, `strata.prepare_year` with the base only):
  area type from PLURAL_Y with the strata run's t1 / t2 (`results/validation/conus/strata/breaks.csv`, never refitted),
  cell group built / undated / no_record; 9 strata + none (PLURAL nodata, all groups in one column). Checks (stop): the
  MATCH of prepare_year (v5.7 cells and tract file), cells / people per stratum = the strata run's `strata_cells.csv`,
  sum_s P = pop_model per tract, sum_s Q = census per county, v5.7 TEST rows = the strata run's `test_metrics.csv`.
- P[t, s] = v5.7 people of tract t's cells in s; Q[c, s] of county c. Tracts = v5.7's evaluated tracts
  (`tract_errors_{YEAR}.csv`), part train / test from `configs/conus_split.csv`. County class g = `degurba_2010` of
  `county_type.csv` (inherited by every tract of the county; town_suburb -> intermediate); tract class = 2020-DEGURBA
  breaks on the tract's own observed density (`tract_classes_2020/breaks.csv`, as class_screen).
- Part A: e = ln(pop_model / pop_obs) on tracts with both > 0 (others counted per year and set); var_total = between
  (tract-weighted variance of the county means) + within. R2_within = R2 of the county-demeaned e on the
  county-demeaned shares w = P / pop_model (OLS, no intercept, reference share dropped): strata9 (+ none if it has
  people), area3, group3, strata9_by_class (shares x county class; tracts of a county without a class left out). For
  all / TRAIN / TEST tracts.
- Part B: est_t = census_c x sum_s m_s P[t, s] / sum_s m_s Q[c, s] (c = the tract's county; m = 1 gives pop_model,
  checked; the calibrated cells keep the county sums = census, checked). ln m fitted on TRAIN tracts (obs > 0) by
  least squares of ln est - ln obs (bounds -5..5, start 0, analytic Jacobian); urban built = 1 (reference), none = 1.
  national = one set, by_class = one set per county class (fitted on that class's TRAIN tracts; no class -> m = 1).
  Identification rule (fixed before any result): fitted only with TRAIN people share >= 1 % and >= 50 tracts with
  w >= 0.1, else m = 1 (logged, `status` in `multipliers.csv`). Reported on TEST tracts (strata run parts + tract
  classes + county class) and on TRAIN tracts labelled in-sample: MdAPE, median pred / obs, d vs v5.7.
- Implementation detail: the est formula uses the tract's county for all its cells; the log gives the number / people
  share of tract cells lying in another county (0 in the test world; expected tiny on CONUS).
- Known counties (sanity): Wayne MI, New York NY, Cook IL, Suffolk MA, Middlesex MA in 1940 and 2010 (+ 1980): tracts,
  median e per method, urban-tract median pred / obs (`known_counties.csv`).
- Outputs `results/validation/conus/stratum_decomp/`: `tract_strata_{YEAR}.csv.gz`, `variance.csv`,
  `multipliers.csv`, `calib_metrics.csv`, `known_counties.csv`, `stratum_decomp.png`, `README.txt`.
- How to read it: a small R2_within with little TEST gain from the multipliers = the error is within strata (cell
  order), so a better score inside the strata could still help; a large R2_within with a clear TEST gain = a stratum
  bias (people per county x stratum) that the strata method cannot touch.

### Stratum error decomposition: result (read 2026-12-23, job 38198763, 2 min; 38198366 stopped on a check tolerance, fixed in 0f97dce)

Checks: MATCH x9 (v5.7 cells / tract file, strata cells, v5.7 TEST rows = the strata run), sums, no tract cells in
another county, DONE.

Part A (all evaluated tracts; e = ln(pred / obs)): variance total / between counties / within counties, and the share
of the within part explained by the stratum shares:

| Year | total | between | within | R2 strata9 | area3 | group3 | strata9 by class |
|---|---|---|---|---|---|---|---|
| 1940 | 1.23 | 0.19 | 1.03 | 0.29 | 0.07 | 0.19 | 0.30 |
| 1980 | 0.49 | 0.07 | 0.42 | 0.11 | 0.01 | 0.08 | 0.12 |
| 2010 | 0.38 | 0.02 | 0.36 | 0.15 | 0.01 | 0.11 | 0.16 |

Part B (TRAIN-fitted multipliers, TEST tracts, MdAPE %): v5.7 / national / by class: 1940 40.9 / 39.1 / 39.5 (12 TEST
counties), 1980 26.7 / 26.2 / 26.0, 2010 25.3 / 24.6 / 24.5 (strata score swaps 2010: 23.8; 1940 / 1980: no change).
Urban tracts do not gain (2010 29.8 -> 30.2), rural / intermediate do. Multipliers vs urban built: rural no_record
-> 0.007 (bound) in 1980, 0.05 in 2010; peri-urban / rural built 0.5-0.8; 1940 undated / no_record strata unidentified
(few TRAIN tracts outside cities) and fixed at 1. Known counties: Middlesex MA 1940 urban pred / obs 0.49 -> 0.78,
Wayne 0.60 -> 0.63, Cook (TRAIN) 0.78 -> 0.67.

Reading: most of the within-county tract error (71-89 %) is not a systematic stratum bias; mostly it is the cell
group (built / undated / no record), hardly the PLURAL area type. The best between-stratum correction gains 0.6-1.8 pp
on TEST tracts, less than the strata score swaps in 2010. "Within" here = everything a national (or per-class)
stratum multiplier cannot explain: cell order inside strata, county-specific stratum errors, tract-specific error. So
the room lies inside strata / counties; a within-stratum score candidate test (e.g. cls / clss) is not ruled out.

County-specific follow-up (local, 2026-12-23, tracked `tract_strata_{YEAR}.csv.gz` only; scripts + numbers in
`results/validation/conus/stratum_decomp/county_specific/`): counties with >= 20 evaluated tracts (62 / 457 / 644), tracts
split in half per county (5 seeds); county-demeaned e on the stratum shares, fitted on one half, R2 on the other half.
Decision rule fixed before: county-specific coefficients >= 0.15 more than national -> county-varying stratum allocation
is the lever; else within-stratum order. R2 out of sample, national / county-specific (ridge 1 / 0.1): 1940 0.25 /
0.25 / 0.25, 1980 0.10 / 0.11 / 0.10, 2010 0.12 / 0.13 / 0.14 (national in-sample 0.30 / 0.11 / 0.13). County-specific
stratum effects add nothing. A multiplicative version (multipliers per county, identification share >= 5 % and >= 5
tracts with w >= 0.1) fitted < 1 stratum per county on average and is not used. Result: the remaining 70-90 % of the
within-county tract error lies inside strata (cell order, tract-specific), not in a county-varying stratum split
(consistent with cap transfer's null result). Limit: counties with >= 20 tracts only (urban-leaning).

## Within-stratum scores (tract-trained) (request 2026-12-23, `docs/handoff/stratum_scores_request.md`; runbook section 41; code, not run)

User decision 2026-12-23 after the stratum decomposition (70-90 % of the within-county tract error lies inside the
strata, not in a county-varying stratum split): a score per stratum fitted on TRAIN-county tracts with feature
selection per stratum. One step past the strata precedent (a choice among a few scores on TRAIN tracts): coefficients
are learned on TRAIN-county tracts; TEST-county tracts stay out of every fit and choice. Recorded in
`docs/open_items.md`; Stefan to confirm the principle before it enters the method. `src/validation/stratum_scores.py`
(`sbatch/stratum_scores.sh`, `bash sbatch/submit_conus.sh stratumscores`; `stratum_scores:` block of
`configs/external_grids.yaml`, + `strata:` and `stratum_decomp:`).

- Units: cells -> tracts / counties, 1940 / 1980 / 2010, one job per year in parallel + a report job. Cells and strata
  as the strata run (`strata.strata_strip` + the year's cell features of the same cells in the same strip pass,
  `strata.prepare_year` with the base only; t1 / t2 of `strata/breaks.csv`, never refitted): 9 strata + none (PLURAL
  nodata, kept at v5.7). V[c, s] = v5.7's people of county c in stratum s (kept).
- Score: score_i = v57_i x exp(beta_s . z_i); cell_i = V[c, s] x score_i / sum over the county's cells of s (score sum
  0 -> v5.7's cells; v57_i = 0 stays 0, counted). beta_s = 0 = v5.7 exactly (checked: cells and tract file). Tract
  estimate = sum of its cells; loss on a set of tracts = RMSE of ln(est / obs).
- Features z per year: the era's cell features of `conus_rf_v3_all_nby.yaml` (`common.cell_features` on the cells; 1940 /
  1980 / 2010: bui, bldg_size, mu_ratio, dist_built, res_share, rent_share, elev, slope, nby) + plural (the PLURAL_Y
  cell value of the strata) + 2010 ntl / ntlv2 (cutout layers NTL / NTLV2). slog1p, then standardised per stratum on
  the stratum's cells of the TRAIN counties (sd 0 -> dropped, `features_used.csv`). The config check compares the
  lists with the model config's eras.
- Fitting tracts of a stratum (detail fixed in code): TRAIN-county tracts with obs > 0, pop_model > 0 and v5.7 people in
  the stratum (only their estimate changes with beta_s; tracts without the stratum would only dilute the CV).
- Fit: sum (ln est - ln obs)^2 + 1e-4 x n_tracts x |beta|^2, L-BFGS-B, analytic gradient (checked against central
  finite differences on the first stratum fitted, rel < 1e-4), |beta_k| <= 5, start 0; the other strata at their current
  beta; one pass in the order urban built, urban undated, ..., rural no_record. Cells = the stratum's cells in the
  counties holding cells of the fitting tracts; > 5,000,000 of them -> a fixed Bernoulli sample (seed 0, rate 5e6 / n),
  sums x 1 / rate. Every CV evaluation, the final allocation and every reported number use all cells (detail fixed in
  code: the CV of a fold is evaluated on all cells of the fold's counties, so the beta = 0 baseline and the fitted
  models are compared exactly). A synthetic check: with spatially structured features the sampled fit is unbiased at
  >= ~30 sampled cells per tract, attenuated with only a few; the log gives the median sampled cells per fitting
  tract (`median_fit_cells_per_tract` in `chosen.csv`).
- CV = the 5 folds of `configs/conus_split.csv` (TRAIN counties). Backward selection per stratum (as
  `class_fit.backward`): start with all z, drop the feature whose removal gives the lowest CV, stop when no removal
  lowers it. Kept only if its CV ln-RMSE is >= 0.5 % below beta_s = 0, else beta_s = 0; final beta_s = refit on all
  fitting tracts with the kept features. Fits of one backward step run in a worker pool (folds x candidates).
- Report (no further selection): TEST-county tracts by the strata run's parts + 2020-DEGURBA tract classes + 2010
  county class (`stratum_decomp.report_rows`): v5.7, strata (strata3's final 2010 set, recomputed = its
  `test_metrics.csv`; 1940 / 1980 = v5.7) and scores; the same on TRAIN tracts labelled in-sample; known counties as
  the decomposition.
- Checks (stop): beta = 0 everywhere = v5.7 cells and tract file; strata cells = `strata_cells.csv`; v5.7 TEST rows =
  the strata run's; strata3's 2010 set = its TEST rows; final county x stratum sums = V and county sums = census
  (rel 1e-6); tract sums of the final cells = the running estimates.
- Outputs `results/validation/conus/stratum_scores/`: `by_year/<Y>/` (the year jobs), `features_used.csv`,
  `selection_path.csv`, `chosen.csv`, `test_metrics.csv`, `train_metrics.csv`, `known_counties.csv`,
  `stratum_scores.png`, `README.txt`.
- How to read it: a TEST gain of scores over v5.7 (and over strata in 2010) with kept strata = tract-trained cell order
  carries to held-out counties; no kept stratum or no TEST gain = the within-stratum error is not learnable from these
  cell features at this level.

## PLURAL at county level only (request 2026-11-19, `docs/handoff/plural_countymean_request.md`; runbook section 25)

Background ("PLURAL on v5.7: result"): PLURAL improves county CV (-3 to -5 %) but worsens tracts in 1980 / 2010 by 2-6
points (rural most); SHAP: plural takes weight from the cell-separating features (nby / BUI / dist_built). Hypothesis:
plural separates counties (good for the county prediction) but its cell values blur the allocation inside a county.
Test without retraining: the trained pq5 / plc models predict with every cell's plural = its county's plural. A cause
check, not a selection (the user decides). Code 2026-11-19, not run (`bash sbatch/submit_conus.sh pluralcm`).

| Topic | Decision |
|---|---|
| Prediction option | Model-config `plural: {cell_value: cell \| county_mean}` (`common.check_plural`; default cell = every earlier version, kept out of the loaded block so earlier configs load unchanged). county_mean (`predict.county_plural`): a cell's plural = the `plural` of its 2010 county in the model's `<era>/features/county_features.csv` of the same year (the value the model was trained on; zone_id / GISJOIN checked against the zone table). Other features, water mask, mass preservation, NoData rules unchanged. A used county without a county-feature row (no unmasked cell) gets 0 and must be skipped after pass 1, else stop |
| No retraining | Model-config `model_from: <version>`: `predict.py` reads the era models, county features, plural breaks and nby_age factors from `<out-root>/<name>/<model_from>/<era>/`; `county_features.py` / `train.py` refuse such a config. Before predicting, the loaded model must give the source's TEST predictions (`model/test_predictions.csv`) from its county features (rtol 1e-9; same model = same county numbers), else stop. Model / county-feature / breaks sha256 + the era's `cv_summary` row -> log line `MODEL ...` and `<version>/<era>/model_from.json` (copied to `results/dasymetric/conus/<version>/<era>/`) |
| Versions | `Dasy_CONUS_RF_v3_all_nby_pq5cm` (pq5's models), `Dasy_CONUS_RF_v3_all_nby_plccm` (plc's models): `configs/conus_rf_v3_all_nby_{pq5,plc}cm.yaml` = the PLURAL config + `model_from` / `compare_with` the PLURAL version + `cell_value: county_mean` (checked by `plural_countymean.py config`, login node). 1940 / 1980 / 2010. Predict + tract validation (gap counties = v5.6's, as before) |
| Model hashes | Login node before submitting: `plural_countymean.py snapshot` -> `logs/conus_pluralcm_models.json` (sha256 of the reused model / county features / breaks files on scratch). The compare checks `model_from.json` = snapshot = the model file on scratch now, else stop |
| Variance split | Job `pluralcm_variance` (no model, beside the predicts): over the study cells (the unmasked cells of v5.7's counties = the cells averaged into the county features) the variance of plural (bilinear value; pq5 class with pq5's breaks), bui, nby, bldg_size split into within counties (sum over counties of the within-county sum of squares / total sum of squares) and between; 1940 / 1980 / 2010; two strip passes. First the county means of the pass must equal the county features (v5.7 bui / nby / bldg_size, plc plural, pq5 plural; rtol 1e-9), else stop -> `pluralcm_variance_split.csv` |
| Built contrast | In the compare: per county, mean weight (people / km2 after allocation) of built cells (BUI > 0) / of BUI = 0 cells, and of BUI = 0 cells with NobuiltYear > 0 / = 0 (water-masked cells left out); county median + 10 / 90 % (+ the group densities, share of counties with ratio < 1); v5.7, pq5, pq5cm, plc, plccm. People of this pass = people of the cell pass, else stop |
| Comparison | `plural_countymean.py compare`: the five versions, 1940 / 1980 / 2010: county on ALL TEST counties (`v54_nby_compare.county_rows`; a cm version gets its PLURAL version's rows, column `county_from`: same model and county features), tract MdAPE / MAPE (all, kept / excluded t070, no_gap / gap, four density classes; `plural_compare.tract_rows`), `d_mdape` (vs v5.7), `d_mdape_orig` (cm vs its PLURAL version), people on BUI = 0 cells (`nobuilt_compare.cell_sums`), built contrast, variance table (logged) |
| Stop rule | Before writing: v5.7 / pq5 / plc / areal weighting rows = `plural_grid_v57/plural_v57_comparison.csv` (county, tract, cells; 1e-9), their cell rows = `plural_v57_cells.csv`; the model check above; tract rows of a cm version without a model check. Checked locally 2026-11-19 on the tracked files: 135 rows MATCH |
| Interpretation | Fixed 2026-11-19 before the results, logged first: per pair (pq5 / pq5cm, plc / plccm) and year, tract MdAPE of all tracts, judged where \|P - v5.7\| > 1.0 pp: `cell_level` = \|Pcm - v5.7\| <= 0.5 pp (the cell values of plural cause the loss); `county_level` = \|Pcm - P\| <= 0.5 pp (the changed county prediction causes it); `beyond_v57` / `further` = more than 0.5 pp past v5.7 / further from v5.7 than P; `partial` = in between, with recovered = (P - Pcm) / (P - v5.7); `not_judged` otherwise. Other sets: the same numbers, not judged -> `pluralcm_rule.csv`, `RULE` lines |
| Output | `results/validation/conus/plural_grid_v57/countymean/pluralcm_{comparison,cells,built_contrast,rule,model_check,variance_split}.csv`; no figure. `plural_grid_v57/` and the earlier tables read only |
| Tests | `tests/test_pluralcm.py`: configs + mutations; default cell_value byte for byte = the code of 7508b5f (`git show`) and = explicit `cell_value: cell`; county_mean: cell plural = county value (constant), prediction by hand, mass preserved, strips = whole window, model files unchanged (sha256 = model_from.json), a changed source TEST prediction stops; snapshot / model check; variance split and built contrast = brute force, a changed county feature stops; compare on a synthetic world whose earlier tables come from the earlier scripts (cm county rows, tracts, d_mdape, the rule by hand; changed numbers / failed or missing model check / snapshot mismatch stop); the tracked numbers |

## BUI outliers (bui_qa, job 34921582)

Unit confirmed from `BUI_README.txt`: "indoor building gross area sum per pixel area in square feet". A 250 m cell is
672,700 sq ft; a very dense Manhattan cell (floor area about 20 x land) is about 1.3e7 sq ft. p99.99 of positive
cells is 6.9-8.1e6 (plausible). Cells above 3e7: 10 (1920), 119 (1960), 298 (2010); above 1e8: 3, 27, 86. Of the top
50 per year, 27-35 are more than 100 x their 3 x 3 neighbour median, and several have BUPL 0 or 2 (e.g. Ingham MI
1920: BUI 3.1e8 with 2 buildings; Carson TX 1920: two cells 8.8e7 with 0 BUPL, county pop 3,078). These are record
errors, not dense cores; they pull county population into single cells.

**Treatment (decided 2026-10-27, with the user):** a cell with BUI > 3e7 sq ft (about 45 x its land area, beyond any
real block) is a record error; its BUI is replaced by the median BUI of its 3 x 3 neighbours (the cell itself left
out). BUPL, BUPR and Land_Use are not changed. Applied in the cutout to every year, logged per year (cells replaced,
before / after values, top cells) and listed in a QA CSV. Affects 10 / 119 / 298 cells (1920 / 1960 / 2010) of
about 1.8 / 4.5 / 10.9 million built cells. The raw HISDAC files are not changed. Massachusetts runs are unchanged
(its config has no cap); the same submission counts the Massachusetts cells above 3e7 from the raw files.

## BUI fix and v3 base rerun (request 2026-10-27; run steps `docs/runbooks/Running_CONUS.md`, section 3)

| Topic | Decision |
|---|---|
| Where | separate step after the cutout: `src/grid/bui_fix.py` (`sbatch/bui_fix.sh`), in place on the cutout's `layers/BUI/`. The first run moves the original to `layers/BUI_raw/{YEAR}_BUI.tif`; every run reads `BUI_raw` and writes `layers/BUI/` again, so a rerun gives the same file. Simpler than inside `make_cutout.py` (no re-cut of the other layers). Re-cutting BUI (`--layers BUI`) needs a new `bui_fix` run |
| Switch | `bui_cap: {max: 3.0e+7, replace: neighbour_median}` in `configs/conus_study_area.yaml`; without the block (Massachusetts `study_area.yaml`) `bui_fix.py` refuses to change a cutout and only `--check` counts |
| Rule | BUI > max -> median of the 3 x 3 neighbours, the cell itself out; neighbours outside the window, with nodata or themselves above max are left out; none left -> 0. Always the original neighbour values (order-free). A cell exactly at max is kept. Nodata stays nodata |
| Strips | `--block-rows` strips (512) read with one halo row above and below: strips = whole window = a brute-force loop (`tests/test_bui_fix.py`, strips of 1, 7, 512 rows) |
| QA | `results/cutout/conus/bui_fix_summary.csv` (per year: cells above max, set to 0, max before / after, BUI sum before / after, share removed) and `bui_fixed_{YEAR}.csv` (every replaced cell: row, col, lon, lat, county, BUI before / after, neighbours in the window / used / above max, BUPL); the 15 largest per year in the log |
| Massachusetts | count only: `bui_fix.py --check --hisdac-dir` on the raw HISDAC BUI over `results/cutout/massachusetts/window.json` (the scratch cutout may be purged) -> `results/cutout/massachusetts/bui_check_summary.csv` (+ `bui_check_{YEAR}.csv` for years with cells above 3e7). Nothing is written in any cutout |
| Versions | `Dasy_CONUS_RF_v1_bui` = v1 on the fixed cutout (1920, 1960, 2010; `compare_with: Dasy_CONUS_RF_v1`): the effect of the fix alone. `Dasy_CONUS_RF_v3_bui` = v3 on the fixed cutout for 1920, 1960, 2010 (1920: v1's 1920 features + `elev`, `slope`; `compare_with: Dasy_CONUS_RF_v3`, which has no 1920, so 1920 has no CV / test comparison in train). Same split and folds. The old v1 / v3 outputs are not overwritten |
| Validation | tract validation 1920 / 1960 / 2010 with the density classes for both |
| County maps | 2010, v1_bui / v2 / v3_bui / v4 on the same 4 counties; differences against v1_bui; BUI drawn = fixed BUI. `place_points` CRS bug fixed (`place_dist.crs_label` takes pyproj and rasterio CRS; `tests/test_place_dist.py`) |

## Model family (request 2026-10-27; run steps `docs/runbooks/Running_CONUS.md`, section 4)

RF, LightGBM, XGBoost and CatBoost under the same conditions, to choose the model before the run over all years.

| Topic | Decision |
|---|---|
| Versions | `Dasy_CONUS_RF_v3_n60`, `Dasy_CONUS_LGBM_v3_n60`, `Dasy_CONUS_XGB_v3_n60`, `Dasy_CONUS_CAT_v3_n60` (`configs/conus_{rf,lgbm,xgb,cat}_v3_n60.yaml` = `conus_rf_v3_bui.yaml` with only `model`, `models` and `search.n_iter` changed). `Dasy_CONUS_RF_v3_bui` (20 candidates) stays as it is, for reference |
| Features | exactly v3_bui's: its `<era>/features/county_features.csv` (1920, 1960, 2010; BUI-fixed cutout) is copied into each version by `submit_conus.sh models`, nothing recomputed. Prediction computes the cell features from the same cutout |
| Split / folds | `configs/conus_split.csv`. `folds_from` can't be combined with `split` (`common.load_config` stops), and it is not needed: the split table gives v3_bui's folds, and train.py checks them against v3_bui's saved out-of-fold predictions (`compare_with: Dasy_CONUS_RF_v3_bui`, error if a fold differs) |
| Search | RandomizedSearchCV, 60 candidates for every model, 5-fold county CV, scoring negative RMSE of log density, `random_state` 42; no early stopping (same CV procedure as RF). Tracts are never used in the search |
| Threads | parallel candidates only (`--n-jobs` = cores); each model single-threaded and quiet: RF / LightGBM / XGBoost `n_jobs=1`, CatBoost `thread_count=1`; `verbose=-1` / `verbosity=0` / `verbose=0`, CatBoost `allow_writing_files=False`; XGBoost `tree_method: hist` (`src/dasymetric/models.py`). Seeds `random_state` / `random_seed` 42 |
| Space syntax | `models.<name>.space`: a list = one of the values (as before; the Massachusetts configs are unchanged), a dict = a distribution: `{dist: loguniform, low, high}` = `scipy.stats.loguniform(low, high)`, `{dist: uniform, ...}` = `uniform(low, high - low)`, `{dist: randint, ...}` = `randint(low, high + 1)` (high included). With a distribution the search draws `n_iter` candidates; with lists only, at most the number of combinations. An era's `params:` still replaces a key with `[value]`. The space and the chosen values go to the log and `metrics.json` (`search_space`, `fixed_params`, `best_params`, `n_candidates`, `search_seconds`, `train_seconds`) |
| RF | `n_estimators` randint 200-1000, `max_depth` [null, 5, 10, 15, 20, 30], `min_samples_leaf` randint 1-10, `max_features` [sqrt, 0.33, 0.5, 0.75, 1.0] |
| LightGBM | `n_estimators` randint 200-2000, `learning_rate` loguniform 0.01-0.2, `num_leaves` randint 7-63, `min_child_samples` randint 5-50, `subsample` uniform 0.5-1.0 (fixed `subsample_freq: 1`), `colsample_bytree` uniform 0.5-1.0, `reg_lambda` / `reg_alpha` loguniform 1e-3-10 |
| XGBoost | `n_estimators` randint 200-2000, `learning_rate` loguniform 0.01-0.2, `max_depth` randint 3-8, `min_child_weight` randint 1-10, `subsample` / `colsample_bytree` uniform 0.5-1.0, `reg_lambda` / `reg_alpha` loguniform 1e-3-10 |
| CatBoost | `iterations` randint 300-2000, `learning_rate` loguniform 0.01-0.2, `depth` randint 4-8, `l2_leaf_reg` loguniform 0.1-10, `rsm` uniform 0.5-1.0, `subsample` uniform 0.5-1.0 (fixed `bootstrap_type: Bernoulli`) |
| Prediction | unchanged: whole CONUS (allocation divides by the county's cell sum, so it can't be limited to tracted areas), w = exp(y_hat), county mass preserved. The fitted model is pickled with joblib as before (`<model>.joblib`) |
| Env | `xgboost>=2.1.4`, `catboost>=1.2.8` added to `envs/hisdac/environment.yml` (conda-forge). CatBoost 1.2.7 has no `__sklearn_tags__` and fails in RandomizedSearchCV with scikit-learn >= 1.6 (seen locally 2026-10-27), hence the pin. `sbatch/test_env_hisdac.sh` runs a search with a distribution, a pickle round trip and SHAP for LightGBM, XGBoost, CatBoost; every job of the chain waits for it |
| Gap counties | `tract_validate.py --gap-share 0.05` (CONUS; default off, so Massachusetts is unchanged): county BUI floor area per person = mean `bui` x (`n_cells` - `n_masked`) / `pop` from the version's `county_features.csv`; below 5 % of that year's median over the counties = gap county (533 / 479 / 416 in 1920 / 1960 / 2010, reproduced from the v3_bui features). Parts `no_gap` and `gap` next to all / train / test, columns `gap_counties`, `gap_tracts`; `gap` column in `tract_errors_{YEAR}.csv`. v3_bui is validated again to get them |
| Comparison | `src/validation/compare_models.py` (`sbatch/compare_models.sh`, end of the chain) -> `results/validation/conus/model_comparison.csv`: per version (4 x n60 + v3_bui) and year CV RMSE mean / sd, CV R2, TEST RMSE / R2, tract MdAPE / MAE / R2 (log pop) for all / train / test / no_gap / gap, MdAPE per density class, areal weighting MdAPE, chosen hyperparameters, train time (empty for v3_bui, trained before the timing was recorded); a summary per year in the log |
| County maps | 2010, the same 4 counties, the four n60 models (differences against RF n60) |
| Choice | tract validation first (all tracts, density classes, no_gap), county TEST R2 second (`docs/open_items.md`) |
| Resources | train 16 cores, 2 h (3 x the candidates of v3_bui, whose train took ~9 min; boosting time unknown); predict, validate, maps as the bui chain |

## Implementation decisions (2026-10-23)

Made while implementing; each is the simplest option consistent with the decisions above.

| Topic | Decision |
|---|---|
| Config files | `configs/conus_study_area.yaml`, `configs/conus_rf_v1.yaml`, `configs/conus_rf_v2.yaml` (flat in `configs/`: model configs resolve paths from the repo root). Massachusetts files unchanged |
| Window | `window: full` = the whole HISDAC raster; zones are 2010 counties, the same `zone_id` in every year |
| Census input | `src/census/conus_counties.py` -> `$DATA_ROOT/processed/census_conus/counties_{YEAR}.gpkg` (2010 polygons sorted by GISJOIN; `pop` = CSV value). Status `ok` (pop > 0), `filled_nhgis` / `filled_nhgis_alloc` (2010 polygon without a CSV row, pop from NHGIS, area ratio within / outside 0.95-1.05; added 2026-10-24, see "Known input errors"), `no_value` (no value), `zero_pop` (0). `ok`, `filled_nhgis`, `filled_nhgis_alloc` are allocated; `ok` + `filled_nhgis` are trained on / scored; the others are NoData |
| Counties that can't be allocated | `unusable: skip`: a used county with 0 cells (cell-centre rasterization) or no unmasked cell is dropped with a warning and is NoData (Massachusetts still stops) |
| Per-year models | one era per year (`Y1920`, `Y1960`, `Y2010`); v2 lists `years: [1960, 2010]` (1920 = v1) |
| Split | `configs/conus_split.csv` (`src/dasymetric/make_split.py`, seed 42): the CSV's 3,105 CONUS counties, 2,483 train / 622 test; test = round(0.2 x n) per state, so DC (1 county) has no test county. Folds: train counties in random order, fold = position mod 5 (a GroupKFold with one county per group): 497/497/497/496/496. 2026-10-24: + the 4 counties without a CSV row as train (`--append-train`, existing rows unchanged) -> 3,109 counties, 2,487 train, folds 498/498/497/497/497 |
| Test score | `test_rmse`, `test_r2` in `metrics.json`, `test_predictions.csv`; v2 also scores v1's saved test predictions on the same rows |
| Jobs | the Massachusetts stage scripts with `CONFIG=` (and `CENSUS_DIR=`, `COVERAGE=`) passed by `sbatch/submit_conus.sh`, which also holds the CONUS resources |
| Tract validation | all states; metrics for `all`, `train`, `test` (part of the 2010 county the tract lies in); the totals QA by nominal county (`coverage_by_county`) is skipped, because the zones are 2010 counties |
| Layers not cut | FBUY, NobuiltYear (`age` dropped). DEM added 2026-10-27 for v3 / v4, NTL (2000 / 2010) and NTLV (VIIRS-like, 2000 / 2010) 2026-10-28 for v3_ntl / v3_ntlv |
| JRC no data | counted as water as in Massachusetts; checked only there (open sea). From the pilot on, `water_frac.py` logs the share inside study cells (`study_jrc_nodata_mean`, `study_cells_jrc_nodata_gt50` in `water_qa.csv`) and per county (`qa/water_jrc_nodata_by_county.csv`, top 20 in the log); decide from it before the full run |

## Order

1. Scale review of each stage (above) and a resource estimate per job (memory, time, disk). Done 2026-10-23.
2. Trial (1960 only, v1; prediction timed on 3 strips, nothing written): measures time and memory
   (`docs/runbooks/Running_CONUS.md`, step 0). Adjust the resources in `sbatch/submit_conus.sh` from it.
3. Pilot: CONUS cutout for 1920, 1960, 2010 + water mask + distances; census input on 2010 polygons; split
   table (`configs/conus_split.csv`, made 2026-10-23); per-year features, train (v1, v2), predict, tract validation.
4. Review time, memory and results. Done 2026-10-27: v3 chosen (above).
5. BUI fix in the cutout; rerun v3 for 1920, 1960, 2010 (1920 not run with terrain yet); county maps (bug fixed).
   Code 2026-10-27 ("BUI fix and v3 base rerun"; `bash sbatch/submit_conus.sh bui`).
6. Model family: RF / LightGBM / XGBoost / CatBoost on v3_bui features, 1920 / 1960 / 2010, chosen by tract
   validation + county TEST R2 (`docs/handoff/conus_models_request.md`). Code 2026-10-27 ("Model family";
   `bash sbatch/submit_conus.sh models`).
7. Then the remaining years (1900-2010) with the chosen model and v3 features, then 2020. Code 2026-10-27 ("All
   census years"; `bash sbatch/submit_conus.sh all`). Done 2026-10-27 ("All census years result"). Next: 2020.
8. NTL test for 2000 / 2010 (`Dasy_CONUS_RF_v3_ntl` vs v3_all). Code 2026-10-28 ("NTL test";
   `bash sbatch/submit_conus.sh ntl`). If NTL helps, 2020 gets it too. Ran 2026-10-28 ("NTL test result").
9. VIIRS-like NTL test for 2000 / 2010 (`Dasy_CONUS_RF_v3_ntlv` vs v3_all and v3_ntl). Code 2026-10-28 ("VIIRS-like
   NTL test"; `bash sbatch/ntlv_download.sh`, `sbatch --wait sbatch/ntlv_check.sh`, `bash sbatch/submit_conus.sh ntlv`).
   Ran 2026-10-28 ("VIIRS-like NTL test result"): night light left out of the base model.
10. External comparison: v5.4 vs GHS-POP, WorldPop, GPW v4.11, GRUMP v1, Fang & Jawitz (M3, M5) on the same tracts.
   Code 2026-10-28 ("External comparison"; `bash sbatch/external_download.sh`, `bash sbatch/submit_conus.sh external`).
   Redone with v5.6 (+ v5.4 column, MAPE, input class) + city maps: code 2026-11-03 ("External comparison with v5.6";
   `bash sbatch/submit_conus.sh externalv56`), not run yet.
