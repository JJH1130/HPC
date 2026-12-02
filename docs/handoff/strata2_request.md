git pull 받고 아래를 해줘. 사용자에게 하는 보고는 한국어로. 배경: docs/conus_plan.md "Strata: result" (2010: three strata swapped,
TEST tracts 25.3 -> 23.8 %, gap counties 44.2 -> 28.4 %; 1940 / 1980 nothing chosen) + open_items "Strata follow-ups". Two steps,
one submit. No change to v5.7; statistics (bootstrap, role swap) stay deferred.

[1. 2010: coordinate search over the 9 strata (extend src/validation/strata.py, e.g. command `search`)]
- Start = the chosen set of the strata run (peri_urban built -> ntl, rural undated -> ntl, rural no_record -> pq5ntlv, else v57);
  first reproduce its combined TEST numbers (test_metrics.csv, else stop).
- Pass: strata in a fixed order (urban built, urban undated, urban no_record, peri_urban ..., rural ...); for the stratum, try all 6
  scores with the other 8 strata at their CURRENT choice; switch to the best if it beats the current by more than 0.1 pp TRAIN MdAPE
  (same tolerance code as the strata run), else keep. Repeat passes until one pass changes nothing (max 5; log every pass).
- Report: the path (pass, stratum, old -> new, TRAIN MdAPE), the final set, TEST metrics of the final set next to v5.7 and the start
  set (same parts as test_metrics.csv). No TEST tract used for any choice (test: changing TEST observations leaves the path).

[2. 2000 and 2020]
- Data check first (no guessing; say what you find):
  - NTLV: our download is Chen et al. Version1 = 2000-2018. For 2020 look on Dataverse (doi:10.7910/DVN/YGIVCD) for a later version
    that covers 2020; if there is one, register it in docs/data_sources.md, download (ntlv_download.sh with a version option, md5),
    check with ntlv_check.py. If none: use 2018 as the 2020 layer, labelled `NTLV_2018_for_2020` in logs / tables.
  - NTL (DMSP) has no 2020 (ends 2013): 2020 has no ntl candidate.
  - Cutout: add NTL / NTLV years as needed (`grid_cutout.sh --layers NTL NTLV` with the new years in configs/conus_study_area.yaml;
    2000 / 2010 cut files must stay byte for byte).
- New era rows (`--years`, the existing 2010 era byte for byte, kept_years_check as in v57all):
  - Dasy_CONUS_RF_v3_all_nby_ntl:  + Y2000 (v5.7's Y2000 era + ntl)
  - Dasy_CONUS_RF_v3_all_nby_ntlv: + Y2000, + Y2020 (v5.7's era + ntlv)
  - no PLURAL versions (no PLURAL grid for 2000 / 2020).
- Area type for 2000 and 2020 = PLURAL 2010 with the same t1 / t2 (no grid for those years; log it).
- (a) Rule transfer (main result): apply the FINAL 2010 set of step 1 by feature: v57 -> v57; ntl -> ntl (2020: ntlv); ntlv -> ntlv;
  pq5 -> v57; pq5ntl -> ntl (2020: ntlv); pq5ntlv -> ntlv. No 2000 / 2020 tract used for anything but the report.
- (b) Per-year selection (comparison): the strata rule (single swaps from v57, TRAIN tracts, > 0.1 pp) and then the coordinate search of
  step 1, with that year's candidates (2000: v57, ntl, ntlv; 2020: v57, ntlv).
- Report on TEST-county tracts of each year: v5.7, (a), (b), and the full + ntl / + ntlv models; same parts as test_metrics.csv
  (incl. gap / excluded t070 / dens_* / county class / tract area type).
- Checks as the strata run: v57 everywhere = v5.7 cells and tract file of the year; county sums = census; else stop.

[Outputs] results/validation/conus/strata2/: search_path.csv, final_set.csv, transfer_rules.csv, chosen_by_year.csv, test_metrics.csv
(year x method x part), strata2_mdape.png; the new eras' usual result files; compare_models rows for 2000 / 2020 (v5.7 + the new eras).

[Common]
- Reuse strata.py / cap_allocation code; sbatch / submit mode `strata2` (pre-check: NTL / NTLV years in the cutout, PLURAL 2010, the
  new eras' configs (2010 unchanged), v5.7 tract files 2000 / 2010 / 2020). Local tests: coordinate search by hand on a small world
  (stops when nothing changes, max passes, TRAIN only), rule mapping table, kept years, PLURAL 2010 used for 2000 / 2020.
- docs/conus_plan.md section "Strata 2 (search + 2000 / 2020)", runbook section 33, CLAUDE.md, open_items, data_sources.
- Alpine commands: (0) NTLV download if a new version exists (login node), (1) pre-check + submit, (2) logs + results commit; success
  line per block. Numbers only.
