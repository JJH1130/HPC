# Where we stopped (2026-12-08)

County type models read 2026-12-08 (`docs/conus_plan.md` "County type models: result"): separate models worse on
tracts (+4 to +9 pp), six strata ~ nine strata in 2010, +0.24 pp gain in 1980 only. Meeting doc: add section 6, then
report to Stefan.

(2026-12-05)

County type models coded 2026-12-05 (not run): `bash sbatch/submit_conus.sh countytype`, runbook section 35,
`docs/conus_plan.md` "County type models (Stefan point 5, second half)". When the user pushes: read
`results/validation/conus/county_type/` + the ct / ctf results + logs, record a "County type models: result" section,
then report to Stefan.


Meeting doc in progress (Claude Doc "Progress since the Nov 25 meeting", sections 1-5 written: unbuilt-cell shares,
group shares 1980, group shares learned in 2010, strata 2010, strata 2000 / 2020). Next run requested 2026-12-05:
county type models (`docs/handoff/county_type_request.md`, Stefan point 5 second half). Then report to Stefan.

(2026-12-04)

Strata 3 read 2026-12-04 (`docs/conus_plan.md` "Strata 3: result"): NTLV Version2 for every year; the 2010 set =
peri-urban built NTL, rural undated NTL, rural no-record NTLV2 (no PLURAL); same gains as Version1. Next: report to
Stefan (cap results + strata 2 / 3).

(2026-12-03)

Strata 2 read 2026-12-03 (`docs/conus_plan.md` "Strata 2: result"): 2010 search = the strata set (no change); the 2010
rule transferred to 2000 / 2020 gives -1.0 / -1.5 pp TEST tracts, gap counties -19 / -11 pp. Next (user 2026-12-03): NTLV Version2 for every
year, strata redone (`docs/handoff/strata3_ntlv2_request.md`); then report to Stefan (cap results + strata 2 / 3).

(2026-12-02)

Strata run read 2026-12-02 (`docs/conus_plan.md` "Strata: result"): 2010 combined (NTL inside rural uncertain cells) -1.5 pp
TEST tracts, gap counties -16 pp; 1940 / 1980 nothing chosen. Population maps 1900-2020 + GIF / MP4 in
`results/validation/conus/pop_series/`. Next: report to Stefan.

(older notes below)

Running on Alpine (submitted 2026-11-26, 18 jobs, `bash sbatch/submit_conus.sh strata`, runbook section 32): four new 2010
versions (`Dasy_CONUS_RF_v3_all_nby_{ntl,ntlv,pq5ntl,pq5ntlv}` = v5.7 + NTL / NTLV / + PLURAL pq5) features -> train ->
predict -> validate, then `compare_models` and the strata job (PLURAL area type x cell group, v5.7's people per county
stratum, order inside a stratum by another model; scores chosen on TRAIN-county tracts, reported on TEST-county tracts).
Design: `docs/handoff/strata_request.md`, `docs/conus_plan.md` "Strata (PLURAL area type x cell group)".
When the user pushes: read `results/validation/conus/strata/` + the new versions' results + logs, record in
`docs/conus_plan.md`, and give the user a reminder of what was run plus the interpretation (Korean).

Done since the 2026-11-25 meeting (all in `docs/conus_plan.md`): 1980 missed cells; cap allocation 1980 (GHS-POP 1980 =
back-cast, worse); cap transfer (2010 GHS caps ~ v5.7, caps add nothing); unit ratios A + B (v5.7 follows household-size
decline; odd allocated ratios flag error-prone counties); scratch backup to `/projects/jaju1407/data/scratch_backup/hisdac/`.
Next after strata: report to Stefan (cap results + strata).
