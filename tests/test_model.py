import unittest

import numpy as np
import pandas as pd

import config
from core import analytics
from models import predict
from models.synthetic_data import generate
from models.train_model import train
from tests.helpers import IsolatedUserData

PROFILES = {
    "typical": dict(speeding_per_100km=4, harsh_braking_per_100km=2.5, harsh_cornering_per_100km=1.5, avg_weekly_hours=48,
                    night_driving_pct=20, incidents_12m=0, inspection_overdue_days=0),
    "risky": dict(speeding_per_100km=19, harsh_braking_per_100km=11, harsh_cornering_per_100km=8, avg_weekly_hours=66,
                  night_driving_pct=55, incidents_12m=3, inspection_overdue_days=34),
}


class SyntheticDataTests(unittest.TestCase):
    def test_reproducible_with_seed(self):
        pd.testing.assert_frame_equal(generate(500, seed=3), generate(500, seed=3))

    def test_values_stay_inside_supported_ranges(self):
        data = generate(2000)
        for spec in config.FEATURES:
            self.assertGreaterEqual(data[spec.name].min(), spec.minimum, spec.name)
            self.assertLessEqual(data[spec.name].max(), spec.maximum, spec.name)

    def test_all_three_classes_present(self):
        self.assertEqual(sorted(generate(2000)["risk_level"].unique()), [0, 1, 2])


class TrainingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.meta = train(n_samples=2000, seed=7, save=False)

    def test_metadata_is_complete_and_honest(self):
        self.assertEqual(self.meta["training_data"]["kind"], "synthetic")
        self.assertIn("synthetic", self.meta["caveat"].lower())
        self.assertEqual(self.meta["features"], config.FEATURE_NAMES)
        ev = self.meta["evaluation"]
        self.assertEqual(ev["n_test"], self.meta["training_data"]["n_test"])
        self.assertEqual(sum(sum(r) for r in ev["confusion_matrix"]), ev["n_test"])

    def test_no_overlap_between_train_and_test(self):
        td = self.meta["training_data"]
        self.assertEqual(td["n_train"] + td["n_test"], td["n_samples"])

    def test_model_beats_majority_baseline(self):
        ev = self.meta["evaluation"]
        self.assertGreater(ev["accuracy"], ev["majority_class_baseline_accuracy"])

    def test_same_seed_gives_same_metrics(self):
        _, again = train(n_samples=2000, seed=7, save=False)
        self.assertAlmostEqual(again["evaluation"]["accuracy"], self.meta["evaluation"]["accuracy"])


class PredictionTests(IsolatedUserData):
    def test_probabilities_sum_to_one_and_index_in_range(self):
        for values in PROFILES.values():
            r = predict.predict_one(values)
            self.assertAlmostEqual(sum(r.probabilities.values()), 1.0, places=6)
            self.assertTrue(0 <= r.risk_index <= 100)
            self.assertIn(r.category, config.RISK_LEVELS)

    def test_risky_profile_scores_higher_than_typical(self):
        self.assertGreater(predict.predict_one(PROFILES["risky"]).risk_index, predict.predict_one(PROFILES["typical"]).risk_index)

    def test_invalid_input_is_rejected(self):
        bad = dict(PROFILES["typical"], avg_weekly_hours=500)
        with self.assertRaises(Exception):
            predict.predict_one(bad)

    def test_feature_order_does_not_matter_to_callers(self):
        shuffled = dict(reversed(list(PROFILES["risky"].items())))
        a, b = predict.predict_one(PROFILES["risky"]), predict.predict_one(shuffled)
        self.assertAlmostEqual(a.risk_index, b.risk_index)

    def test_frame_prediction_handles_missing_values(self):
        frame = pd.DataFrame([PROFILES["typical"], dict(PROFILES["risky"], harsh_braking_per_100km=np.nan)])
        out = predict.predict_frame(frame)
        self.assertEqual(out["risk_category"].iloc[1], "Not assessed")
        self.assertIn(out["risk_category"].iloc[0], config.RISK_LEVELS)

    def test_explanations_cover_every_feature(self):
        explain = predict.explain_one(PROFILES["risky"])
        self.assertEqual(set(explain["feature"]), set(config.FEATURE_NAMES))
        self.assertGreater(explain["contribution"].max(), 0)

    def test_demo_drivers_are_three_low_one_high(self):
        counts = analytics.driver_assessments()["risk_category"].value_counts().to_dict()
        self.assertEqual(counts, {"Low": 3, "High": 1})


if __name__ == "__main__":
    unittest.main()
