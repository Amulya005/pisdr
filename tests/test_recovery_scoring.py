import importlib.util
from pathlib import Path
import os
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pisdr.artifact import ArtifactError
from pisdr.recovery import Offer
from pisdr.recovery_scoring import recommend
from pisdr import api

spec = importlib.util.spec_from_file_location("recovery_model_demo",
    Path(__file__).resolve().parents[1] / "scripts" / "recovery_model.py")
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


def batch():
    return [(Offer("Z",5,2,.9,4,2),demo.booking(321,5,1)),
            (Offer("A",4,3,.8,3,0),demo.booking(321,4,4))]


def run(rows, path):
    return recommend(rows,directory=path,slots=1,budget=4,objective="days")


class ScoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.folder = tmp.name
        demo.fixture(cls.folder)

    def test_api_parity(self):
        with patch.dict(os.environ, PISDR_ARTIFACT_DIR=self.folder), patch.object(api,"_cache",{}):
            result = run(batch(), self.folder)
            for o, row in batch():
                reference = api.predict(api.ShipmentRequest.model_validate(row))
                pred = result["predictions"][o.shipment]
                self.assertAlmostEqual(pred["late_probability"],reference["late_probability"])
                self.assertEqual(pred["prediction_set"],reference["prediction_set"])
            self.assertEqual(result["decision"]["selected"], ("Z",))

    def test_permutation_and_future_fields(self):
        rows = batch()
        expected = run(rows,self.folder)
        rows[0][1]["Late_delivery_risk"] = 1
        rows[0][1]["Days for shipping (real)"] = 10
        self.assertEqual(run(rows[::-1],self.folder),expected)

    def test_no_artifact(self):
        with TemporaryDirectory() as path, self.assertRaises(ArtifactError):
            run(batch(),path)

    def test_mismatched_units(self):
        rows = batch()
        rows[0][1]["Order Item Quantity"] = 4
        with self.assertRaisesRegex(ValueError,"quantities"):
            run(rows,self.folder)

    def test_duplicates(self):
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            run(batch()*2,self.folder)
