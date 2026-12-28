import numpy as np
import pandas as pd

from lucid_ml.categories import category_of
from lucid_ml.location import place_key, state_of
from lucid_ml.metrics import summary
from lucid_ml.model import Baseline, SalaryModel
from lucid_ml.split import assign_sets, near_duplicate_groups


def test_near_duplicates_share_a_group():
    base = [f"word{chr(97 + i % 26)}{chr(97 + i // 26)}" for i in range(200)]
    other = [f"term{chr(97 + i % 26)}{chr(97 + i // 26)}" for i in range(200)]
    df = pd.DataFrame({
        "description": [" ".join(base), " ".join(base[:-4] + ["x"]), " ".join(other), " ".join(reversed(other))],
        "company_name": ["A", "B", "C", "C"], "title": ["cook", "chef", "driver", "driver"]})
    g = near_duplicate_groups(df)
    assert g[0] == g[1] and g[2] == g[3] and g[0] != g[2]


def test_sets_never_share_a_group_and_have_the_right_size():
    groups = np.repeat(np.arange(2000), 3)
    sets = pd.Series(assign_sets(groups))
    assert sets.groupby(groups).nunique().max() == 1
    share = sets.value_counts(normalize=True)
    assert abs(share["train"] - .70) < .01 and abs(share["test"] - .15) < .01


def test_baseline_falls_back_to_overall_median():
    b = Baseline().fit(pd.Series(["Cook", "cook", "CEO"]), np.array([30., 40., 200.]))
    assert b.predict(pd.Series(["COOK", "Pilot"])).tolist() == [35., 40.]


class Fixed:
    def __init__(self, v): self.v = v
    def predict(self, x): return np.full(len(x), self.v)


def test_range_is_ordered_and_calibrated():
    m = SalaryModel(None, [Fixed(1.0), Fixed(0.5), Fixed(0.9)])  # crossed on purpose
    y = np.random.default_rng(0).normal(0.9, 1, 4000)
    x = np.zeros((4000, 1))
    m.calibrate(x, y)
    p = m.predict_log(x)
    assert (np.diff(p, axis=1) >= 0).all()
    assert abs(np.mean((y >= p[:, 0]) & (y <= p[:, 2])) - .8) < .01


def test_locations():
    assert [state_of(x) for x in ("Austin, TX", "New York, United States", "Greater Seattle Area",
            "Austin, Texas Metropolitan Area", "United States", None)] == ["TX", "NY", "WA", "TX", "", ""]
    assert place_key("United States") == "" and place_key("Austin, TX") == "austin tx"


def test_categories_and_metrics():
    assert category_of("Registered Nurse") == "Healthcare" and category_of("Zyx") == "Unclassified"
    s = summary(np.array([100., 200.]), np.array([[90, 110, 120], [90, 110, 120.]]))
    assert s["median_abs_error"] == 50 and s["inside_range"] == .5
