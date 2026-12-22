#!/bin/bash
# Within-stratum scores, tract-trained (src/validation/stratum_scores.py; docs/conus_plan.md "Within-stratum scores
# (tract-trained)"; request docs/handoff/stratum_scores_request.md): score = v57 x exp(beta_s . z) inside each stratum
# of the strata run (county x stratum people kept), beta_s fitted on TRAIN-county tracts with backward selection per
# stratum on fold CV; TEST-county tracts never enter a fit or a choice. `stratum_scores:` + `strata:` +
# `stratum_decomp:` blocks of configs/external_grids.yaml.
# Modes (first argument):
#   run --year Y   one year (1940 / 1980 / 2010): strip pass with the cell features, fits, report rows
#                  -> results/validation/conus/stratum_scores/by_year/Y/
#   report         after the three year jobs: gathers by_year/ -> tables, PNG, README (seconds, 1 core)
#   run --check    login node: inputs only (seconds)
# Inputs: v5.7 predictions 1940 / 1980 / 2010, cutout zones / BUI / PLURAL + the feature layers (BUPL, BUPR, BUA,
# Land_Use, DEM, NOBUILT; 2010 NTL / NTLV2), the 2010 score maps of strata3's final set, NobuiltYear, tracts_{YEAR}.gpkg,
# and in git v5.7's tract_errors_{YEAR}.csv, the strata run's breaks / strata_cells / test_metrics, strata3's
# chosen_by_year / test_metrics, county_type.csv, tract_classes_2020/breaks.csv, configs/conus_split.csv,
# excluded_counties_t070.csv, county_missed_1980.csv.
# Usually submitted by: bash sbatch/submit_conus.sh stratumscores (three year jobs in parallel, then report). Alone
# (repo root, logs/):
#   sbatch --job-name=stratum_scores_2010 sbatch/stratum_scores.sh run --year 2010
#   sbatch --ntasks=1 --time=00:20:00 sbatch/stratum_scores.sh report
#   bash sbatch/stratum_scores.sh run --check
# Resources (estimate): the strata year pass (stratum_decomp job 38198763: 3 passes in 2 min with 12 cores, 22 GB) +
# cell features of 124 M cells (county_features: ~2 min per year) + the whole-window dist_built (1.7 GB); memory: the
# cells with 12 float32 features (~6 GB) + the strata arrays (~8 GB) + per stratum the standardised features of the
# fold evaluation counties (rural no_record 2010: ~5 GB) + one worker per fit (<= 5 M sampled cells, ~0.6 GB each);
# time: up to ~80 fits x 5 folds per stratum in a worker pool -> 32 cores (121 GB), 8 h per year
# (SCORES_TASKS / SCORES_TIME in submit_conus.sh).
#SBATCH --job-name=stratum_scores
#SBATCH --partition=acpu
#SBATCH --qos=cpu-normal
# Ascent allocation ucb852_asc1 (450,000 SU), valid until 2027-10-05; see CLAUDE.md.
#SBATCH --account=ucb852_asc1
#SBATCH --nodes=1
#SBATCH --ntasks=32
#SBATCH --time=08:00:00
#SBATCH --output=logs/%x.%j.out

set -euo pipefail
source "${SLURM_SUBMIT_DIR:-.}/sbatch/cluster_env.sh"
job_banner
activate_env hisdac
cd "$REPO"
export MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mode=${1:-}
[[ $mode == run || $mode == report ]] || { echo "usage: stratum_scores.sh run [--year Y | --check] | report"; exit 1; }
shift
echo "== python: $(command -v python)  workers ${SLURM_CPUS_ON_NODE:-1}  mode $mode  args: $*"

if [[ $mode == report ]]; then
    python -u src/validation/stratum_scores.py report --config configs/external_grids.yaml "$@"
else
    python -u src/validation/stratum_scores.py run \
        --config configs/external_grids.yaml \
        --dasym-root "$HISDAC_SCRATCH/dasymetric" \
        --cutout-root "$HISDAC_SCRATCH/cutouts" \
        --tract-dir "$DATA_ROOT/processed/tract" \
        --hisdac-dir "$HISDAC_DIR" \
        --workers "${SLURM_CPUS_ON_NODE:-1}" \
        "$@"
fi

echo "== done $(date -Is)"
