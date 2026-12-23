# Open Items and Decisions

Pending items and important decisions for this project. This file is the
durable record: Claude's local memory does not move between computers, so any
important decision saved to memory is also written here.

Last updated: 2026-12-03 (Strata 3 written as code, not run: NTLV Version2 in every year, selection + transfer redone); 2026-11-26 (strata written as code, not run: PLURAL area type x cell group, v5.7's people per stratum, scores inside; v5.7 + NTL / NTLV (+ PLURAL) 2010); 2026-11-26 (unit ratios: part A run on the laptop, part B written as code, not run); 2026-11-26 (cap transfer written as code, not run: group shares learned in 2010, applied to 1940-2010); 2026-11-25 (cap allocation 1980: county class dropped from the cap model features); 2026-11-25 (cap allocation 1980 written as code, not run); 2026-11-25 (1980 missed-cell diagnosis run); 2026-11-25 (1980 missed-cell diagnosis written as code, not run); 2026-11-25 (meeting with Stefan recorded); 2026-11-21 (unbuilt-cell overlap run); 2026-11-21 (unbuilt-cell overlap written as code, not run); 2026-11-21 (DEGURBA boxes run); 2026-11-21 (DEGURBA boxes written as code, not run); 2026-11-21 (PLURAL county-level test run); 2026-11-19 (city density classes run); 2026-11-19 (city boxes by density class extended: v5.7 + pq5, cell-type shares; written as code, not run); 2026-11-19 (PLURAL on v5.7 run: county vs tract conflict open); 2026-11-19 (items 2 / 4 of the 2026-11-17 meeting: PLURAL on v5.7 and city boxes by density class written as code, not run); 2026-11-19 (v5.7 nby_age run: v5.7 kept); 2026-11-18 (item 1 of the 2026-11-17 meeting, v5.7 with nby_age, written as code, not run); 2026-11-18 (meeting with Stefan 2026-11-17 recorded); 2026-11-04 (v5.7 all years written as code, not run); 2026-11-04 (v5.7 = v5.4 + nby chosen; all years requested); 2026-11-04 (v5.4 + nby without the filter run); 2026-11-04 (v5.4 + nby without the filter + undated-record age diagnosis written as code, not run); 2026-11-04 (NobuiltYear feature test run); 2026-11-03 (meeting city maps fix 3: common scatter axes, gap blocks for every city / year, written as code, not run); 2026-11-03 (meeting city maps: display fixes + 1980 written as code, not run; F&J city maps moved to city_maps_internal_with_fj/); 2026-11-03 (meeting city maps 2010 written as code, not run; city map display bug: 0-people cells drawn grey); 2026-11-03 (external comparison with v5.6 + city maps written as code, not run); 2026-10-31 (built-cell aggregation test written as code, not run); 2026-10-30 (county feature aggregation diagnosis written as code, not run); 2026-10-30 (v5.6 run for all years 1900-2020); 2026-10-30 (PLURAL grid test run: no gain on tracts, drop proposed); 2026-10-30 (PLURAL grid test written as code, not run); 2026-10-30 (uncertainty filter written as code: u090 / u070 / u050, rule fixed); 2026-10-30 (2020 run; record uncertainty without BUPR_contemp); 2026-10-30 (metrics over time computed; 2020 and HISDAC record uncertainty written as code)

## Open items

- **Reporting rule (user, 2026-11-04):** county-level metrics are always reported on ALL TEST counties (kept + excluded
  by the filter), never only on the kept ones; a kept-only number may appear next to it, labelled.

### CONUS Dasy_CONUS_RF_v1 - v4

- **Status (2026-11-04, v5.7 all years, request `docs/handoff/v57_all_years_request.md`):** written as code, NOT run
  (`docs/conus_plan.md` "v5.7 all years"; runbook section 21, `bash sbatch/submit_conus.sh v57all`): eight eras added
  to `configs/conus_rf_v3_all_nby.yaml` (the five run eras byte for byte), `--years` of the eight, a snapshot of the
  five kept years checked after the run (`kept_years_check`), all tract years validated, summaries with all-TEST county
  columns (`compare_models.py` / `metrics_over_time.py`, stop if the five years differ from `v54_nby_comparison.csv`;
  checked locally on the tracked files), meeting maps v5.7 (`city_maps_meeting_v57/`, v5.6 recomputed + checked,
  `meeting_summary_v56_v57.csv`) and external evaluate with v5.7 as reference (`external_comparison_v57.csv`; after
  validate, since it needs v5.7's tracts). Next: user runs block 1-3; Claude analyses; then the meeting doc.
- **Status (2026-11-04, v5.4 + nby without the filter):** run 2026-11-03 MT (jobs 35240999-35241004, 291e789; result
  in `docs/conus_plan.md` "v5.4 + NobuiltYear (no filter): result"). v5.4 + nby is the best on ALL TEST counties in
  every year (R2 0.861-0.917), ties v5.6 + nby on kept counties, and is the best on tracts 1940 / 1960 (1980 within
  0.1 pp of v5.6; 2010 +1.1 pp). Undated-record age diagnosis: no clear age lean. **Decided (user, 2026-11-04):** v5.7 =
  `Dasy_CONUS_RF_v3_all_nby` (v5.4, no filter, + nby) is the new base (best on all TEST counties; the 2010 tract cost of
  1.1 pp vs v5.6 is reported, not tuned away). All 13 years run 2026-11-03 MT (`docs/conus_plan.md` "v5.7 all years: result"): best county
  every year; tracts worse than v5.6 in 1970-1990 / 2010-2020 (up to 3.5 pp, dense well-recorded urban counties). Open:
  that urban cost, after the meeting, chosen by county CV only.
- **Status (2026-11-04, NobuiltYear feature test, request `docs/handoff/nobuiltyear_feature_request.md`):** run
  2026-11-03 MT (jobs 35233305-35233314; result in `docs/conus_plan.md` "NobuiltYear feature test result"); code was
  written (runbook section 19, `bash sbatch/submit_conus.sh nobuilt`; `docs/conus_plan.md` "NobuiltYear feature
  test"). v5.6 + `nby` (HISDAC NobuiltYear per cell, cutout layer NOBUILT) and v5.6 + `nby_age` (nby x BUPR_year /
  BUPR_2015 of the 2010 county, clipped to 0-1, 1 where BUPR_2015 = 0), 1910 / 1940 / 1960 / 1980 / 2010 (user
  2026-11-04: early years included; 1910 tracts = 10 counties, reference only). **Decided (user):** no selection rule,
  both variants reported, the user decides; tracts not used for tuning. The user wants the result before the Stefan
  meeting.
- **Status (2026-11-03, meeting city maps fix 3, request `docs/handoff/city_maps_meeting_fix3_request.md`):** code
  written, not run (runbook section 18c). Decision: gap blocks (same fixed rule) shown for every city and year, one
  table `gap_blocks.csv` replaces `chicago_gap_blocks.csv` (its rows checked equal in the run); scatter axes fixed
  to 0.01 - 30,000 per km2 in every figure.
- **Status (2026-11-03, meeting city maps fixes, request `docs/handoff/city_maps_meeting_fix_request.md`):** display
  fixes + 1980 maps (v5.6 | GHS-POP) written as code, not run (runbook section 18b); numbers checked against the
  earlier outputs in the run. Decision: F&J is not shown in this meeting; the F&J city maps moved to `city_maps_internal_with_fj/`
  (internal, README.txt).
- **Status (2026-11-03, meeting city maps, request `docs/handoff/city_maps_meeting_request.md`):** code written, run
  2026-11-03 (job 35200677) (runbook section 18, `bash sbatch/submit_conus.sh citymeeting`; `docs/conus_plan.md` "Meeting city maps"). For
  the Stefan meeting only GHS-POP / WorldPop are shown (no F&J): block input makes the tract check unfair, so the
  spatial pattern is compared (1 km Spearman, scatter). Chicago gap rule fixed before the run (v5.6 / GHS < 0.25, GHS
  >= 1,000 per km2) -> do v5.6's empty blocks lack HISDAC records, and do they hold records without a built year? Also
  found: the city map PNGs of 2026-11-02 drew 0-people cells inside the mask grey (as masked); fixed in code, those
  PNGs not redrawn.
- **Status (2026-11-03, external comparison with v5.6, run):** `docs/conus_plan.md` "External comparison with v5.6:
  result". v5.6 beats F&J every year; GHS-POP 1980 only 3 pp better than v5.6 despite finer input; city maps agree with
  GHS-POP (1 km rho 0.79-0.94); Chicago: 17 of 856 1 km blocks (downtown) far below GHS; 39 % of their cells have undated records only (NobuiltYear > 0, BUI = 0) vs 6 % elsewhere -> meeting example for the NobuiltYear point.

- **Status (2026-11-03, external comparison with v5.6, request `docs/handoff/external_v56_request.md`):** v5.6 is the
  best version so far, **not declared final** (user, 2026-11-03). Stefan wants a GHS comparison; GHS-POP / WorldPop use
  block-level US input, so a tract comparison is not fair (2010 MdAPE ~1 %). Agreed (user): (1) redo the tract numbers
  with v5.6 (+ MAPE >= 10, as Noi et al.) and label block-input products as a reference, not a competitor; (2) city map
  comparison (Denver, Salt Lake City as in Noi et al. Fig. 10, + Chicago, Boston; 1980 / 2010; v5.6 | GHS-POP | F&J).
  **For the meeting only (not run):** a fair quantitative GHS test = same county-input dasymetric with GHS-BUILT
  (1975-2020) instead of HISDAC as the ancillary layer, compared on tracts (1980-2020); asks "which ancillary layer is
  better", Stefan's call. Noi et al. (draft) compared with GHS-POP only at county totals (log r 0.99-1.00; they note it
  is not independent) and by eye on 1980 maps of Denver / Salt Lake City; their tract MAPE ~30 % (2010) uses tract
  totals in preallocation and 2,466 screened counties, so it is not comparable with ours (v5.6 2010 MAPE >= 10: 47.4 %).
  **Code written 2026-11-03, not run:** `docs/conus_plan.md` "External comparison with v5.6", runbook section 17
  (`bash sbatch/submit_conus.sh externalv56`; reuses the scratch tract sums of 2026-10-30, stops if purged). Outputs
  `external_comparison_v56.csv` / `external_mdape_by_year_v56.png` + `city_maps/` (now `city_maps_internal_with_fj/`). Open after the run: read the city
  maps with the user before any text for Stefan; the GHS-BUILT test stays a meeting question.

- **Status (2026-11-03, built-cell aggregation test, closed):** `docs/conus_plan.md` "Built-cell aggregation test result".
  County CV / TEST better (RMSE -0.045, TEST R2 +0.02-0.03), tracts worse (2010 23.8 -> 28.2-28.9 %) because the
  population on empty cells rises from 5 to 17-22 % (built_local non-zero next to buildings). **Decision (user,
  2026-11-03): keep v5.6.** "Allocate only to built cells" not used: HISDAC completeness cannot be judged per cell
  (records without a built year are measurable via NobuiltYear; buildings missing from ZTRAX are not), and v5.6's small
  share on empty cells absorbs part of that. **For the meeting slides:** summarise item 5 (diagnosis -> built-cell test ->
  not adopted, why) and the NobuiltYear point: per-cell count of records without a built year = where buildings of
  unknown year exist; possible later uses = a cell feature to tell "empty but with undated buildings" cells apart, and
  a county completeness check against census housing-unit counts (records missing from ZTRAX entirely; not tried).

- **Status (2026-10-31, aggregation diagnosis, run):** `docs/conus_plan.md` "County feature aggregation: diagnosis
  result". Empty cells are all out of range (5-21 % of the population on them); county means of bui / bldg_size /
  mu_ratio = built share; mu_ratio / res_share differ in meaning between county and cell. **Open (user):** test the
  "built-cell aggregation" variant (built_share + built-cell means; cell: own values + 5 x 5 local built share) on 1960 /
  2010.

- **Status (2026-10-30, v5.6 all years, run):** done (`docs/conus_plan.md` "v5.6 all years result"). Stefan items
  1, 2, 3, 4 and the every-decade tract MdAPE are answered with v5.6: tract MdAPE 53 % (1910) -> 24 % (2010 / 2020),
  better than v5.4 from 1960; fixed sets improve over time; county TEST MdAPE 22-29 %. **Next:** item 5 (county feature
  aggregation); move the final v5.6 rasters off scratch (90-day purge); Word docx update.

- **Status (2026-10-30, PLURAL grid test, run):** all 31 jobs done (`docs/conus_plan.md` "PLURAL grid test result").
  No variant beats v5.6 on tracts (2010: v5.6 23.8 %, variants 24.1-28.2 %; 1980: 26.8 vs 28.1-33.2 %); county CV R2
  +0.005-0.01; more population on BUI = 0 cells (same pattern as PLURAL distances / NTL). Coast / border leak of the 0
  fill exists (about 8 % of edge cells = 0) but is moot. **Open (user):** drop PLURAL and run v5.6 for all census years
  1900-2020 (proposed); asking Siqiao what index3 is no longer blocks anything.

- **Status (2026-10-30, request `docs/handoff/validation_2020_uncertainty_request.md`):** (A) county MdAPE and fixed
  tract sets computed on the laptop from the tracked v5.4 files (`docs/conus_plan.md` "Metrics over time"): county
  TEST MdAPE 27-33 % in every year while R2 rises 0.82 -> 0.88; on the fixed big-city sets the tract error still falls
  over time (1910+: ~50 % before 1940, ~31 % from 1960), with areal weighting falling too on those counties. Map
  colour-bar label fixed (old PNGs not redrawn: values right, only the label; reason in the plan). (B) 2020 added to
  v3_all as era Y2020 (code, not run: `Running_CONUS.md` section 10). **Open (user):** Land_Use 2020 rule if the
  pre-check finds `Count_2020_*` missing or identical to 2015 (options in the plan, "2020"). (C) HISDAC record
  uncertainty diagnosis written (download + one job, section 11); `BUPR_contemp.tif` is not in the Dataverse
  archive (asked of Stefan), so the job runs on NobuiltYear alone (`ratio_A_nby`, `ratio_B`), not run yet; thresholds and the selection rule are decided by the
  user from its tables, then training / imputation is requested separately.

- **Status (2026-10-28, external comparison):** written as code, not run yet (`docs/runbooks/Running_CONUS.md`
  section 8, `docs/conus_plan.md` "External comparison"): GHS-POP R2023A, WorldPop, GPW v4.11, GRUMP v1, Fang &
  Jawitz (2018) M3 / M5 summed per tract in their own CRS (exactextract), compared with v5.4 and areal weighting on
  the same tracts -> `results/validation/conus/external/external_comparison.csv`. Open: the US input unit of GPW v4.11,
  GHS-POP (= GPW's), WorldPop and GRUMP is unverified (SEDAC documents need an Earthdata login; the inventory prints
  the USA rows of the GPWv4 country summary); GPW / GRUMP need the user's Earthdata account (skipped without it);
  coastal tracts over a sea stored as nodata drop out under the strict no-nodata rule (rerun `evaluate` with
  `--max-nodata-share` if many do).

- **Status (2026-10-28, later):** VIIRS-like NTL test written as code, not run yet (`docs/runbooks/Running_CONUS.md`
  section 7, `docs/conus_plan.md` "VIIRS-like NTL test"): download (`sbatch/ntlv_download.sh`) + check
  (`sbatch/ntlv_check.sh`), layer NTLV, NTL QA of NTL and NTLV side by side, `Dasy_CONUS_RF_v3_ntlv`, comparison
  `ntl_viirs_comparison.csv`, county maps of 5 counties (DuPage IL added). Open: Version2 of the product (Chen et al.
  2026, 1992-2025) is on the same Dataverse record and not tested; ntl / ntlv for 2000 / 2010 decided with the user
  from the gap / no_gap tract metrics.

- **Status (2026-10-28):** NTL test ran (jobs 34956826-34956833; `ntl_qa` FAILED only on the known DN >= 60 box rule,
  everything else COMPLETED). ntl ranks first (permutation and SHAP) and lifts county CV R2 from 0.86 to 0.96, but tract
  MdAPE gets worse (2000: 27.2 -> 32.8 %, 2010: 26.6 -> 31.0 %), and people move onto cells without buildings (2010
  share on BUI = 0: Chelan 15 -> 41 %, Reno 7 -> 21 %, Fremont 5 -> 36 %). Same pattern as the PLURAL distances.
  But in BUI gap counties ntl halves the tract error (2010: 72.0 -> 35.1 %); elsewhere it costs ~5 points (25.6 -> 30.8 %).
  Decided with the user: keep testing ntl with a less-blooming product (VIIRS-like 2000 / 2010; EOG VIIRS for 2020).
  Details: `docs/conus_plan.md` "NTL test result".

- **Status (2026-10-27, later):** v3 / v4 ran (jobs 34921582-34921594): v3 = CONUS base, distances dropped, BUI
  treatment decided (`docs/conus_plan.md`, "Version comparison v1-v4", "BUI outliers"). County maps failed on a CRS
  bug (`place_points` called `.name` on a rasterio CRS), fixed. Code written for the next submission
  (`bash sbatch/submit_conus.sh bui`, `docs/runbooks/Running_CONUS.md` section 3), not run yet: BUI fix in the cutout
  (`src/grid/bui_fix.py`, `bui_cap` in `configs/conus_study_area.yaml`), `Dasy_CONUS_RF_v1_bui` and
  `Dasy_CONUS_RF_v3_bui` for 1920 / 1960 / 2010 (compared with v1 / v3), county maps v1_bui / v2 / v3_bui / v4,
  Massachusetts count of cells above 3e7 (check only).
- Open (BUI): the Massachusetts count (`results/cutout/massachusetts/bui_check_summary.csv`); if it finds cells, decide
  whether the closed Massachusetts runs need a note (their config stays without a cap).

- **Status (2026-10-23):** scale review done (`docs/conus_plan.md`, "Scale checks"); trial (1960, v1) passed, jobs
  34814376-34814382: whole chain ~25 min, peak 16 GB (water), prediction ~4 min per year (far below the estimate);
  1960 test RMSE 0.778 / R² 0.738, CV R² 0.719 (`docs/conus_plan.md`, "Trial result"). Before the pilot
  (2026-10-24): the 4 counties without a CSV row filled from NHGIS (status `filled_nhgis`), per-county JRC no-data
  QA added, pilot resources set from the trial. Next: the 1920/1960/2010 pilot (`docs/runbooks/Running_CONUS.md`,
  section 1).
- Implementation decisions (details in `docs/conus_plan.md`, "Implementation decisions"): separate configs
  `configs/conus_*.yaml`; window = whole HISDAC raster; county statuses ok / no_value / zero_pop (only ok used, others
  NoData); counties with 0 cells or no unmasked cell skipped with a warning; one era per year; split
  `configs/conus_split.csv` (seed 42, 2,483 train / 622 test, DC has no test county; + 4 filled counties appended
  as train 2026-10-24), never regenerated; tract
  totals QA by nominal county skipped for CONUS.
- Pilot 2026-10-26 (jobs 34820550-34820561): grid_cutout failed, `BUI 2010 values 0.0..5447140510.0 don't fit
  int32`; the 12 dependent jobs were cancelled. Fix: BUI dtype float32 in `configs/conus_study_area.yaml`; resubmit.
- Open: implausible BUI maxima on the CONUS grid: 306,635,538 (1920), 709,978,539 (1960), 5,447,140,510 (2010) in a
  single 250 m cell (62,500 m2), whatever the unit (BUI unit still to confirm, data inventory). Likely a few
  outlier records; they enter `bui` and `bldg_size` (county means, cell weights). Before the full run: count cells
  above a plausible cap per year and look at where they are.
- Open: JRC no data counted as water was only checked in Massachusetts (trial: 2.0 % of the covered JRC pixels in
  the computed blocks). The pilot writes the share inside study cells and per county
  (`results/cutout/conus/water_jrc_nodata_by_county.csv`); decide from it before the full run.
- Decided 2026-10-24: the 2010 polygons without a CSV row (Miami-Dade, Shannon SD, Broomfield, Bedford city; no row
  under any code, so no FIPS remap) take that year's NHGIS nominal county pop (Miami-Dade = Dade G1200250 where
  NHGIS uses the old code); years without an NHGIS county stay `no_value`. Area ratio NHGIS / 2010 polygon logged
  (`results/census_conus/counties_conus_filled.csv`). Same day (user): they are appended to `configs/conus_split.csv`
  as train (existing rows unchanged) and trained on when the area ratio is within 0.95-1.05 (status `filled_nhgis`);
  outside it they are `filled_nhgis_alloc`, allocated only.

