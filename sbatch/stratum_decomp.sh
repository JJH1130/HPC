#!/bin/bash
# Stratum error decomposition (src/validation/stratum_decomp.py run; docs/conus_plan.md "Stratum error decomposition";
# request docs/handoff/stratum_decomp_request.md; diagnosis only, no new model): v5.7's tract log error split into
# between counties / within counties explained by the strata shares (PLURAL area type x cell group, the strata run's
# breaks) / rest, and the TEST gain of a TRAIN-fitted multiplier per stratum (county totals kept; national and per
# 2010 DEGURBA county class). `stratum_decomp:` + `strata:` blocks of configs/external_grids.yaml.
# Inputs: v5.7 predictions 1940 / 1980 / 2010, cutout zones / BUI / PLURAL of the three years, NobuiltYear,
# tracts_{YEAR}.gpkg, and in git v5.7's tract_errors_{YEAR}.csv, the strata run's breaks / strata_cells / test_metrics,
# county_type.csv, tract_classes_2020/breaks.csv, configs/conus_split.csv, excluded_counties_t070.csv,
# county_missed_1980.csv.
# Writes results/validation/conus/stratum_decomp/ (tract tables .csv.gz, 4 tables, PNG, README; tracked).
# Usually submitted by: bash sbatch/submit_conus.sh stratumdecomp. Alone (repo root, logs/):
#   sbatch sbatch/stratum_decomp.sh
#   bash sbatch/stratum_decomp.sh --check      # login node: inputs only (seconds)
# Resources: the strata run's year passes (job 36371466: three passes in 6 min with 12 cores) without score maps,
# then P / Q bincounts and small least-squares fits on ~50,000 tracts: 12 cores (memory of the strata job), 1 h
# (STRATDEC_TIME / STRATDEC_TASKS in submit_conus.sh; estimate).
#SBATCH --job-name=stratum_decomp
#SBATCH --partition=acpu
#SBATCH --qos=cpu-normal
# Ascent allocation ucb852_asc1 (450,000 SU), valid until 2027-10-05; see CLAUDE.md.
#SBATCH --account=ucb852_asc1
#SBATCH --nodes=1
#SBATCH --ntasks=12
#SBATCH --time=01:00:00
#SBATCH --output=logs/%x.%j.out

set -euo pipefail
source "${SLURM_SUBMIT_DIR:-.}/sbatch/cluster_env.sh"
job_banner
activate_env hisdac
cd "$REPO"
export MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
echo "== python: $(command -v python)  workers ${SLURM_CPUS_ON_NODE:-1}  args: $*"

python -u src/validation/stratum_decomp.py run \
    --config configs/external_grids.yaml \
    --dasym-root "$HISDAC_SCRATCH/dasymetric" \
    --cutout-root "$HISDAC_SCRATCH/cutouts" \
    --tract-dir "$DATA_ROOT/processed/tract" \
    --hisdac-dir "$HISDAC_DIR" \
    --workers "${SLURM_CPUS_ON_NODE:-1}" \
    "$@"

echo "== done $(date -Is)"
