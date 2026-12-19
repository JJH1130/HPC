#!/bin/bash
# HISDAC completeness by tract (src/validation/hisdac_completeness.py; docs/conus_plan.md "HISDAC completeness by
# tract"): per evaluated v5.7 tract of 1940-2010, (HISDAC BUPR records / census housing units) relative to the 2010
# ratio on the same cells, by the tract's own density class (urban / peri / rural), next to v5.7's predicted /
# observed population. Inputs: cutout layers/BUPR/<YEAR>_BUPR.tif, $DATA_ROOT/processed/tract/tracts_<YEAR>.gpkg, NHGIS
# extract nhgis0003 (tract housing units), tracked results/validation/conus/Dasy_CONUS_RF_v3_all_nby/tract_errors_*.csv.
# Writes results/validation/conus/hisdac_completeness/ (tracked), or COMP_OUT (env) for another run.
# Options passed through to the script: --years, --ref-year (default 2010 = the run of 2026-12-17 unchanged), --breaks
# <tract_classes_2020 breaks.csv> (adds class_new). The pre-check covers the BUPR layers / tracts of every year asked
# and of the reference year, v5.7's tract_errors files and the breaks file.
# Submit from the repo root (logs/ must exist):
#   sbatch sbatch/hisdac_completeness.sh
#   sbatch sbatch/hisdac_completeness.sh --years 1940 2010     # quick test
#   sbatch --export=ALL,COMP_OUT=results/validation/conus/hisdac_completeness_ref2020 sbatch/hisdac_completeness.sh \
#       --ref-year 2020 --years 1940 1950 1960 1970 1980 1990 2000 2010 2020 \
#       --breaks results/validation/conus/tract_classes_2020/breaks.csv    # reference 2020 (submit_conus.sh tractclass2020)
# Resources: whole CONUS window held in memory (BUPR of two years + tract ids + a few float64 work arrays, ~20 GB);
# 16 cores for the memory, single process; tract rasterization of 8 years, 2 h (estimate; 9 years: COMP_TIME 2:30 h).
#SBATCH --job-name=hisdac_completeness
#SBATCH --partition=acpu
#SBATCH --qos=cpu-normal
# Ascent allocation ucb852_asc1 (450,000 SU), valid until 2027-10-05; see CLAUDE.md.
#SBATCH --account=ucb852_asc1
#SBATCH --nodes=1
#SBATCH --ntasks=16
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x.%j.out

set -euo pipefail
source "${SLURM_SUBMIT_DIR:-.}/sbatch/cluster_env.sh"
job_banner
activate_env hisdac
cd "$REPO"
export MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1

CUTOUT="$HISDAC_SCRATCH/cutouts/conus"
NHGIS="$DATA_ROOT/raw/nhgis/housing_nhgis/nhgis0003_csv"
OUT=${COMP_OUT:-results/validation/conus/hisdac_completeness}
TE=results/validation/conus/Dasy_CONUS_RF_v3_all_nby
# years / reference year / breaks file from the arguments (defaults = the script's: 1940-2010, reference 2010)
years="1940 1950 1960 1970 1980 1990 2000 2010" ref=2010 breaks=""
args=("$@")
i=0
while (( i < ${#args[@]} )); do
    case ${args[i]} in
        --years)
            years=""
            while (( i + 1 < ${#args[@]} )) && [[ ${args[i+1]} != --* ]]; do i=$((i + 1)); years="$years ${args[i]}"; done ;;
        --ref-year) i=$((i + 1)); ref=${args[i]} ;;
        --breaks) i=$((i + 1)); breaks=${args[i]} ;;
    esac
    i=$((i + 1))
done
for y in $years $ref; do
    test -f "$CUTOUT/layers/BUPR/${y}_BUPR.tif" || { echo "ERROR: missing $CUTOUT/layers/BUPR/${y}_BUPR.tif"; exit 1; }
    test -f "$DATA_ROOT/processed/tract/tracts_${y}.gpkg" || { echo "ERROR: missing tracts_${y}.gpkg"; exit 1; }
done
for y in $years; do
    test -f "$TE/tract_errors_${y}.csv" || { echo "ERROR: missing $TE/tract_errors_${y}.csv"; exit 1; }
done
test -f "$NHGIS/nhgis0003_ts_nominal_tract.csv" || { echo "ERROR: missing $NHGIS"; exit 1; }
[[ -z $breaks || -f $breaks ]] || { echo "ERROR: missing $breaks"; exit 1; }
echo "== python: $(command -v python)  years:$years  reference $ref  breaks ${breaks:-none}  out $OUT  args: $*"

python -u src/validation/hisdac_completeness.py \
    --cutout "$CUTOUT" \
    --tract-dir "$DATA_ROOT/processed/tract" \
    --nhgis-dir "$NHGIS" \
    --tract-errors "$TE" \
    --out "$OUT" \
    "$@"

ls -la "$OUT"
echo "== done $(date -Is)"
