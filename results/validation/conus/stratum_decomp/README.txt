Stratum error decomposition of v5.7 (src/validation/stratum_decomp.py; docs/conus_plan.md "Stratum error
decomposition"; request docs/handoff/stratum_decomp_request.md). DIAGNOSIS ONLY: nothing here is a model or adopted.

Strata = the strata run's (PLURAL_Y area type with its t1 / t2, never refitted, x cell group built / undated /
no_record; 9 strata + none). P[t, s] = v5.7 people of tract t in stratum s, Q[c, s] = of county c (sum_s P = pop_model,
sum_s Q = census, checked). County class g = degurba_2010 of county_type.csv (town_suburb -> intermediate). Tract class
= 2020-DEGURBA density breaks of tract_classes_2020/breaks.csv on the observed density.

variance.csv     e = ln(pop_model / pop_obs) (tracts with both > 0; n_left_out = the others); var_total = between
                 (tract-weighted variance of county means) + within; r2_within = R2 of the county-demeaned e on the
                 county-demeaned stratum shares w = P / pop_model (OLS, reference share dropped: urban built / urban /
                 built); specs strata9 (+ none if it has people), area3, group3, strata9_by_class (per county class).
                 r2_within = share of the within-county log error that a systematic stratum bias explains; the rest
                 is within-stratum order or tract-specific error.
multipliers.csv  m per stratum: est_t = census_c x sum_s m_s P[t, s] / sum_s m_s Q[c, s]; ln m fitted on TRAIN tracts
                 (least squares of ln est - ln obs, bounds -5..5); urban built = 1 (reference), none = 1; a stratum is
                 fitted only if its TRAIN people share >= 0.01 and >= 50 tracts have w >= 0.1,
                 else fixed at 1. national = one set; by_class = one set per county class (TRAIN tracts of the class).
calib_metrics.csv  set test (TEST-county tracts) and train (in-sample): v5.7 / national / by_class by part (strata
                 run parts + tract_<2020 class> + class2010_<g>): MdAPE, median pred / obs, d_* vs v5.7.
known_counties.csv  per year and known county: tracts, median e and urban-tract median pred / obs per method.
tract_strata_<YEAR>.csv.gz  per evaluated tract: county, part, county class, tract class, pop_obs, pop_model, P_<s>.
