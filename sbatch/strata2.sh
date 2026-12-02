#!/bin/bash
# Strata 2 (src/validation/strata.py search; docs/conus_plan.md "Strata 2 (search + 2000 / 2020)"; request
# docs/handoff/strata2_request.md): 2010 coordinate search over the 9 strata (start = the strata run's chosen set,
# reproduced first; TRAIN-county tracts, > 0.1 pp), then 2000 / 2020 with the 2010 breaks on PLURAL 2010: (a) the
# final 2010 set transferred by feature, (b) per-year selection (single swaps + the same search); report on
# TEST-county tracts. No change to v5.7. `strata:` + `strata2:` blocks of configs/external_grids.yaml.
# Inputs: v5.7 predictions 2000 / 2010 / 2020, the score versions' pop_{YEAR}.tif (2010: pq5 + the four strata
# versions; 2000: + ntl / + ntlv; 2020: + ntlv), cutout zones / BUI of the three years + PLURAL 2010, NobuiltYear,
# tracts_{YEAR}.gpkg, and in git v5.7's tract_errors_{YEAR}.csv, results/validation/conus/strata/ (breaks, chosen,
# test_metrics, strata_cells), configs/conus_split.csv, excluded_counties_t070.csv, county_missed_1980.csv.
# Writes results/validation/conus/strata2/ (5 tables + 1 PNG, tracked).
# Usually submitted by: bash sbatch/submit_conus.sh strata2 (after the new eras). Alone (repo root, logs/):
#   sbatch sbatch/strata2.sh
#   bash sbatch/strata2.sh --check       # login node: inputs + the configs (seconds; new maps may be missing)
# Resources: three year passes as the strata run (job 36371466: 2010 197 s, 1980 75 s with 12 cores, 6 min in all),
# ~45 stratum swaps per year, the search itself on tract vectors (seconds): 12 cores (45 GB), 1:30 h (estimate).
#SBATCH --job-name=strata2
#SBATCH --partition=acpu
#SBATCH --qos=cpu-normal
# Ascent allocation ucb852_asc1 (450,000 SU), valid until 2027-10-05; see CLAUDE.md.
#SBATCH --account=ucb852_asc1
#SBATCH --nodes=1
#SBATCH --ntasks=12
#SBATCH --time=01:30:00
#SBATCH --output=logs/%x.%j.out

set -euo pipefail
source "${SLURM_SUBMIT_DIR:-.}/sbatch/cluster_env.sh"
job_banner
activate_env hisdac
cd "$REPO"
export MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
echo "== python: $(command -v python)  workers ${SLURM_CPUS_ON_NODE:-1}  args: $*"

python -u src/validation/strata.py search \
    --config configs/external_grids.yaml \
    --dasym-root "$HISDAC_SCRATCH/dasymetric" \
    --cutout-root "$HISDAC_SCRATCH/cutouts" \
    --tract-dir "$DATA_ROOT/processed/tract" \
    --hisdac-dir "$HISDAC_DIR" \
    --out-dir results/validation/conus/strata2 \
    --workers "${SLURM_CPUS_ON_NODE:-1}" \
    "$@"

echo "== done $(date -Is)"
