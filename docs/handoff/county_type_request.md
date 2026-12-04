git pull 받고 아래를 해줘. 다 하면 커밋하고 main에 푸시까지 해줘. 사용자에게 하는 보고는 한국어로.

Background: Stefan 2026-11-25 point 5 ("classify whole counties and model them separately, or partition at fine
granularity"). The fine partition was tested (strata, `docs/conus_plan.md` "Strata" / "Strata 2" / "Strata 3"); this is
the other half: **separate models by county type** (user decision 2026-12-05). v5.7 unchanged; nothing earlier
overwritten. Expectation stated before the run: low (2010 TEST tract MdAPE is highest in city counties, 31 %, and lowest
in rural counties, 18 %); the run tells.

[1. County type (fixed before any model result)]
- County PLURAL value = column `plural` of `Dasy_CONUS_RF_v3_all_nby_plc`'s `<era>/features/county_features.csv`
  (the county mean of the bilinear PLURAL grid over the study cells), years 1940 / 1980 / 2010 (the PLURAL grid years).
- Threshold from 2010 only: DEGURBA level 1 class of each 2010 county from GHS-POP 2010 + GHS-SMOD 2010 (the
  `missed_cells.py` rule: >= 50 % of the county's GHS people on urban-centre cells -> city, >= 50 % on rural cells ->
  rural, else town_suburb; same cell / block handling as the 1980 run). s = share of counties that are city or
  town_suburb (used counties of v5.7's 2010 era). t = the PLURAL value with share(county plural <= t) >= s (inverted cdf,
  as `strata.quantile_breaks`). County type: `urban` = plural <= t, `rural` otherwise. The same t for 1940 / 1980 / 2010
  (logged; the 2010 GHS classes enter only t). Log the 2x2 agreement of the PLURAL type with the 2010 DEGURBA class.
- Guard: each type needs >= 300 TRAIN counties in every year, else stop with the counts (no silent fallback).
- Caveat to log once: what Siqiao's `index3` is (PLURAL-1 / -2, scaling across years) is unknown; one t across years
  assumes PLURAL-1 scaled across years.

[2. Two new versions (1940 / 1980 / 2010; v5.7's era features, split, folds, search space and n candidates)]
- `Dasy_CONUS_RF_v3_all_nby_ct` = **two models per year**: one trained on `urban` counties, one on `rural` counties
  (search + CV inside each type on v5.7's folds). Cells of a county get the weights of its type's model; mass
  preservation, water mask, NoData rules unchanged. Model-config block e.g. `county_type: {source: <version>,
  column: plural, threshold_file: ..., mode: separate}`; default (no block) = byte for byte as before (test).
- `Dasy_CONUS_RF_v3_all_nby_ctf` = control: **one model** with v5.7's features + a 0 / 1 feature `ctype` (1 = urban),
  `mode: feature`. Separates "two models" from "the type information".
- County CV: out-of-fold predictions of the two type models combined -> one CV RMSE / R2 per year on the same counties
  and folds as v5.7 (comparable). TEST county predictions, all-TEST county metrics as `compare_models.py`.
- Normal features / train / predict / validate chain (gap counties from v5.6 as before), then `compare_models.py
  --years 1940 1980 2010` (v5.7, ct, ctf; + county MdAPE by type).

[3. Six strata (county type x cell group)]
- Strata = county type (urban / rural, as above, per county) x cell group (built / undated / no-record) = 6. v5.7's
  people per county and stratum kept; inside a stratum, people ordered by the chosen model's cell predictions (the
  strata code: cap x score / sum, a 0 score sum keeps v5.7).
- Candidates: 1940 / 1980: v57, ct, ctf; 2010: v57, ct, ctf, ntl, ntlv2 (the strata3 versions).
- Selection as strata3 (fixed): single swaps from v57 on TRAIN-county tracts (> 0.1 pp), then the coordinate search
  (max 5 passes). TEST tracts never enter a choice.
- Report on TEST-county tracts, the parts of `strata3/test_metrics.csv` + tracts by county type: v5.7, ct, ctf (full),
  six-strata set; 2010 also the strata3 nine-strata set (`s3_*` rows recomputed from strata3's maps and checked equal
  to `strata3/test_metrics.csv`, else stop).
- Checks as strata: v57 everywhere = v5.7 cells and tract file; county sums = census; county x stratum sums = v5.7.

[Outputs] `results/validation/conus/county_type/`: `county_type.csv` (county, year, plural, type, 2010 DEGURBA class),
`threshold.csv` (s, t, agreement 2x2), `model_comparison.csv`, `search_path.csv`, `chosen_by_year.csv`,
`test_metrics.csv` (year x method x part), `county_type_mdape.png` (TEST tract MdAPE all / by county type / uncertain
counties per method and year); the new versions' usual result files.

[Common]
- New data: none (GHS-POP 2010 and GHS-SMOD 2010 are on the cluster). Reuse missed_cells / strata code.
- sbatch + submit mode `countytype` (pre-check: plc county features for the three years, GHS 2010 files, strata3
  results, the two configs = v5.7 eras + one change, kept-years snapshot of nothing earlier being touched).
- Local tests: type threshold by hand (inverted cdf, ties), the 300-county guard, default config byte for byte, two
  models -> each county predicted by its type's model, mass preserved, OOF combined = by hand, the control feature,
  six strata end to end on a small world (selection on TRAIN only, TEST changes leave the choice, s3 rows check stops
  on a change).
- docs/conus_plan.md section "County type models (Stefan point 5, second half)", runbook section 35, CLAUDE.md,
  open_items.
- Alpine commands: (1) pre-check + submit, (2) progress, (3) logs + results commit; success line per block. Numbers
  only.
