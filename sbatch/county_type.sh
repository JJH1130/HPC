#!/bin/bash
# County type models (src/validation/county_type.py; docs/conus_plan.md "County type models (Stefan point 5, second
# half)"; request docs/handoff/county_type_request.md): whole counties classified urban / rural by their county PLURAL
# and modelled separately. No change to v5.7; the strata / strata3 results are read only.
#   classify  county type: DEGURBA level 1 of every 2010 county from GHS-POP 2010 + GHS-SMOD 2010 (the missed_cells
#             rule) -> s = share of city + town_suburb counties -> t = inverted-cdf s quantile of the county PLURAL
#             (Dasy_CONUS_RF_v3_all_nby_plc's county features), the same t for 1940 / 1980 / 2010; guard >= 300 TRAIN
#             counties per type and year, else exit 1 (the chain stops) -> results/validation/conus/county_type/
#             county_type.csv + threshold.csv (tracked). Must run before the new versions' features.
#   strata    six strata (county type x cell group): single swaps from v57, then the coordinate search on TRAIN-county
#             tracts (1940 / 1980: ct, ctf; 2010: + ntl, ntlv2), reported on TEST-county tracts; 2010 also strata3's
#             nine-strata sets recomputed (= strata3/test_metrics.csv, else stop) -> search_path / chosen_by_year /
#             test_metrics CSV + county_type_mdape.png (tracked).
# Inputs: classify = GHS-POP 2010 + GHS-SMOD 2010 in $DATA_ROOT/raw/external, v5.7 pop_2010.tif + Y2010 county
# features, the cutout zones 2010, plc county features 1940 / 1980 / 2010 (scratch), configs/conus_split.csv;
# strata = v5.7 / ct / ctf predictions 1940 / 1980 / 2010 + the strata3 2010 maps (pq5, ntl, ntlv2, pq5ntl, pq5ntlv2),
# cutout zones / BUI / PLURAL, NobuiltYear, tracts_{YEAR}.gpkg, and in git v5.7's tract_errors_{YEAR}.csv,
# results/validation/conus/strata/breaks.csv, strata3/ (chosen_by_year, test_metrics), county_type/.
# Usually submitted by: bash sbatch/submit_conus.sh countytype. Alone (repo root, logs/):
#   sbatch --ntasks=8 sbatch/county_type.sh classify
#   sbatch sbatch/county_type.sh strata
#   bash sbatch/county_type.sh classify --check        # login node: inputs only
#   bash sbatch/county_type.sh strata --check          # login node: inputs + configs (new maps may be missing)
# Resources: classify = one strip pass of missed_cells (GHS-POP only, one year; job of section 28: 8 cores) -> 8 cores,
# 1:30 h; strata = strata3's job (three year passes, 12 cores) with up to seven score maps in 2010 -> 12 cores (45 GB),
# 1:30 h (estimates; COUNTYTYPE_TASKS / COUNTYTYPE_TIME in submit_conus.sh).
#SBATCH --job-name=county_type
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
mode=${1:-}
[[ $mode == classify || $mode == strata ]] || { echo "usage: sbatch/county_type.sh classify|strata [args]"; exit 1; }
shift
echo "== python: $(command -v python)  workers ${SLURM_CPUS_ON_NODE:-1}  mode $mode  args: $*"

python -u src/validation/county_type.py "$mode" \
    --config configs/external_grids.yaml \
    --data-root "$DATA_ROOT/raw/external" \
    --dasym-root "$HISDAC_SCRATCH/dasymetric" \
    --cutout-root "$HISDAC_SCRATCH/cutouts" \
    --tract-dir "$DATA_ROOT/processed/tract" \
    --hisdac-dir "$HISDAC_DIR" \
    --out-dir results/validation/conus/county_type \
    --workers "${SLURM_CPUS_ON_NODE:-1}" \
    "$@"

echo "== done $(date -Is)"
