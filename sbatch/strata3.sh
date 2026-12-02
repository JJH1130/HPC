#!/bin/bash
# Strata 3 (src/validation/strata.py strata3 / twin; docs/conus_plan.md "Strata 3 (NTLV Version2 for every year)";
# request docs/handoff/strata3_ntlv2_request.md): NTLV Version2 in every year (feature ntlv2), the strata selection
# and transfer of Strata 2 done again. No change to v5.7; the Strata / Strata 2 results are read only.
#   strata3  2010 chosen from scratch (single swaps from v57, then the coordinate search; TRAIN-county tracts, > 0.1 pp),
#            2000 / 2020 (a) transfer of the final 2010 set by feature, (b) per-year selection; the strata2 sets
#            recomputed with its score maps (s2_* rows, = strata2/test_metrics.csv, else stop); TEST-county tracts.
#            Writes results/validation/conus/strata3/ (5 tables + 1 PNG, tracked).
#   twin --step features|models   Dasy_CONUS_RF_v3_all_nby_ntlv2 Y2020 against Dasy_CONUS_RF_v3_all_nby_ntlv Y2020
#            (same layer values): features = county_features.csv equal after the rename (else exit 1, the chain
#            stops); models = sha256 of both model files, fitted models / predictions / pop_2020.tif compared ->
#            SAME MODEL or MODEL DIFFERS (training not deterministic), results/validation/conus/strata3/twin_2020.csv.
# Inputs (strata3): v5.7 predictions 2000 / 2010 / 2020, the score maps (2010: pq5, ntl, ntlv2, pq5ntl, pq5ntlv2 + the
# strata2 maps ntlv, pq5ntlv; 2000: ntl, ntlv2 + ntlv; 2020: ntlv2 + ntlv), cutout zones / BUI of the three years +
# PLURAL 2010, NobuiltYear, tracts_{YEAR}.gpkg, and in git v5.7's tract_errors_{YEAR}.csv, results/validation/conus/
# strata/ (breaks, strata_cells, chosen, test_metrics), strata2/ (chosen_by_year, test_metrics), configs/conus_split.csv,
# excluded_counties_t070.csv, county_missed_1980.csv.
# Usually submitted by: bash sbatch/submit_conus.sh strata3. Alone (repo root, logs/):
#   sbatch sbatch/strata3.sh strata3
#   bash sbatch/strata3.sh strata3 --check            # login node: inputs + the configs (new maps may be missing)
#   sbatch --ntasks=4 --time=00:30:00 sbatch/strata3.sh twin --step features
# Resources: strata3 = strata2 (job 36706954: three year passes + the search) with two more score maps per year:
# 12 cores (45 GB), 1:30 h (estimate); twin: 4 cores, 30 min (two models, two pop_2020.tif in strips).
#SBATCH --job-name=strata3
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
[[ $mode == strata3 || $mode == twin ]] || { echo "usage: sbatch/strata3.sh strata3|twin [args]"; exit 1; }
shift
echo "== python: $(command -v python)  workers ${SLURM_CPUS_ON_NODE:-1}  mode $mode  args: $*"

python -u src/validation/strata.py "$mode" \
    --config configs/external_grids.yaml \
    --dasym-root "$HISDAC_SCRATCH/dasymetric" \
    --cutout-root "$HISDAC_SCRATCH/cutouts" \
    --tract-dir "$DATA_ROOT/processed/tract" \
    --hisdac-dir "$HISDAC_DIR" \
    --out-dir results/validation/conus/strata3 \
    --workers "${SLURM_CPUS_ON_NODE:-1}" \
    "$@"

echo "== done $(date -Is)"
