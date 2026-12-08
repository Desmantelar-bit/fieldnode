import json
import unittest

import numpy as np

from ml.features.audio import extract_audio_features
from ml.features.features import FeatureExtractionError
from scripts.ia_offline import _insert_200, _db


class S15T15T16Test(unittest.TestCase):
    def test_offline_adapter_is_idempotent_for_200_readings(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            db = _db(Path(directory) / "state.sqlite3")
            counts = _insert_200(db, "session-test")
            self.assertEqual(counts["persisted"], 200)
            self.assertEqual(counts["after_replay"], 200)
            db.close()

    def test_audio_features_are_numeric_and_do_not_contain_raw_samples(self):
        result = extract_audio_features(np.sin(np.arange(32) * 0.2), 8000)
        self.assertEqual(result["spec_version"], "fieldnode.audio.v1")
        self.assertIn("energy_bands", result)
        self.assertNotIn("samples", result)
        self.assertNotIn("audio", result)

    def test_audio_rejects_non_finite_values_and_short_windows(self):
        with self.assertRaises(FeatureExtractionError):
            extract_audio_features([1, 2, float("nan")], 8000)
        with self.assertRaises(FeatureExtractionError):
            extract_audio_features([1] * 7, 8000)


if __name__ == "__main__":
    unittest.main()
