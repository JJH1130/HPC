"""County PLURAL per census year and the accuracy of a version by county class (urban / peri_urban / rural).

Why (Stefan meeting 2026-12-08, point 3): past tracts sit mostly in cities, so past tract accuracy is city accuracy.
County-model accuracy (every county, every year) and tract accuracy are reported side by side per county class to see
where accuracy falls going back in time. Report use only: PLURAL holds place population, related to the target.

County PLURAL (as Uhl et al. 2023, Landscape and Urban Planning 236, 104762, section 3.3: "average place value per
county"): the simple mean of the place-level PLURAL-1 index over the places of the county with population > 0 in that
year, from `place_level_remoteness_all_scaled_across_years.csv` (scaled across all years, so comparable over time).
Weighting scheme metro-centric by default (the most robust scheme in the paper's sensitivity analysis). PLURAL years
1930 ... 2010, 2018; census years 1900 / 1910 / 1920 use 1930, 2020 uses 2018 (column plural_year). Counties of a
year without a place -> rural (no_place = True). Low PLURAL = urban.

Classes: two breaks fixed once in 2010 so that the class shares match the 2010 DEGURBA level 1 county classes of
`county_type.csv` (GHS-POP / GHS-SMOD 2010, the rule of missed_cells.py): t_urban = the smallest 2010 county PLURAL with
share(PLURAL <= t) >= the city share, t_peri the same with the city + town_suburb share (inverted cdf, as
county_type.py). urban PLURAL <= t_urban < peri_urban <= t_peri < rural. Same breaks in every year.

Accuracy per year x class (counties of that year's class):
  county test / cv   MdAPE of exp(y_hat or oof) x area_km2 vs census (as metrics_over_time.py), the version's
                     test_predictions.csv / oof_predictions.csv + county_features.csv
  tract all          MdAPE of the version's tract_errors_<year>.csv (observed > 0), class of the tract's county
Inputs: results/dasymetric/conus/<version>/Y<year>/, results/validation/conus/<version>/tract_errors_<year>.csv,
results/validation/conus/county_type/county_type.csv; grid check against the county `plural` of
results/dasymetric/conus/<grid_version>/Y<year>/county_features.csv (Siqiao's grid, 1940 / 1980 / 2010; Spearman).

Output results/validation/conus/county_plural/: county_plural.csv, breaks.csv, agreement_2010.csv, grid_check.csv,
accuracy_by_class.csv, accuracy_by_class.png.

Usage (local): python src/validation/county_plural.py --places <place_level_remoteness_all_scaled_across_years.csv>
"""
from __future__ import annotations

import argparse
import logging
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLURAL_YEARS = [1930, 1940, 1950, 1960, 1970, 1980, 1990, 2000, 2010, 2018]
CLASSES = ("urban", "peri_urban", "rural")
log = logging.getLogger("county_plural")


def plural_year(census_year: int) -> int:
    if census_year < 1930:
        return 1930
    if census_year == 2020:
        return 2018
    if census_year not in PLURAL_YEARS:
        sys.exit(f"ERROR: no PLURAL year for {census_year}")
    return census_year


def place_county_means(places: pd.DataFrame, scheme: str) -> pd.DataFrame:
    """GISJOIN, plural_year, plural (simple mean over places with population > 0), n_places."""
    gis = "G" + places["county_fips"].str[:2] + "0" + places["county_fips"].str[2:] + "0"
    out = []
    for y in PLURAL_YEARS:
        pop = places[f"placepop_{y}"]
        ix = places[f"plural1_{scheme}_{y}"]
        m = (pop > 0) & ix.notna()
        g = pd.DataFrame({"GISJOIN": gis[m], "x": ix[m]}).groupby("GISJOIN")["x"].agg(["mean", "size"])
        out.append(pd.DataFrame({"GISJOIN": g.index, "plural_year": y, "plural": g["mean"].to_numpy(),
                                 "n_places": g["size"].to_numpy()}))
    return pd.concat(out, ignore_index=True)


def inverted_cdf(values: np.ndarray, share: float) -> float:
    """Smallest value v with share(values <= v) >= share."""
    return float(np.quantile(values, share, method="inverted_cdf"))


def classify(p: np.ndarray, t_urban: float, t_peri: float) -> np.ndarray:
    return np.where(p <= t_urban, "urban", np.where(p <= t_peri, "peri_urban", "rural"))


