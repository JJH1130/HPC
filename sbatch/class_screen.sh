#!/bin/bash
# County-class models, linear screening -> ML (src/validation/class_screen.py; docs/conus_plan.md "County-class
# models: linear screening -> ML"; request docs/handoff/class_models_screen_request.md). No change to v5.7 / ct / cls.
#   tracts   TRAIN-county tract MdAPE of every candidate of cls (7 per class) and clss (ols_back_plc / rf_screen /
#            lgbm_screen): each candidate predicts the cells of the TRAIN counties of its class (strip by strip, water
#            mask, county mass), sums per tract; checked: candidates = their test_predictions.csv, chosen = the tract
#            pop_model of cls / clss -> results/validation/conus/class_screen/train_tract_candidates.csv (tracked)
#   compare  (tracked files only) v5.7 / ct / cls / clss county + tract tables, both runs' candidates; v5.7 / ct / cls
#            rows = class_models/class_comparison.csv else stop -> class_screen_comparison.csv, screen_candidates.csv,
#            screen_chosen.csv, README.txt (tracked)
# Inputs: $HISDAC_SCRATCH/dasymetric/conus/<cls | clss>/Y<year>/ (models, features), the cutout, tracts_<year>.gpkg,
# results/dasymetric/conus/<versions>/ and results/validation/conus/<versions>/tract_errors_<year>.csv (git).
# Usually submitted by: bash sbatch/submit_conus.sh classscreen (tracts after the clss validate, compare after tracts).
# Alone (repo root, logs/):
#   sbatch --ntasks=32 --time=06:00:00 sbatch/class_screen.sh tracts
#   sbatch sbatch/class_screen.sh compare
#   python src/validation/class_screen.py config      # login node / laptop: CONFIG OK
# Resources (estimates): tracts = the cls predict (32 cores, 29 min, 13 GB for one model per cell) with up to 10
# candidate models per cell (3 RF) + the tract grid: 32 cores, limit 6 h; compare = CSV only, 1 core, minutes.
#SBATCH --job-name=class_screen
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
NJOBS=${SLURM_CPUS_ON_NODE:-1}
export MPLBACKEND=Agg   # thread counts as dasymetric_predict.sh (models get --n-jobs)
mode=${1:-}
[[ $mode == tracts || $mode == compare ]] || { echo "usage: sbatch/class_screen.sh tracts|compare [args]"; exit 1; }
shift
echo "== python: $(command -v python)  mode $mode  n_jobs $NJOBS  args: $*"

if [[ $mode == tracts ]]; then
    python -u src/validation/class_screen.py tracts \
        --out-root "$HISDAC_SCRATCH/dasymetric" \
        --cutout-root "$HISDAC_SCRATCH/cutouts" \
        --tract-dir "$DATA_ROOT/processed/tract" \
        --n-jobs "$NJOBS" \
        "$@"
else
    python -u src/validation/class_screen.py compare "$@"
fi
ls -la results/validation/conus/class_screen
echo "== done $(date -Is)"
