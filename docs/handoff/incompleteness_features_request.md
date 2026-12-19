# Request: HISDAC incompleteness features (A) + census-informed upper bound (B)

Written 2026-12-20 by the design session for the PowerShell Claude (implements). Source: Stefan meeting 2026-12-18 MT,
point 5 (`docs/open_items.md`): nby alone is probably not enough to tell the model how incomplete HISDAC is; find more.
SHAP check done (2026-12-20, tracked files): nby is rank 1-2 of 7-9 features in every v5.7 year (19-28 % of total mean
|SHAP|), Spearman(nby value, its SHAP) 0.94-0.97 in every year; weaker with night lights and in the t070-filtered v5.6
(rank 3-5), i.e. its signal comes mostly from counties with poor records. Part C (poor / good county split) waits for
the A results and is not in this request.

Rules: county CV decides, tracts validate only (user principle). No feature may use census data (population, housing):
those carry the target. B breaks this rule on purpose and is labelled an upper bound everywhere.

## Part A: four HISDAC-only candidate features

All from cutout layers we already have (BUPR / BUI per year, NOBUILT static). Cell value -> county feature by the default
all-cell mean (as every other feature). Names and definitions (cells with a zero denominator -> 0, counted in the log):

| Feature | Cell value | Year dependence | Meaning |
|---|---|---|---|
| `nby_share` | NOBUILT / (BUPR_2020 + NOBUILT) | static (2020 = the series year nearest the ZTRAX collection; ratio_A_nby uses 2015, 2020 also exists - state which, keep one) | share of today's records without a built year: how poorly this place is dated |
| `undated_only` | 1 if BUI_Y = 0 and NOBUILT > 0, else 0 | year Y | cells with records but none dated by Y |
| `bui_missing` | 1 if BUPR_Y > 0 and BUI_Y = 0, else 0 | year Y | dated records without floor area (first check how many such cells exist per year; if ~0 everywhere, report and drop it) |
| `old_share` | BUPR_1940 / BUPR_2020 | static | share of today's dated records built by 1940: old stock, where demolition losses are likely |

Versions (one config each, v5.7 eras of **1910 / 1940 / 1980 / 2010** + the change; v5.7's eras byte for byte otherwise):
`Dasy_CONUS_RF_v3_all_nby_{ns,uo,bm,os}` (+ one feature) and `Dasy_CONUS_RF_v3_all_nby_inc` (+ all kept features).
Same split / folds / search as v5.7. Normal features / train / predict / validate chain.

Comparison script (`src/validation/incompleteness_compare.py`, also runs locally on tracked files): per version and year
county CV RMSE (v5.7's folds), all-TEST county MdAPE / R2, TEST tract MdAPE (all, by the new 2020-DEGURBA tract class
from `results/validation/conus/tract_classes_2020/breaks.csv`, kept / excluded t070, gap counties), median predicted /
observed by tract class, and the SHAP rank / share of the new feature and of nby. v5.7 rows must equal the existing
tracked v5.7 numbers (`v54_nby_*` / `compare_models` outputs), else stop.

Selection rule, fixed now before any result: a candidate is "kept on county CV" if its mean county CV RMSE change over
the four years is <= -1 % and no year is worse by more than +1 %. Tracts are reported next to it, not used to choose;
the user decides after seeing both.

## Part B: census-informed upper bound ("oracle"), clearly labelled

Question it answers: how much of the **county-level** error would go away if the model knew HISDAC's completeness
exactly. Feature `hu_comp` per county and year = (county BUPR_Y / county housing units_Y) / (county BUPR_2020 / county
housing units_2020), a county-constant cell value. Note for the report: a county-constant feature changes the county
prediction, but hardly the split of people inside a county, so it says little about tract errors; tract housing is not
used (it would leak the tract validation data).

Data needed first: county housing units 1940, 1980, 2010, 2020 on our 2010 county polygons. NHGIS county tables
(1940-1960 source tables, 1970-2020 time series A41) are not downloaded. Please (1) list the exact NHGIS tables /
time series and geographic integration the user should request, (2) state how counties whose boundaries changed are
mapped to the 2010 polygons (reuse the `conus_counties.py` rules; counties that cannot be mapped -> left out of B's fit
and TEST, counted), (3) register in `docs/data_sources.md`. If the data step is long, implement A first and stop B
at the data list; say so in the report.

Version `Dasy_CONUS_RF_v3_all_nby_oracle` (v5.7 eras 1940 / 1980 / 2010 + hu_comp), rows in the same comparison
tables with `oracle = True`.

## Code / jobs

- Features in `common.cell_features` (new names; v5.7 and every earlier config byte for byte unchanged: test with
  `git show HEAD`), config check script mode `config` (CONFIG OK: each new config = v5.7 eras + exactly the named change).
- `bash sbatch/submit_conus.sh incomplete` (A: five versions side by side, then compare), `... oracle` (B, after the
  data). Runbook section 37 with every block written out (CLAUDE.md: all blocks in the answer, incl. block 3).
- `kept_years_check.py snapshot` before submitting if any shared file could be touched.
- `conus_plan.md` section "HISDAC incompleteness features (+ oracle)" (design, not run), CLAUDE.md entry.

## Tests (`tests/test_incompleteness.py`)

Cell values by hand for each feature (zero denominators, the year switch of undated_only / bui_missing), county means,
strips = whole window; configs + mutations; default features byte for byte; compare on a synthetic world (metrics,
selection rule by hand, a changed v5.7 row stops); hu_comp by hand, oracle flag in every output row.
