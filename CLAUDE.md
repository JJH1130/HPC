# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project status

Dissertation plan (Ch1 dasymetric population, Ch2 settlement patch trajectories + hazard exposure decomposition,
Ch3 ConvLSTM BUI projection + SSP downscaling): `docs/proposal/research_plan.md` (+ the proposal docx files there). The
goal is all three chapters; read it before planning Ch2 / Ch3 work.

This repository is an early-stage project (MIT licensed, Jaeheon Jung) for computational work on CU
Boulder's Alpine HPC cluster. Structure so far: `sbatch/` (Slurm submission scripts + `cluster_env.sh`,
the one place this repo's Alpine paths live), `logs/` (tracked job logs pulled back from the cluster),
`src/` (project code), and `environment.yml` (the `analysis` conda env: numpy, pandas,
matplotlib, JupyterLab; conda-forge only). On Alpine the env lives at
`/projects/jaju1407/software/envs/analysis`; build/update steps are in
`docs/runbooks/Creating_Cluster_Envs.md`, and `sbatch/test_env_analysis.sh` checks it. Locally:
`conda env create -f environment.yml`. A second env, `hisdac` (rasterio/geopandas/LightGBM/XGBoost/CatBoost/SHAP/exactextract
stack for the HISDAC_US_V2 work), is defined in `envs/hisdac/environment.yml`, lives at
`/projects/jaju1407/software/envs/hisdac`, is built per `docs/runbooks/Creating_Env_hisdac.md`, and
is checked by `sbatch/test_env_hisdac.sh`. First pipeline stage: `src/census/prepare_census.py` (NHGIS
county pop + boundaries → `counties_{YEAR}.gpkg` in ESRI:102039; manual fixes in `configs/nhgis_*.csv`, rules in `docs/census_preprocessing.md`),
run by `sbatch/census_prepare.sh` per `docs/runbooks/Preparing_Census.md`. `src/census/std_county_check.py` (`sbatch/std_county_check.sh`,
`docs/runbooks/Checking_Std_Counties.md`) compares Stefan's county CSV by 2010 FIPS (`data/census_std/`, tracked in git) with the nominal counties
(stable / boundary_change / missing per county-year → `results/census_std/`) and writes `counties_std_2010.gpkg`.
`src/census/prepare_tracts.py` (`sbatch/tract_prepare.sh`, `docs/runbooks/Preparing_Tracts.md`, rules in `docs/tract_preprocessing.md`;
population column per source table from the codebooks, overrides in `configs/nhgis_tract_tables.csv`) turns NHGIS extract nhgis0002 into
`tracts_{YEAR}.gpkg` (1910–2020, `$DATA_ROOT/processed/tract`) + QA/coverage CSVs in `results/tract/`, for fine-scale validation. `src/validation/tract_validate.py` (`sbatch/validate_tract.sh --version <v>`,
`docs/runbooks/Validating_Tracts.md`, design `docs/validation_tract.md`) scores a dasymetric version's Massachusetts predictions against those tracts
and an areal-weighting baseline (+ totals QA; metrics for all / small / non-small tracts and observed-density classes `dens_*`) → `results/validation/<name>/<version>/`;
`src/validation/county_maps.py` (`sbatch/county_maps.sh`) draws zoomed county maps of several CONUS versions side by side;
`src/validation/external_compare.py` (`sbatch/external_compare.sh inventory|extract|evaluate`; products, years, paths and US
input units in `configs/external_grids.yaml`; data fetched by `sbatch/external_download.sh` on a login node into
`$DATA_ROOT/raw/external/`) sums external population grids (GHS-POP, WorldPop, GPW v4.11, GRUMP v1, Fang & Jawitz M3 / M5)
per tract in each grid's own CRS with exactextract (`extract`, one job per product, sums on scratch) and compares them with
our versions and areal weighting on the same tracts (`evaluate`: tracts the product covers without nodata; config
`reference` = v5.6 picks the tracts, `compare_versions` = v5.4 on the same tracts, rows from their `tract_errors_{YEAR}.csv`;
MdAPE + MAPE; column `input_unit_class` block / county / unverified, block products dashed = reference, not a competitor;
`--strict-sums` stops on missing sums) -> `results/validation/conus/external/external_comparison_v56.csv` + figure (the v5.4
`external_comparison.csv` of 2026-10-30 kept); `src/validation/external_city_maps.py` (`sbatch/external_city_maps.sh`,
`city_maps:` block of the same config; `--check` = inputs only) draws 40 x 40 km boxes of v5.6 next to GHS-POP / F&J M5
(+ WorldPop 2010) for Denver / Salt Lake City / Chicago / Boston, 1980 / 2010, products moved to our 250 m cells with
population kept (k x k sub-points per pixel), masked cells grey, + totals / 1 km Spearman / BUI = 0 share ("agreement,
not accuracy"; 0-people cells white, masked grey: `for_imshow`) -> `results/validation/conus/external/city_maps_internal_with_fj/` (renamed from `city_maps/`: internal, not for the meeting);
`src/validation/external_city_meeting.py` (`sbatch/external_city_meeting.sh`, `city_meeting:` block) reuses it for the
meeting figures, Boston / Denver / Chicago, 2010: v5.6 | GHS-POP | WorldPop, 1980: v5.6 | GHS-POP (one figure size /
layout); maps + 1 km block scatter on one fixed square range 0.01 - 30,000 per km2 (= the Spearman
blocks; checked in the run), gap blocks of every city and year (v5.6 / GHS < 0.25, GHS >= 1,000 per km2; `gap_blocks.csv`) vs HISDAC BUI / NobuiltYear
(`$HISDAC_DIR/FBUY/NobuiltYear.tif`, NA without it); rho / totals / gap table compared with the previous outputs
(+ `--compare-with` the city maps summary) before writing, a difference stops -> `results/validation/conus/external/city_maps_meeting/`;
`src/validation/compare_models.py` (`sbatch/compare_models.sh`) tabulates CV / TEST / tract metrics of several versions
(`model_comparison.csv`; for one version over years `--out summary_by_year.csv --plot ... --repro-with <version>`;
`--years` filters, `--rank-features ntl ntlv` adds a feature's permutation / SHAP rank; logs tract MdAPE by part side by side);
`--gap-share 0.05` (CONUS) adds tract parts without / within BUI gap counties;
`src/validation/metrics_over_time.py` (`sbatch/metrics_over_time.sh`; also runs locally, tracked files only) adds county
MdAPE / MAPE / R2 for TEST and CV counties (exp(y_hat) x the target's area_km2 vs census, before allocation) and tract
MdAPE on fixed county sets (counties tracted in every year from 1910 / 1920 / 1940 / 1960) next to all tracts ->
`county_metrics_by_year.csv`, `fixed_tract_metrics.csv`, `mdape_over_time.png` in `results/validation/conus/<version>/`;
`src/grid/record_uncertainty.py` (`sbatch/record_uncertainty.sh`; `BUPR_contemp.tif` from `sbatch/hisdac_extra_download.sh`,
login node) measures the HISDAC records without a built year per 2010 county (`ratio_A_contemp` = (contemp - BUPR_2015) /
contemp, only with contemp - not in the Dataverse BUPR.tar, asked of Stefan; `ratio_A_nby` = NobuiltYear / (BUPR_2015 +
NobuiltYear) (+ `_2020`); `ratio_B_<year>` = NobuiltYear / (BUPR_year + NobuiltYear); both A ratios -> `a_compare.csv`;
no contemp + a 0/1 NobuiltYear = value distribution only, exit 0), vs the BUI gap counties, and threshold tables per
ratio (column `measure`) -> `results/hisdac_uncertainty/` (diagnosis only);
`src/grid/uncertainty_filter.py` (`sbatch/uncertainty_filter.sh`) turns that table + the BUI_2015 county sums into one fixed
exclusion set per threshold (`ratio_A_nby >= t`, t = 0.9 / 0.7 / 0.5, or the fixed records / area rules at 5 % of the
median) -> `results/hisdac_uncertainty/excluded_counties_t{090,070,050}.csv` + summaries, used by
`configs/conus_rf_v3_u{090,070,050}.yaml` (v5.4 settings, 1920 / 1960 / 2010 / 2020, `exclude_counties:` = out of search,
fit and TEST in `train.py`, which writes `excluded_predictions.csv`; still allocated by `predict.py`);
`src/validation/filter_compare.py` (`sbatch/filter_compare.sh`; also runs locally) compares v5.4 and the three on the
common TEST counties (a), the TEST counties excluded at 0.9 (b, imputed) and tract parts, with the selection rule fixed
before the results (lowest mean of (a) and (b); within 1 pp the one keeping more counties; the user decides) ->
`results/validation/conus/uncertainty_filter/` (t = 0.7 chosen: v5.6 = `Dasy_CONUS_RF_v3_u070`, the final version, 13 eras 1900-2020 with
v5.4's features per year; `docs/conus_plan.md` "v5.6 all years"; summaries next to v5.4 by `compare_models.py
--exclusions <excluded_counties_t070.csv>` (tract MdAPE of kept / excluded counties; other versions dotted in the figure)
and `metrics_over_time.py --compare-with Dasy_CONUS_RF_v3_all`). PLURAL grid test (`docs/conus_plan.md` "PLURAL grid test"): cutout layers `PLURAL` (bilinear) /
`PLURALC` (cubic, `clip: [0, 1]` = a `make_cutout.py` layer option) from Siqiao's 900 m grid, 1940 / 1980 / 2010;
`src/grid/plural_qa.py` (`sbatch/plural_qa.sh`) measures the leak of the 0 fill outside the US into coast / border cells
(weight of outside pixels, edge vs interior, points) -> `results/cutout/conus/plural_qa.csv`; feature `plural` with a
model-config block `plural: {layer, classes, breaks: quantile|equal}` (`common.plural_setup`: quantile breaks over the
year's study cells -> `<era>/features/plural_breaks.csv`, checked again by `predict.py`); configs
`conus_rf_v3_u070_{plc,plcc,pq3,pq5,pe3,pe5}.yaml` (v5.6 + plural); `src/validation/plural_compare.py`
(`sbatch/plural_compare.sh`, + county maps of v5.6 / plc / the best classed variant by a fixed rule; also runs locally)
-> `results/validation/conus/plural_grid/`. County feature aggregation diagnosis (Stefan item 5, `docs/conus_plan.md`
"County feature aggregation: diagnosis", runbook section 15): `src/validation/aggregation_diag.py`
(`sbatch/aggregation_diag.sh`, `bash sbatch/submit_conus.sh aggdiag`; no training / prediction) re-reads v5.6's cells of
1960 / 2010 as `county_features.py` does (mean must equal `county_features.csv`, else stop) + its `pop_{YEAR}.tif` ->
cells / allocated people outside the training county range per feature, built-cell mean / median, all-cell median,
built share, top 10 % BUI share, Gini, Spearman, tract MdAPE per county (>= 5 tracts) by concentration ->
`results/aggregation/conus/`. Built-cell aggregation test (`docs/conus_plan.md` "Built-cell aggregation test", runbook
section 16): model-config block `aggregation: {<feature>: mean | built_mean, built_local: {window: k}}` (default = all-cell
mean, outputs unchanged; `common.check_aggregation`), feature `built_local` (share of built cells among the study cells
in a k x k window, `common.built_local_rows`, halo rows per strip), configs `conus_rf_v3_u070_bc{3,5,9}.yaml` (v5.6 +
built_local + built-cell means, 1960 / 2010), `tract_validate.py --gap-version` (gap counties of another version),
`src/validation/builtcell_compare.py` (`sbatch/builtcell_compare.sh`; window k by county CV RMSE, + county maps) ->
`results/validation/conus/builtcell/`. NobuiltYear feature test (`docs/conus_plan.md` "NobuiltYear feature test", runbook
section 19): static cutout layer `NOBUILT` (HISDAC `FBUY/NobuiltYear.tif`, int32), features `nby` (the layer) and `nby_age`
(nby x f_c(year), f_c = 2010-county sum of BUPR_year / BUPR_2015 from `county_record_uncertainty.csv`, clipped 0-1, 1 where
BUPR_2015 = 0; model-config block `nby_age: {bupr_ref: ...}`, `common.nby_age_setup`; factors -> `<era>/features/nby_age_factor.csv`,
checked again by `predict.py`), configs `conus_rf_v3_u070_{nby,nbya}.yaml` (v5.6 + one feature, 1910 / 1940 / 1960 / 1980 / 2010),
`src/validation/nobuilt_compare.py` (`sbatch/nobuilt_compare.sh`; tract / county rows as plural_compare, people on BUI = 0 /
NobuiltYear > 0 cells, city gap blocks of the meeting maps per version (v5.6's = `gap_blocks.csv`, else stop), ranks; no
selection rule; the table part also runs locally) -> `results/validation/conus/nobuilt/`. v5.4 + NobuiltYear without the filter
(`docs/conus_plan.md` "v5.4 + NobuiltYear (no filter)", runbook section 20): `configs/conus_rf_v3_all_nby.yaml` (v5.4 + nby, no
`exclude_counties`, the same five years), `src/validation/v54_nby_compare.py` (`sbatch/v54_nby_compare.sh`; v5.4 / v5.4 + nby /
v5.6 / v5.6 + nby; county metrics on ALL TEST counties = test_predictions + the TEST part of excluded_predictions, kept /
excluded t070 labelled; CV only in columns named by the CV county set; tracts / cells / city gap blocks reuse
nobuilt_compare (`city_table(strict_mask=False)` logs a differing mask), v5.6 rows must equal the `nobuilt_*.csv`, else stop)
-> `results/validation/conus/nobuilt/v54_nby_*.csv`; `src/grid/undated_age_diag.py` (`sbatch/undated_age_diag.sh`; diagnosis
only: FBUY of built cells with / without NobuiltYear records, county Spearman of ratio_A_nby vs BUPR_1940 / BUPR_2015)
-> `results/hisdac_uncertainty/undated_age_diag.csv`. v5.7 = `Dasy_CONUS_RF_v3_all_nby` (chosen 2026-11-04, the next
base) for all 13 years (`docs/conus_plan.md` "v5.7 all years", runbook section 21, `bash sbatch/submit_conus.sh v57all`):
13 eras in `configs/conus_rf_v3_all_nby.yaml` (the five run eras byte for byte), `--years` of the eight new ones;
`src/dasymetric/kept_years_check.py` (`snapshot` on the login node before submitting -> `logs/conus_v57all_kept_years.json`,
`check` = `sbatch/kept_years_check.sh` after validate: hashes / CSV rows of the kept years, `--files` = sha256 of extra files, `KEPT YEARS OK` or exit 1);
county numbers on ALL TEST counties in `compare_models.py` (`test_all_*`, `test_kept_t070_*` / `test_excluded_t070_*`
with `--exclusions`) and `metrics_over_time.py` (sets `test_all` / kept / excluded, several `--compare-with`), both
`--check-against v54_nby_comparison.csv` (shared numbers must be equal, else stop; `metrics_over_time.check_against`);
`external_city_meeting.py --version / --version-label / --base-dir` (another version's meeting maps, gap column
`pop_<label>`, the config version recomputed and checked, `meeting_summary_<a>_<b>.csv`; sbatch env `MEET_VERSION` /
`MEET_LABEL` / `MEET_OUT`) -> `city_maps_meeting_v57/`; `external_compare.py evaluate --reference / --reference-label /
--compare-versions V=LABEL / --check-with <csv>` (sbatch env `EXT_TAG`) -> `external_comparison_v57.csv`. v5.7 with nby_age instead of nby (Stefan
2026-11-17 item 1, `docs/conus_plan.md` "v5.7 with nby_age instead of nby", runbook section 22, `bash sbatch/submit_conus.sh
v57nbya`): `configs/conus_rf_v3_all_nbya.yaml` (`Dasy_CONUS_RF_v3_all_nbya` = v5.7's eras of 1910 / 1940 / 1960 / 1980 / 2010 with
nby -> nby_age, the `nby_age:` block of `conus_rf_v3_u070_nbya.yaml`); `src/validation/v57_nbya_compare.py`
(`sbatch/v57_nbya_compare.sh factors|compare`): `config` (login-node pre-check: CONFIG OK), `factors` (job between features
and train: factors = `Dasy_CONUS_RF_v3_u070_nbya`'s on the common counties, county features = v5.7's with nby_age = nby x
factor; FACTORS OK or the chain stops), `compare` (v5.4 / v5.6 / v5.7 / new / v5.6 + nby_age as `v54_nby_compare`
(`county_rows(rank_features=...)`), d_mdape vs v5.7, f_c summary, CV rule = county CV RMSE on v5.7's folds; v5.4 / v5.6 /
v5.7 rows must equal `v54_nby_*`, v5.6 + nby_age `nobuilt_*`, else stop) -> `results/validation/conus/nobuilt/v57_nbya_*.csv`. PLURAL on v5.7 (Stefan 2026-11-17 item 2, `docs/conus_plan.md`
"PLURAL on v5.7", runbook section 23, `bash sbatch/submit_conus.sh v57plural`): `configs/conus_rf_v3_all_nby_{plc,plcc,pq3,pq5,pe3,pe5}.yaml`
(`Dasy_CONUS_RF_v3_all_nby_<variant>` = v5.7's eras of 1940 / 1980 / 2010 + plural, the plural blocks of `conus_rf_v3_u070_<variant>.yaml`);
`src/validation/v57_plural_compare.py` (`sbatch/v57_plural_compare.sh features|compare`): `config` (login-node pre-check: CONFIG OK),
`features` (job between the six features jobs and train: county features = v5.7's + plural, plural / `plural_breaks.csv` = the v5.6
test's; FEATURES OK or the chain stops), `compare` (v5.7 + six, v5.6 + six as reference columns, definitions of `v54_nby_compare` /
`plural_compare` / `nobuilt_compare.cell_sums`; d_mdape vs v5.7 + d_mdape_own vs the own base; CV rule = per variant years with county
CV RMSE below v5.7's + mean change; v5.6 / v5.7 rows must equal `v54_nby_*`, v5.6 + plural `plural_comparison.csv`, else stop; no
figure) -> `results/validation/conus/plural_grid_v57/plural_v57_*.csv`. PLURAL at county level only (cause test of PLURAL's tract loss, no
retraining; `docs/conus_plan.md` "PLURAL at county level only", runbook section 25, `bash sbatch/submit_conus.sh pluralcm`):
model-config `plural: {cell_value: cell | county_mean}` (default cell = unchanged; county_mean = each cell gets its county's plural
of the model's `county_features.csv`, `predict.county_plural`) and `model_from: <version>` (predict.py reads that version's era
models / county features / breaks; features / train refuse it; TEST predictions of the reused model checked, sha256 -> `MODEL`
log line + `<era>/model_from.json`); configs `conus_rf_v3_all_nby_{pq5,plc}cm.yaml` (`Dasy_CONUS_RF_v3_all_nby_<v>cm`);
`src/validation/plural_countymean.py` (`sbatch/plural_countymean.sh variance|compare`): `config` / `snapshot` (login node,
`logs/conus_pluralcm_models.json`), `variance` (between / within county variance of plural / bui / nby / bldg_size over the study
cells; county means = county features, else stop), `compare` (v5.7 / pq5 / pq5cm / plc / plccm: county rows (cm = its PLURAL
version's), tracts, BUI = 0 cell shares, per-county built / BUI = 0 weight contrast, the fixed interpretation rule cell_level /
county_level / partial; v5.7 / pq5 / plc rows must equal `plural_v57_*.csv`, model hashes = snapshot, else stop)
-> `results/validation/conus/plural_grid_v57/countymean/pluralcm_*.csv`. City boxes by density class (item 4, `docs/conus_plan.md`
"City boxes by density class", runbook section 24, code only): `src/validation/external_city_density.py`
(`sbatch/external_city_density.sh`, env `DENS_VERSION` / `DENS_LABEL` / `DENS_CHECK_WITH`; `bash sbatch/submit_conus.sh citydensity
[VERSION LABEL]`; `city_density:` block of `configs/external_grids.yaml`): the meeting boxes / blocks split by GHS-POP block density
(rural < 100, peri_urban 100 - 1,000, urban >= 1,000 per km2, a break = the upper class; same breaks on our density as a check),
per class blocks / Spearman / totals / block-ratio quantiles / zero blocks / x4 shares + one figure per city and year; whole box =
the version's `meeting_summary_<a>_<b>.csv`, else stop -> `results/validation/conus/external/city_density_classes_<label>/`; `--extra-version V=LABEL` (sbatch env `DENS_EXTRA`, default v5.7 + PLURAL pq5) adds a version's class rows without the whole-box check, and `cell_type_shares.csv` + `<city>_<year>_cell_types.png` give the people share of each product / version on cells with BUI > 0 / BUI = 0 and NobuiltYear > 0 / no record (BUI from the cutout, NobuiltYear as the meeting maps; per class and the box; the meeting `gap_blocks.csv` cell shares recomputed, else stop). DEGURBA boxes (`docs/conus_plan.md` "DEGURBA boxes", runbook section 26, `bash sbatch/submit_conus.sh degurbaboxes`;
GHS-SMOD R2023A 1980 / 2010 by `PRODUCTS=ghs_smod bash sbatch/external_download.sh`, login node): `src/validation/degurba_boxes.py`
(`sbatch/degurba_boxes.sh select|run`, `rural_boxes:` block of `configs/external_grids.yaml`): `select` (once, refused while
`boxes` is filled; the submit adds it only then) picks 4 rural + 4 peri-urban boxes per Census region from the SMOD 2010
classes of the 2010 counties (median density, fixed rule) and writes them into the config + `boxes_selected.csv`; `run` = those
+ the 3 city boxes, classes A (SMOD code of each cell centre, block majority, tie -> more urban) and B (stage I rules on v5.7's
block density on the box + 20 km; then gaps < 15 km2 filled and 5-of-8 edge smoothing repeated, as flexurba; no built-up condition), v5.7 + pq5, `external_city_density` metrics +
cell types per box and per box type, totals side by side, city boxes checked against the meeting table ->
`results/validation/conus/external/degurba_boxes_v57/`; `overlap` (`bash sbatch/submit_conus.sh unbuiltoverlap`, runbook section 27,
`docs/conus_plan.md` "Unbuilt-cell overlap"): the same boxes / cells (`run_box`), per box and box type (cells pooled), cell group
(unbuilt = undated + no_record, built) and pair (v5.7 / pq5 vs GHS-POP / WorldPop + GHS-POP vs WorldPop) overlap sum min of the
shares / of the people, even-spread baseline, Spearman (also on scheme A rural blocks); group sums = the run's
`cell_type_shares.csv`, else stop -> `unbuilt_overlap.csv` + `.png`. 1980 missed cells (`docs/conus_plan.md` "1980 missed cells", runbook section 28, `bash sbatch/submit_conus.sh missed1980`; GHS-BUILT-S 1980 by `PRODUCTS=ghs_built bash sbatch/external_download.sh`, login node): `src/validation/missed_cells.py` (`sbatch/missed_cells.sh`, `missed_cells:` block of `configs/external_grids.yaml`; one job, no model change): the whole CONUS window in `block_rows` strips (worker pool, GHS-POP / GHS-BUILT moved per column tile with `to_grid`), mask = v5.7 1980 cells, groups built / undated / no_record, cell class = GHS-SMOD 1980 block majority (scheme A), county class = DEGURBA level 1 (50 % of GHS people on urban centre -> city, on rural -> rural, else town_suburb); no threshold on GHS-POP (a mass) -> `county_missed_1980.csv` (unbuilt shares of GHS / v5.7 / pq5 / v5.4, gap, GHS-BUILT shares, overlap), `by_class_1980.csv`, `plural_capture_1980.csv` (within-county capture curves of GHS on unbuilt cells by score: ghs = upper bound, 1 - PLURAL, v57, pq5, NobuiltYear, - PLACEDIST if cut; ties = expected value; Spearman) + `capture_1980.png`, `county_gap_1980.png`; checks: v5.7 county sums = census, the 11 DEGURBA boxes' group sums = `degurba_boxes_v57/cell_type_shares.csv`, else stop -> `results/validation/conus/missed_cells_1980/`. Cap allocation 1980 (`docs/conus_plan.md` "Cap allocation 1980", runbook section 29, `bash sbatch/submit_conus.sh cap1980`): `src/validation/cap_allocation.py` (`sbatch/cap_allocation.sh`, `cap_allocation:` block of `configs/external_grids.yaml`, cells from its `missed_cells:` block; one job, no new dasymetric training): the missed_cells strip reads with every mask cell kept, county table = `county_missed_1980.csv` (else stop); per county a cap per cell group (v57 = v5.7's own shares / ghs = GHS-POP's / model + model_noplural = two out-of-fold random forests on the log ratios undated / built and no_record / built, fixed settings, eps 1e-4, folds of `conus_split.csv`; features v5.7 county features + plural (plc) + cell shares, nothing derived from GHS: the DEGURBA county class only splits the tables, a GHS-derived feature name stops) x a score inside the group (v57 / pq5 / mixed / even / plural_inv): cell = P_c x cap x score / group sum; cap v57 + score v57 = v5.7 cells and its `tract_errors_1980.csv` (x P_c / county sum), else stop; tract metrics on v5.7's evaluated 1980 tracts by part (all, train / test, dens_*, kept / excluded t070, gap, county class; `tract_validate.read_tracts` / `tract_ids` / `metrics`), group capture of GHS on undated / no_record cells -> `results/validation/conus/cap_allocation_1980/` (cap_model / caps / group_shares / tract_metrics / group_capture CSV, `tract_pop_1980.csv.gz`, `tract_mdape_1980.png`; no selection rule). Cap transfer (`docs/conus_plan.md` "Cap transfer (learn 2010, apply 1940-1980)", runbook section 30, `bash sbatch/submit_conus.sh captransfer`; GHS-BUILT-S total + NRES 2015 by `PRODUCTS=ghs_built_2015 bash sbatch/external_download.sh`, login node): `cap_allocation.py transfer` (`sbatch/cap_transfer.sh`, `cap_transfer:` block of `configs/external_grids.yaml`; the `run` mode and its 1980 files unchanged): one strip pass per year (learn year 2010 first, + GHS-POP 2010 / GHS-BUILT-S 2015 total - NRES moved to the cells), targets P (GHS-POP 2010 group shares) / B (residential surface shares), two forests each (the 1980 settings; features = the v5.7 county features common to every year's era + cell shares, no PLURAL / GHS), 2010 out of fold, 1940 / 1960 / 1980 the all-train models on that year's features; methods v57 / P|B_transfer / P|B_scaled (undated x f_c = clip(bupr_year / bupr_2015, 0, 1)) / P|B_direct (2010) x scores v57 / plural_inv / mixed / pq5_unbuilt (1960 v57 only); checks as the run (county sums, v57 + v57 = v5.7 cells and tract file); tract parts with the fixed 1980 county classes; `circular` column on 2010 P rows -> `results/validation/conus/cap_transfer/` (cap_model / caps / group_shares / fc_summary / tract_metrics CSV, `tract_pop.csv.gz`, `tract_mdape.png`). Unit ratios (`docs/conus_plan.md` "Unit ratios", runbook section 31; descriptive only): `src/validation/unit_ratios.py` (`unit_ratios:` block of `configs/external_grids.yaml`) `local` (laptop, tracked files: census pop of v5.7's county features / BUPR_year and / (BUPR_year + NobuiltYear) from `county_record_uncertainty.csv`, records per capita, people per built cell from `cap_transfer/caps.csv`; summaries by year x fixed 1980 county class / Census region, pooled = sum / sum; US household size from `configs/household_size_hh6.csv` (Census HH-6, 1940-2020); flags outside the class-year 1-99 % with ratio_A_nby / t070) and `job` (`sbatch/unit_ratios.sh`, `bash sbatch/submit_conus.sh unitratios`: v5.7 people per BUPR record / built cell / NobuiltYear record per county 1940-2010, county sums = census, Spearman of the class-median deviation vs county tract MdAPE) -> `results/validation/conus/unit_ratios/`. Strata (`docs/conus_plan.md` "Strata (PLURAL area type x cell group)", runbook section 32, `bash sbatch/submit_conus.sh strata`): configs `conus_rf_v3_all_nby_{ntl,ntlv,pq5ntl,pq5ntlv}.yaml` (`Dasy_CONUS_RF_v3_all_nby_<v>` = v5.7's era Y2010 + ntl / ntlv / + plural (pq5 block), 2010 only; normal features / train / predict / validate chain, then `compare_models --years 2010` -> `strata/model_comparison_2010.csv`); `src/validation/strata.py` (`strata:` block of `configs/external_grids.yaml`; `config` = login-node check of the four configs against v5.7: CONFIG OK; `run` = `sbatch/strata.sh`, `cap_allocation.year_pass` with its own strip worker): area type from PLURAL_Y with two breaks fixed once from 2010 by quantile matching to the GHS-SMOD 2010 cell class shares (scheme A per cell; GHS-SMOD enters only t1 / t2) x cell group = 9 strata per year (1940 / 1980 / 2010); v5.7's people per county stratum kept, inside a stratum cap x score / sum (score = a model's cell people; score sum 0 -> v5.7); per stratum the score (1940 / 1980 pq5, 2010 + the four new) chosen on TRAIN-county tracts (> 0.1 pp), one combined allocation, reported on TEST-county tracts (v5.7 / combined / each full model by part incl. tract area type); score v57 everywhere = v5.7 cells and tract file, county sums = census, else stop -> `results/validation/conus/strata/`. Strata 2 (`docs/conus_plan.md` "Strata 2 (search + 2000 / 2020)", runbook section 33, `bash sbatch/submit_conus.sh strata2`; NTLV 2020 = VIIRS-like Version2 by `VERSION=2 YEARS=2020 bash sbatch/ntlv_download.sh`, login node, layer option `path_by_year` of `make_cutout.py`): `strata.py search` (`sbatch/strata2.sh`, `strata2:` block of `configs/external_grids.yaml`): the strata run's breaks / chosen 2010 set (its TEST rows reproduced, else stop), a coordinate search over the 9 strata on TRAIN tracts (fixed order, > 0.1 pp vs the current choice, until a pass changes nothing, max 5; on tract vectors = v5.7 + per-stratum changes, sets rebuilt from cells and checked), then 2000 / 2020 (area type from PLURAL 2010, same breaks; (a) the final 2010 set by feature, `transfer` / `transfer_fallback`; (b) strata rule + search per year) with the new eras `Dasy_CONUS_RF_v3_all_nby_ntl` + Y2000 / `_ntlv` + Y2000 / Y2020 (`strata2.new_eras`, checked by `strata.py config`; their Y2010 and the NTL / NTLV 2000 / 2010 cut files kept: `kept_years_check.py --files`) -> `results/validation/conus/strata2/` (search_path / final_set / transfer_rules / chosen_by_year / test_metrics CSV, `strata2_mdape.png`, `model_comparison_2000_2020.csv`). Strata 3 (`docs/conus_plan.md` "Strata 3 (NTLV Version2 for every year)", runbook section 34, `bash sbatch/submit_conus.sh strata3`; user decision 2026-12-03; Version2 2000 / 2010 by `VERSION=2 YEARS="2000 2010" bash sbatch/ntlv_download.sh`, login node): cutout layer `NTLV2` (VIIRS-like Version2 in every year; `NTLV` and every Version1 result kept), feature `ntlv2`, configs `conus_rf_v3_all_nby_{ntlv2,pq5ntlv2}.yaml` (v5.7 eras 2000 / 2010 / 2020 + ntlv2; Y2010 + ntlv2 + plural), checked by `strata.py config` (`strata3:` block of `configs/external_grids.yaml`); `ntl_qa.py --pair NTLV NTLV2 --pair-equal-years 2020 --pair-out` (2020 identical, else the chain stops; Version1 vs Version2 numbers logged -> `strata3/ntlv_v1_v2.csv`); `kept_years_check.py snapshot --files` alone (NTL / NTLV cut files); `strata.py twin --step features|models` (`sbatch/strata3.sh twin`: `_ntlv2` Y2020 county features = `_ntlv`'s else stop; models compared field by field apart from the feature name -> SAME MODEL / MODEL DIFFERS, `twin_2020.csv`); `strata.py strata3` (`sbatch/strata3.sh strata3`): 2010 from scratch (single swaps, then the search), 2000 / 2020 transfer by feature + per year, strata2's sets recomputed with its maps as `s2_*` rows (= `strata2/test_metrics.csv`, else stop) -> `results/validation/conus/strata3/` (strata2's tables, `strata3_mdape.png`, `model_comparison_ntlv2.csv`). County type models (Stefan 2026-11-25 point 5 second half, user decision 2026-12-05;
`docs/conus_plan.md` "County type models (Stefan point 5, second half)", runbook section 35, `bash sbatch/submit_conus.sh countytype`):
model-config block `county_type: {source, column, threshold_file, types_file, mode: separate | feature, min_train}` (`common.check_county_type` /
`county_types` / `county_type_setup`; no block = byte for byte as before; types = source version's county `plural` <= t, checked against
`county_type.csv`; train.py stops below min_train TRAIN counties per type); mode separate = one model per type (`train.fit_rows` per type ->
`<era>/model/type_<urban|rural>/`, combined OOF / TEST / metrics / `rf.joblib` with `models` in `<era>/model/`; predict.py: each county's cells by
its type model), mode feature = cell / county feature `ctype` (1 urban); configs `conus_rf_v3_all_nby_{ct,ctf}.yaml` (v5.7 eras 1940 / 1980 / 2010
+ one change); `compare_models.py --county-types` (`test_ctype_*` / `tract_ctype_*`); `src/validation/county_type.py` (`county_type:` block of
`configs/external_grids.yaml`; `sbatch/county_type.sh classify|strata`): `config` (CONFIG OK), `classify` (2010 DEGURBA level 1 county class from
GHS-POP / GHS-SMOD 2010 as `missed_cells`, s = city + town_suburb share, t = inverted-cdf s quantile of the plc county PLURAL, same t for every
year, guard -> `county_type.csv`, `threshold.csv`), `strata` (county type x cell group = 6 strata, strata3 selection on TRAIN tracts, TEST
parts + `ctype_*`, strata3's 2010 sets recomputed = its file else stop) -> `results/validation/conus/county_type/`. `src/validation/region_residuals.py` (local, tracked files only; diagnosis, Stefan meeting 2026-12-08 point 4): a version's county CV / TEST residuals (log density) by Census region and 1980 DEGURBA county class per year -> `results/validation/conus/region_residuals/`. `src/validation/county_plural.py` (local; `--places` = the PLURAL 2023 place CSV, untracked; Stefan meeting 2026-12-08 point 3): county PLURAL = place-population-weighted mean of place PLURAL-1 metro-centric (Uhl et al. 2023), 1930-2018 (1900-1920 -> 1930, 2020 -> 2018; no place = none), 3 classes by breaks from the 2010 DEGURBA county shares; tracts by their own density (Census urban-area tract thresholds 1,000 / 500 per sq mi); MdAPE by class and year (county TEST / CV by county class, tracts by own class) -> `results/validation/conus/county_plural/`. `src/validation/hisdac_completeness.py` (`sbatch/hisdac_completeness.sh`; NHGIS nhgis0003 tract housing units): per evaluated tract of 1940-2010, (BUPR records / housing units) relative to the 2010 ratio on the same cells, by the tract's own density class, vs v5.7 predicted / observed -> `results/validation/conus/hisdac_completeness/`; `--ref-year` (default 2010 = those outputs byte for byte) / `--breaks <breaks.csv>` (adds `class_new`, `summary_class_new.csv`, `completeness_class_new.png`), sbatch env `COMP_OUT`. Tract classes from 2020 DEGURBA (`docs/conus_plan.md` "Tract classes from 2020 DEGURBA + completeness ref 2020", runbook section 36, `bash sbatch/submit_conus.sh tractclass2020` after `PRODUCTS=ghs_2020 bash sbatch/external_download.sh` on the login node): `src/validation/tract_classes_2020.py` (`sbatch/tract_classes_2020.sh config|ghs|breaks`, `tract_classes_2020:` block of `configs/external_grids.yaml` with explicit GHS-POP / GHS-SMOD 2020 paths, kept out of `products` / `rural_boxes.smod` years): `ghs` (job: GHS-POP 2020 on our cells + SMOD 2020 per cell centre, per 2020 tract GHS people total / urban centre / rural, DEGURBA level 1 adapted to tracts -> urban / intermediate / rural / no_ghs; cell counts = v5.7's `n_cells`), `breaks` (tracked files, also local: t_urban / t_rural = inverted-cdf density quantiles matching the 2020 class shares, applied to v5.7's tracts 1910-2020 next to the Census 1,000 / 500; counts, MdAPE, pred / obs per class, all tracts + `metrics_over_time` fixed sets; sanity) -> `results/validation/conus/tract_classes_2020/`; the chain then runs completeness `--ref-year 2020 --breaks` -> `hisdac_completeness_ref2020/`. HISDAC incompleteness features (Stefan 2026-12-18 point 5, `docs/conus_plan.md` "HISDAC incompleteness features (+ oracle)", runbook section 37, `bash sbatch/submit_conus.sh incompletecount` then `incomplete`): cell features in `common.cell_features` (`INC_REF` 2020 / `INC_OLD` 1940; zero denominator -> 0) `nby_share` = NOBUILT / (BUPR_2020 + NOBUILT), `undated_only` = BUI_Y = 0 and NOBUILT > 0, `bui_missing` = BUPR_Y > 0 and BUI_Y = 0, `old_share` = BUPR_1940 / BUPR_2020; configs `conus_rf_v3_all_nby_{ns,uo,bm,os,inc,inc_nobm}.yaml` (v5.7 eras 1910 / 1940 / 1980 / 2010 + the feature(s); inc_nobm = same version as inc without bui_missing); `src/validation/incompleteness_compare.py` (`sbatch/incompleteness.sh count|compare`): `config` (CONFIG OK), `count` (cells / zero denominators per year; fixed rule: bui_missing dropped if < 0.1 % of BUPR_Y > 0 cells in every year -> `bui_missing_counts.csv`), `decide` (login node: BUI_MISSING / INC_CONFIG), `compare` (county CV RMSE on v5.7's folds + all-TEST counties, TEST tracts by 2020-DEGURBA class, SHAP; v5.7 rows = `v54_nby_comparison.csv` else stop; fixed rule kept_on_county_cv = mean relative CV RMSE change <= -1 % and no year > +1 %; `oracle` column) -> `results/validation/conus/incompleteness/`. Part B (oracle `hu_comp`, census-informed upper bound) stopped at the data list (NHGIS county housing units not downloaded; `docs/data_sources.md`). County-class models (Stefan 2026-12-18 point 3, `docs/conus_plan.md` "County-class models", runbook section 38, `bash sbatch/submit_conus.sh classmodels`): model-config block `class_models: {classes_file, column, min_train, merge_into}` (`common.check_class_models` / `county_classes` / `merge_classes` / `class_setup`; no block = byte for byte as before): class = fixed 2010 DEGURBA level 1 of the county (`degurba_2010` of `county_type.csv`, town_suburb -> intermediate), a class with < min_train TRAIN counties merged into merge_into; `train.py` hands the era to `src/dasymetric/class_fit.py` (per class seven candidates ols_full / ols_back (backward elimination by class CV) / rf / lgbm / ols_back_plc / rf_plc / lgbm_plc on v5.7's folds in the class; OLS = `models.make_ols`, slog1p + least squares; fixed rule `class_fit.RULE`: lowest class CV RMSE, a simpler candidate within 1 % wins; files `class_<c>/<candidate>/`, `class_candidates.csv`, `class_merge.csv`, `chosen_explain.csv`, combined OOF / TEST / metrics), `predict.py` gives each county's cells its class's model (classes checked against the stored ones); config `conus_rf_v3_all_nby_cls.yaml` (v5.7 eras 1940 / 1980 / 2010 + plural, + models.lgbm); `src/validation/class_models.py` (`sbatch/class_models.sh step1|compare`): `config` (CONFIG OK), `step1` (local: OLS per class and pooled on v5.7's TRAIN counties, Chow test, R2, OLS CV pooled vs per class -> `step1_*`), `compare` (v5.7 / ct / ctf / cls: county CV + all-TEST counties (+ by class), TEST tracts by 2020-DEGURBA tract class / county class / gap, chosen candidates + SHAP / coefficients; v5.7 rows = `incompleteness_comparison.csv` and v5.7 / ct / ctf rows = `county_type/model_comparison.csv` else stop) -> `results/validation/conus/class_models/`. County-class models, linear screening -> ML (fix of the cls design, `docs/conus_plan.md` "County-class models: linear screening -> ML", runbook section 39, `bash sbatch/submit_conus.sh classscreen`): optional `class_models` keys `screen_from: ols_back_plc` / `screen_check: <results folder>` (`common.CLASS_SCREEN_*`; without them = the cls code of 70df50d byte for byte): per class the OLS backward path is the screening (must equal `<screen_check>/<era>/class_candidates.csv`, else train stops), `rf_screen` / `lgbm_screen` on the screened set only, `class_fit.SCREEN_RULE` = lower class CV RMSE on TRAIN counties, within 1 % RF; `class_candidates.csv` then has `cv_rmse_train` / `cv_r2_train` / `role` / `screened`; config `conus_rf_v3_all_nby_clss.yaml` (`Dasy_CONUS_RF_v3_all_nby_clss` = cls + the two keys); `src/validation/class_screen.py` (`sbatch/class_screen.sh tracts|compare`): `config` (CONFIG OK), `reuse` (login node: cls county features copied to clss when the scratch sha256 = the tracked copies -> FEATURES REUSED, else FEATURES RECOMPUTE + features job), `tracts` (job: every candidate of cls / clss allocates its class's TRAIN counties' cells, mass per county, water mask -> TRAIN-tract MdAPE, tract picks reported not used; candidates = their test_predictions.csv, chosen = their tract pop_model, else stop -> `train_tract_candidates.csv`), `compare` (v5.7 / ct / cls / clss as class_models compare; v5.7 / ct / cls rows = `class_models/class_comparison.csv`, clss features = cls's, screened sets = cls's, else stop) -> `results/validation/conus/class_screen/` (`class_screen_comparison.csv`, `screen_candidates.csv`, `screen_chosen.csv`, README). Stratum error decomposition (diagnosis only, `docs/conus_plan.md` "Stratum error decomposition", runbook section 40, `bash sbatch/submit_conus.sh stratumdecomp`): `src/validation/stratum_decomp.py` (`sbatch/stratum_decomp.sh`, `stratum_decomp:` block of `configs/external_grids.yaml` + the `strata:` block): `config` (CONFIG OK), `run` (one job, 1940 / 1980 / 2010: the strata run's cells / strata via `strata.strata_strip` without scores + `strata.prepare_year` with the base only, t1 / t2 from `strata/breaks.csv`; P = v5.7 people per tract x stratum (9 + none), Q per county, checks sum P = pop_model / sum Q = census / strata cells and v5.7 TEST rows = the strata run's; part A variance of ln(pred / obs) = between counties + within, R2 of the county-demeaned error on county-demeaned stratum shares (strata9 / area3 / group3 / strata9_by_class with degurba_2010 county classes); part B TRAIN-fitted multipliers per stratum (least squares, urban built = 1, identification rule min_share / min_tracts / w_min), national + by class, on TEST tracts by strata parts + 2020-DEGURBA tract classes; known counties) -> `results/validation/conus/stratum_decomp/`. Within-stratum scores, tract-trained (`docs/conus_plan.md` "Within-stratum scores (tract-trained)", runbook section 41, `bash sbatch/submit_conus.sh stratumscores`; Stefan to confirm the principle): `src/validation/stratum_scores.py` (`sbatch/stratum_scores.sh run --year Y | report`, `stratum_scores:` block of `configs/external_grids.yaml` + `strata:` / `stratum_decomp:`): `config` (CONFIG OK; feature lists = the model config's era + plural (+ 2010 ntl / ntlv2)), `run --year Y` (one job per year: strata strip pass + `common.cell_features` of the same cells; score = v57 x exp(beta_s . z) inside each stratum, county x stratum people kept; z = slog1p standardised on TRAIN-county cells; beta_s fitted on TRAIN-county tracts holding the stratum (L-BFGS-B, analytic gradient checked by finite differences, ridge, sample above max_cells), backward selection on conus_split fold CV ln-RMSE, kept only if >= 0.5 % below beta = 0; checks beta = 0 = v5.7, strata cells, v5.7 / strata3 2010 TEST rows, sums -> `by_year/<Y>/`), `report` (tables, PNG, README) -> `results/validation/conus/stratum_scores/`. `src/validation/shap_figures.py` (local, tracked files only: `--versions V=LABEL ... --years ... --out`; per year one
figure, a row per version: mean |SHAP| bar + beeswarm from the era's `shap_values.csv` / `county_features.csv`, bars checked
against `shap_importance.csv`) -> `results/validation/conus/shap_figures/` (Stefan 2026-11-17 item 3). Compute allocation: Ascent account `ucb852_asc1` (450,000 SU, approved 2026-10, **valid until 2027-10-05**); every
`sbatch/*.sh` has `#SBATCH --account=ucb852_asc1` (renew or remove the line before it expires). Publications must include the Alpine
acknowledgement in `docs/acknowledgements.md`. Raw/processed data live under
`/projects/jaju1407/data` (`$DATA_ROOT` in `sbatch/cluster_env.sh`), not in git. Second stage: `src/grid/make_cutout.py`
(study area + the only layer list in `configs/study_area.yaml` → HISDAC/Land_Use/NTL layers clipped to one shared 250 m window + per-year
county zone grids; `--layers NAME` adds one layer to an existing cutout), run by `sbatch/grid_cutout.sh` per `docs/runbooks/Making_Cutout.md`, rules in
`docs/cutout.md`; `src/grid/ntl_qa.py` (`sbatch/ntl_qa.sh`, `CONFIG=` for CONUS, `--layer NTL NTLV` for several layers side by side)
checks the night-light layers (DMSP NTL: DN >= 60 box rule unchanged, on hold; VIIRS-like NTLV: radiance rules, fails
only on negative values; logged-only edge lines: lights outside the counties, glow / lit share of BUI = 0 cells at the
coast / border); `sbatch/ntlv_download.sh` (login node, not a job) downloads the VIIRS-like NTL (Chen et al. 2021,
Version1, Dataverse API + md5) and `src/grid/ntlv_check.py` (`sbatch/ntlv_check.sh`) checks it before the cutout; a
config layer with `nodata_to: <value>` gets its nodata cells written as that value (NTLV sea mask -> 0, counted); `src/grid/bui_qa.py` (`sbatch/bui_qa.sh`) lists BUI quantiles and the
largest cells of a cutout (CONUS outlier check, look only), `src/grid/bui_fix.py` (`sbatch/bui_fix.sh`; `bui_cap:` block of
`configs/conus_study_area.yaml`, none for Massachusetts) replaces BUI cells above the cap by their 3 x 3 neighbour median
in place on the cutout (original kept in `layers/BUI_raw/`; `--check` counts only, also from the raw HISDAC files), and `src/grid/water_frac.py`
(`sbatch/water_frac.sh`; `water:` block of `configs/study_area.yaml`) adds the water-fraction layer from JRC tiles
(auto-selected by overlap): static minus HydroLAKES reservoirs (`reservoir_source: hydrolakes`, v3.1–v3.4) or one layer per study year with Global Dam Watch reservoirs counted as water from their completion year (`reservoir_source: gdw`, v4).
`src/grid/place_dist.py` (`sbatch/place_dist.sh`; `place_dist:` block of `configs/study_area.yaml`) adds the v4.1 PLURAL-1 distance layers
`layers/PLACEDIST/d_{10k,20k,50k,100k,250k}/{YEAR}_*.tif` (km to the nearest US place of each size class, 1940–2020, single-decade gaps filled). External data sources are listed in `docs/data_sources.md`. HISDAC is read from `$HISDAC_DIR` (PetaLibrary, read only); cutouts go to
`$HISDAC_SCRATCH/cutouts/<name>` (scratch, 90-day purge). Third stage: `src/dasymetric/` (design
`docs/dasymetric_v1.md`, changes in `docs/dasymetric_v2.md`, v3: `docs/dasymetric_v3.md`, v3.1 (water mask): `docs/dasymetric_v3_1.md`, v3.2 (E3 without ntl): `docs/dasymetric_v3_2.md`, v3.3 (E3 with fixed hyperparameters via an era's `params:`): `docs/dasymetric_v3_3.md`, v3.4 (E2+E3 merged; last Massachusetts experiment, closed 2026-10-13): `docs/dasymetric_v3_4.md`, v4 (v3.4 + terrain `elev`/`slope` from the GMTED2010 `DEM` cutout layer + yearly water mask from Global Dam Watch reservoir years, `water_mask: yearly`): `docs/dasymetric_v4.md`, v4.1 (v3.4 + yearly water mask + PLURAL-1 distances `d_*` in E23, no terrain): `docs/dasymetric_v4_1.md`; config currently at v4_1), three separately runnable steps sharing `common.py` (config, cell features, raster
I/O) and `plots.py` (correlation/SHAP plots, maps): `county_features.py` → `train.py` → `predict.py`, run by `sbatch/dasymetric_{features,train,predict}.sh`
per `docs/runbooks/Running_Dasymetric.md`. CONUS (`docs/conus_plan.md`, scale table + implementation decisions there;
steps `docs/runbooks/Running_CONUS.md`): separate configs `configs/conus_study_area.yaml` (`window: full` = the whole
HISDAC raster, 1920/1960/2010, water `only_zone_blocks`), `configs/conus_rf_v1.yaml` / `conus_rf_v2.yaml`
(`Dasy_CONUS_RF_v1/v2`; `conus_rf_v3.yaml` / `conus_rf_v4.yaml` = v1 + terrain / v1 + distances + terrain, 1960 + 2010; `conus_rf_v1_bui.yaml` /
`conus_rf_v3_bui.yaml` = v1 / v3 on the BUI-fixed cutout, 1920 + 1960 + 2010, compared with v1 / v3 (v3_bui = CONUS base);
`conus_{rf,lgbm,xgb,cat}_v3_n60.yaml` = the model family comparison on v3_bui's features (60 candidates each);
`conus_rf_v3_all.yaml` = the chosen RF v3 n60 for all census years 1900-2010 + 2020 (era Y2020, 2026-10-30; study area
years 1900-2020; every other CONUS config has its own `years:`); `conus_rf_v3_ntl.yaml` = v3_all + `ntl` for 2000 / 2010 (NTL layer of the CONUS study
area, years [2000, 2010]), compared with v3_all; `conus_rf_v3_ntlv.yaml` = v3_ntl with `ntlv` (VIIRS-like NTL,
layer NTLV) instead of `ntl`; one era per year, `split: configs/conus_split.csv` = tracked train/test + fold table from
`src/dasymetric/make_split.py`, never regenerated; `block_rows` = strip-wise features/prediction (terrain slope per strip with one halo row = whole window); `unusable: skip`;
`years`), county input `src/census/conus_counties.py` (`sbatch/census_conus.sh`: Stefan's CSV on 2010 polygons, status
ok / filled_nhgis (2010 polygons without a CSV row, pop from NHGIS, area ratio 0.95-1.05: trained, appended to the split as
train) / filled_nhgis_alloc (ratio outside: allocated only, `train_status`) / no_value /
zero_pop; 2020 = NHGIS 2020 counties on the 2010 polygons with the 2010 -> 2020 changes in `NHGIS_REMAP` / `NHGIS_MERGED`,
decisions in `results/census_conus/counties_2020_nhgis_match.csv`; `--years` keeps the other years' summary rows), all
submitted by `bash sbatch/submit_conus.sh trial|pilot|v3v4|bui|models|all|ntl|ntlv|external|y2020|uncertainty|uncfilter|plural|v56all|aggdiag|builtcell|externalv56|citymeeting|nobuilt|v54nby|v57all|v57nbya|v57plural|citydensity|pluralcm|degurbaboxes|unbuiltoverlap|missed1980|cap1980|captransfer|unitratios|strata|strata2|strata3|countytype|tractclass2020|incompletecount|incomplete|classmodels|classscreen|stratumdecomp|stratumscores` (`stratumdecomp` = stratum error decomposition, see above; `stratumscores` = within-stratum scores, tract-trained, see above; `tractclass2020` = tract classes from 2020 DEGURBA + completeness ref 2020, see above; `incompletecount` / `incomplete` = HISDAC incompleteness features, see above; `countytype` = county type models, see above; `missed1980` / `cap1980` / `captransfer` / `unitratios` / `strata` / `strata2` / `strata3` = 1980 missed cells / cap allocation 1980 / cap transfer / unit ratios part B / strata / strata 2 / strata 3, see above; `v57plural` / `citydensity` / `pluralcm` / `degurbaboxes` / `unbuiltoverlap` = PLURAL on v5.7 / city boxes by density class / PLURAL at county level only / DEGURBA boxes / their unbuilt-cell overlap, see above; `v57nbya` = v5.7 with nby_age, see above; `v57all` = v5.7 all years, see above; `v54nby` = v5.4 + nby features / train / predict / validate -> `v54_nby_compare`,
`undated_age_diag` side by side; the pre-check prints the time left before a CURC maintenance window (`MAINT_START` / `MAINT_END`,
MT) and which jobs would wait; `nobuilt` = NOBUILT layer -> nby / nbya features / train / predict / validate side by side -> `nobuilt_compare`; `uncfilter` = exclusion sets, then u090 / u070 / u050 side by side, then
`filter_compare`; `plural` = PLURAL layers -> plural_qa, v5.6 `--years 1940 1980`, six plural variants, `plural_compare`; `externalv56` = pre-check of the reused tract sums + map inputs, then evaluate and city maps side by side; `citymeeting` = pre-check of the meeting-map inputs, one job; `v56all` = v5.6 `--years` of the 7 missing years -> validation of every tract year -> `compare_models` + `metrics_over_time`, one chain; `y2020` =
2020 added to `Dasy_CONUS_RF_v3_all` as era Y2020 with `--years 2020`, after `sbatch/y2020_precheck.sh`; with `--years`,
`county_features` / `train` / `predict` keep the other years' rows of `water_mask_by_year.csv` / `cv_summary.csv` /
`reallocation_qa.csv`; stage scripts take `CONFIG=`,
`CENSUS_DIR=`, `COVERAGE=` env overrides; CONUS resources live there). Model choice, search space, eras (years + features per era; or one `features` list = one
pooled model), SHAP groups, used statuses, `water_mask`, `compare_with` / `folds_from` (earlier version read for comparison / fold reuse) and map
years live in `configs/model.yaml` (model registry `MODELS` in `src/dasymetric/models.py`: rf, lgbm, xgb, catboost, single-threaded models with a parallel
search; a space value is a list or a distribution `{dist: loguniform|uniform|randint, low, high}`). Outputs go to
`$HISDAC_SCRATCH/dasymetric/<name>/<version>[/<era>]`; small files are copied to `results/dasymetric/`. Env changes go through the yml files + `conda env update
--prune`, never ad-hoc `mamba install`. There is no build step. Lint sbatch scripts with
`python <CURC_Alpine skill>/scripts/check_sbatch.py sbatch/*.sh`. Tests (plain scripts, no pytest; need the local
`hisdac` env activated - on Windows, running its python.exe without `Library\bin` on PATH crashes numpy's BLAS
with 0xc06d007f): `python tests/test_place_dist.py` (synthetic check of `place_dist.py` distances and gap fill; `crs_label` / `place_points`
with a rasterio CRS), `python tests/test_models.py` (model registry: list spaces unchanged, distributions, builders, search + pickle per model),
`python tests/test_bui_fix.py` (BUI cap: isolated cell, neighbours above the cap, window edges,
strips = whole window = brute force, rerun, `--check`),
`python tests/test_conus_dasymetric.py` (CONUS: strips = whole window for features and prediction, split held out
in train, NoData for unused counties, tract validation train/test parts + density classes, terrain strips = whole
window, `bui_qa.py`, gap-county parts, LightGBM / XGBoost / CatBoost search -> predict with mass preserved,
`compare_models.py`, all census years (a pre-1940 year without Land_Use; shared years reproduce the compared version;
`--repro-with`, summary figure), `conus_counties.py` statuses + 2020 NHGIS match, `--years` keeps the other years' rows, NTL (`test_ntl`: real configs, ntl era next to one
without, NTL nodata, `ntl_qa.py` against brute force, `compare_models --years --rank-features`), VIIRS-like NTL (`test_ntlv`: real configs, `nodata_to`, `ntlv_check.py`,
county ntlv, `ntl_qa.py` NTL + NTLV); stubs `shap` and `plots`;
one function alone: `python -c "import sys; sys.path[:0]=['tests']; import test_conus_dasymetric as t; t.test_ntl()"`), `python tests/test_external_compare.py` (tract sums of a projected and a lon / lat raster = brute-force polygon x
pixel intersection, nodata / outside tracts left out, extract -> evaluate: product, v5.4 and areal weighting metrics on
the kept subset = by hand, a missing product = `missing` row, path resolution; a compare version + MAPE by hand,
`--strict-sums`), `python tests/test_external_city_maps.py` (population kept on the move to our cells, nested grids exact,
1 km blocks / Spearman / shares by hand, mask grey, 0 white, end to end + `--check`), `python tests/test_external_city_meeting.py` (scatter blocks = Spearman blocks, gap rule and cell shares by hand, fixed scatter range / ticks, 0 band only with 0 blocks, its label apart from every tick (bbox), 0 < v < 0.01 edge triangles, one PNG size + margins, gap table of every city / year by hand, older Chicago table compared, 2010 / 1980 panel counts, Chicago text = gap table, a changed previous number stops the rerun,
NobuiltYear source order + window / WarpedVRT reads, end to end: rho / totals = city maps, gap table by hand, NA
without NobuiltYear, `--check`), `python tests/test_record_uncertainty.py` (shifted contemp grid aligned by WarpedVRT, county ratio_A_contemp /
ratio_A_nby / ratio_B, A compare, cell checks, thresholds, gap overlap, strips = one strip; contemp + 0/1 NobuiltYear;
no contemp + NobuiltYear counts = same NobuiltYear ratios; no contemp + 0/1 = value distribution only, exit 0),
`python tests/test_uncertainty_filter.py` (exclusion sets: BUI sums, fixed rules, nested sets, reasons, summary, strips;
filter_compare: common / imputed TEST sets, metrics by hand, tract parts, the rule with the 1 pp tie, a leak stops the
run; `exclude_counties` in train / predict: `test_conus_dasymetric.test_exclude_counties`), `python tests/test_plural.py` (PLURAL grid test: resampling of a linear LAEA field = the field at the cell centres,
cubic clip, plural_qa deficit, breaks / classes / strips, predict breaks check, a new era via `--years` leaves the old
era byte for byte, plural_compare by hand + figure; `test_v56all`: kept / excluded t070 MdAPE by hand on a copy of the
tracked v5.6 / v5.4 results, `--compare-with`), `python tests/test_aggregation_diag.py` (synthetic cutout through features / train / predict:
aggregates, out-of-range shares, quantiles, Spearman, tract table = brute force; strips = whole window; a changed
`county_features.csv` or a missing prediction stops it), `python tests/test_builtcell.py` (built_local by hand,
strips = whole window, default aggregation byte for byte, built-cell means, predict mass preserved, compare + window rule),
`python tests/test_nobuilt.py` (nby_age factor by hand: ratio, clip to 1, BUPR_2015 = 0, missing county stops; county nby / nby_age = cell means by hand, strips = whole window, other columns unchanged; predict stops on a changed / missing factor file; selection, city gap blocks on the synthetic city world = the meeting table, tables),
`python tests/test_v54nby.py` (config = v5.4 eras + nby, no filter, v5.4 unchanged; v54_nby_compare on four synthetic
versions: all TEST = test + excluded TEST rows, metrics / kept / excluded / reported R2 by hand, CV columns by set, ranks,
d_mdape vs v5.4, the nobuilt check and a changed TEST set stop; undated_age_diag on a synthetic HISDAC: FBUY quantiles / decade
shares by hand, WarpedVRT read, Spearman = scipy),
`python tests/test_v57all.py` (13-era config = v5.4 eras + nby, the five run eras byte for byte; `--years` on the
synthetic pipeline keeps the first year (kept_years_check OK) and a changed QA row / rewritten prediction / tract row ->
DIFFERS; compare_models / metrics_over_time all-TEST / kept / excluded by hand, `--check-against` passes / stops; the
tracked v5.4 / v5.6 / v5.7 numbers = `v54_nby_comparison.csv`; meeting-map version option in
`test_external_city_meeting.test_version_option`, evaluate overrides + `--check-with` in `test_external_compare`),
`python tests/test_v57nbya.py` (config = v5.7 eras with nby -> nby_age + mutations; factor check + f_c summary by hand,
a changed factor / feature stops; compare on a synthetic world whose earlier tables come from v54_nby_compare /
nobuilt_compare (metrics, d_mdape, ranks, CV rule by hand; changed rows / other folds stop); the tracked numbers),
`python tests/test_v57plural.py` (six configs = v5.7 eras + plural + mutations; features check on synthetic
files (changed column / plural / break / study cells stop); compare on a synthetic world whose earlier tables come from
v54_nby_compare / plural_compare (metrics, d_mdape / d_mdape_own, ranks, cells, CV rule by hand; changed rows / other
folds stop); the tracked numbers), `python tests/test_external_city_density.py` (class split on the breaks + metrics by
hand; end to end on the meeting test's city world: class rows by hand, classes add up, all = the meeting numbers, a
changed meeting number stops; a second version + cell types / shares by hand, a changed gap share stops; the config block),
`python tests/test_pluralcm.py` (cm configs + mutations; default cell_value byte for byte = the code of 7508b5f
(`git show`); county_mean: cell plural = county value, prediction by hand, mass preserved, strips = whole window, model files
unchanged (sha256 = model_from.json), a changed source TEST prediction stops; snapshot / model check; variance split and built
contrast = brute force; compare on a synthetic world from the earlier scripts (cm county rows, tracts, the rule by hand; changed
numbers / model check stop); the tracked numbers),
`python tests/test_degurba_boxes.py` (SMOD per cell centre / block majority by hand; scheme B
4- / 8-connectivity, thresholds, gaps 14 filled / 15 not, 5-of-8 smoothing repeated, margin = not cut; box selection on synthetic counties: candidates, median /
even / tie, 50 km, outside CONUS, config written once; run end to end on the meeting city world, city check stops on a change; overlap metrics by hand (self = 1, disjoint
= 0) and the overlap step on the same world by hand, a changed cell_type_shares sum stops),
`python tests/test_missed_cells.py` (to_grid per strip x column tile = whole window, mass kept; cell groups, block classes, DEGURBA level 1 county class at the 50 % bounds; capture with ties / NaN by hand + an independent loop, <= the GHS upper bound, random = k, Spearman per group = scipy; end to end on the DEGURBA test world: county / class / capture rows by hand, box sums = `cell_type_shares.csv`, strips = one strip, a changed box / census number stops), `python tests/test_cap_allocation.py` (allocation by hand: cap x score share, county sums kept, a group without cells rescaled, zero scores even; log ratios / softmax sum 1; out of fold: a county's own target never seen; no GHS-derived feature; group capture = an independent loop; end to end on the missed-cells test world after missed_cells + tract_validate: county table = missed table, cap v57 + v57 = v5.7 cells and tract file, a combination's tracts / metrics by hand, changed numbers stop), `python tests/test_cap_transfer.py` (scaled shares / f_c / common features by hand; end to end on a 16-county 1980 + 2010 world: targets by hand, the forests refit by hand = the transferred y1 / y2, scaled / direct, v57 = v5.7, a combination's tracts by hand, 1980 score v57 only, changed numbers stop), `python tests/test_unit_ratios.py` (part A ratios / summaries / flags by hand on a synthetic table; part B on the cap-transfer test world + BUPR layers: allocated ratios and tract MdAPE by hand, Spearman = scipy, a census difference stops), `python tests/test_strata.py` (quantile-matched breaks / types / confusion by hand; swap cap x score / sum, zero score sum kept, the 0.1 pp rule and ties; the four real configs = v5.7 Y2010 + one addition, mutations reported; end to end on the cap-transfer world + SMOD / PLURAL / score maps: breaks and strata cells by hand, v57 = v5.7, a single swap by hand inside its county stratum, chosen = the TRAIN rule, combined / full models by hand, changed TEST observations leave the choice, a changed pop_model stops; Strata 2: coordinate search by hand (passes, max passes, 0.1 pp, tie, current = base), the real 2000 / 2020 transfer mapping + strata2 mutations, `path_by_year`, the new eras in the config check, end to end with 1980 as the other year: start reproduced, path replayed by hand on TRAIN tracts, transfer / per-year sets by hand, strata from PLURAL 2010, TEST changes leave the path, a changed strata-run number stops; Strata 3: NTLV2 = NTLV's settings, ntlv2 configs + mutations, the real transfer with ntlv2, `ntl_qa --pair` by hand (a changed NTLV2 2020 cell fails), files-only snapshot, twin features / models (same seed = SAME MODEL, other trees = MODEL DIFFERS), strata3 end to end: 2010 single swaps + search from scratch by hand, strata2 rows recomputed = its file, a changed strata2 number stops), `python tests/test_county_type.py` (threshold inverted cdf / ties / guard by hand; check_county_type + the real ct / ctf configs and
mutations; no block = git show 396b482 byte for byte; ct: type rows, combined OOF / CV by hand, TEST and cells by the type model, mass, a
changed types file / min_train stops; ctf feature; classify on the strata world (GHS / class by hand, strips); six strata end to end: TRAIN-only
selection by hand, TEST changes leave the choice, strata3 rows checked, a changed strata3 number stops), `python tests/test_hisdac_completeness.py` (reference ratio by hand, self reference = 1, unusable 2010 tracts left out, density bounds, housing tables + fallback), `python tests/test_tract_classes_2020.py` (tract rule at the 50 % bounds, breaks with ties / classes / agreement by hand, fixed sets = metrics_over_time, accuracy rows by hand; ghs end to end on a synthetic grid: tract sums = a point-in-polygon loop, mass kept, strips = one strip, config stops on 2020 in products; breaks / classes / counts by hand, a changed evaluated set stops; completeness default = `git show HEAD` byte for byte, `--ref-year 2020` rel = 1 in 2020, `--breaks` adds class_new only), `python tests/test_incompleteness.py` (cell values = an explicit loop incl. zero denominators and the year switch, strips = whole, county means by hand, no new feature = `git show 476696a` byte for byte, real configs + mutations, count / rule / decide by hand, compare on copies of the tracked v5.7 results + two synthetic candidates: v5.7 rows checked, tract classes / d_mdape / SHAP share / CV rule by hand, a changed v5.7 number or other folds stop), `python tests/test_class_models.py` (merge / selection rule incl. the 1 % / simplicity tie by hand, closed-form OLS / Chow, backward path by hand, real config = CONFIG OK and v5.7 / plc / ct / ctf configs = `git show 1f155fd`, no block = `git show 1f155fd` byte for byte, synthetic pipeline: candidates on their class's rows, chosen = the rule, combined OOF / CV by hand, cells by the class model, mass kept, strips = whole window, merge, a changed classes file stops; compare on the tracked results: MATCH, a changed v5.7 / ct number stops; screening: SCREEN_RULE + RF tie by hand, clss config = CONFIG OK + mutations, screen_from off = `git show 70df50d` byte for byte, reuse by hash, screened set = cls's ols_back_plc list, only screened columns reach rf_screen / lgbm_screen, TRAIN-tract MdAPE of every candidate by hand, a changed cls screening / tract / class_comparison number stops), `python tests/test_stratum_decomp.py` (P / Q = a loop, sums checks stop on a changed tract / census number, variance split by hand, R2 = 1 for an error built from stratum shares / ~0 for noise (+ by class), multipliers recovered on TRAIN tracts and TEST changes leave the fit, identification rule, calibrated cells keep census; end to end on the strata world after the strata run: P by a cell loop, variance / R2 / national refit / TEST MdAPE / known counties by hand, v5.7 rows = the strata run, a changed pop_model or strata TEST row stops), `python tests/test_stratum_scores.py` (allocation by hand, analytic gradient = finite differences, a planted score recovered on TRAIN tracts and a noise feature dropped by the backward path, TEST changes leave every fit, sampled sums / p = 1, the 0.5 % rule, TRAIN-only standardisation, feature lists of the real config; end to end on the strata world + feature layers: features_used by hand, cells rebuilt from chosen.csv -> TEST / TRAIN MdAPE by hand, CV of beta = 0 by hand, v5.7 / strata rows = the strata run, a sampled fit, changed strata / v5.7 numbers stop, report stops on a missing year), `python tests/test_water_frac_parallel.py` (block worker processes = one process, GDW year switch,
`only_zone_blocks`).

When more code is added, update this file with:
- Commands to build, lint, and run tests (including running a single test)
- The high-level architecture/module layout, focused on things not obvious from reading one file

## 언어 규칙

사용자에게 하는 답변은 항상 한국어로 한다. 코드, 주석, 커밋 메시지, docs 문서는 영어로 유지한다.

## 작업 방식: Claude ↔ Alpine 클러스터

이 저장소의 코드는 CU Boulder Alpine HPC 클러스터에서 `sbatch`로 실행된다. **Claude는 클러스터에 직접
접속할 수 없다** (SSH, `sbatch`, `/scratch`, 로그 열람 전부 불가) — 사용자가 유일한 다리다.

워크플로:
1. Claude가 로컬 저장소에서 코드, sbatch 스크립트, 러너북을 작성한다.
2. 사용자가 로컬에서 커밋/푸시 → 클러스터에서 `git pull` → Claude가 준 명령어를 Alpine 터미널에 그대로
   붙여넣어 실행한다. 명령은 러너북을 가리키지 말고 매번 모든 block(다운로드 / submit / 진행 확인 / block 3
   마무리: sacct·seff·grep·git add·commit·pull --rebase·push)을 답변에 전부 붙여서 준다 (사용자 요청 2026-12-20).
3. 잡이 `logs/`에 로그를 쓴다 (작은 결과 파일은 결과 폴더로).
4. 사용자가 클러스터에서 `logs/`(+작은 결과물)를 커밋·푸시하면, Claude가 로컬에서 `git pull`해서 읽고
   분석한다.

Claude는 로그/결과를 직접 pull해서 읽기 전까지는 잡이 실행됐다거나 성공했다거나 어떤 수치가 나왔다고
단정하지 않는다.

클러스터 관련 작업(온보딩, sbatch 스크립트 작성, conda 환경, 하드웨어/파티션 선택, 잡 체이닝, 스토리지
경로, 러너북 작성, 잡 상태 확인·트러블슈팅 등)은 `CURC_Alpine` 스킬을 따른다.

클러스터 온보딩(로그인, GitHub SSH, `/projects` clone 등) 절차는 `docs/runbooks/Cluster_Setup.md`
참고.

## PowerShell Claude handoff (사용자 결정 2026-12-17, 2026-12-20)

새 코드는 이 세션이 설계해 `docs/handoff/<name>.md`로 쓰고, 로컬 PowerShell Claude가 구현한다(두 세션이 교차 검증).
handoff를 쓸 때마다 사용자가 PowerShell Claude 창에 그대로 붙여넣을 지시문(코드 블록)을 답변에 함께 준다.

## 분석 설명 방식 (사용자 요청 2026-12-17)

분석을 돌리기 전에 과정을 사용자에게 구체적으로 설명한다: 분석 단위(셀 / tract / county), 각 단위에 값·유형이
어떻게 붙는지(물려받는지, 직접 계산하는지), 빠진 경우의 규칙(장소 없는 county 등)과 그 영향, 각 선택의 이유.
결론을 말하기 전에 알려진 사례(대도시 county 등)로 결과가 상식에 맞는지 먼저 확인하고, 그 확인 결과도 함께 보고한다.

## 데이터 출처

외부 데이터는 `docs/data_sources.md`에 등록돼 있다. 새 데이터를 파이프라인에서 쓰기 전에 먼저 그 문서에 행(요약
표)과 인용·다운로드 정보(Details)를 추가한다.

## 보류 사항과 결정 기록

보류 사항과 중요한 결정은 `docs/open_items.md`에 있다 — 작업 전에 읽는다. memory는 컴퓨터 간에 옮겨지지
않으므로, memory에 저장하는 중요한 결정은 이 파일에도 같이 기록하고 커밋한다.