### Meeting with Stefan, 2026-11-25 (steps 1, 2, 4 run 2026-11-25/26; results in docs/conus_plan.md)

Presented: the follow-up notes of Nov 17 (nby_age, PLURAL on v5.7, PLURAL county-value test, DEGURBA boxes + unbuilt
overlap, SHAP). Stefan's points (from the live captions; "his deck / his stack" = HISDAC):

1. **Control at county level.** The county model should give an expected number of people per unit (per built cell,
   per building). Built cells x that ratio = people the records explain; the rest of the census total is what
   unbuilt / unrecorded cells must take, per county.
2. **PLURAL** is a related, not a constraining variable: a smooth surface, good over large areas, wrong at fine
   granularity (it does not catch real built-up areas). Within a county it favours low-remoteness cells on average.
   (Our county-value test: the loss stays without any within-county PLURAL variation, i.e. it is in the trained
   model; both points agree that PLURAL should not drive cell weights.)
3. **1980 GHS anchor ("asymmetric refinement").** Take the last reliable modern point (GHS-BUILT / GHS-POP 1980).
   Find cells populated in GHS-POP 1980 but not built in HISDAC, keep them (or clusters) in ranked order; allocate
   first to them and to the most probable PLURAL / remoteness values where people were in 1980. Those places are the
   likeliest to have been populated in 1970 / 1940 / 1910 too; then adjust how many people were there earlier
   ("re-channeling"). At least for 1970 this narrows where people should be and tests whether PLURAL translates to
   it. He does not yet know the mathematical form. Close to the imputation idea (Tim's HISDAC imputations): if they
   fit and improve accuracy, that is evidence for them. Use the modern GHS cohort and extrapolate back in time.
4. **Change of the expected value over time.** Build in a progression: how people per building count change by year,
   including counties whose population declines.
5. **Strata.** Urban / peri-urban / rural have very different extents (urban ~2.5 % of the land). Open: classify
   whole counties and model them separately, or partition at fine granularity.
6. **Ratios as helper variables / calibration.** People per building, buildings per capita, etc., per area type, to
   calibrate what the model should estimate: avoid over-estimating rural (wrong per-capita ratio) and
   under-estimating urban.

Caveats to settle before any run (Claude, 2026-11-25): GHS-POP 1980 in the US is modelled (census back-cast with
GHS-BUILT), not a block count, so it is a reference, not a hard fact; GHS-BUILT 1975 / 1980 (Landsat) is the more
independent anchor. Any GHS layer used as an input or constraint can no longer be used to validate (tracts stay the
independent check). GHS-SMOD / -POP start in 1975.

**Next steps (proposed by Claude, agreed in order by the user 2026-11-25; 1980 first, then other years).** Each step
decides the next; nothing beyond step 2 is planned in detail.

1. *1980 missed-cell diagnosis (no model change; code + tests 2026-11-25, `src/validation/missed_cells.py`, runbook
   section 28, `docs/conus_plan.md` "1980 missed cells"; run and read 2026-11-25, see "1980 missed cells: result").* Cells populated in GHS-POP 1980 but unbuilt in HISDAC (BUI_1980 =
   0) = "missed cells"; per county and per area type (DEGURBA blocks): GHS-POP people on missed cells vs v5.7's people
   on the same cells / on all unbuilt cells; where they are (rural / peri-urban / metro fringe, clusters). Also
   GHS-BUILT 1980 (Landsat, to download; registered in `docs/data_sources.md` first) vs HISDAC built, as the more
   independent anchor.
2. *Does PLURAL / remoteness pick the missed cells? (in the same job as 1: capture curves, `plural_capture_1980.csv`)* Same data: overlap / ranking of missed cells by PLURAL vs GHS-POP
   ("test if PLURAL translates to that"). Can run in the same job as 1.
3. *Per-unit ratios (descriptive):* people per built cell, per building record (BUPR), buildings per capita, per
   county, area type and year (Stefan points 4 and 6; for the county shares and calibration). Part A (census people
   per dated / all records, per built cell; by fixed 1980 county class, region and year 1900-2020; HH-6 household size
   as reference; flags vs t070) run on the laptop 2026-11-26 (`src/validation/unit_ratios.py local`, numbers in
   `docs/conus_plan.md` "Unit ratios"); part B (v5.7's allocated ratios vs county tract MdAPE, 1940-2010) written as
   code, not run (runbook section 31).
4. *Allocation design (after 1-3; first test = cap allocation 1980, code + tests 2026-11-25,
   `src/validation/cap_allocation.py`, runbook section 29, `docs/conus_plan.md` "Cap allocation 1980"; not run):* county people split into a built-cell share and an unbuilt-cell share; the
   unbuilt share to the missed cells by weight (e.g. proportional to GHS-POP 1980) or rank. Test on 1980 / 1975-1970
   first. 1980 run read 2026-11-26 (`docs/conus_plan.md` "Cap allocation 1980: result"): GHS caps worse on 1980 tracts.
   Next test = *cap transfer* (code + tests 2026-11-26, `cap_allocation.py transfer`, runbook section 30,
   `docs/conus_plan.md` "Cap transfer"; not run): shares learned in 2010 (GHS-POP 2010 / GHS-BUILT-S 2015 residential),
   applied to 1940 / 1960 / 1980 / 2010 with each year's features (+ f_c-scaled variants), PLURAL as a score inside
   the groups. Run read 2026-11-26 (`docs/conus_plan.md` "Cap transfer: result"): even GHS-POP 2010's own shares
   improve 2010 tracts by only 0.2 pp; transferred + f_c-scaled = v5.7 in 1940-1980; PLURAL inside the groups worse,
   pq5 inside the unbuilt groups -2 pp in gap counties only. Conclusion: v5.7 already sets the group shares about
   right; caps add almost nothing. To report to Stefan.
5. *Extend in time:* GHS years 1975-2020 (5-year steps) as checks (from 1990 GHS-POP uses block census: closer to
   truth, but then not a validation reference); before 1975 only by carrying the 1980 locations back and adjusting
   amounts (Stefan: "re-channeling"); the form is open.
6. *Strata:* county classes vs fine partition, decided on 1-3 (is the missing population spread over counties or
   concentrated at the fringe?). Design left to us (Stefan); after the cap transfer the fine partition is tested:
   PLURAL area type (breaks fixed once from GHS-SMOD 2010 cell shares) x cell group, v5.7's people per county stratum
   kept, cells ordered inside by another model (pq5; 2010 also v5.7 + NTL / NTLV (+ PLURAL), four new versions), the
   score per stratum chosen on TRAIN-county tracts (> 0.1 pp), reported on TEST-county tracts. Code + tests
   2026-11-26 (`src/validation/strata.py`, runbook section 32, `docs/conus_plan.md` "Strata (PLURAL area type x cell
   group)"); not run. Second half (county classes modelled separately; user decision 2026-12-05,
   `docs/handoff/county_type_request.md`): county type urban / rural from the county PLURAL (threshold = the 2010
   DEGURBA city + town / suburb county share), two models per year (`_ct`) vs one model + a type feature (`_ctf`), six
   strata (county type x cell group) chosen on TRAIN tracts. Code + tests 2026-12-05, not run (`docs/conus_plan.md`
   "County type models (Stefan point 5, second half)", runbook section 35, `bash sbatch/submit_conus.sh countytype`).
   Open: what PLURAL `index3` is (PLURAL-1 / -2, scaled across years) - ask Siqiao; one threshold for every year
   assumes PLURAL-1 scaled across years.

Keep in mind (Stefan, same meeting):
- *Road density* would likely help; no usable variable yet. Stefan's group has historical road data: CHRONEX-US (Uhl,
  Burghardt & Leyk; construction-year estimates per road segment from the USGS National Transportation Dataset +
  HISDAC-US; 693 metro / micro CBSAs only, not rural areas) and historical county-level road network statistics for
  CONUS 1900-2015 (same authors). Caution: road years are estimated from HISDAC built years, so not independent of BUI.
  Register in `docs/data_sources.md` before any use.
