# Request: county-class models (step 1 homogeneity, step 2 per-class algorithm + features)

Written 2026-12-22 by the design session for the PowerShell Claude (implements). Source: Stefan meeting 2026-12-18 MT,
point 3 (`docs/open_items.md`): urban / intermediate / rural models still have potential; check first that the classes
group similar units, then give each class its own algorithm and features. Stefan also wants PLURAL kept as a
candidate: it may help in some classes (e.g. rural or intermediate) even though it did not help the pooled model.

Rules (user principles): choices on county CV, tracts validate only; selection rules fixed in code before any result.

## Units and classes

- Model unit = county (as v5.7: target = log county density, county features = means of the cell features; the
  chosen class model is applied to the county's cells; county totals fixed to the census).
- County class = fixed 2010 DEGURBA level 1 (decision 2026-12-17), column `degurba_2010` of
  `results/validation/conus/county_type/county_type.csv` (city / town_suburb / rural; written `intermediate` in new
  outputs). The same class in every year. 2010 counts: city 86 train + 11 test, town_suburb 514 + 141, rural 1,887 + 470.
- Fixed merge rule: a class with fewer than 60 TRAIN counties in a year is merged into town_suburb (city has 86 now;
  log the rule outcome per year). Counties without a class -> stop (list them).
- Years 1940 / 1980 / 2010 (= the ct / ctf runs, so v5.7, ct and the new models share every year).

## Step 1: do the classes differ? (local, tracked files only: v5.7's `county_features.csv` per era + the class file)

- Per year and class: OLS of y (log density) on the standardized log1p features of v5.7's era (+ PLURAL plc county mean
  where the plc run has it: `Dasy_CONUS_RF_v3_all_nby_plc` county features), TRAIN counties.
- Output per year x class x feature: coefficient, 95 % CI, n; a Chow test pooled vs per class (F, p); R2 per class;
  OLS county CV RMSE pooled vs per class on v5.7's folds.
- -> `results/validation/conus/class_models/step1_coefficients.csv`, `step1_tests.csv`, one coefficient figure.

## Step 2: per class, its own algorithm and features (job)

Candidates per class and year (all fitted on that class's TRAIN counties, CV on v5.7's folds restricted to the class):
1. `ols_full`: OLS on v5.7's features;
2. `ols_back`: OLS, backward elimination by class CV RMSE (drop one feature at a time while CV RMSE improves);
3. `rf`: v5.7's RF settings / search space on v5.7's features;
4. `lgbm`: the LightGBM space of `models.py` on v5.7's features;
5. `rf_plc` and `lgbm_plc`: 3 / 4 + plural (continuous, the plc block: layer PLURAL, classes null);
6. `ols_back` may also drop / keep plural (start from v5.7 features + plural).

Fixed selection rule per class and year: lowest class CV RMSE; any candidate within 1 % of the lowest that is simpler
wins (order of simplicity: ols_back < ols_full < rf < lgbm; without plural < with plural). Write the rule into the code
and the log before fitting.

Combination: each county's cells by its class's chosen model (OLS predictions in log space as the RF ones),
allocation and validation as v5.7 (`predict.py` / `tract_validate.py`; reuse the county_type `mode: separate`
machinery where possible, extended to 3 classes, per-class model kind and feature list). Report next to v5.7, ct (2
county types) and ctf: county CV (pooled over classes), all-TEST county MdAPE / R2, TEST tract MdAPE (all, by
2020-DEGURBA tract class from `tract_classes_2020/breaks.csv`, gap / no gap), median predicted / observed by tract
class, the chosen candidate per class and year with its features, SHAP / coefficients of the chosen models.
v5.7 / ct / ctf rows must equal their tracked numbers, else stop.

## Code / jobs

- New version `Dasy_CONUS_RF_v3_all_nby_cls` (config `conus_rf_v3_all_nby_cls.yaml`, v5.7 eras 1940 / 1980 / 2010 +
  a `class_models:` block); v5.7 and every earlier config byte for byte unchanged (`git show` test); config check
  (CONFIG OK).
- `src/validation/class_models.py` (`step1` local; `compare` local + job); `bash sbatch/submit_conus.sh classmodels`
  (features (+ plural) / train (all candidates per class) / predict / validate / compare). Estimate the time; the
  user hopes for about 2 hours of wall time: trim the LightGBM / RF candidate counts if needed and say so.
- Runbook section 38 with every block written out (CLAUDE.md), `conus_plan.md` section "County-class models"
  (design, not run), CLAUDE.md entry. Run step 1 locally before pushing and put its numbers in conus_plan.

## Tests (`tests/test_class_models.py`)

Class merge rule by hand; OLS coefficients / Chow test = statsmodels or a closed form; backward elimination path by
hand on a small table; selection rule incl. the 1 % / simplicity tie; cells predicted by their class's model, mass
kept, strips = whole window; v5.7 config byte for byte; a changed v5.7 / ct number stops the compare.