def mdape(obs: np.ndarray, pred: np.ndarray) -> float:
    pos = obs > 0  # as tract_validate.mdape / metrics_over_time.mdape
    return float(np.median(np.abs(pred[pos] - obs[pos]) / obs[pos]) * 100) if pos.any() else np.nan


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--places", required=True, help="place_level_remoteness_all_scaled_across_years.csv")
    ap.add_argument("--scheme", default="metro_centric",
                    choices=["equal_weights", "metro_centric", "place_centric", "place_and_metro_centric"])
    ap.add_argument("--version", default="Dasy_CONUS_RF_v3_all_nby")
    ap.add_argument("--grid-version", default="Dasy_CONUS_RF_v3_all_nby_plc")
    ap.add_argument("--out", default=os.path.join(ROOT, "results/validation/conus/county_plural"))
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    ddir = os.path.join(ROOT, "results/dasymetric/conus", a.version)
    vdir = os.path.join(ROOT, "results/validation/conus", a.version)
    years = sorted(int(d[1:]) for d in os.listdir(ddir) if d.startswith("Y") and d[1:].isdigit())
    places = pd.read_csv(a.places, dtype={"county_fips": str},
                         usecols=lambda c: c == "county_fips" or c.startswith("placepop_")
                         or c.startswith(f"plural1_{a.scheme}_"))
    if places["county_fips"].str.len().ne(5).any():
        sys.exit("ERROR: county_fips must be 5 digits")
    pm = place_county_means(places, a.scheme)

    # county x census year, counties of the version's county features
    rows = []
    for y in years:
        cf = pd.read_csv(os.path.join(ddir, f"Y{y}", "county_features.csv"))[["GISJOIN", "year", "pop", "area_km2", "y"]]
        py = plural_year(y)
        c = cf.merge(pm[pm["plural_year"] == py].drop(columns="plural_year"), on="GISJOIN", how="left")
        c["plural_year"] = py
        c["no_place"] = c["plural"].isna()
        c["n_places"] = c["n_places"].fillna(0).astype(int)
        rows.append(c)
    cp = pd.concat(rows, ignore_index=True)

    # breaks from the 2010 DEGURBA county shares
    ct = pd.read_csv(os.path.join(ROOT, "results/validation/conus/county_type/county_type.csv"))
    dg = ct.loc[ct["year"] == 2010, ["GISJOIN", "degurba_2010"]].dropna()
    c10 = cp[(cp["year"] == 2010) & ~cp["no_place"]].merge(dg, on="GISJOIN")
    s_city = float((c10["degurba_2010"] == "city").mean())
    s_town = float((c10["degurba_2010"] == "town_suburb").mean())
    t_urban = inverted_cdf(c10["plural"].to_numpy(), s_city)
    t_peri = inverted_cdf(c10["plural"].to_numpy(), s_city + s_town)
    log.info("2010 DEGURBA shares over %d counties: city %.4f, town_suburb %.4f -> t_urban %.4f, t_peri %.4f",
             len(c10), s_city, s_town, t_urban, t_peri)
    cls = classify(cp["plural"].fillna(np.inf).to_numpy(), t_urban, t_peri)
    cp["class"] = np.where(cp["no_place"], "rural", cls)

    os.makedirs(a.out, exist_ok=True)
    cp[["GISJOIN", "year", "plural_year", "plural", "n_places", "no_place", "class"]].to_csv(
        os.path.join(a.out, "county_plural.csv"), index=False, float_format="%.6f")
    pd.DataFrame([{"scheme": a.scheme, "calib_year": 2010, "counties": len(c10), "share_city": s_city,
                   "share_town_suburb": s_town, "t_urban": t_urban, "t_peri": t_peri}]).to_csv(
        os.path.join(a.out, "breaks.csv"), index=False, float_format="%.6f")
    c10 = c10.merge(cp.loc[cp["year"] == 2010, ["GISJOIN", "class"]], on="GISJOIN")
    conf = pd.crosstab(c10["class"], c10["degurba_2010"])
    conf.to_csv(os.path.join(a.out, "agreement_2010.csv"))
    match = {"urban": "city", "peri_urban": "town_suburb", "rural": "rural"}
    agree = float((c10["class"].map(match) == c10["degurba_2010"]).mean())
    log.info("2010 agreement with DEGURBA (urban=city, peri=town_suburb, rural=rural): %.3f\n%s", agree, conf)

    # check against Siqiao's grid county means
    gc = []
    for y in (1940, 1980, 2010):
        f = os.path.join(ROOT, "results/dasymetric/conus", a.grid_version, f"Y{y}", "county_features.csv")
        if not os.path.exists(f):
            continue
        g = pd.read_csv(f)[["GISJOIN", "plural"]].rename(columns={"plural": "grid"})
        m = cp[(cp["year"] == y) & ~cp["no_place"]].merge(g, on="GISJOIN")
        gc.append({"year": y, "counties": len(m), "spearman": float(spearmanr(m["plural"], m["grid"])[0])})
        log.info("grid check %d: Spearman %.3f over %d counties", y, gc[-1]["spearman"], len(m))
    pd.DataFrame(gc).to_csv(os.path.join(a.out, "grid_check.csv"), index=False, float_format="%.4f")

    # accuracy per year x class
    acc = []
    for y in years:
        cy = cp[cp["year"] == y][["GISJOIN", "class", "pop", "area_km2", "y"]]
        for name, fn, col in (("county_test", "test_predictions.csv", "y_hat"), ("county_cv", "oof_predictions.csv", "oof")):
            p = pd.read_csv(os.path.join(ddir, f"Y{y}", fn))[["GISJOIN", "y", col]].merge(
                cy, on="GISJOIN", suffixes=("", "_cf"))
            if not np.allclose(p["y"], p["y_cf"], atol=1e-9):
                sys.exit(f"ERROR: {y} {fn}: y differs from county_features.csv")
            pred = np.exp(p[col].to_numpy()) * p["area_km2"].to_numpy()
            for k in CLASSES + ("all",):
                m = (p["class"] == k).to_numpy() if k != "all" else np.ones(len(p), bool)
                acc.append({"year": y, "level": name, "class": k, "n": int(m.sum()),
                            "mdape": mdape(p["pop"].to_numpy()[m], pred[m]) if m.any() else np.nan})
        tf = os.path.join(vdir, f"tract_errors_{y}.csv")
        if os.path.exists(tf):
            t = pd.read_csv(tf, usecols=["county_gisjoin", "pop_obs", "pop_model"]).merge(
                cy[["GISJOIN", "class"]], left_on="county_gisjoin", right_on="GISJOIN", how="left")
            for k in CLASSES + ("all",):
                m = (t["class"] == k).to_numpy() if k != "all" else np.ones(len(t), bool)
                acc.append({"year": y, "level": "tract", "class": k, "n": int(m.sum()),
                            "n_counties": int(t.loc[m, "county_gisjoin"].nunique()),
                            "mdape": mdape(t["pop_obs"].to_numpy()[m], t["pop_model"].to_numpy()[m]) if m.any()
                            else np.nan})
    acc = pd.DataFrame(acc)
    acc.to_csv(os.path.join(a.out, "accuracy_by_class.csv"), index=False, float_format="%.4f")
    counts = cp.pivot_table(index="year", columns="class", values="GISJOIN", aggfunc="count")
    log.info("counties per class:\n%s", counts)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colors = {"urban": "#c0392b", "peri_urban": "#e69f00", "rural": "#2e7d32", "all": "#444444"}
    fig, axes = plt.subplots(1, 3, figsize=(14, 4), sharey=True)
    for ax, lev, title in zip(axes, ("county_test", "county_cv", "tract"),
                              ("County model, TEST counties", "County model, CV counties", "Tracts (allocated)")):
        for k in CLASSES + ("all",):
            d = acc[(acc["level"] == lev) & (acc["class"] == k) & (acc["n"] > 0)]
            ax.plot(d["year"], d["mdape"], marker="o", ms=3, color=colors[k], lw=2 if k == "all" else 1.4,
                    ls="--" if k == "all" else "-", label=k)
        ax.set_title(title)
        ax.set_xlabel("census year")
    axes[0].set_ylabel("MdAPE (%)")
    axes[2].legend(frameon=False)
    fig.suptitle(f"{a.version}: accuracy by county class (county PLURAL-1 {a.scheme}, breaks from 2010 DEGURBA)")
    fig.tight_layout()
    fig.savefig(os.path.join(a.out, "accuracy_by_class.png"), dpi=150)
    log.info("wrote %s", a.out)


if __name__ == "__main__":
    main()
