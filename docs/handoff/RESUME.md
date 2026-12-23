# Where we stopped (2026-12-22)

Meeting schedule (user, 2026-12-22 KST): (1) Tim alone on imputation (HISDAC v3) first, (2) regular Stefan meeting,
(3) Wednesday: Tim + Stefan + user together. Incompleteness stage 2 read 2026-12-22 (conus_plan result): bui_missing / inc pass the county CV rule, tracts worse.

Stefan meeting doc: claude.ai artifact 1qSmvmnduEdqyGeNdoUL4p ("Meeting on Dec 22"). County-class models (step 1 + 2,
PLURAL as a per-class candidate): handoff `docs/handoff/class_models_request.md` written 2026-12-22; ran (cls: county
better, tracts much worse; conus_plan). Fix (linear screening -> ML, `clss`): handoff `class_models_screen_request.md`,
waiting for the PowerShell Claude / the run. Tim meeting doc: claude.ai artifact RZhGgYdUn5xs8qKKfbWfRL. Coded 2026-12-22 by
the PowerShell Claude: step 1 run locally (`conus_plan.md` "County-class models", step 1 result: classes differ, Chow p <
1e-50, per-class OLS CV 4-14 % below pooled OLS, still far above v5.7's RF); step 2 not run: runbook section 38 (`bash
sbatch/submit_conus.sh classmodels`, 5 jobs, ~1.5 h). When the user pushes: read `results/validation/conus/class_models/`
(two MATCH lines first, then CHOSEN per class / year, then county CV vs tracts).

# Earlier (2026-12-20)

Meeting with Stefan held 2026-12-18 MT; notes in `docs/open_items.md` (2026-12-19 meeting row). Next, in order:
1. Redo HISDAC completeness and the tract class table with 2020 as the reference year: handoff written 2026-12-20,
   `docs/handoff/tract_classes_2020_request.md` (2020 tracts classed by DEGURBA stage 2 on GHS 2020, two density breaks by
   quantile matching, applied to 1910-2020; completeness `--ref-year 2020`). User agreed. Coded 2026-12-20 by the
   PowerShell Claude (not run): runbook section 36 (block 0 = `PRODUCTS=ghs_2020` download on the login node, then
   `bash sbatch/submit_conus.sh tractclass2020`), `docs/conus_plan.md` "Tract classes from 2020 DEGURBA + completeness ref
   2020". When the user pushes: read `results/validation/conus/tract_classes_2020/` (sanity first) and
   `hisdac_completeness_ref2020/`.
2. SHAP check of nby: done 2026-12-20 (rank 1-2 in every v5.7 year, consistent direction). Incompleteness features (A:
   nby_share / undated_only / bui_missing / old_share) + census-informed upper bound (B, oracle): handoff
   `docs/handoff/incompleteness_features_request.md` written 2026-12-20. Part C (poor / good county split) after A.
   Count job ran 2026-12-19 MT (bui_missing 7.6-11.4 % of record cells -> keep); stage 2 (`incomplete`, 21 jobs) submitted
   2026-12-20 KST, user pushes block 6 when done -> read results/validation/conus/incompleteness/. Part B waits for the
   user's decision on the NHGIS county housing extract.
   Part A coded 2026-12-20 by the PowerShell Claude (not run): runbook section 37 (`incompletecount` -> push -> `incomplete`),
   `conus_plan.md` "HISDAC incompleteness features (+ oracle)" (nby_share reference 2020; bui_missing count rule; county CV
   selection rule fixed in code). Part B stopped at the data list (NHGIS county housing not downloaded; `data_sources.md`).
   When the user pushes: read `incompleteness/bui_missing_counts.csv` first (keep / drop), then the comparison tables.
3. Class-wise models: step 1 class homogeneity (county / tract / cell), step 2 per-class algorithms / features
   (selection on county CV; tracts validate only).
4. Before the Tim meeting (next Thursday): our own imputation idea; then read his HISDAC v3 draft.
5. Chapter restructure (Ch2 = exposure + projection, Ch3 = other countries): record in research_plan.md after the user confirms.
Cell group names: the user prefers not to call undated-only cells "unbuilt"; candidate names dated / undated only / no record
(open_items 2026-12-19 naming row to update once decided).

(2026-12-17)

Tract classes / accuracy by class done (`conus_plan.md` "Accuracy by county class over time", redo + correction; meeting doc
"Progress since the Dec 8 meeting"). Job 37858254 ran 2026-12-16 (sacct shows PENDING after the maintenance, the log says done); result in conus_plan.md and the meeting doc.
When the user pushes: read logs/hisdac_completeness.37858254.out + results/validation/conus/hisdac_completeness/, report by
density class (sanity checks first: 2010 rel = 1, known old cores vs suburbs).
User decision 2026-12-17: from now on new code goes through a handoff to the PowerShell Claude (docs/handoff/<name>.md),
so the design and the implementation are checked by two sessions; this session writes the design / handoff and reads results.

(2026-12-09)

Meeting with Stefan held 2026-12-08 MT; points in `docs/open_items.md` (2026-12-09 row). Plan for the week, in order:
1. DONE 2026-12-17 (`conus_plan.md` "Accuracy by county class over time"; place means, not the formula). County PLURAL computed directly per county and year (PLURAL-1 terms: census population, density, distances to the
   nearest place of each size class; formula from `PLURAL_indices_documentation.pdf`; places 1930-2018 from the PLURAL
   2023 points, 1900-1920 need NHGIS place tables) -> county type in 3 classes per year (checked against Siqiao's grid
   county means in 1940 / 1980 / 2010) -> accuracy trend by type 1900-2020: county-model metrics (all TEST counties)
   next to tract metrics. Report use only: the index holds county population = the target, so not a model split
   without a population-free variant.
2. DONE 2026-12-09 (`conus_plan.md` "County residuals by region"). County CV residuals of v5.7 by Census region and year (local): only a regional pattern justifies a regional split.
3. HISDAC completeness: NHGIS county housing units 1940-2020 vs HISDAC BUPR per county / year (register in
   data_sources.md, NHGIS extract by the user).
4. Past validation design: (a) pseudo-past test (2010, HISDAC records removed at the past missing rate of item 3,
   accuracy drop by urban / rural), (b) check for past sub-county counts (places 1930+, township / MCD), (c) fixed
   tract sets (exists), (d) plausibility (unit ratios).
5. Past-trend assumption variants from the 2010 v5.7 cells, fitted to each past county census: V0 uniform (= 2010
   distribution, baseline; a uniform factor changes nothing after the census fit), V1 cells built by Y keep, later
   built 0, unbuilt cells x county built-cell ratio, V2 BUI ratios, V3 V1 / V2 + item 3 completeness; vs v5.7.
6. DEGURBA vs PLURAL over the years both exist (GHS-SMOD 1975+).
Ch2 / Ch3 feedback from the meeting: not told yet (ask the user).

(2026-12-08)

Meeting with Stefan on 2026-12-08 with two Claude Docs: "Progress since the Nov 25 meeting" (Ch1) and "Chapters 2 and 3:
plan for discussion". Proposals from the session, to confirm in the meeting and then record (research_plan.md /
open_items.md / data_sources.md):
- Ch2: settled cells = FBUY <= year, 1900-2020; 8-neighbour patches; small patches kept as dispersed, Burghardt et al.
  (2022) thresholds (1 km share 5 %, 10 buildings, 90th pct per CBSA) only as sensitivity (steps 3-4 serve their city
  objective). Patch IDs assigned at emergence and carried forward (whiteboard 2026-09-22; research_plan.md still says
  backward); merge rule to decide. New growth by LEI (Liu et al. 2010), unit and buffer to decide.
- Ch2 exposure: per patch and decade, exact cell-level split dE = H0*dP (population) + P1*H1 on new cells (expansion;
  can be split by H0) + P0*dH (hazard) + dP*dH (overlap); largest part labels the decade. Time-varying hazard needed:
  ICS-209-PLUS (St. Denis et al. 2023) is 1999-2020 only.
- Ch3: (1) future-capable Ch1 model chosen by an ablation on past years ((a) bui / dist_built / terrain, (b) + nby
  (static), (c) + bldg_size / mu_ratio, (d) v5.7) and a time test (one year's model on later years); (2) settled 0/1
  from FBUY (yearly) on empty cells + (3) BUI growth on settled cells only (HISDAC is 5-yearly 1810-2020, not 13 steps):
  RF baseline first, ConvLSTM (one net, two outputs) tried on the same hindcast (fit to 2000, predict 2010 / 2020);
  (4) county totals = Hauer (2019) SSP county projections (SEDAC, 2020-2100, 5-yearly, all SSPs) as growth ratios on
  the 2020 census, totals only (never a target); ICLUS for comparison; (5) allocate, exposure, SHAP.
  "Land use" in Ch1 = HISDAC property-use record counts, call it property use.

County type models read 2026-12-08 (`docs/conus_plan.md` "County type models: result"): separate models worse on
tracts (+4 to +9 pp), six strata ~ nine strata in 2010, +0.24 pp gain in 1980 only. Meeting doc: add section 6, then
report to Stefan.

(2026-12-05)

County type models coded 2026-12-05 (not run): `bash sbatch/submit_conus.sh countytype`, runbook section 35,
`docs/conus_plan.md` "County type models (Stefan point 5, second half)". When the user pushes: read
`results/validation/conus/county_type/` + the ct / ctf results + logs, record a "County type models: result" section,
then report to Stefan.


Meeting doc in progress (Claude Doc "Progress since the Nov 25 meeting", sections 1-5 written: unbuilt-cell shares,
group shares 1980, group shares learned in 2010, strata 2010, strata 2000 / 2020). Next run requested 2026-12-05:
county type models (`docs/handoff/county_type_request.md`, Stefan point 5 second half). Then report to Stefan.

(2026-12-04)

Strata 3 read 2026-12-04 (`docs/conus_plan.md` "Strata 3: result"): NTLV Version2 for every year; the 2010 set =
peri-urban built NTL, rural undated NTL, rural no-record NTLV2 (no PLURAL); same gains as Version1. Next: report to
Stefan (cap results + strata 2 / 3).

(2026-12-03)

Strata 2 read 2026-12-03 (`docs/conus_plan.md` "Strata 2: result"): 2010 search = the strata set (no change); the 2010
rule transferred to 2000 / 2020 gives -1.0 / -1.5 pp TEST tracts, gap counties -19 / -11 pp. Next (user 2026-12-03): NTLV Version2 for every
year, strata redone (`docs/handoff/strata3_ntlv2_request.md`); then report to Stefan (cap results + strata 2 / 3).

(2026-12-02)

Strata run read 2026-12-02 (`docs/conus_plan.md` "Strata: result"): 2010 combined (NTL inside rural uncertain cells) -1.5 pp
TEST tracts, gap counties -16 pp; 1940 / 1980 nothing chosen. Population maps 1900-2020 + GIF / MP4 in
`results/validation/conus/pop_series/`. Next: report to Stefan.

(older notes below)

Running on Alpine (submitted 2026-11-26, 18 jobs, `bash sbatch/submit_conus.sh strata`, runbook section 32): four new 2010
versions (`Dasy_CONUS_RF_v3_all_nby_{ntl,ntlv,pq5ntl,pq5ntlv}` = v5.7 + NTL / NTLV / + PLURAL pq5) features -> train ->
predict -> validate, then `compare_models` and the strata job (PLURAL area type x cell group, v5.7's people per county
stratum, order inside a stratum by another model; scores chosen on TRAIN-county tracts, reported on TEST-county tracts).
Design: `docs/handoff/strata_request.md`, `docs/conus_plan.md` "Strata (PLURAL area type x cell group)".
When the user pushes: read `results/validation/conus/strata/` + the new versions' results + logs, record in
`docs/conus_plan.md`, and give the user a reminder of what was run plus the interpretation (Korean).

Done since the 2026-11-25 meeting (all in `docs/conus_plan.md`): 1980 missed cells; cap allocation 1980 (GHS-POP 1980 =
back-cast, worse); cap transfer (2010 GHS caps ~ v5.7, caps add nothing); unit ratios A + B (v5.7 follows household-size
decline; odd allocated ratios flag error-prone counties); scratch backup to `/projects/jaju1407/data/scratch_backup/hisdac/`.
Next after strata: report to Stefan (cap results + strata).

## 2026-12-23

clss (linear screening -> ML) ran and is read: county CV gain kept, TEST tracts worse than cls; every class candidate is far worse than pooled v5.7 on TRAIN tracts inside its class -> the loss comes from splitting the training counties. Not adopted. Result in conus_plan and Stefan doc section 4 (step 3). Next: Stefan meeting; open decisions unchanged.

Meeting with Stefan + Tim (US Dec 22) recorded in open_items (2026-12-23 row): imputation pilot on a few well / poorly counted counties of one region with GHSL-BUILT, historical places, CHRONEX / HIRONEX. stratum_scores submitted? (check logs). Next: design the imputation pilot once the imputed quantity is settled.
