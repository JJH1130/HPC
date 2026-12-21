#!/bin/bash
# County-class models (src/validation/class_models.py; docs/conus_plan.md "County-class models"; request
# docs/handoff/class_models_request.md). No change to v5.7 / ct / ctf.
#   step1    (also local) OLS by 2010 DEGURBA class on v5.7's TRAIN counties (+ plc county plural): coefficients, Chow
#            test, R2, OLS county CV pooled vs per class -> results/validation/conus/class_models/step1_* (tracked)
#   compare  (tracked files only) v5.7 / ct / ctf / cls: county CV (pooled over classes), all-TEST county MdAPE / R2 (+ by
#            county class), TEST tract MdAPE by 2020-DEGURBA tract class / county class / gap, median predicted /
#            observed, chosen candidate per class and year + SHAP / coefficients; v5.7 / ct / ctf rows = their tracked
#            numbers else stop -> class_{comparison,chosen,explain,merge}.csv (tracked)
# Inputs: results/dasymetric/conus/<version>/Y<year>/ and results/validation/conus/<version>/tract_errors_<year>.csv of
# the versions, county_type/county_type.csv + model_comparison.csv, incompleteness/incompleteness_comparison.csv,
# tract_classes_2020/breaks.csv (all in git).
# Usually submitted by: bash sbatch/submit_conus.sh classmodels (compare after validate). Alone (repo root, logs/):
#   sbatch sbatch/class_models.sh compare
#   python src/validation/class_models.py config      # login node / laptop: CONFIG OK
# Resources: CSV only, 1 core, minutes (estimate).
#SBATCH --job-name=class_models
#SBATCH --partition=acpu
#SBATCH --qos=cpu-normal
# Ascent allocation ucb852_asc1 (450,000 SU), valid until 2027-10-05; see CLAUDE.md.
#SBATCH --account=ucb852_asc1
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --time=00:20:00
#SBATCH --output=logs/%x.%j.out

set -euo pipefail
source "${SLURM_SUBMIT_DIR:-.}/sbatch/cluster_env.sh"
job_banner
activate_env hisdac
cd "$REPO"
export MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mode=${1:-}
[[ $mode == step1 || $mode == compare ]] || { echo "usage: sbatch/class_models.sh step1|compare [args]"; exit 1; }
shift
echo "== python: $(command -v python)  mode $mode  args: $*"

python -u src/validation/class_models.py "$mode" "$@"
ls -la results/validation/conus/class_models
echo "== done $(date -Is)"