- *Tract validation is biased by era.* Early tracts cover only (large) cities; the further back, the closer the
  tracted area is to metropolitan areas, so 1910 / 1940 tract MdAPE says little about rural allocation (tracts cover
  the whole US only from 1990 / 2000). Report tract numbers with that caveat; the fixed county sets of
  `metrics_over_time.py` (counties tracted since 1910 / 1920 / 1940 / 1960) already separate part of it.

Ideas of the user (2026-11-26; both taken up by the strata test, step 6, code 2026-11-26, not run):
- *NTL as a within-group score* for the uncertain (undated / no-record) cells: no v5.7-based NTL model exists (v3_ntl /
  v3_ntlv = v5.4 base, 2000 / 2010; no PLURAL + NTL model): quick = their predictions or the raw NTL / NTLV value as the
  score inside the v5.7 caps; proper = train v5.7 + NTLV and v5.7 + NTLV + PLURAL (2010 only, PLURAL grid years); 2010 tracts are an independent check
  (lights do not use the census). Only from 1992 (DMSP), so no help before 1990.
- *Strata by PLURAL x cell group*: area type (urban / peri-urban / rural from PLURAL, per era, 1930+) x cell group
  (built / undated / no-record) = 6-9 cells, each with its own score (v5.7 / pq5 / PLURAL / NTL ...). Choose the score
  per cell on the TRAIN counties' tracts only and report on the TEST counties' tracts (never pick and report on the
  same tracts); expect noise from many comparisons. Fits Stefan's points 2 (PLURAL as a related variable, here a
  classifier), 3 (refine only where records are uncertain) and 5 (strata).

Strata follow-ups (2026-12-02, after "Strata: result"; statistics deferred by the user, not urgent): county-cluster
bootstrap 95 % interval of the TEST tract MdAPE difference (all / gap / rural), the TRAIN / TEST roles swapped, and
note in the paper that the TEST tracts were looked at across many experiments. Next run (requested 2026-12-02,
`docs/handoff/strata2_request.md`; code 2026-12-02, not run; `docs/conus_plan.md` "Strata 2 (search + 2000 / 2020)",
runbook section 33): coordinate search over the 9 strata from the chosen set (TRAIN tracts, max 5 passes) + 2000 / 2020
(rule transfer of the final 2010 set by feature = main result; per-year selection = comparison). **Run 2026-12-01 (read 2026-12-03, `docs/conus_plan.md` "Strata 2: result"): the search changed nothing;
the transferred rule improves 2000 / 2020 TEST tracts by 1.0 / 1.5 pp (gap counties -19 / -11 pp); user 2026-12-03: unify NTLV on Version2 (2000 / 2010 / 2020) and redo the selection + transfer
(`docs/handoff/strata3_ntlv2_request.md`), Version1 results kept as record; then report to Stefan.** Strata 3 code
2026-12-03, not run (`docs/conus_plan.md` "Strata 3 (NTLV Version2 for every year)", runbook section 34, `bash
sbatch/submit_conus.sh strata3`): cutout layer NTLV2 (Version2 2000 / 2010 / 2020), + ntlv2 / + pq5ntlv2, 2010 chosen
from scratch (single swaps + search), 2000 / 2020 transfer + per year, the strata2 rows recomputed as the reference. 2020: NTLV from the
VIIRS-like Version2 (Version1 has no plain 2020 file); no ntl (DMSP). Open for the user: the Li et al. harmonized NTL
release also has a 2020 file (`Harmonized_DN_NTL_2020_simVIIRS.tif`, VIIRS converted to DMSP-like DN; used by the
Massachusetts config), not used here as requested; and Version1 `2020_HasMask` exists (meaning undocumented).

Also pending: scratch backed up 2026-11-25 to `/projects/jaju1407/data/scratch_backup/hisdac/` (snapshot; later outputs
still on scratch only); ask Stefan about BUPR_contemp; the user shares the
paper draft with co-authors and the abstract is revised after everyone has read it (Stefan).

### Meeting with Stefan, 2026-11-17 (done 2026-11-24; results in docs/conus_plan.md)

Base = v5.7 (`Dasy_CONUS_RF_v3_all_nby`). Order: 1 first, then 2 on its result; 3 and 4 can run beside them; 5 later.

1. **Year-scaled NobuiltYear (main idea).** Instead of the same NobuiltYear count in every year, scale it to the
   year by the built-up ratio: nby_year = NobuiltYear x BUI_year / BUI_2020 (Stefan's example: NobuiltYear 20,
   BUI_2020 100, BUI_1900 20 -> 4; the user settled BUPR record counts, not BUI). One value per year, so each era's model gets its own nby.
   - Ratio per 2010 county (user, 2026-11-18: training is on counties). This is the `nby_age` form already tested on
     v5.6 (factor = county BUPR_year / BUPR_2015, clipped 0-1), which was worse than raw nby (tract 1980 28.8 vs
     27.6 %, all-TEST county R2 1980 0.770 vs 0.858). Layer = BUPR record counts (user, 2026-11-18: the
     growth of the dated record count applied to NobuiltYear), so the new run = `nby_age` on v5.7 (no filter);
     reference year 2015 (as before). Run 2026-11-18 MT: nby_age worse than nby by county CV in all 5 years -> v5.7 kept
     (`docs/conus_plan.md` "v5.7 with nby_age instead of nby: result"). Request was `docs/handoff/v57_nbya_request.md` (v5.7 with nby
     replaced by nby_age, 1910 / 1940 / 1960 / 1980 / 2010).
   - Compare with v5.7 by county CV / all TEST counties (selection), tracts reported.
   - **Status (2026-11-18):** written as code, NOT run (`docs/conus_plan.md` "v5.7 with nby_age instead of nby";
     runbook section 22, `bash sbatch/submit_conus.sh v57nbya`): `configs/conus_rf_v3_all_nbya.yaml`
     (`Dasy_CONUS_RF_v3_all_nbya`), config check before submit, factor check between features and train (factors =
     the NobuiltYear test's), `src/validation/v57_nbya_compare.py` (v5.4 / v5.6 / v5.7 / new / v5.6 + nby_age; v5.7 and
     v5.6 + nby_age rows checked against `v54_nby_*` / `nobuilt_*`; f_c summary; CV rule). Selection rule fixed before
     the results: county CV RMSE on v5.7's CV counties only; the user decides. Expected f_c from the earlier factors:
     median 1910 0.045, 1940 0.17, 1960 0.34, 1980 0.62, 2010 0.98 (share of v5.7's undated records kept 13 / 23 / 38
     / 59 / 97 %), i.e. nby_age is close to 0 in most counties before 1940. Next: user runs blocks 1-3; Claude analyses.
