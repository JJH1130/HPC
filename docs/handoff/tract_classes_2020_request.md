# Request: tract classes from 2020 DEGURBA + HISDAC completeness with 2020 as reference

Written 2026-12-20 by the design session (claude.ai) for the PowerShell Claude, which implements. The design session reads
the results. Source: Stefan meeting 2026-12-18 MT (`docs/open_items.md`, 2026-12-19 meeting row, points 4 and 6).

## Why

1. Tract classes (`src/validation/county_plural.py`, `conus_plan.md` "Accuracy by county class over time"): each tract is
   classed by its own density with fixed Census thresholds (urban >= 1,000 people per sq mi, peri-urban >= 500). In 1910,
   96 % of evaluated tracts come out urban; Stefan finds this too high. Fixed density thresholds are kept for every year,
   but the two thresholds are now set on 2020 data from an independent classification (DEGURBA), the way the strata
   PLURAL breaks were set on 2010 GHS-SMOD shares. Deriving them from "2020 urban tracts" classed by the old thresholds
   would be circular (it returns 1,000 / 500).
2. HISDAC completeness (`src/validation/hisdac_completeness.py`, `conus_plan.md` "HISDAC completeness by tract"): the
   reference year is 2010; Stefan: 2010 records are also incomplete, 2020 is the most complete. Redo with 2020.

Naming: the middle class is called **intermediate** in new outputs (decision 2026-12-19, `open_items.md`); existing
outputs and column names (`peri_urban`) stay unchanged.

## Part A: 2020 tract classes from DEGURBA, density breaks, all years

Unit: 2020 census tract (NHGIS, `tracts_2020.gpkg`), the evaluated set of v5.7 (`tract_errors_2020.csv`, flag ok).

A1. GHS on our grid (job, Alpine). GHS-POP R2023A 2020 (100 m, ESRI:54009) moved to our 250 m cells with population kept,
and the GHS-SMOD R2023A 2020 code of each 250 m cell centre (scheme A per cell, as `degurba_boxes.smod_on_cells` /
`missed_cells`), over the whole CONUS window in strips. Reuse `missed_cells` strip machinery (`product_rows`,
`cell_classes`, `to_grid`) rather than new code where possible.

A2. Per 2020 tract (cells by centre, `tract_validate.read_tracts` / `tract_ids`): GHS people in total, on urban-centre
cells (SMOD 30) and on rural cells (11-13). DEGURBA level 1 rule as `missed_cells.county_class` (urban if >= 50 % on
urban-centre cells; else rural if >= 50 % on rural cells; else intermediate; no GHS people -> `no_ghs`, left out and
counted). This is our adaptation of DEGURBA stage 2 to tracts (stated in the docstring).

A3. Breaks (local part, tracked files only): density of each evaluated 2020 tract = pop_obs / (n_cells x 0.0625 km2), as
county_plural. Two breaks by quantile matching to the A2 class shares: t_urban = inverted-cdf quantile of density at
(1 - urban share), t_rural = at the rural share (urban if dens >= t_urban, intermediate if >= t_rural, else rural). Write
the breaks in people per km2 and per sq mi next to the Census 1,000 / 500, and the 3 x 3 agreement of A2 classes vs
density classes in 2020 (and vs the old Census thresholds).

A4. Apply the two breaks to every year 1910-2020 (tracts of each year, v5.7 `tract_errors_<Y>.csv`, flag ok):
- tract counts per class and year (new vs old classes side by side);
- per class and year: tract MdAPE, median predicted / observed (as county_plural `accuracy_by_class.csv`);
- the same on the fixed county sets of `metrics_over_time.py` (counties tracted in every year from 1910 / 1920 / 1940 /
  1960; reuse its definition), to separate the threshold effect from the sample effect (1910 tracts are 10 big-city
  counties).

