#!/bin/bash
# Tract classes from 2020 DEGURBA (src/validation/tract_classes_2020.py; docs/conus_plan.md "Tract classes from 2020
# DEGURBA + completeness ref 2020"; request docs/handoff/tract_classes_2020_request.md). No model change.
#   config  (login node, seconds) the tract_classes_2020 block + every input: CONFIG OK or exit 1
#   ghs     GHS-POP 2020 moved to our 250 m cells (population kept) + the GHS-SMOD 2020 code of each cell centre over the
#           whole CONUS window in strips; per 2020 tract GHS people in total / on urban-centre / on rural cells and the
#           DEGURBA level 1 class adapted to tracts -> results/validation/conus/tract_classes_2020/tract_degurba_2020.csv
#   breaks  (tracked files only; also runs locally) two density breaks by quantile matching to the 2020 tract classes,
#           applied to v5.7's evaluated tracts of every year 1910-2020 -> breaks / agreement / classes / counts /
#           accuracy / sanity files + accuracy_by_class.png in the same folder
# Inputs: GHS-POP 2020 + GHS-SMOD 2020 in $DATA_ROOT/raw/external (PRODUCTS=ghs_2020 bash sbatch/external_download.sh,
# login node), the cutout zones_2020.tif (grid only), $DATA_ROOT/processed/tract/tracts_2020.gpkg, in git v5.7's
# results/validation/conus/Dasy_CONUS_RF_v3_all_nby/tract_errors_<YEAR>.csv.
# Usually submitted by: bash sbatch/submit_conus.sh tractclass2020. Alone (repo root, logs/ must exist):
#   bash sbatch/tract_classes_2020.sh config       # login node
#   sbatch sbatch/tract_classes_2020.sh ghs
#   sbatch --ntasks=1 --time=00:20:00 sbatch/tract_classes_2020.sh breaks
# Resources: ghs = missed_cells' strip pass with one product (GHS-POP) and no per-cell tables (job of section 28: 8 cores,
# 3 h requested) + the 2020 tract id grid of the whole window (int32, ~1 GB, shared by the forked workers): 8 cores,
# 1:30 h (estimate; TRACTCLASS_TIME / TRACTCLASS_TASKS in submit_conus.sh); breaks = a few CSV of tracts, 1 core, minutes.
#SBATCH --job-name=tract_classes_2020
#SBATCH --partition=acpu
#SBATCH --qos=cpu-normal
# Ascent allocation ucb852_asc1 (450,000 SU), valid until 2027-10-05; see CLAUDE.md.
#SBATCH --account=ucb852_asc1
#SBATCH --nodes=1
#SBATCH --ntasks=8
#SBATCH --time=01:30:00
#SBATCH --output=logs/%x.%j.out

set -euo pipefail
source "${SLURM_SUBMIT_DIR:-.}/sbatch/cluster_env.sh"
job_banner
activate_env hisdac
cd "$REPO"
export MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mode=${1:-}
[[ $mode == config || $mode == ghs || $mode == breaks ]] || { echo "usage: sbatch/tract_classes_2020.sh config|ghs|breaks [args]"; exit 1; }
shift
echo "== python: $(command -v python)  workers ${SLURM_CPUS_ON_NODE:-1}  mode $mode  args: $*"

python -u src/validation/tract_classes_2020.py "$mode" \
    --config configs/external_grids.yaml \
    --data-root "$DATA_ROOT/raw/external" \
    --cutout-root "$HISDAC_SCRATCH/cutouts" \
    --tract-dir "$DATA_ROOT/processed/tract" \
    --results results/validation/conus \
    --workers "${SLURM_CPUS_ON_NODE:-1}" \
    "$@"

echo "== done $(date -Is)"
