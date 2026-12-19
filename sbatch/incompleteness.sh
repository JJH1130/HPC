#!/bin/bash
# HISDAC incompleteness features (src/validation/incompleteness_compare.py; docs/conus_plan.md "HISDAC incompleteness
# features (+ oracle)"; request docs/handoff/incompleteness_features_request.md). No change to v5.7.
#   count    per year 1910 / 1940 / 1980 / 2010 over the study cells of the features: bui_missing / undated_only cells,
#            zero denominators of nby_share / old_share; fixed rule: bui_missing dropped if < 0.1 % of the BUPR_Y > 0
#            cells in every year -> results/validation/conus/incompleteness/bui_missing_counts.csv (tracked)
#   compare  (tracked files only) v5.7 / + ns / + uo / + bm / + os / + inc: county CV RMSE on v5.7's folds, all-TEST
#            county MdAPE / R2, TEST tract MdAPE by 2020-DEGURBA class, SHAP ranks; v5.7 rows = v54_nby_comparison.csv
#            else stop; the fixed CV rule -> incompleteness_{comparison,shap,cv_rule}.csv (tracked)
# Inputs: count = the CONUS cutout (zones, BUI / BUPR of the four years + 2020, NOBUILT, water_frac) on scratch;
# compare = results/dasymetric/conus/<version>/Y<year>/ and results/validation/conus/<version>/tract_errors_<year>.csv
# of the versions run, tract_classes_2020/breaks.csv, nobuilt/v54_nby_comparison.csv (all in git).
# Usually submitted by: bash sbatch/submit_conus.sh incompletecount, then ... incomplete. Alone (repo root, logs/):
#   sbatch sbatch/incompleteness.sh count
#   sbatch --ntasks=1 --time=00:20:00 sbatch/incompleteness.sh compare
#   python src/validation/incompleteness_compare.py config      # login node / laptop: CONFIG OK
# Resources: count = the features job's strip pass of four years without dist_built / terrain (v5.7 features: 6 cores
# for memory, ~10 min per year) -> 4 cores, 1 h; compare = CSV only, 1 core, minutes (estimates; INC_COUNT_TIME).
#SBATCH --job-name=incompleteness
#SBATCH --partition=acpu
#SBATCH --qos=cpu-normal
# Ascent allocation ucb852_asc1 (450,000 SU), valid until 2027-10-05; see CLAUDE.md.
#SBATCH --account=ucb852_asc1
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --time=01:00:00
#SBATCH --output=logs/%x.%j.out

set -euo pipefail
source "${SLURM_SUBMIT_DIR:-.}/sbatch/cluster_env.sh"
job_banner
activate_env hisdac
cd "$REPO"
export MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mode=${1:-}
[[ $mode == count || $mode == compare ]] || { echo "usage: sbatch/incompleteness.sh count|compare [args]"; exit 1; }
shift
echo "== python: $(command -v python)  mode $mode  args: $*"

if [[ $mode == count ]]; then
    python -u src/validation/incompleteness_compare.py count --cutout-root "$HISDAC_SCRATCH/cutouts" "$@"
else
    python -u src/validation/incompleteness_compare.py compare "$@"
fi
ls -la results/validation/conus/incompleteness
echo "== done $(date -Is)"