Sanity checks before any conclusion (CLAUDE.md "분석 설명 방식"), written to the log and a small CSV: class of 2020 tracts
in known places (New York County 36061 -> urban; DuPage 17043 mostly urban / intermediate; a rural county, e.g. a Great
Plains county -> rural), share of 2020 population per A2 class, breaks vs Census thresholds.

Outputs -> `results/validation/conus/tract_classes_2020/`: `tract_degurba_2020.csv` (per tract: GHS total / urban-centre /
rural people, shares, class), `breaks.csv`, `agreement_2020.csv`, `tract_classes.csv.gz` (year, GISJOIN, dens, class_old,
class_new), `class_counts.csv`, `accuracy_by_class.csv` (all tracts and each fixed set), `accuracy_by_class.png`,
`sanity_2020.csv`.

## Part B: HISDAC completeness with reference year 2020

- `hisdac_completeness.py`: option `--ref-year` (default 2010 = byte for byte the current outputs; test with `git show`
  of the current file) and `--breaks <breaks.csv>` (adds `class_new` from Part A next to the current class).
- Run with `--ref-year 2020`, years 1940 1950 1960 1970 1980 1990 2000 2010 2020; check: rel = 1 for every 2020 tract,
  else stop. Output folder `results/validation/conus/hisdac_completeness_ref2020/` (the 2010-reference results stay).
- summary by both class columns; same figure.
- Inputs exist: BUPR 2020 in the cutout (`layers/BUPR/2020_BUPR.tif`), NHGIS nhgis0003 time series A41AA2020,
  `tracts_2020.gpkg`, v5.7 `tract_errors_2020.csv`. Check them in the sbatch pre-check.

## Data

GHS-POP 2020 and GHS-SMOD 2020 (R2023A, same products as the 1980 / 2010 files) are not downloaded yet:
- register in `docs/data_sources.md` first (row + Details: citation, URL, file names) - CLAUDE.md rule;
- download on the login node with `sbatch/external_download.sh` (a new PRODUCTS key such as `ghs_2020`, or 2020 added to
  the download list) **without changing any earlier output**: `configs/external_grids.yaml` product `years:` lists drive
  other steps (external_compare evaluate, city maps); do not add 2020 there if that would make those steps run for 2020.
  Prefer explicit paths in a new `tract_classes_2020:` block.

## Code / jobs

- New `src/validation/tract_classes_2020.py` with modes `ghs` (A1-A2, job), `breaks` (A3-A4, local, tracked files),
  `config` (login-node pre-check of inputs).
- `sbatch/tract_classes_2020.sh` (A1-A2; resources as `missed_cells.sh`), `sbatch/hisdac_completeness.sh` passes
  `--ref-year` / `--breaks` / output folder through (default unchanged).
- `bash sbatch/submit_conus.sh tractclass2020`: ghs job -> (afterok) completeness ref 2020 job. The breaks step runs
  locally after the ghs results are pulled, then the completeness job can be rerun with `--breaks`, or: run breaks
  inside the chain right after ghs (it only needs tracked files + the ghs CSV) - implementer's choice, documented.
- Runbook section 36, `conus_plan.md` section "Tract classes from 2020 DEGURBA + completeness ref 2020" (design, not
  run), CLAUDE.md entry.

## Tests (`tests/test_tract_classes_2020.py`, plain script)

- tract GHS sums on a synthetic grid = brute force; mass kept on the move to 250 m; strips = one strip;
- DEGURBA tract rule at the 50 % bounds (by hand), `no_ghs`;
- quantile breaks with ties by hand; classes from breaks; agreement table by hand;
- fixed county sets = `metrics_over_time` definition; accuracy table by hand on a small table;
- completeness: `--ref-year 2020` gives rel = 1 in 2020 on the synthetic world; default (2010) output byte for byte equal
  to the current code (`git show HEAD:src/validation/hisdac_completeness.py` run on the same world); `--breaks` adds the
  column only.

## Not in scope

No retraining, no change to v5.7 or strata outputs; county classes unchanged.
