# Request: within-stratum scores learned on TRAIN tracts, feature selection per stratum

Written 2026-12-23 by the design session for the PowerShell Claude. Background (`docs/conus_plan.md` "Stratum error
decomposition" + its county-specific follow-up): 70-90 % of v5.7's within-county tract error lies inside the strata
(which cells of a stratum get the stratum's people), not in the split between strata, nationally or per county. The
county model cannot learn that order (its target is a county total). The only observation of it is the tract. User
decision 2026-12-23: try a within-stratum score per stratum, fitted on TRAIN-county tracts with feature selection
per stratum; TEST-county tracts stay out of every fit and choice. This goes one step past the strata precedent
(choosing among a few scores on TRAIN tracts): coefficients are learned on TRAIN tracts. Record it as such
(`docs/open_items.md`); Stefan to confirm before it enters the method.

## Frame (strata, unchanged)

- Years 1940 / 1980 / 2010. Cells, strata (PLURAL area type with the strata run's t1 / t2 from
  `results/validation/conus/strata/breaks.csv` x cell group; 9 strata + none), county x stratum people V[c, s] = v5.7's,
  tracts = v5.7's evaluated tracts, part from `configs/conus_split.csv` (TRAIN / TEST, folds 0-4 of the TRAIN counties)
  - all as the strata run (`strata.strata_strip`, `strata.prepare_year` with the base only, as `stratum_decomp.py`).
- Score of cell i in stratum s: score_i = v57_i x exp(beta_s . z_i). beta_s = 0 gives v5.7 exactly (nested baseline).
  Cells with v57_i = 0 keep 0 (count them).
- Allocation: cell_i = V[c, s] x score_i / sum of score over the cells of county c in stratum s (score sum 0 -> v5.7's
  cells). none cells keep v5.7. County x stratum sums and county sums (census) unchanged.
- Tract estimate = sum of its cells. Loss on a set of tracts (obs > 0, est > 0): RMSE of ln(est / obs).

## Features z (per year, cell level)

- v5.7's cell features of that year's era (`common.cell_features` with the era's feature list, as `county_features.py`
  computes them before the county mean) + `plural` (the PLURAL_Y cell value as read for the strata) + 2010 only `ntl`
  and `ntlv2` (cutout layers NTL / NTLV2 as in their configs). Transform slog1p (`models` OLS convention), then
  standardise per stratum on the stratum's cells of the TRAIN counties (mean / sd stored; sd 0 -> feature dropped for
  that stratum, logged).
- Write the per-year candidate list + per-stratum dropped features to `features_used.csv`.

## Fitting and selection (TRAIN-county tracts only)

- One stratum at a time, fixed order of the strata search (urban built, urban undated, urban no_record, peri-urban
  ..., rural no_record), one pass. While stratum s is fitted the other strata keep their current beta (start: all 0).
- Fit beta_s: minimise the squared ln error over the fitting tracts + ridge 1e-4 x n_tracts x |beta|^2, L-BFGS-B with
  analytic gradient, |beta_k| <= 5. Only cells of counties that hold fitting tracts are needed (all cells of those
  counties in stratum s, for the county sums).
- Large strata: if stratum s has more than 5,000,000 cells in the fitting counties, fit on a fixed sample (seed 0,
  rate p = 5e6 / n, the same sample for every fit of that stratum and year): sums over sampled cells x 1 / p. The final
  allocation and every reported number use all cells. Log p per stratum.
- CV = the 5 folds of `conus_split.csv` (TRAIN counties): fit on the tracts of 4 folds, ln-RMSE on the tracts of the
  fifth, mean over folds.
- Backward selection per stratum (as `class_fit.backward`, criterion CV ln-RMSE): start with all z of the stratum,
  each step drop the feature whose removal gives the lowest CV; stop when no removal lowers it. Then keep the stratum's
  model only if its CV ln-RMSE is at least 0.5 % below beta_s = 0 (v5.7 in that stratum); else beta_s = 0. Final
  beta_s = refit on all TRAIN tracts with the kept features. Fixed before any result.
- Log per stratum and year: path of the backward steps, kept features, CV of beta = 0 / full / kept, standardized beta.

## Report (TEST-county tracts)

- `test_rows` parts as the strata run (all, dens_*, kept / excluded t070, gap, county class, tract area type) + the
  2020-DEGURBA tract classes (as `stratum_decomp`): v5.7, the strata choice (strata3's 2010 set; 1940 / 1980 = v5.7) and
  `scores` (this). MdAPE, median pred / obs, d_mdape vs v5.7.
- Also the same rows on TRAIN tracts, labelled in-sample.
- Known counties as `stratum_decomp` (1940 / 1980 / 2010; Wayne, New York, Cook, Suffolk, Middlesex MA).

## Checks (stop on a difference)

- beta = 0 everywhere -> cells = v5.7 cells, tract sums = v5.7 tract file (MATCH); strata cells = the strata run's
  `strata_cells.csv`; v5.7 TEST rows = the strata run's `test_metrics.csv`; strata3's 2010 set recomputed = its
  `test_metrics.csv` rows.
- Final allocation: county x stratum sums = V, county sums = census (rel 1e-6).
- The gradient equals a finite-difference gradient on the first stratum fitted (rel 1e-4, logged).

## Outputs

`results/validation/conus/stratum_scores/`: `features_used.csv`, `selection_path.csv`, `chosen.csv` (year, stratum,
kept features, beta standardized + mean / sd, CV beta0 / full / kept, kept_model yes / no, sample rate),
`test_metrics.csv`, `train_metrics.csv`, `known_counties.csv`, `stratum_scores.png` (TEST MdAPE by year and tract
class: v5.7 / strata / scores), `README.txt` (definitions, the fixed rules, "tract-trained, TEST held out").

## Code, job, docs

- `src/validation/stratum_scores.py` (imports `strata`, `stratum_decomp`; modes `config` = login-node check -> CONFIG OK,
  `run`), `sbatch/stratum_scores.sh` (one job per year in parallel, then a `report` step that gathers them; resources:
  estimate from the strata run + the cell feature reads (`county_features` strip times), memory for the 2010 rural
  no_record stratum; folds may run in a worker pool), `bash sbatch/submit_conus.sh stratumscores`. Block
  `stratum_scores:` in `configs/external_grids.yaml` (years, max_cells 5e6, ridge 1e-4, beta bound 5, min_gain 0.005,
  feature lists per year).
- `docs/conus_plan.md` section "Within-stratum scores (tract-trained)", runbook section 41 with every Alpine block,
  CLAUDE.md line, `docs/open_items.md` row (the principle step, Stefan to confirm).
- `tests/test_stratum_scores.py` on the strata test world: beta = 0 = v5.7; allocation by hand (county x stratum sums
  kept); analytic gradient = finite differences; a planted score (cells' true people = v57 x exp(b x z) inside a
  stratum, tracts summed from it) is recovered on TRAIN tracts and the backward path drops a pure-noise feature;
  sampled sums = full sums in expectation and the fit with p = 1 = the unsampled fit; changing TEST observations leaves
  every fit and choice unchanged; the 0.5 % rule; features standardised on TRAIN-county cells only; checks stop on a
  changed strata / v5.7 number.
- Do not change `strata.py` / `stratum_decomp.py` behaviour (their tests pass unchanged).
