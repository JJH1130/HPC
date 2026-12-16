"""Checks of src/validation/hisdac_completeness.py on small synthetic grids (no rasters, no tract files).

Run: python tests/test_hisdac_completeness.py
"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "validation"))
import hisdac_completeness as hc  # noqa: E402


def test_reference_by_hand():
    # 2 x 3 grid; reference tracts: k=1 on columns 0-1, k=2 on column 2
    tid_r = np.array([[1, 1, 2], [1, 1, 2]])
    bupr_r = np.array([[2.0, 2.0, 3.0], [0.0, 4.0, 1.0]])   # k1 b = 8, k2 b = 4
    hu = {1: 16.0, 2: 2.0}                                   # r_1 = 0.5, r_2 = 2.0
    r_k = np.array([np.nan, 8 / hu[1], 4 / hu[2]])
    # year-Y tracts: T1 = column 0 and column 2 of row 0; T2 = the rest
    tid_y = np.array([[1, 2, 1], [2, 2, 2]])
    r_ref, cover = hc.reference(tid_y, 3, tid_r, bupr_r, r_k)
    # T1 cells: (0,0) k1 b=2 -> hu 4 ; (0,2) k2 b=3 -> hu 1.5 ; r_ref = 5 / 5.5
    # T2 cells: (0,1) k1 2 -> 4 ; (1,0) k1 0 -> 0 ; (1,1) k1 4 -> 8 ; (1,2) k2 1 -> 0.5 ; r_ref = 7 / 12.5
    assert np.allclose(r_ref, [5 / 5.5, 7 / 12.5])
    assert np.allclose(cover, [1.0, 1.0])


def test_self_reference_is_one():
    rng = np.random.default_rng(1)
    tid = rng.integers(0, 6, size=(20, 20))
    bupr = rng.integers(0, 5, size=(20, 20)).astype(float)
    n = 6
    b = hc.tract_sums(tid, bupr, n)
    hu = rng.integers(1, 50, size=n - 1).astype(float)
    r_k = np.full(n, np.nan)
    ok = b > 0
    r_k[1:][ok] = b[ok] / hu[ok]
    r_ref, cover = hc.reference(tid, n, tid, bupr, r_k)
    r_y = b / hu
    assert np.allclose((r_y / r_ref)[ok], 1.0)
    assert np.allclose(cover[ok], 1.0)


def test_unusable_reference_left_out():
    tid_r = np.array([[1, 2]])
    bupr_r = np.array([[4.0, 6.0]])
    r_k = np.array([np.nan, 2.0, np.nan])          # k2 has no housing count
    r_ref, cover = hc.reference(np.array([[1, 1]]), 2, tid_r, bupr_r, r_k)
    assert np.allclose(r_ref, [2.0]) and np.allclose(cover, [0.4])
    r_ref, cover = hc.reference(np.array([[0, 1]]), 2, tid_r, bupr_r, r_k)
    assert np.isnan(r_ref[0]) and cover[0] == 0.0


def test_density_classes_at_bounds():
    d = np.array([hc.TRACT_URBAN, hc.TRACT_URBAN - 1e-9, hc.TRACT_PERI, hc.TRACT_PERI - 1e-9, 0.0])
    assert list(hc.density_class(d)) == ["urban", "peri_urban", "peri_urban", "rural", "rural"]
    assert abs(hc.TRACT_URBAN - 386.102) < 1e-3 and abs(hc.TRACT_PERI - 193.051) < 1e-3


def test_housing_units_tables():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        pd.DataFrame({"GISJOIN": ["G1", "G2", "G3"], "CA5001": [10, None, 5], "B62001": [11, 7, None],
                      "B61001": [10, 7, 5]}).to_csv(tmp / hc.SOURCE[1960][0], index=False)
        pd.DataFrame({"GISJOIN": ["G1"], "BU1001": [3]}).to_csv(tmp / hc.SOURCE[1940][0], index=False)
        pd.DataFrame({"NHGISCODE": ["a", "b"], "GJOIN1980": ["G9", None], "A41AA1980": ["12", "4"],
                      "GJOIN2010": ["G8", "G7"], "A41AA2010": ["1", "2"]}).to_csv(tmp / hc.TS_FILE, index=False)
        h60 = hc.housing_units(tmp, 1960)
        assert h60.to_dict() == {"G1": 10.0, "G2": 7.0, "G3": 5.0}   # CA5001 first, NBT41 fills G2
        assert hc.housing_units(tmp, 1940).to_dict() == {"G1": 3.0}
        assert hc.housing_units(tmp, 1980).to_dict() == {"G9": 12.0}  # row without a 1980 GISJOIN dropped
        assert hc.housing_units(tmp, 2010).to_dict() == {"G8": 1.0, "G7": 2.0}


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
    print("all passed")