2. **PLURAL again, on the new base.** After 1: Stefan expects a compensating effect (spreading people where records
   are missing, and damping over-allocation), and that PLURAL may work once NobuiltYear is in. Same variants as
   the v5.6 test (continuous bilinear / cubic, 3 / 5 classes quantile / equal), on v5.7 (item 1 kept v5.7).
   Run 2026-11-18 MT (`docs/conus_plan.md` "PLURAL on v5.7: result"): county CV better for all six variants
   (-3 to -5 %), tracts worse in 1980 / 2010 (+2 to +6 pp, rural most), more people on unbuilt cells. Open (user):
   the county rule and the tracts disagree. Keep v5.7 for now (user, 2026-11-19). Decided 2026-11-21 (user): PLURAL is
   not used as a model feature (tracts, cause test and unbuilt-cell overlap all against it); kept as a candidate for
   classing counties (area-type models). The user presents the future direction to Stefan himself. Cause test requested 2026-11-19:
   `docs/handoff/plural_countymean_request.md` (trained PLURAL model, cell plural = county value at prediction). Run 2026-11-20 MT: no recovery -> the PLURAL-trained
   model itself flattens the built / unbuilt contrast (38-45 x -> 23-26 x); `docs/conus_plan.md` "PLURAL at county level only: result". Requested as `docs/handoff/v57_plural_density_request.md` part A. The
   version for items 3 / 4 is settled after this (user).
   - **Status (2026-11-19):** written as code, NOT run (`docs/conus_plan.md` "PLURAL on v5.7"; runbook section 23,
     `bash sbatch/submit_conus.sh v57plural`): `configs/conus_rf_v3_all_nby_{plc,plcc,pq3,pq5,pe3,pe5}.yaml` (v5.7's
     eras of 1940 / 1980 / 2010 + plural, plural blocks of the v5.6 test), config check before submit, features check
     between features and train (county plural + breaks = the v5.6 test's), `src/validation/v57_plural_compare.py`
     (v5.7 + six, v5.6 + six as reference; v5.6 / v5.7 rows checked against `v54_nby_*`, v5.6 + plural against
     `plural_comparison.csv`; checked locally on the tracked files). Selection rule fixed before the results: per
     variant the years with county CV RMSE below v5.7's + mean change; not by tracts; the user decides. Next: user runs
     blocks 1-3; Claude analyses.
   - **Status (2026-11-19, cause test `docs/handoff/plural_countymean_request.md`):** written as code, NOT run
     (`docs/conus_plan.md` "PLURAL at county level only"; runbook section 25, `bash sbatch/submit_conus.sh pluralcm`):
     pq5 / plc models reused without retraining (`model_from`), every cell's plural = its county's (`plural: {cell_value:
     county_mean}`) -> `Dasy_CONUS_RF_v3_all_nby_{pq5,plc}cm`, 1940 / 1980 / 2010, predict + tracts; variance split
     (within / between counties) of plural / bui / nby / bldg_size; per-county built / BUI = 0 weight contrast; people on
     BUI = 0 cells; `src/validation/plural_countymean.py` -> `results/validation/conus/plural_grid_v57/countymean/`.
     Interpretation fixed before the results: cm tract MdAPE within 0.5 pp of v5.7 = the cell values of plural cause the
     loss; within 0.5 pp of the PLURAL version = the changed county prediction itself; else partial. Cause check, not a
     selection (user decides). Next: user runs blocks 1-3; Claude analyses.
3. **Feature importance figures for Stefan.** SHAP bar plot (mean |SHAP| per feature) + SHAP summary (beeswarm)
   plot, per era, for the version chosen after item 2 (from the tracked `shap_values.csv`, locally by Claude).
   Drawn 2026-11-19 for v5.7 and v5.7 + PLURAL pq5, 1940 / 1980 / 2010: `src/validation/shap_figures.py` ->
   `results/validation/conus/shap_figures/` (PLURAL takes importance from nby / dist_built / elev / BUI; rank 1 in 1940).
4. **City boxes split by density class.** The 40 x 40 km boxes (Boston / Denver / Chicago, 1980 / 2010) split into
   rural / peri-urban / urban by population density, then the comparison with GHS-POP / WorldPop per class (Spearman,
   totals, scatter); Stefan wants to see how close or different we are in rural areas. Fixed 2026-11-19: 1 km blocks,
   GHS-POP density of the year, rural < 100 / peri-urban 100-1,000 / urban >= 1,000 per km2 (+ the same breaks on our
   density as a check). Run 2026-11-18 MT for v5.7 + pq5 (`docs/conus_plan.md` "City boxes by density class: result"):
   urban / peri-urban close to the products; cells without dated buildings hold people in GHS-POP / WorldPop
   (rural 24-43 %), v5.7 6-10 %, pq5 closer. Rural class totals depend on the class basis (selection effect), no
   over-allocation shown. The boxes are metro areas only ("rural" = metro fringe); rural / peri-urban boxes requested 2026-11-21:
   `docs/handoff/rural_boxes_request.md` (classes and box choice by the Degree of Urbanisation: GHS-SMOD R2023A as the
   main classes, the same rules on our v5.7 density as a check; user decision, replacing the ad-hoc 100 / 1,000 breaks).
   Run 2026-11-20 MT (`docs/conus_plan.md` "DEGURBA boxes: result"): in true rural boxes v5.7 matches GHS-POP's
   unbuilt-cell share (2010 20 % vs 20 %), PLURAL overshoots (26 %); only the metro fringe gets too few. Overlap on the
   same cells (`docs/conus_plan.md` "Unbuilt-cell overlap: result"): v5.7 0.28-0.32 on unbuilt cells (even spread
   0.11-0.17), PLURAL lower everywhere; GHS-POP and WorldPop agree on rural unbuilt cells no better than an even spread.
   Later idea (user): if this works, split the model (counties / cells) into urban centre / urban cluster / rural.
   Caveats: GHS-SMOD starts 1975 (earlier years need our own classes); SMOD for 1990+ carries block-census information
   from GHS-POP, so using it as a model input would leak that year's fine census into a county-input model.
   - **Status (2026-11-19):** code + tests only, NOT run (`docs/conus_plan.md` "City boxes by density class"; runbook
     section 24, `bash sbatch/submit_conus.sh citydensity [VERSION LABEL]`): `src/validation/external_city_density.py`
     (`city_density:` block of `configs/external_grids.yaml`; whole box checked against the version's meeting
     side-by-side table) -> `results/validation/conus/external/city_density_classes_<label>/`. Run after item 2.
   - **Status (2026-11-19, run request `docs/handoff/city_density_run_request.md`):** extended, NOT run: v5.7 +
     v5.7 + PLURAL pq5 in one run (pq5 without the whole-box check) + `cell_type_shares.csv` (people of GHS-POP /
     WorldPop / v5.7 / pq5 on BUI > 0 / undated-only / no-record cells, per density class) and bar figures; the
     question: do the products also have people on the no-record cells where PLURAL puts its extra people? Runbook
     section 24 (`bash sbatch/submit_conus.sh citydensity`); then the user pushes logs + results, Claude analyses.
   - **Status (2026-11-21, `docs/handoff/rural_boxes_request.md`):** DEGURBA boxes written as code + tests, NOT run
     (`docs/conus_plan.md` "DEGURBA boxes"; runbook section 26): GHS-SMOD R2023A 1980 / 2010 (download block 0),
     `src/validation/degurba_boxes.py` select (once: 4 rural + 4 peri-urban boxes by Census region, rule fixed before
     any result, written into `rural_boxes.boxes` of `configs/external_grids.yaml`) and run (classes A = GHS-SMOD, B =
     stage I rules on v5.7's density; 8 new + 3 city boxes; v5.7 + pq5) -> `degurba_boxes_v57/`. Not verified: the
     SMOD class codes (checked against the Data Package at download and against the raster in the run). Scheme B
     gap filling / edge smoothing fixed 2026-11-21 (request addendum, from flexurba's DEGURBA defaults: gaps < 15 km2
     enclosed by one centre filled, then 5-of-8 majority smoothing repeated; built-up share condition not used).
   - **Status (2026-11-21, `docs/handoff/unbuilt_overlap_request.md`):** after the DEGURBA result (rural v5.7 unbuilt
     share = GHS-POP's) the question: the same cells, or only the same share? Written as code + tests, NOT run
     (`docs/conus_plan.md` "Unbuilt-cell overlap"; runbook section 27, `bash sbatch/submit_conus.sh unbuiltoverlap`):
     `degurba_boxes.py overlap` (same 11 boxes and cells; overlap of shares / people, even-spread baseline, Spearman per
     cell group and pair, boxes and box types) -> `degurba_boxes_v57/unbuilt_overlap.{csv,png}`.
- **For the next meeting write-up:** item 1 result = `docs/conus_plan.md` "v5.7 with nby_age instead of nby: result"
  (nby_age worse by county CV in all 5 years, on v5.7 as on v5.6; early-year factors near 0).
5. **(Later, next meeting) Separate models for rural / peri-urban / urban.** Notes 2026-11-21 (user / Claude): how to class
   counties per year - (1) the 2010 classes for every year (simple, but 1900 suburbs would count as urban: population
   grew), (2) the same absolute rule per year (fits one model per year; few urban counties in early years), (3) relative
   classes per year (density ranks; stable counts, meaning changes). GHS-SMOD only from 1975 and carries block-census
   information from 1990; county census density works in every year but must not choose the model when scoring county
   TEST predictions. User: (2) is hardly usable - today's absolute
   thresholds (DEGURBA 300 / 1,500 per km2) miss most of what was urban in 1900. Era-aware options: relative classes per
   year; the Census's own historical urban rule (places >= 2,500, share of the county's people in them; place data before
   1930 needed); PLURAL as a county classifier only (computed per year from that year's places, 1930+). Decide after
   the unbuilt-cell overlap result. Idea only; how to split (by county,
   by cell, by which variable) is the hard part. Discuss next meeting, no analysis now.

### Meeting with Stefan, 2026-10-28 (to do; details to be settled)

- **Status (2026-10-31, item 5 follow-up, request `docs/handoff/builtcell_aggregation_request.md`):** built-cell
  aggregation test written as code, not run (`docs/conus_plan.md` "Built-cell aggregation test", runbook section 16,
  `bash sbatch/submit_conus.sh builtcell`): `Dasy_CONUS_RF_v3_u070_bc3 / bc5 / bc9` = v5.6 with built-cell county means
  of bui / bldg_size / mu_ratio / res_share / rent_share + built_local (k x k local built share), 1960 / 2010. Window k
  by county CV RMSE (rule fixed before the results); tracts reported for all three. **Open (user):** keep or drop from
  the results.
- **Status (2026-10-30, item 5, request `docs/handoff/aggregation_diagnosis_request.md`):** diagnosis written as code,
  not run (`docs/conus_plan.md` "County feature aggregation: diagnosis", `docs/runbooks/Running_CONUS.md` section 15,
  `bash sbatch/submit_conus.sh aggdiag`): v5.6 1960 / 2010, cells outside the training county range (cells and
  allocated people), built-cell mean / median, all-cell median, built share, top 10 % BUI share, Gini, Spearman, tract
  MdAPE per county by concentration. **Open (Claude + user):** which alternative aggregation to test, from its results.

- Stefan: R2 and MdAPE cannot be ranked as metrics; report both. Compute tract MdAPE for every decade 1920-2020 so
  the trajectory over time is clear (2020 needs the 2020 county input).
1. County level: MdAPE (not only R2) for the TEST counties.
2. Tract validation on two sets: (a) all tracts of each year (as now); (b) a fixed set usable in every year (e.g. a box,
   a county or a state), so that improvement from better input data over time can be separated from a changing
   tract set.
3. PLURAL 900 m grid (Siqiao, `index3`): resample to 250 m (bilinear / cubic), align to the HISDAC grid, test as a
   continuous feature and as a few classes.
4. HISDAC record uncertainty: overlay the complete record counts (with or without built year) and the time-series
   counts (records with a built year only); per cell / county, share of records without a built year (e.g. 15 of 40).
   Leave counties above a threshold out of training and testing; choose the threshold by sensitivity analysis
   (how many counties remain vs accuracy).
5. (Later, not now) County aggregation of the features: county features are the mean over all unmasked cells and
   the target is county density. Stefan: check whether the mean really represents both the county and the cell
   level; alternatives to test: the median, an index of clustering / concentration of the built-up cells, or, where
   population is concentrated in one part of a county, features (and density) of that part only. Related
   observation: the means include all unbuilt cells (zeros), so bui, bldg_size and mu_ratio mostly measure the built
   share of the county (Spearman 0.97-0.99 at county level), which also makes their separate SHAP values unstable.
- Settled with the user (2026-10-28): 2020 county input from NHGIS 2020 counties (small boundary changes). County
  MdAPE = TEST counties, model prediction before mass-preserving allocation vs census (as TEST R2). Fixed set = tracts
  inside the counties tracted in every year (big cities only, known to be unrepresentative), each year's own tracts;
  reported next to the all-tracts validation. PLURAL grid: test only in its three years (1940, 1980, 2010) first;
  continuous and classed (number of classes and breaks as a sensitivity analysis); `index3` presumably the 0-1 PLURAL
  index (check the value range). County CSV: Stefan said the boundary mismatches of option A (CSV on 2010 polygons:
  La Paz AZ / Cibola NM empty before 1990, Yuma / Valencia crowded) make sense; keep option A, a known input error.
  HISDAC uncertainty: excluded counties get their population allocated by the model
  trained on the reliable counties (imputation). Checked 2026-10-28 (`logs/hisdac_inventory.txt`): the yearly BUPR
  counts records with a built year; the 'complete' layer is `BUPR_contemp.tif` (all records, ~2016), in the Dataverse
  archive but not in `$HISDAC_DIR` -> download needed; `NobuiltYear.tif` count or flag to check; ratio per year (NobuiltYear / (BUPR_year + NobuiltYear)) or one static ratio from 2020.

### CONUS: hyperparameter sensitivity and source gaps (open, 2026-10-27)

- Hyperparameters of a model are chosen on county CV only (5 folds within the train counties, lowest mean RMSE of
  log density); tracts are never used inside the search. The fixed model is then scored on the county TEST set and on
  tracts. Settings that tie on county CV can differ on tracts (v3 vs v3_bui in 2010: `max_features` 0.5 vs 1.0, CV
  RMSE 0.6336 vs 0.6302, tract MdAPE 29.2 vs 25.2 %), which is expected (different scale) and is why tract validation
  is the main criterion. Report the chosen settings with every result.
- **Model family (decided 2026-10-27)**: before the run over all years, compare RF, LightGBM, XGBoost and CatBoost on
  the v3_bui features for 1920 / 1960 / 2010 (each tuned by the same county CV with the same budget: RandomizedSearchCV, 60 candidates, continuous ranges
  (log-uniform for learning rate and regularisation); same split and folds; RF rerun with 60 too) and choose the
  family from the validation results: tract validation first (all tracts, density classes, gap counties left out),
  county TEST R2 second. Request: `docs/handoff/conus_models_request.md`; run 2026-10-27 (`bash sbatch/submit_conus.sh
  models`, jobs 34932548-34932563): `Dasy_CONUS_{RF,LGBM,XGB,CAT}_v3_n60`, `compare_models.py` -> `model_comparison.csv`.
  **Result: RF** (tie on county CV / TEST R2; RF best or tied on tracts in every year, boosting worst in 2010 and
  sparse tracts; table in `docs/conus_plan.md` "Model family result"). If overfitting shows later, revisit that
  model's search space.
- **CONUS all census years (Order 7)**: `Dasy_CONUS_RF_v3_all` = RF v3 n60 for 1900-2010 (12 eras). Request:
  `docs/handoff/conus_all_years_request.md`. Code written 2026-10-27, not run yet (`bash sbatch/submit_conus.sh all`,
  `docs/runbooks/Running_CONUS.md` section 5; `docs/conus_plan.md`, "All census years"). 1920 / 1960 / 2010 must
  reproduce v3_n60 (checked in the summary log). 2020 next: needs a county input beyond Stefan's CSV.
- **Why RF wins on tracts (later, recheck with HISDAC v3)**: likely the scale gap - trained on county means (median
  county ~25,800 cells of 250 m, 10-90 %: 12 k-74 k; median 2010 tract 80 cells) and applied to single cells, whose
  feature values and combinations never occur among county means; county scores are at their ceiling and cannot
  separate models that behave differently there. Hypothesis, not tested: count cells outside the county feature
  range and compare model weights there. Rerun the model comparison when HISDAC v3 is in.
- **BUPR-proportional baseline (later, after the NTL test)**: besides areal weighting, score a plain building-based
  allocation on tracts (county population split over cells in proportion to BUPR, no model), with the same tract set
  and metrics, plus MAPE with tracts < 10 people left out. Shows whether the RF adds anything over buildings alone.
- **Counties with (almost) no BUI**: counted 2026-10-27 from `county_features.csv` of v3_bui as BUI floor area per
  person (county mean BUI x unmasked cells / pop) below 5 % of the national median (median 96 / 368 / 935 sq ft per
  person in 1920 / 1960 / 2010):

  | Year | Counties < 5 % of median | Population (share) | < 1 % of median |
  |---|---|---|---|
  | 1920 | 533 | 10.3 M (9.8 %) | 419 |
  | 1960 | 479 | 11.6 M (6.5 %) | 409 |
  | 2010 | 416 | 14.6 M (4.7 %) | 356 |

  Concentrated in some states (2010: Illinois 56, Wisconsin 50, Michigan 43, North Dakota 43, South Dakota 39,
  Louisiana 37, Virginia 22, Pennsylvania 17); large ones include DuPage IL (917 k), Lake IL, Dane WI, Jefferson LA,
  Luzerne PA. Likely gaps in the source records (ZTRAX) of HISDAC-US v2. In these counties the model is no better
  than areal weighting (2010 tract MdAPE 72.7 % vs baseline 75.6 %; other counties 24.2 % vs 74.5 %). To discuss with
  Stefan (meeting 2026-10-28); a newer HISDAC version is planned and may close the gaps. Until then: keep them, flag
  them in results, and report validation with and without them.

### Compute allocation (Ascent)

- **Status:** approved. Slurm account `ucb852_asc1`, 450,000 SU,
  **valid until 2027-10-05**.
- Every `sbatch/*.sh` sets `#SBATCH --account=ucb852_asc1` (before this, jobs
  ran on `ucb-general`). New scripts must carry the same line.
- Before 2027-10-05: renew the allocation, or switch the scripts back to
  `ucb-general` (remove the line); jobs on an expired account are rejected.
- Publications: include the Alpine acknowledgement in
  `docs/acknowledgements.md`.

### PetaLibrary mount (closed ticket)

- After the October 2026 Alpine maintenance, `/pl/active/Leyk_Lab` was not mounted. RC ticket
  **INC1495434** ("/pl/active/Leyk_Lab not mounted after maintenance") was closed by Andrew Monaghan
  (OIT Research Computing) on 2026-10-20 as "Resolved - Successful"; the mount works again (v4 ran on it).
- If it breaks again: within five business days of the closure, reply "Not Resolved: INC1495434" to
  rc-help@colorado.edu (keep the ticket number in the subject); after that, open a new incident at the same
  address and cite INC1495434.

### 2010-standardized counties

- **Status:** decided 2026-10-09 (see below). Open: ask Stefan whether an
  areally standardized version exists.
- The advisor suggested using counties standardized to 2010 boundaries.
- NHGIS standardized tables cover only 1990–2020. The source said to cover
  years from 1900 is not yet identified; the user is confirming what it is.
- 2026-10-06: received `data/census_std/all_county_census_MSA_full.csv` from
  Stefan Leyk (counties 1900–2010 by 2010 FIPS + 2015 estimate, with CBSA/CSA
  codes). Original publisher to confirm (`docs/data_sources.md`).
- 2026-10-07: values look like each year's count for the county holding that
  FIPS, not areally standardized to 2010 boundaries. Diagnostic
  `src/census/std_county_check.py` (`docs/runbooks/Checking_Std_Counties.md`)
  classifies each county-year as stable / boundary_change / missing against the
  nominal counties. Grouping of changed counties waits for its summary.
- 2026-10-09: result of `std_county_check` job 33505541 (reviewed by the user
  with the advisor; not re-analyzed here):
  - The CSV equals the NHGIS nominal counts: 36,560 of 36,565 county-years
    match (1900–2010). 5 small differences: Morton ND 1900, James City VA
    1910/1920, Fremont ID 1930, Park MT 1980. It is **not** areally
    standardized.
  - Attaching its counts to 2010 polygons misplaces ~10 % of population in
    1900–1910 (counties whose area differs > 5 % from 2010) and drops ~1–2 %
    (counties absent in 2010, e.g. Indian Territory 1900; Miami-Dade,
    Broomfield, Shannon, Bedford city).
- **Decision (2026-10-09):** keep NHGIS nominal boundaries + counts for the
  dasymetric model (1810–2020). For a consistent-boundary series, aggregate
  the 250 m outputs to 2010 counties. Use the CSV only for CBSA attributes
  (Metropolitan/Micropolitan, Central/Outlying).
- **Open:** ask Stefan whether an areally standardized version exists.

### Tract validation data (nhgis0002)

- **Status:** design + code written 2026-10-13 (`docs/tract_preprocessing.md`,
  `src/census/prepare_tracts.py`); not yet run. Next: quick test 1910/1960/1970,
  review the table inventory, conflicts and coverage, then the full run
  (`docs/runbooks/Preparing_Tracts.md`).
- Tracts in several tables with different values are `conflict` with pop left
  empty (no value is chosen). County outputs are not changed.

### Tract validation of the dasymetric outputs

- **Status:** design + code written 2026-10-13 (`docs/validation_tract.md`,
  `src/validation/tract_validate.py`); not yet run on v3_1. Massachusetts only,
  11 years (1920 has no MA tracts); model vs areal-weighting baseline; stops if
  cells of a fully tracted county are lost in rasterization.

### Dasymetric v3.2–v3.4: the 2000–2020 (E3) gap (closed 2026-10-13)

- **v3.2 result (2026-10-13):** E3 tract MdAPE unchanged (45–46 %), E3 county CV worse → `ntl` is not
  the cause (`docs/dasymetric_v3_2.md`).
- **v3.3 result (2026-10-13):** E3 with E2's hyperparameters (max_features 1.0): tract MdAPE 2000–2020
  43.0 / 41.8 / 40.6 vs v3.1 46.5 / 45.1 / 44.0, R² log density +0.03–0.04, although the E3 county CV is
  worse (R² 0.646 vs 0.657). **County CV (42 rows) and tract validation disagree**; for CONUS, don't rely on
  small per-era county CV alone to pick hyperparameters. Gain is modest (still 12+ pt above 1990's 28 %).
- **v3.4 result (2026-10-13, `docs/dasymetric_v3_4.md`):** E2 + E3 merged into E23 (1940–2020, no ntl,
  126 rows): 2000–2020 tract MdAPE 44–46 % → 29.8 / 30.5 / 30.9 %, R² log density 0.77–0.87; 1940–1990
  cost 0–2.4 pt. **The E3 gap was a small-sample problem** (42 rows), not period-specific.
- **CONUS implication: enough training rows, not pooled years.** CONUS keeps per-year models (needed
  for per-year SHAP); each has ~3,000 counties, far more than v3.4's 126 rows. Check at CONUS: compare
  per-year vs pooled models on tract validation.
- **Massachusetts experiments closed (2026-10-13)** with v3.4.
- **Provisional:** conclusions on the E3 gap wait for PLURAL (urban–rural continuum, from Siqiao), which is
  not yet included and may address the remaining rural-over / urban-under pattern.
- v3.2 background: tract validation (2026-10-13) rejected the E3 y_hat-floor explanation: 2000–2020 tract MdAPE is
  ~45 % for both v2 and v3_1, while v3_1 is better in 1940–1990. v3.2 drops `ntl` from E3 (E2's
  features) to test whether night lights cause it. Compare with v3_1 for 2000–2020.

### Dasymetric v4 (terrain + reservoir years)

- **Status:** run 2026-10-19 (cluster time; jobs 34662977–34662982, code 7f83c2e); result in
  `docs/dasymetric_v4.md`, "Result". Run steps `docs/runbooks/Running_Dasymetric.md`, section "v4".
- **Result:** worse than v3.4. County CV RMSE E1 0.780 → 0.852, E23 0.554 → 0.580. Tract MdAPE 1950–2020
  +6 to +8 pt (2020: 30.9 → 38.0 %), R² log density −0.03 to −0.05. Better only for small (rural) tracts and
  1910. SHAP: E1 `elev` 3rd (0.19), `slope` last; in E23 both near the bottom (0.03).
- **Decision (2026-10-20):** no mask-only run. The mask change touches only 0.35 % of the cells, so terrain is
  taken as the cause (a static county mean that acts as a county label with 14–22 counties). The drop is
  most likely overfitting with few Massachusetts counties; terrain is **not decided** and is re-tested on
  CONUS. GDW yearly water mask **kept** (it is the correct treatment of reservoirs, independent of the
  score). Terrain re-test on CONUS (~3,000 counties per year, much larger relief
  contrast), with and without, and possibly as relative elevation (cell minus county mean) instead of absolute
  elevation, which means different things in different regions.
- v4 = v3.4 + `elev`, `slope` (GMTED2010 averaged to 250 m; slope in degrees on the 250 m grid) in both eras
  + yearly water mask from GDW reservoir years (`water_mask: yearly`, `water.reservoir_source: gdw`).
- `reservoir_source: hydrolakes` + `water_mask: true` reproduce v3.1–v3.4 (static `water_frac.tif`, kept in the
  cutout).
- Census for v4 and later Massachusetts experiments: keep the current setup (NHGIS nominal counties,
  1810–2020) so versions stay comparable; switch to the 1900–2020 study period with Stefan's CSV on 2010
  county polygons only at the end (decided 2026-10-20).

### Dasymetric v4.1 (PLURAL-1 distances)

- **Status:** run 2026-10-22 (cluster time; jobs 34785497-34785501, code ee55448). Result in
  `docs/dasymetric_v4_1.md`, "Result": worse than v3.4 and v4 (tract MdAPE 2020 30.9 -> 43.0 %, E23 CV R2
  0.727 -> 0.694); the distances dominate SHAP with 14 counties. Not kept for Massachusetts; re-test on CONUS.
- v4.1 = v3.4 features + yearly GDW water mask (as v4) + `d_10k`, `d_20k`, `d_50k`, `d_100k`, `d_250k` (km from
  each cell centre to the nearest place of that size class that year, all US PLURAL places) in E23 only.
  No terrain. `compare_with: v3_4`, `folds_from: v2`. 2020 uses PLURAL 2018.
- Gap fill for New England towns missing in single decades (0 between two > 0 neighbouring PLURAL years → mean
  of the two; 1930 and 2018 not filled). Millbury 1940 (= Milford's 15,388, likely a PLURAL matching error) is
  left as is (limit in the design doc).

### PLURAL gridded data

- **Meeting with Siqiao (2026-10-20):** she has two PLURAL-1 products for 1992–2022: census tract level and a
  900 m grid (same years). Details and code to reproduce them arrive Wednesday 2026-10-21. Options under
  discussion: (a) compute PLURAL ourselves for earlier years from tract (or other) population; (b) use the
  1992–2022 products as they are (tract value given to every 250 m cell in the tract, or the 900 m grid
  resampled). Open concern: PLURAL is computed from population, so as a dasymetric predictor it can leak the
  target (and the tract validation data); see the discussion before choosing.
- **Decision (Stefan meeting, 2026-10-23):** compute only the five PLURAL-1 **distance** terms ourselves, per
  250 m cell, and use them as features (v4.1). Place population and focal population density are **excluded**
  (they are population, so they would leak the target). This replaces options (a)/(b) above for now.
- **Status:** waiting to receive the grid from Siqiao (not needed for v4.1). The published point data are on Alpine:
  `/projects/jaju1407/data/raw/plural/plural_2023/` (`PLURAL_CSV/PLURAL_CSV/`, `PLURAL_SHP/PLURAL_SHP/`,
  `PLURAL_indices_documentation.pdf`).
- Use **PLURAL-1 scaled across years** only: PLURAL-2 is rank-based and not comparable over time (Uhl et al.
  2023). Values 0–1, 0 = large place near other places (urban), 1 = small remote place (rural); New York 2010
  = 0.013. Years 1930–2010 + 2018 (no 1900–1920, no 2020). Points in ESRI:102003.
- PLURAL (urban–rural continuum) may address the rural-over / urban-under pattern left in the
  tract validation (2026-10-13); the E3-gap conclusions (v3.2–v3.4) are provisional until it is tested.
- On arrival: check resolution, CRS and year coverage, then add it as a layer
  in `configs/study_area.yaml` (the cutout layer list) per `docs/cutout.md`.

### Dasymetric v2: closed

- Design `docs/dasymetric_v2.md`; first Alpine run passed 2026-10-05 (jobs
  33445813-33445815); results in `docs/runbooks/Running_Dasymetric.md` (Notes).
- Decisions from its results are in the decision log (2026-10-06) and in
  `docs/dasymetric_v3.md`, "Decisions carried over from v2 results".
- v1 and v2 outputs (scratch `.../dasymetric/massachusetts/{v1,v2}/`,
  `results/dasymetric/massachusetts/{v1,v2}/`) are read only and must not change.

### Dasymetric v3 (eras + NTL)

- **Status:** implemented and run on Alpine 2026-10-05: NTL cutout 33458909,
  NTL QA 33458910, v3 33459257-33459259. Results are in the Notes of
  `docs/runbooks/Making_Cutout.md` and `docs/runbooks/Running_Dasymetric.md`.
  Waiting on the user's review.
- NTL QA failed only because 2010 peaks at DN 59 (fixed rule DN >= 60). The user
  judged the layer correct (NTL-BUI Spearman 0.528 / 0.540 / 0.516). **The QA
  rule change is on hold** (do not edit `src/grid/ntl_qa.py` until decided). 2026-10-28: for the CONUS NTL test
  `ntl_qa.py` got logged-only edge lines (lights outside the counties, glow at the coast / border, top counties) and
  a box computed from row / column ranges (same cells); the DN >= 60 rule itself is unchanged.
- CV vs v2 on the same rows: E1 about equal (0.781 vs 0.774), E2 better
  (0.557 vs 0.668), E3 better (0.498 vs 0.679). Land use and Lights take a
  visible SHAP share in E2/E3.
- Needs a decision: in E2 and E3 the cell-level contrast shrinks (y_hat floor
  3.07 / 3.77 against 0.63 in v2's 2020; 2020 map visibly flatter), because RF
  can't predict below the lowest county y of the era's training rows. The
  floor jumps at the 1930/1940 and 1990/2000 boundaries.
- Eras (E1 1810-1930, E2 1940-1990, E3 2000-2020) and their feature lists
  live in `configs/model.yaml`; v3 reuses `v2/model/folds.csv` and compares
  each era model with v2's out-of-fold predictions on the same rows.
- Small samples per era (E3: 42 rows, 14 counties): v3 checks mechanics, not
  model quality. Per the design, do not tune or drop features on v3
  Massachusetts results alone.
- Later (design "Open items"): scale to CONUS (per-year models, ~3,000 counties each; compare per-year
  vs pooled on tract validation, see v3.4 below; re-check collinearity and `age` there), Ascent allocation (approved 2026-10, see above), DEM, water,
  PLURAL, fine-scale validation.

### Dasymetric v3.1 (water mask)

- **Status:** run on Alpine 2026-10-05 (water_frac 33463268, v3.1
  33463269-33463271); results in the Notes of both runbooks. Waiting on the
  user's review.
- Result: the mask removes 0.32 % of cells from 1820 on (0.72 % in 1810); CV
  changes by < 0.004 in every era; the 2020 map changes only at ponds.
- Decided (2026-10-06): dam-raised natural lakes flagged as reservoirs by
  HydroLAKES (`Lake_type = 2`: Moosehead, Chesuncook, Chamberlain, Eagle Lake in
  the 1810 Maine area) **stay land** for now. Decide again together with
  reservoir construction years (GRanD/NID) at CONUS scale. Reason: treating water
  as land only leaks a small weight onto unbuilt water cells, while treating land
  as water would delete real population. Keeping them land is the safer error.
- Decided (2026-10-06): JRC no-data (255; not defined in the JRC Data Users
  Guide v4) **counts as water** (`nodata_as_water: true` in the `water:` block).
  Basis: `jrc_nodata_check` job 33464358 found 0 no-data pixels in the study
  counties in every year. All of it (18 % of window pixels) lies on the open
  sea, starting about 10-20 km off the coast. Coastal water near land has valid
  values. v3.1 results do not change: water_frac is identical in every study
  cell (confirmed by the rerun, job 33464549). Re-check where land could be
  affected when scaling to CONUS.
- Rule: per year, mask only cells with water_frac = 1 **and** BUI = 0 (weight 0,
  left out of county area and county feature means). Dry unbuilt cells and
  partly-water cells are not masked; features are raw (no land-share scaling);
  water is not a feature.
- JRC tiles are selected by overlap with the window (Massachusetts: 80W_50N
  and 70W_50N; all 21 CONUS tiles are on Alpine).
- Check after the run: a river narrower than 250 m never fills a cell, so it is
  never masked (the Connecticut River QA point may warn).
- Deferred (design): occurrence threshold sensitivity, distance to water as a
  feature. Reservoir construction years: decided 2026-10-13 (next section).

### CONUS water step: reservoirs from GDW (decided 2026-10-13)

- **Status:** implemented in `src/grid/water_frac.py` (`reservoir_source: gdw`, yearly layers) for v4
  (2026-10-20), not run yet; first tested on Massachusetts. Data: GDW v1.0 (`docs/data_sources.md`).
- Water = JRC occurrence >= 75 (unchanged).
- GDW reservoir polygons replace HydroLAKES `Lake_type = 2`:
  - a) `YEAR_DAM` present and `QUALITY` 1–3: water from `YEAR_DAM` on; land
    before.
  - b) `LAKE_CTRL` = Yes or Maybe: water in all years (natural lake raised by a
    dam).
  - c) No `YEAR_DAM`, or `QUALITY` 4–5: land in all years (current behaviour).
- Known gap (accepted): dam-raised natural lakes not flagged in `LAKE_CTRL`
  (e.g. Moosehead 1835, Chesuncook 1916, Chamberlain 1890, Red Lake MN 1931) are
  land before `YEAR_DAM`. Same error as now, only for pre-dam years.
- Consequence: `water_frac` becomes year-dependent (reservoir pixels switch at
  `YEAR_DAM`); today it is one static layer.
- This supersedes the 2026-10-06 rule that dam-raised natural lakes stay land
  (for the CONUS step; v3.1 Massachusetts outputs stay as they are).

## Decision log

| Date | Decision |
|---|---|
| 2026-10-06 | Keep nominal counties until the source for pre-1990 2010-standardized counties is confirmed. |
| 2026-10-06 | No dasymetric code changes until the v2 design is given. (Lifted the same day: design delivered.) |
| 2026-10-06 | Implement v2 per `docs/dasymetric_v2.md`: v1 code structure kept, features and their SHAP groups in `configs/model.yaml`, v1 outputs read only. |
| 2026-10-06 | Important decisions saved to Claude's memory are also recorded in this file. |
| 2026-10-06 | From v2 results: **drop `age`** (rho 0.95 with `year`, small SHAP; revisit in per-year CONUS models). |
| 2026-10-06 | From v2 results: **keep `bui`, `bldg_size`, `mu_ratio`** despite county-level rho 0.98-0.99 (only 22 counties in Massachusetts); re-check on CONUS; interpret grouped SHAP for now. |
| 2026-10-06 | From v2 results: **no fold changes**; the 1810 Maine errors come from extreme `dist_built`, not from fold assignment. Keep `dist_built`. |
| 2026-10-06 | NTL QA: 2010 failure on the fixed DN >= 60 rule accepted as a rule artifact (layer correct); QA rule change on hold. |
| 2026-10-06 | New external data must first be added (row + citation) to `docs/data_sources.md`; rule also in CLAUDE.md. |
| 2026-10-06 | HydroLAKES `Lake_type = 2` dam-raised natural lakes stay land until reservoir years (GRanD/NID) are handled at CONUS scale: land-as-water would delete real population, water-as-land only leaks a small weight. |
| 2026-10-07 | Stefan's county CSV is treated as nominal-by-FIPS, not areally standardized; run a stable/boundary_change/missing diagnostic before deciding how to group changed counties. Existing census outputs stay unchanged. |
| 2026-10-07 | Track `all_county_census_MSA_full.csv` in git (`data/census_std/`, .gitignore exception); source provisionally "Stefan", to re-confirm. |
| 2026-10-06 | JRC no-data (255): check where it lies first (map + per-county share). Only at sea → treat as water; also inland → decide from the results. |
| 2026-10-06 | JRC no-data check (job 33464358): only on the open sea, 0 pixels in the study counties → `nodata_as_water: true`. |
| 2026-10-06 | v3.1 water: final design = mask only (water_frac = 1 and BUI = 0, per year); earlier drafts (weights x land share, BUI / land share) dropped. |
| 2026-10-09 | Stefan's county CSV = NHGIS nominal counts (36,560 / 36,565 county-years match, job 33505541), not areally standardized. Keep NHGIS nominal boundaries + counts for dasymetric (1810–2020); consistent-boundary series = 250 m outputs aggregated to 2010 counties; CSV used only for CBSA attributes. |
| 2026-10-09 | Ascent allocation approved: account `ucb852_asc1`, 450,000 SU, valid until 2027-10-05. All sbatch scripts use `--account=ucb852_asc1`; Alpine acknowledgement kept in `docs/acknowledgements.md`. |
| 2026-10-13 | CONUS water step: JRC occurrence >= 75 unchanged; GDW v1.0 reservoir polygons replace HydroLAKES `Lake_type = 2`. `YEAR_DAM` + `QUALITY` 1–3 → water from `YEAR_DAM` on; `LAKE_CTRL` Yes/Maybe → water in all years; no `YEAR_DAM` or `QUALITY` 4–5 → land in all years. Unflagged dam-raised natural lakes are land before `YEAR_DAM` (accepted). `water_frac` becomes year-dependent. |
| 2026-10-13 | Massachusetts dasymetric experiments closed (v3.2–v3.4). The 2000–2020 tract gap was a small-sample problem (E3 = 42 rows; merging E2+E3 → MdAPE 30–31 %). Lesson for CONUS: enough training rows, not pooled years; CONUS keeps per-year models (per-year SHAP, ~3,000 counties each) and checks per-year vs pooled on tract validation. Provisional until PLURAL is included. |
| 2026-10-06 | v3 per `docs/dasymetric_v3.md`: one model per era, era boundaries and feature lists in `configs/model.yaml`, v2 folds reused; order = NTL cutout + QA, then era training/prediction; v1/v2 outputs read only. |
| 2026-10-20 | v4 = v3.4 + terrain (`elev`, `slope` from GMTED2010) + GDW reservoir years in a yearly water mask; HydroLAKES path kept for reproducing v3.1–v3.4. PLURAL: use PLURAL-1 scaled across years only (PLURAL-2 not comparable over time). |
| 2026-10-20 | Experiments (v4 onward) keep NHGIS nominal counties 1810–2020 for comparability; the switch to 1900–2020 with Stefan's CSV on 2010 county polygons (agreed with Stefan 2026-10-14) is made last. SHAP: `elev` and `slope` are separate groups, not one `Terrain` group. |
| 2026-10-20 | v4 result (worse than v3.4) attributed to terrain without a mask-only run. Likely overfitting with few MA counties; terrain not decided, re-tested on CONUS. GDW yearly water mask kept. Terrain re-test (with/without; absolute vs relative elevation). |
| 2026-10-20 | Version order: v4.1 = PLURAL-1 distance terms from cell centres (1930–2020); v5 = HISDAC-US v3; v6 = CONUS with model comparison and hyperparameter tuning last, after all data and the study area are fixed. |
| 2026-10-23 | Stefan meeting: (1) approved computing only the five PLURAL-1 distance terms per cell as features; place population and focal population density excluded (target leakage). (2) Population data: go with Stefan's CSV (2010 boundaries, 1900–) for now and fix later if needed; Massachusetts experiments continue on NHGIS same-year boundaries, and the switch to the CSV stays the last step (2026-10-20 decision kept). |
| 2026-10-23 | v4.1 design: v3.4 features + yearly GDW water mask + `d_10k` … `d_250k` in E23 only (E1 = v3.4); no terrain; `compare_with: v3_4`, `folds_from: v2`; PLURAL year = census year (2020 → 2018); single-decade gaps filled with the mean of the neighbouring PLURAL years. |
| 2026-10-23 | v4.1 (PLURAL-1 distances in E23) worse than v3.4 and v4 in Massachusetts; like terrain, likely overfitting with 14 counties. Not kept for Massachusetts; distances and terrain re-tested on CONUS. |
| 2026-10-24 | CONUS: the 4 filled counties are appended to `configs/conus_split.csv` as train (existing rows unchanged; fold = fewest train counties) and trained on when NHGIS / 2010 area ratio is within 0.95-1.05 (`filled_nhgis`); otherwise allocation only (`filled_nhgis_alloc`). Supersedes "allocation only" below. |
| 2026-10-24 | CONUS: Miami-Dade, Shannon SD, Broomfield, Bedford city (no CSV row under any code) filled from the NHGIS nominal county of the same year (Dade = G1200250), status `filled_nhgis`, allocation only (`train_status: [ok]`, split unchanged). JRC no-data share checked per county in the pilot before deciding the inland rule. Pilot resources from the trial (features 6 cores, wall times ~3-4x measured). |
| 2026-10-23 | CONUS implementation (`docs/conus_plan.md`, "Implementation decisions"): configs `configs/conus_study_area.yaml`, `conus_rf_v1.yaml`, `conus_rf_v2.yaml` (Massachusetts configs unchanged); window = whole HISDAC raster; Stefan CSV on 2010 polygons via `conus_counties.py` with status ok / no_value / zero_pop (only ok used); unallocatable counties skipped (NoData); per-year eras; split table `configs/conus_split.csv` made once (seed 42); trial run (1960, prediction timed only) before the 1920/1960/2010 pilot. |
| 2026-10-23 | CONUS (`docs/conus_plan.md`): name `Dasy_CONUS_RF_v1`; RF; census years 1900-2010 first (2020 later from NHGIS; CSV 2015 is an estimate); Stefan CSV on 2010 polygons; one model per year; counties split at random 80:20 within each state (stratified, fixed seed) into train/test before tuning, 5-fold CV grouped by county inside train (whole-state hold-out rejected: every state's land-use coding should be seen in training; tract validation is the independent check); trial years 1920, 1960, 2010; feature sets v1 (MA v3.4 set) and v2 (+ PLURAL-1 distances). |
| 2026-10-27 | CONUS v3 = v1 + elev, slope; v4 = v1 + distances + elev, slope (1960, 2010; split, folds and compare_with v1 as v2). Absolute elevation only: elevation relative to the county mean has county mean 0, so a county-level model can't learn it. Slope computed per strip with one halo row (= whole window). BUI outliers: look first (`bui_qa`), treatment decided after. Tract metrics get observed-density classes < 50, 50-500, 500-2000, 2000+ people/km2. |
| 2026-10-27 | CONUS pilot (1920/1960/2010): v1 tract MdAPE 38.4 % (1960) and 29.8 % (2010) vs 82.7 / 74.5 % areal weighting, test ~ train. v2 (+ PLURAL-1 distances) better on county TEST R2 (0.90 vs 0.78 in 2010) but worse on tracts (40.2 vs 29.8 %): distances not used for allocation; tract validation, not county CV, chooses features. JRC no data inside study cells = 0, `nodata_as_water` kept. |
| 2026-10-27 | CONUS v3 (+ elev, slope) best on tracts (2010 MdAPE 29.2 vs 29.8 %, every density class) and becomes the CONUS base; v4 (+ distances + terrain) ~ v2: distances dropped. BUI unit = sq ft (README); cells > 3e7 sq ft are record errors (10 / 119 / 298 cells in 1920 / 1960 / 2010), treatment to decide. |
| 2026-10-27 | BUI outliers: cells with BUI > 3e7 sq ft are replaced by their 3 x 3 neighbour median in the CONUS cutout (every year; BUPL/BUPR/Land_Use unchanged; raw files untouched; logged + QA CSV). Then v3 is rerun for 1920/1960/2010 as the CONUS base before the full 1900-2010 run. |
| 2026-10-27 | Hyperparameters: county CV only (tracts never in the search). Model family chosen before the all-years run: RF / LightGBM / XGBoost / CatBoost on v3_bui features, 1920 / 1960 / 2010, picked by tract validation + county TEST R2. Gap counties (BUI per person < 5 % of the median): 533 / 479 / 416 in 1920 / 1960 / 2010; kept, flagged, validation reported with and without. |
| 2026-10-31 | Built-cell aggregation test (with the user): county value of bui / bldg_size / mu_ratio / res_share / rent_share = mean over built cells (0 without one), cell value unchanged; new feature built_local = share of built cells among the study cells in a k x k window (cells outside the study mask left out of both counts, neighbouring counties' study cells counted), county value = mean of the cell values; dist_built / elev / slope unchanged; empty cells not changed. k = 3 / 5 / 9, chosen by the lowest mean county CV RMSE over 1960 + 2010 (within 0.005 the smaller k), not by tracts. Gap parts from v5.6's gap counties. |
| 2026-10-30 | Order (with the user): PLURAL 900 m grid test first (v5.6 + plural, 1940 / 1980 / 2010; continuous bilinear / cubic, classes 3 / 5 by quantile / equal interval); if useful, build PLURAL for 1900-2020 and then run all years; else v5.6 all years. Questions to Stefan (BUPR_contemp, NobuiltYear even values) not needed for now. Request `docs/handoff/plural_grid_request.md`. |
| 2026-10-30 | Uncertainty filter: **t = 0.7 chosen** (with the user). The pre-set rule was ill-posed: criterion (b) scores county totals before allocation, which the census replaces, so it says nothing about the product; the allocation is judged on tracts. Choosing among 4 candidates on tract validation is stated openly and all thresholds are reported as a sensitivity. 0.7 ~ 0.5 on tracts (2010 23.8 vs 23.7 %) and keeps more counties (pop 91 vs 80 %). Next: u070 for all years 1900-2020. |
| 2026-10-30 | Uncertainty filter result (all jobs COMPLETED): t = 0.9 / 0.7 / 0.5 exclude 538 / 1,020 / 1,776 counties (pop kept 2010: 94 / 91 / 80 %). Rule (fixed beforehand) picks v5.4 (no filter): common TEST counties improve slightly with filters (2010 23.8 -> 21.9 %), but county totals of the excluded counties are predicted much worse (2010 51 -> 89-94 %). Tract MdAPE improves with filters: 2010 all 26.6 -> 23.7 (0.5) / 23.8 (0.7) / 26.1 (0.9); 1960 37.9 -> 34.9 / 36.0 / 37.8; even tracts of excluded counties 41.8 -> 33 %. Gap-county tracts slightly worse (72 -> 75-78 %). Note: criterion (b) measures county totals before allocation, which the census fixes anyway; the allocation inside counties is what the tracts show. Decision pending with the user. |
| 2026-10-30 | Uncertainty filter test (decided with the user): exclude counties with ratio_A_nby >= t (t = 0.9 / 0.7 / 0.5) plus two fixed rules (records per person < 5 % of the median: record gaps such as DuPage; BUI per record < 5 % of the median: missing floor area such as Tehama, Codington) from training and testing; impute them with the model. Years 1920 / 1960 / 2010 / 2020; compare with v5.4 on a common TEST set and a common unseen excluded set at county level (selection rule fixed beforehand); tract metrics reported, not used to choose. Request `docs/handoff/uncertainty_filter_request.md`. |
| 2026-10-30 | Record uncertainty diagnosis (NobuiltYear, a count): 39 % of records nationally have no built year; 54 % of record cells hold only such records (BUI = 0 in every year). The 416 BUI gap counties are the counties without built years (ratio median 1.00). Keeping ratio < 0.5 / 0.7 / 0.9 leaves 1,337 / 2,098 / 2,590 counties (80 / 91 / 95 % of the population). NobuiltYear even values far more common than odd: possible double counting, ask Stefan. Threshold and selection rule: to decide (not from tracts). |
| 2026-10-30 | 2020 added to v5.4 (jobs 35053415-35053424, all COMPLETED): NHGIS 2020 counties on 2010 polygons; Land_Use 2020 files exist and differ from 2015 (used as is). 2020: TEST R2 0.868, tract MdAPE 26.1 % (no gap 25.1 %) vs areal weighting 74.5 %, 2,945 tract counties. County TEST MdAPE 27-33 % in every year (before allocation; exp(y_hat) under-predicts county totals by ~14 %, retransformation bias, no effect on allocation). Fixed set (6 counties tracted since 1910): ~50 % before 1940 -> ~31 % after 1960, areal weighting there 82 -> 49 %. |
| 2026-10-30 | External comparison: GHS-POP / WorldPop near-exact on tracts in 2000 / 2010 (MdAPE ~1 %): built from sub-tract census units in the US, not a fair benchmark. Fang & Jawitz (county input) worse than v5.4 in every year (2010: 38.2 vs 26.3 %; 1910: 81-85 vs 53 %), better only in BUI gap counties. GPW / GRUMP skipped (Earthdata login). |
| 2026-10-28 | External benchmark: compare v5.4 on the same tracts with GHS-POP, WorldPop, GPW v4, GRUMP and Fang & Jawitz (2018, county input, M3 / M5); record each product's US input unit (finer than tract = advantage on tract validation). Request `docs/handoff/external_grids_request.md`. |
| 2026-10-28 | External comparison implementation: products summed per tract in their own CRS with exactextract (partial pixels by area share; rasters not reprojected / resampled); tracts = v5.4's evaluated tracts that the product covers fully without nodata (strict, as requested); v5.4 and areal weighting recomputed on each product's subset from `tract_errors_{YEAR}.csv`; GHS-POP 100 m Mollweide from JRC's AWS bucket (FTP did not answer); Fang & Jawitz M3 and M5 (the paper's lowest tract error is M4, M5 nearly equal; M3-M5 use 2000 tracts for the low-population mask and calibration, so 2000 is not independent for them); GRUMP kept on the cluster only (no redistribution); env + `exactextract`, `py7zr`, `openpyxl`. |
| 2026-10-28 | Night lights left out of the CONUS base model (both products; 2020 too unless EOG VIIRS changes the picture). Gap-county gain kept as a finding; revisit if gaps remain in the next HISDAC version. MA pilot v3.4 vs CONUS v3 on MA tracts: 30.5 vs 30.1 % (2010), 29.8 vs 27.4 % (2000), 37.2 vs 41.5 % (1960). Proposal version table: CONUS = v5 series (v5-v5.5), HISDAC-US v3 = v6. |
| 2026-10-28 | Night light only in gap counties rejected (the model learned from all counties; choosing it by region is after the fact). Mean APE (tracts >= 10 people, 2010): v3 54.0 %, DMSP 79.7 %, VIIRS-like 87.0 %. |
| 2026-10-28 | VIIRS-like NTL test implementation: Chen et al. 2021 **Version1** (the cited paper; Version2 on the same record left for later), CC0 1.0; files from the Dataverse API with md5 check; layer `NTLV` float32 `nearest` (cells smaller than the source pixels; bilinear would spread light); `nodata_to: 0` for its sea mask (no light; counted in the cutout log; DMSP NTL keeps the stop rule); `ntl_qa.py` takes several layers: DMSP rules unchanged, VIIRS-like fails only on negative values, box = p99 of lit zone cells (warning only), glow >= 10 nW (logged only), scale-free lit share / mean ratio of BUI = 0 cells side by side (`ntl_edges_compare.csv`); `Dasy_CONUS_RF_v3_ntlv` = v3_ntl with ntlv; comparison with v3_all and v3_ntl (`ntl_viirs_comparison.csv`); county maps + DuPage IL in `county_maps_ntlv/`. |
| 2026-10-28 | VIIRS-like NTL (Chen et al. 2021) test: much less glow than DMSP but tract MdAPE worse (2010: 36.2 % vs DMSP 31.0 %, v3 26.6 %); gap counties 38.6 % (DMSP 35.1, v3 72.0). Night light helps only in BUI gap counties; idea to discuss: night light only there. |
| 2026-10-28 | NTL test result: county CV R2 0.86 -> 0.96 with ntl (rank 1), tract MdAPE worse in 2000 (27.2 -> 32.8 %) and 2010 (26.6 -> 31.0 %); better only in tracts < 50 / km2 (29.4 -> 27.4, 30.7 -> 27.7 %). Glow puts people on empty cells (Fremont 5 -> 36 % on BUI = 0). But in BUI gap counties 72.0 -> 35.1 % (2010): lights fill missing HISDAC records. ntl kept under test; next: VIIRS-like NTL 2000 / 2010. |
| 2026-10-28 | NTL test in CONUS: MA dropped `ntl` on 14 counties only (v3.2: tract error unchanged). Features stay era-specific (pre-1940 no Land_Use; 2000+ may add NTL, available from 1992), so `Dasy_CONUS_RF_v3_ntl` = v3_all features + ntl for 2000 / 2010, compared with v3_all on tracts (`docs/handoff/conus_ntl_request.md`). |
| 2026-10-28 | NTL test implementation: the MA NTL layer definition in `conus_study_area.yaml` (2000 / 2010), cut with `--layers NTL`; NTL nodata inside a used county stops the features (no silent 0); NTL QA runs on CONUS but nothing waits for it (the DN >= 60 rule may fail as in MA); comparison `compare_models.py --years 2000 2010 --rank-features ntl` -> `results/validation/conus/ntl_comparison.csv`; county maps in their own folder `county_maps_ntl/`. |
| 2026-10-28 | CONUS RF v3 all census years 1900-2010 ran (jobs 34939345-34939353): 12 models, 1920/1960/2010 identical to RF_v3_n60, mass check passes. Tract MdAPE 53 % (1910) -> 27 % (2010) vs 74-87 % areal weighting; early years cover a few big cities only. Next: 2020 county input. |
| 2026-10-27 | Model family: RF. Four models tie on county CV / TEST R2; on tracts RF n60 53.3 / 37.9 / 26.6 % (1920 / 1960 / 2010) vs XGB 55.1 / 38.1 / 27.2, LGBM 56.9 / 39.0 / 28.1, CatBoost 54.3 / 38.7 / 35.6. Lower county CV RMSE went with higher 2010 tract error. Hyperparameters = county-CV choice with 60 candidates (not the 20-candidate run, though better on 2010 tracts). Next: all years 1900-2010 with RF, then 2020. |
| 2026-10-30 | Request A/B/C (`docs/handoff/validation_2020_uncertainty_request.md`): county MdAPE = TEST counties, exp(y_hat) x the target's area (0.0625 km2 x unmasked cells) vs census, before allocation (+ CV counties); fixed tract set = counties (2010 zone of the evaluated tracts) tracted in every year from 1910 / 1920 / 1940 / 1960, each year's own tracts, MAPE over tracts >= 10 people. 2020 = era Y2020 of `Dasy_CONUS_RF_v3_all` (not a new version), run with `--years 2020`; `--years` keeps the other years' rows of the per-version QA / summary CSVs. 2020 county input: NHGIS 2020 on the 2010 polygons; Shannon -> Oglala Lakota remapped; Bedford city `no_value` and Bedford County `filled_nhgis_alloc` (its 2020 pop holds the former city); CT has its 8 counties in 2020. Map colour bar label fixed; old PNGs not redrawn. HISDAC record uncertainty: A = (contemp - BUPR_2015) / contemp per 2010 county, B_year = NobuiltYear / (BUPR_year + NobuiltYear) if NobuiltYear is a count; diagnosis only. |
| 2026-10-30 | `BUPR_contemp.tif` is not in the Dataverse BUPR.tar (v2, 45 members); its location asked of Stefan. Record uncertainty runs without it (`docs/handoff/record_uncertainty_fallback_request.md`): `ratio_A_nby = NobuiltYear / (BUPR_2015 + NobuiltYear)` (+ BUPR_2020 version, difference logged), `ratio_B_<year>` unchanged; `ratio_A_contemp` and the A comparison only once contemp exists; a 0/1 NobuiltYear without contemp = value distribution only, exit 0. |
| 2026-10-30 | Uncertainty filter (`docs/handoff/uncertainty_filter_request.md`, plan "Uncertainty filter"): one fixed 2010 county set per t, the same every year: `ratio_A_nby >= t` (0.9 / 0.7 / 0.5) or records per person (2015 records / 2010 pop) or BUI_2015 per dated record below 5 % of the national median (fixed, not tuned). `Dasy_CONUS_RF_v3_u090/u070/u050` = v5.4 settings without those counties in search / fit / TEST, all counties allocated (imputation), 1920 / 1960 / 2010 / 2020; no-filter = v5.4 as it is. **Selection rule fixed before the results:** lowest mean over the 4 years of (county MdAPE on the common TEST set + on the TEST counties excluded at 0.9) / 2; within 1 pp the one keeping more counties (no filter > 0.9 > 0.7 > 0.5); tracts not used for the choice; the final decision is the user's. NobuiltYear even / odd excess logged, not corrected. |
| 2026-10-27 | BUI fix implemented as a separate step after the cutout (`src/grid/bui_fix.py`, in place on `layers/BUI/`, original kept in `layers/BUI_raw/`, reruns identical), switched on by `bui_cap` in the study area config (Massachusetts: none, check only). Neighbours above the cap, with nodata or outside the window are left out of the median (none left -> 0); strips use one halo row. New versions `Dasy_CONUS_RF_v1_bui` / `Dasy_CONUS_RF_v3_bui` (1920/1960/2010, compare_with v1 / v3) so the old v1 / v3 outputs stay. |
| 2026-10-27 | BUI fix (cap 3e7 sq ft -> 3 x 3 neighbour median) applied; alone it changes tract error by about 0.1 point. v3_bui (v1 + terrain on fixed BUI) is the CONUS base: tract MdAPE 53.7 / 38.2 / 25.2 % (1920 / 1960 / 2010); the 2010 gain over v3 comes with `max_features` 1.0 picked on a CV tie. Distances spread population onto empty cells (county maps); terrain keeps it in valleys. |
| 2026-10-27 | Model family comparison implemented: `models.py` registry (rf, lgbm, xgb, catboost; single-threaded models, parallel search, no early stopping), search spaces may use distributions (`{dist: loguniform|uniform|randint, low, high}`; lists unchanged), 60 candidates each, v3_bui features copied (not recomputed), split table folds checked against v3_bui. Tract metrics get BUI gap-county parts `no_gap` / `gap` (`--gap-share 0.05`, CONUS only). `catboost>=1.2.8` pinned: 1.2.7 fails with scikit-learn >= 1.6. |
| 2026-10-27 | All census years: study area years 1900-2010; `Dasy_CONUS_RF_v3_all` one era per year (1900-1930 without res_share / rent_share). Inputs only where missing: cutout and BUI fix for the 9 new years (`--years`; QA files keep the old rows, DEM kept), census input and water for all 12 (cheap / QA points stay; deterministic, so the old years come out the same). Features, train, predict for all 12, so 1920 / 1960 / 2010 check reproducibility against v3_n60 (`compare_models.py --repro-with`). v1 / v1_bui configs pinned to 1920 / 1960 / 2010. |
| 2026-12-03 | Strata 3 (user decision 2026-12-03, request docs/handoff/strata3_ntlv2_request.md): NTLV = VIIRS-like NTL Version2 in 2000 / 2010 / 2020 (new cutout layer NTLV2, feature ntlv2; NTLV and every Version1 result kept as the record, v5.7 unchanged). New versions `_ntlv2` (v5.7 eras 2000 / 2010 / 2020 + ntlv2) and `_pq5ntlv2` (2010). Selection fixed before the results: 2010 from scratch (single swaps from v57, then the strata2 coordinate search, max 5 passes, 0.1 pp TRAIN), 2000 / 2020 (a) transfer of the final 2010 set by feature (pq5 -> v57, pq5ntl -> ntl / 2020 ntlv2, pq5ntlv2 -> ntlv2), (b) per-year single swaps + search. Strata2 sets recomputed with its maps as s2_* reference rows (= its test_metrics.csv, else stop). Checks: NTLV2 2020 = NTLV 2020 (ntl_qa pair), `_ntlv2` Y2020 county features = `_ntlv`'s (twin; the model compared and reported, SAME MODEL / MODEL DIFFERS). |
| 2026-12-04 | Strata 3 run: NTLV Version2 kept as the product for every year (the user's decision of 2026-12-03 holds; gains = Version1's within 0.4 pp). Final rule: peri-urban built -> NTL, rural undated -> NTL, rural no-record -> NTLV2 (2020: NTLV2 for all three), else v5.7; PLURAL no longer in the rule. Next: report to Stefan. |
| 2026-12-05 | County type models (Stefan 2026-11-25 point 5, second half; user decision): counties split by their PLURAL 2010-grid county mean into urban (city + town / suburb) and rural, one threshold set so the urban share = the 2010 DEGURBA level-1 county share (GHS-POP / SMOD 2010 enter only that number), same threshold in 1940 / 1980 / 2010; two models per year (`_ct`) vs one model + a type feature (`_ctf`, control); six strata (county type x cell group) chosen on TRAIN tracts as strata3. Request docs/handoff/county_type_request.md. Expectation low (2010 tract error highest in city counties). Term: "group shares" replaces "cap" in reports. |
| 2026-12-08 | County type run 36826523 stopped at the guard: 1940 urban had 299 TRAIN counties (< 300; 1980 431, 2010 613; t = 0.729 from s = 0.242, PLURAL vs DEGURBA agreement 0.80). User decision: min_train 300 -> 250 in `configs/conus_rf_v3_all_nby_{ct,ctf}.yaml` and the `county_type:` block (the 300 had no source; feasibility only, no model result seen); classification rule and t unchanged. |
| 2026-12-09 | Meeting with Stefan (user's notes, may be incomplete): (1) show the DEGURBA - PLURAL relation over the years GHS-SMOD exists (1975+); a stable relation would support PLURAL classes back to 1900 (caveat: SMOD before 2000 uses the GHS-POP back-cast). (2) HISDAC reliability: assume the past trend from the present, where few cells are uncertain; check with an independent source (census housing units per county 1940+ vs HISDAC BUPR = HISDAC completeness by year). (3) past tracts sit mostly in cities: report county-model and tract accuracy by county type (urban / peri / rural) 1900-2020; county metrics judge the county model only (allocation leaves county sums = census). (4) regions (e.g. West / South) as another split; keep enough TRAIN counties (feature, weights, merged regions or strata); first check county CV residuals by region. (5) present accuracy is good (tract MdAPE ~20-25 %); the open question is the past and how to validate it. (6) validate only as far back as data are reliable, use stated assumptions before that. Also asked: built cells with NobuiltYear records (= built group; records enter as nby) and how county / cell classes were made (Ch1 doc supplementary). |
| 2026-12-17 | County classes for reporting accuracy over time (meeting point 3): county PLURAL = simple mean of the place PLURAL-1 metro-centric index (scaled across years), as Uhl et al. (2023) aggregate to counties; metro-centric chosen as the most robust scheme in their sensitivity analysis (also the closest to Siqiao's grid county means: 0.87-0.93). 3 classes by two breaks fixed in 2010 on the DEGURBA county shares; 1900-1920 use 1930. User decision: computing PLURAL-1 for counties from the formula is not needed. Stefan (2026-12-08): the target link through place population is a small statistical risk; report use only. |
| 2026-12-19 | Cell group names in text for Stefan / papers (user decision): "undated" was misread as built cells with NobuiltYear records. Write the groups as **built** (at least one record dated by that year; NobuiltYear records there enter as the nby feature), **unbuilt with undated records** (BUI_year = 0, NobuiltYear > 0) and **unbuilt without records** (BUI_year = 0, NobuiltYear = 0); groups are set per year. Code, file and column names (`undated`, `no_record`) stay unchanged so earlier results and kept-year checks still match. |
| 2026-12-19 | Middle density class renamed in text (user decision): **intermediate** ("intermediate density" at first use) replaces "peri-urban" for cells, tracts and counties, since every class here is set by population density only, not location. Source: Eurostat et al., Applying the Degree of Urbanisation (2021 ed.), ch. 6: level 1 = cities (densely populated), towns and semi-dense areas (intermediate density areas), rural areas (thinly populated); the manual notes semi-dense areas are called peri-urban in low- / middle-income countries and suburbs in high-income ones. When county classes cite DEGURBA directly, add its name "towns and semi-dense areas". Code, file and column names (`peri_urban`, `town_suburb`) stay unchanged. Ch1 meeting doc updated. |
| 2026-12-19 | Meeting with Stefan 2026-12-18 MT (user's notes, may be incomplete). (1) Direction good. Tim (HISDAC-US v3) imputes HISDAC incompleteness per county from GHS trends (e.g. 1980-2020); the user meets Tim next Thursday for the manuscript draft. Until then: keep improving accuracy and look at an imputation of our own. (2) Chapter structure suggestion: merge exposure (old Ch2) and projection (old Ch3) into one chapter; the new Ch3 applies the same method to other countries with HISDAC-like data (e.g. Spain, Netherlands; availability to check) - not yet written into research_plan.md, the user to confirm. (3) Urban / intermediate / rural models: Stefan sees potential. Step 1 check that the classes group similar samples (county, tract and cell level); step 2 per class other algorithms and feature sets (VI / SHAP / ablation; a simple regression first as a guide); optional regional split (West / South ...). (4) HISDAC completeness: reference year 2020, not 2010 (2010 records are also incomplete); redo the class table with 2020. (5) SHAP: check that nby works in every model; nby alone is probably not enough for imputation - look for more features that tell the model how incomplete HISDAC is. (6) Tract classes: 96 % urban in 1910 looks too high; tracts are drawn to similar population sizes, so set class breaks on 2020 and apply them to every year (as the PLURAL breaks were fixed on 2010 DEGURBA shares) - exact rule to clarify with the user. |
| 2026-12-20 | Incompleteness features (Part A, coded, not run; `docs/conus_plan.md` "HISDAC incompleteness features (+ oracle)"): reference year of `nby_share` / `old_share` = **2020** (BUPR_2015 is not a cutout layer; 2020 = the completeness reference). Rules fixed before any result: bui_missing dropped if < 0.1 % of BUPR_Y > 0 cells in every year (count step first); a candidate is kept on county CV if the mean relative CV RMSE change vs v5.7 over 1910 / 1940 / 1980 / 2010 is <= -1 % and no year > +1 % (tracts reported only; the user decides). Part B (oracle hu_comp) waits for an NHGIS county housing extract (1940 county dwelling units, A41 county 1980 / 2010 / 2020; list in `docs/data_sources.md`). |
| 2026-12-22 | County-class models (request docs/handoff/class_models_request.md; coded, step 2 not run; `docs/conus_plan.md` "County-class models"): details the request left open, fixed in code before any step-2 result: (a) OLS uses sign(x) log(1 + abs(x)) of every feature (a county mean elevation can be negative; = log1p elsewhere); (b) two OLS-backward candidates, `ols_back` from v5.7's features and `ols_back_plc` from v5.7's + plural (seven candidates per class); (c) the simplicity order is lexicographic: kind first (ols_back < ols_full < rf < lgbm), then without < with plural (plural in the final features), then lower CV RMSE, then name; the 1 % tie is inclusive (cv <= lowest x 1.01); (d) merged classes go into town_suburb, written `intermediate`; (e) step-1 features are standardized over the year's pooled TRAIN counties so the class coefficients are comparable; (f) RF / LightGBM keep 60 candidates each (no trim; ~1.5 h estimated). |
| 2026-12-23 | Meeting with Stefan + Tim (US Dec 22; user's notes, to be checked against Tim's draft): (1) Tim's HISDAC v3 imputation uses HISDAC and GHSL-BUILT as references for each other: counties grouped by region / similar character, their trend lines compared from 1975 (GHSL starts 1975): the shape of the curve, i.e. how fast settlement grew (fast vs slow development), which GHSL shows for every county, well counted or not, and the well-counted counties of a group serve as the reference to impute the poorly counted ones; GHSL-BUILT is backcast before 1975 from well-counted HISDAC counties. (2) Well-counted counties from Yuying's new paper: level 1 = HISDAC complete buildings vs Microsoft building footprints, level 2 = of those, the share with a built year; above a cutoff = well counted (cutoff to test by spatial unit and region, sensitivity). (3) Stefan: past tract accuracy is hard to raise (a few sampled cells decide it, good cells elsewhere are not seen); most ideas inside the current frame are tried, a new algorithm / idea is needed. Proposal: apply the imputation idea to population: pick a few well- and poorly-counted counties in the same region, impute the poorly counted ones with GHSL-BUILT (+ the well-counted references), look at the result, then widen step by step. (4) Historical places / locations that tell where people crowded in the past (e.g. an old town centre) could guide the model. (5) CHRONEX-US (road segment construction epochs, NTD + HISDAC; Uhl, Burghardt, Leyk 2025) and HIRONEX (road extraction from historical maps; Uhl et al. 2022) as references of development over time. Decided (user, 2026-12-23): impute the settlement inputs (HISDAC layers of poorly counted counties) first and run the population model on them, not the allocation itself (Stefan: settlements first, population later). Open: Yuying's paper and cutoffs; CHRONEX is built from HISDAC extents (not independent of HISDAC gaps), HIRONEX reads the historical maps (independent, map coverage limited). |
| 2026-12-23 | Urban / intermediate / rural definition unified (user decision; to apply in new work, Stefan to confirm the strata part): one rule = DEGURBA level 1 on 2020 GHS-POP / GHS-SMOD (>= 50 % of the unit's people in urban-centre cells -> urban, >= 50 % in rural cells -> rural, else intermediate), adapted to US tracts and counties (DEGURBA defines it for LAUs; class meaning depends on unit size, so name the unit). Past years: tracts = the 2020 tract density breaks (1,306 / 159 per km2, agreement 0.81, `tract_classes_2020`); counties = the 2020 class held fixed in every year, not density: checked on 2010 counties, density breaks matched to the DEGURBA shares (528 / 47 per km2) agree 0.83 overall but only 57 % of DEGURBA cities (large western counties: Maricopa, Clark NV -> intermediate, Pima, San Bernardino -> rural); cells (strata) = PLURAL breaks matched to 2020 SMOD cell shares (needs a PLURAL 2020 cell layer; the current strata keep the 2010 breaks until then). Today's sets: county classes 2010 DEGURBA (class models) and 1980 DEGURBA (strata / cap tables), strata breaks 2010; earlier results stay as they are. |
| 2026-12-23 | Within-stratum scores, tract-trained (request docs/handoff/stratum_scores_request.md; user decision; coded, not run; `docs/conus_plan.md` "Within-stratum scores (tract-trained)"): **principle step, Stefan to confirm before it enters the method**: coefficients of a cell score (score = v57 x exp(beta_s . z) per stratum, county x stratum people of v5.7 kept) are fitted on TRAIN-county tracts, one step past the strata precedent (choosing among a few scores on TRAIN tracts); TEST-county tracts never enter a fit or a choice. Rules fixed before any result: backward selection per stratum on fold CV ln-RMSE (conus_split folds), kept only if >= 0.5 % below beta = 0, ridge 1e-4 x n, |beta| <= 5, one pass in the strata order, sample above 5 M cells (seed 0). Details fixed in code: (a) the fitting tracts of a stratum are the TRAIN tracts (obs > 0, pop_model > 0) that hold v5.7 people of the stratum; (b) CV of a fold is evaluated on all cells of the fold's counties (the sample is used only inside the fits); (c) a fitting tract without a sampled cell and no other people is left out of that fit (counted); (d) standardisation over all TRAIN-county cells of the stratum, the same for every fold; (e) strata rows = strata3's final 2010 set (search), 1940 / 1980 = v5.7; (f) beyond the handoff's checks, tract sums of the final cells = the running estimates. |
| 2026-12-23 | Stratum error decomposition (request docs/handoff/stratum_decomp_request.md; coded, not run; `docs/conus_plan.md` "Stratum error decomposition"; diagnosis only, nothing adopted): details fixed in code before any result: (a) the none stratum = one column for the PLURAL-nodata cells of all three groups, m = 1; (b) the reference share dropped in part A = urban built (strata9 / by class), urban (area3), built (group3); (c) least squares with an analytic Jacobian, xtol / ftol / gtol 1e-12, a bound hit is logged; (d) est uses the tract's county for all its cells (the share of tract cells in another county is logged); (e) by_class: tracts of a county without a degurba_2010 class keep m = 1 and are left out of strata9_by_class; (f) besides the handoff's checks, cells / people per stratum must equal the strata run's strata_cells.csv and v5.7's TEST rows its test_metrics.csv.; (g) county class = degurba_2010 and strata breaks = 2010 as the handoff says (the unified 2020 rule of the row above has no 2020 county class / PLURAL 2020 layer yet); tract classes = the 2020 tract density breaks, as that rule. |
| 2026-12-22 | County-class models, linear screening -> ML (request docs/handoff/class_models_screen_request.md; coded, not run; `docs/conus_plan.md` "County-class models: linear screening -> ML"): details fixed in code before any result: (a) the screening check compares the screened list and its CV RMSE (rtol 1e-9) with the cls file; (b) "within 1 % the RF" = RF chosen when its CV RMSE <= LightGBM's x 1.01 (inclusive, as the cls tie); (c) TRAIN-county tracts = evaluated tracts (flag ok) of split-train counties with a class, any used status (filled_nhgis_alloc included, as their cells are allocated by the class model); OLS candidates are refitted for this (their models were not saved), checked on their TEST predictions; (d) tract picks are reported per run and over both runs; (e) cls features are reused only on equal sha256 with the tracked copies, else recomputed. |
| 2026-12-02 | Strata 2 (request docs/handoff/strata2_request.md): 2010 coordinate search from the strata run's chosen set (fixed order urban built ... rural no_record; per stratum every candidate with the others at their current choice; switch if > 0.1 pp better than the CURRENT score on TRAIN tracts, same tolerance; until a pass changes nothing, max 5). 2000 / 2020: area type = PLURAL 2010 with the same t1 / t2; (a) transfer of the final 2010 set by feature (pq5 -> v57, pq5ntl -> ntl, pq5ntlv -> ntlv; 2020 ntl -> ntlv), (b) per-year strata rule + search. NTLV 2020 = VIIRS-like Version2 (checked on Dataverse 2026-12-02: no plain Version1 2020 file), 2000 / 2010 stay Version1 (cut files byte for byte, `kept_years_check --files`). New eras ntl + Y2000, ntlv + Y2000 / Y2020; their 2010 eras kept. |
| 2026-11-26 | Cap transfer: GHS-BUILT-S epoch 2015 for target B (R2023A has no 2014 file; 2015 lies between the 2014 Landsat and 2018 Sentinel-2 observations, JRC144209), residential = total - NRES 2015. Cap model features = the v5.7 county features common to Y1940 / Y1960 / Y1980 / Y2010 (computed: all nine, res_share / rent_share exist from 1940) + cell shares; no PLURAL in the cap model, PLURAL only as a score inside the groups (user 2026-11-26); 1960 score v57 only (no PLURAL grid). County classes = the fixed 1980 GHS labels for every year. GPWv4.11 US input unit still unverified (SEDAC unreachable 2026-11-26). |
| 2026-11-26 | Strata (request docs/handoff/strata_request.md): area type from PLURAL with two breaks fixed once from 2010 by quantile matching to the GHS-SMOD 2010 cell shares (scheme A per 250 m cell; urban <= t1 < peri_urban <= t2 < rural; inverted_cdf, ties logged); GHS-SMOD enters only t1 / t2. PLURAL nodata = type none, kept at v5.7. A county stratum with score sum 0 keeps v5.7. Selection per year and stratum on TRAIN-county tracts (> 0.1 pp, float tolerance 1e-9, a tie -> the first score), report on TEST-county tracts. New versions v5.7 + ntl / ntlv / ntl + plural / ntlv + plural, era Y2010 only, checked against v5.7 by `strata.py config`. |
| 2026-11-25 | Cap allocation 1980: the cap model (model / model_noplural) takes no feature derived from GHS. The DEGURBA level 1 county class is built on the county's own GHS-POP 1980 (it leaks the target) and cannot exist before 1975 (no GHS), so it only splits the result tables; `cap_allocation.py` stops on a GHS-derived feature name. |
