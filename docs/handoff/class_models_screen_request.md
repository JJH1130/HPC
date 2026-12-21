# Request: county-class models, linear screening -> ML (fix of class_models)

Written 2026-12-22 by the design session for the PowerShell Claude. The first class-model run (commit 70df50d,
`docs/conus_plan.md` "County-class models") misread Stefan's point 3: the linear model was one candidate next to the
ML ones, and RF / LightGBM always used all of v5.7's features (+ plural). Stefan meant: the class-wise linear
regression shows which features matter in each class (screening); the ML model of that class is then fitted on the
screened features only.

## Change

- Screening = the existing `ols_back_plc` path per class and year (backward elimination by class CV RMSE, starting
  from v5.7's features + plural). Its kept feature list is the class's screened set. Already computed in
  `results/dasymetric/conus/Dasy_CONUS_RF_v3_all_nby_cls/Y*/class_candidates.csv`; recompute in the run, it must equal
  those lists, else stop.
- New candidates per class and year: `rf_screen` and `lgbm_screen` = RF / LightGBM (same search spaces as rf / lgbm)
  on the screened set. Plural is in them only if screening kept it.
- Selection (fixed before fitting, CV on TRAIN counties only): among `rf_screen` and `lgbm_screen` the lower class CV
  RMSE; within 1 % the RF (v5.7's family). This is the version `Dasy_CONUS_RF_v3_all_nby_clss` (new name; the cls
  version and its files stay as they are).
- Reported next to it, not used to choose: the cls run's candidates (incl. its chosen ones), and for every candidate
  of both runs the median APE of TRAIN-county tracts (TEST tracts stay untouched; this only shows what a tract-based
  choice would have picked).
- Final comparison (TEST counties + TEST tracts, as class_comparison.csv): v5.7 / ct / cls / clss; v5.7 / ct / cls rows
  must equal the tracked `class_comparison.csv`, else stop.

## Wording in outputs

Write "CV" in headers as `cv_rmse_train` with a note in the CSV header comment / README line: cross-validated RMSE of
log density on the TRAIN counties (v5.7's 5 folds); TEST = held-out counties, used only for the final comparison.

## Code / jobs / docs

Reuse `class_fit.py` (a `screen_from: ols_back_plc` option, default off = byte for byte the cls behaviour, `git show
70df50d` test). Config `conus_rf_v3_all_nby_clss.yaml`. `bash sbatch/submit_conus.sh classscreen` (features can be
reused from cls if identical: check the county features hash, else recompute). Runbook section 39 with every block
written out; conus_plan section "County-class models: linear screening -> ML"; CLAUDE.md entry; tests in
`tests/test_class_models.py` (screened set = ols_back_plc list, only screened columns reach the ML fit, rule + RF tie,
TRAIN-tract MdAPE by hand, default off byte for byte, changed cls number stops). Commit, push, and print every
Alpine block.
