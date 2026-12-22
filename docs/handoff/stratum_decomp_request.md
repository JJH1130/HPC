# Request: stratum error decomposition (diagnosis, no new model)

Written 2026-12-23 by the design session for the PowerShell Claude. Question: how much of v5.7's tract error lies
between strata (wrong people per stratum inside a county) and how much within strata (wrong order of cells inside a
stratum)? The strata method (`docs/conus_plan.md` "Strata") keeps v5.7's people per county x stratum and can only
change the within part. If most of the past error is between strata, no score (cls / clss, PLURAL, NTL ...) can fix it
inside the strata frame. Diagnosis only: nothing here becomes a model or is adopted.

## Units and inputs

- Years 1940 / 1980 / 2010 (the strata years; PLURAL exists for them).
- Cells and strata exactly as the strata run: reuse `strata.year_inputs` / `strata.prepare_year` (area type from
  PLURAL_Y with the strata run's breaks t1 / t2 read from `results/validation/conus/strata/breaks.csv`, never refitted;
  cell group built / undated / no_record; 9 strata + `none` for cells outside the three area types, if any). Only the
  base v5.7 is needed: call it with no score versions (if `year_inputs` insists on the `scores` of the config, pass an
  empty dict; do not read score rasters).
- Tracts = v5.7's evaluated tracts of `tract_errors_{YEAR}.csv` (`pop_obs`, `pop_model`, part train / test from
  `configs/conus_split.csv`), as the strata run.
- Per tract t and stratum s: `P[t,s]` = v5.7 people of the tract's cells in stratum s (bincount of the cell tract index
  as `prepare_year.tsum`). Per county c and stratum s: `Q[c,s]` = v5.7 people of the county's cells in s.
- County class g = `degurba_2010` of `results/validation/conus/county_type/county_type.csv` (city / town_suburb ->
  intermediate / rural), as the class models.

Checks (stop on a difference): sum over s (incl. none) of P[t,s] = `pop_model` (rtol 1e-9, atol 1e-6); sum over s of
Q[c,s] = census pop of the county (rel 1e-6); the MATCH line of `prepare_year` (score v57 = v5.7 cells and tract file).

## Part A: variance decomposition (all evaluated tracts, also TRAIN and TEST apart)

- e_t = ln(pop_model / pop_obs) for tracts with both > 0 (count the others, per year and part, in the log and table).
- total variance of e; between-county part = variance of the county means of e (tract-weighted); within-county part =
  variance of e minus its county mean.
- Composition: w[t,s] = P[t,s] / pop_model (the stratum shares of the tract's predicted people; `none` as a 10th share
  if it has people). Regress the county-demeaned e on the county-demeaned shares (one share dropped as reference, OLS,
  numpy lstsq) -> R2_within. Four specifications, each reported:
  1. `strata9` national coefficients (9 + none shares)
  2. `area3` the three area-type shares only (sums over groups)
  3. `group3` the three cell-group shares only
  4. `strata9_by_class` the shares interacted with county class g (separate coefficients per class, still county
     demeaned)
- R2_within = the share of the within-county tract log error that a systematic stratum bias explains. The rest is
  within-stratum order or tract-specific error.

-> `variance.csv`: year, set (all / train / test), n_tracts, n_counties, var_total, var_between, var_within,
spec, r2_within, coefficients as JSON.

## Part B: out-of-sample stratum calibration (upper bound of what a between-stratum correction can gain)

- Multipliers m[s] > 0 per stratum change the people per county x stratum, county totals kept:
  est_t = census_c * sum_s m[s] P[t,s] / sum_s m[s] Q[c,s]   (c = the tract's county; none keeps m = 1).
- Fit on TRAIN tracts only (obs > 0): minimise sum_t (ln est_t - ln obs_t)^2 over ln m with
  `scipy.optimize.least_squares` (bounds -5..5, start 0). Scale is free inside a county, so fix m = 1 for urban built.
  Two variants: `national` (9 multipliers) and `by_class` (one set per county class g, each fitted on that class's
  TRAIN tracts, its own reference m = 1).
- Fixed rule against unidentified strata: a stratum is fitted only if its TRAIN-tract people (sum of P[t,s] over the
  fitting tracts) are >= 1 % of their total and it has >= 50 tracts with w[t,s] >= 0.1; otherwise m[s] = 1. Log and
  write which strata were fixed.
- Apply to the TEST tracts; report as the strata run's `test_rows` (all, dens_*, kept / excluded t070, gap, county
  class) + the 2020-DEGURBA tract classes (urban / intermediate / rural from
  `results/validation/conus/tract_classes_2020/`, as class_screen): MdAPE and median pred / obs for v5.7 and the two
  calibrated variants, d_mdape vs v5.7. Also the same rows on TRAIN tracts (in-sample, labelled so).

-> `multipliers.csv` (year, variant, class, stratum, m, fitted / fixed, train people share, n_tracts_w01),
`calib_metrics.csv`.

## Known counties (sanity check)

1940 Wayne MI, New York NY, Cook IL, Suffolk MA, Middlesex MA; 2010 the same five: per county n tracts, median e
before / after each calibration variant, urban-tract median pred / obs. -> `known_counties.csv`.

## Outputs

`results/validation/conus/stratum_decomp/`: `tract_strata_{YEAR}.csv.gz` (GISJOIN, county, part, class, pop_obs,
pop_model, P per stratum), `variance.csv`, `multipliers.csv`, `calib_metrics.csv`, `known_counties.csv`,
`stratum_decomp.png` (per year: bars of var_between / within explained by strata9 / within rest; TEST MdAPE v5.7 vs
the two variants), `README.txt` (definitions above, the fixed rules, "diagnosis only").

## Code, job, docs

- `src/validation/stratum_decomp.py` (imports `strata`; modes `config` = login-node input check -> CONFIG OK, `run`),
  `sbatch/stratum_decomp.sh` (resources as `sbatch/strata.sh`, one job), `bash sbatch/submit_conus.sh stratumdecomp`
  (config check, then the job). Block `stratum_decomp:` in `configs/external_grids.yaml` (years, paths above,
  min_share 0.01, min_tracts 50, w_min 0.1, known counties by GISJOIN with names).
- `docs/conus_plan.md` section "Stratum error decomposition" (this design, result to come), runbook section 40 with
  every Alpine block, CLAUDE.md line, `docs/open_items.md` row.
- `tests/test_stratum_decomp.py`: synthetic world (reuse the strata test world): P / Q by hand = a cell loop, sums
  checks stop on a changed tract / census number; variance split by hand; R2 = 1 when e is built exactly from stratum
  shares with known coefficients, ~0 when e is noise independent of shares; calibration recovers known multipliers
  on tracts generated with them (TRAIN only; changing TEST observations leaves the fit unchanged); the identification
  rule fixes a stratum below the thresholds; est keeps county totals = census; known-county rows by hand.
- Do not change strata.py behaviour (its tests must pass unchanged).
