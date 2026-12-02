git pull 받고 아래를 해줘. 사용자에게 하는 보고는 한국어로. 배경: docs/conus_plan.md "Strata 2: result". 2000 / 2010은 NTLV
Version1 (Chen et al. 2021), 2020은 Version2 (Chen et al. 2026)라서 연도마다 제품 버전이 다르다. 사용자 결정 (2026-12-03):
**NTLV를 Version2로 통일** (2000 / 2010 / 2020 모두 Version2), 그리고 strata 선택과 연도 이전을 다시 한다. Version1 결과(strata,
strata2, `Dasy_CONUS_RF_v3_all_nby_ntlv` / `_pq5ntlv`)는 기록으로 그대로 두고 덮어쓰지 않는다. v5.7은 바꾸지 않는다.

[1. Data]
- Dataverse doi:10.7910/DVN/YGIVCD에서 Version2 2000 / 2010 파일을 확인 (file id, size, md5; 확인한 대로 적고 추측하지 않는다).
  `VERSION=2 YEARS="2000 2010" bash sbatch/ntlv_download.sh` (login node) -> `$DATA_ROOT/raw/ntl/viirs_like/v2/{YEAR}/`.
  docs/data_sources.md의 Version2 행에 2000 / 2010 추가. ntlv_check.py로 세 해 확인.
- New cutout layer `NTLV2` (path v2/{YEAR}/*.tif, years [2000, 2010, 2020], NTLV와 같은 resampling / dtype / nodata_to: 0).
  The existing `NTLV` layer files (2000 / 2010 Version1, 2020 Version2) stay byte for byte (`kept_years_check.py --files`).
- Check: NTLV2 2020 cut file = NTLV 2020 cut file (same source tif), else stop. ntl_qa.py `--layer NTLV NTLV2` side by side
  (2000 / 2010: Version1 vs Version2 values on our cells, logged only: correlation, totals, lit share of BUI = 0 cells).

[2. New versions (feature `ntlv2`, = ntlv with layer NTLV2)]
- `Dasy_CONUS_RF_v3_all_nby_ntlv2`: v5.7's eras Y2000 / Y2010 / Y2020 + ntlv2.
- `Dasy_CONUS_RF_v3_all_nby_pq5ntlv2`: v5.7's era Y2010 + plural (pq5 block) + ntlv2 (as `_pq5ntlv`).
- Normal features / train / predict / validate chain (gap counties from v5.6, as before), then compare_models for
  2000 / 2010 / 2020 (v5.7, + ntl, + ntlv (V1 2000 / 2010, V2 2020), + ntlv2, + pq5ntlv2 2010; ranks of ntlv / ntlv2).
- Check: `_ntlv2` Y2020 county features = `_ntlv` Y2020 county features (same layer values; only the column name differs),
  else stop. Its model / predictions may differ only if training is not deterministic: say which (same seed should give
  the same model; log sha256 of both).

[3. Strata 3 (strata.py, new block `strata3:` in configs/external_grids.yaml, output results/validation/conus/strata3/)]
- Same breaks (strata/breaks.csv), same 9 strata, same rules and tolerance (0.1 pp TRAIN MdAPE), same checks
  (v57 everywhere = v5.7 cells + tract file, county sums = census, county x stratum sums = v5.7).
- 2010 candidates: v57, pq5, ntl, ntlv2, pq5ntl, pq5ntlv2 (= the strata run with ntlv -> ntlv2).
  Selection from scratch, fixed before results: single swaps from v57 (the strata rule), then the coordinate search of
  strata2 (max 5 passes). Also report the strata2 2010 set (Version1) as a reference row (no selection from it).
- 2000 / 2020: (a) transfer of the final 2010 set by feature: v57 -> v57, ntl -> ntl (2020: ntlv2), ntlv2 -> ntlv2,
  pq5 -> v57, pq5ntl -> ntl (2020: ntlv2), pq5ntlv2 -> ntlv2; (b) per-year selection (single swaps + search), candidates
  2000: v57, ntl, ntlv2; 2020: v57, ntlv2. Area type from PLURAL 2010 as strata2.
- Report on TEST-county tracts, every part of strata2's test_metrics.csv: per year v5.7, the Version1 strata2 rows
  (read from strata2/test_metrics.csv; for 2010 / 2000 recomputed and checked equal, else stop), the new (a) / (b), and
  the full models (+ ntl, + ntlv2, + pq5ntlv2). One figure as strata2_mdape.png with the V1 rows next to the V2 rows.
- Outputs as strata2 (search_path / final_set / transfer_rules / chosen_by_year / test_metrics CSV, png,
  model_comparison_2000_2020.csv -> model_comparison_ntlv2.csv) + `ntlv_v1_v2.csv` (the logged comparison of step 1).

[Common]
- Reuse strata.py / strata2 code (search, transfer, checks); sbatch / submit mode `strata3` (pre-check: NTLV2 cut files /
  sources, the new configs = v5.7 eras + one addition, strata / strata2 result files present, kept-years snapshot).
- Local tests: ntlv2 configs + mutations; NTLV2 2020 = NTLV 2020 check; strata3 on the strata test world (fresh selection,
  V1 reference rows read and checked, transfer mapping with ntlv2, a changed strata2 number stops).
- docs/conus_plan.md section "Strata 3 (NTLV Version2 for every year)", runbook section 34, CLAUDE.md, open_items,
  data_sources.
- Alpine commands: (0) Version2 2000 / 2010 download (login node), (1) pre-check + submit, (2) progress, (3) logs +
  results commit; success line per block. Numbers only.
