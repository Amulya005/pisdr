import unittest
import pandas as pd
import numpy as np
from pisdr.delay_audit import KEY, PLAN
from pisdr.review_value import paired, selected_sets


class ReviewTests(unittest.TestCase):
    def setUp(self):
        days = pd.date_range("2017-01-01",periods=10,freq="7D").repeat(3)
        self.test = pd.DataFrame({KEY:range(30),PLAN:[1,2,4]*10,"day":days,"order_date":days,
                                  "excess":[4,1,0]*10,"risk":[.1,.99,.3]*10})
        self.train = self.test.copy()
        self.train[KEY] += 30
        self.train.order_date -= pd.Timedelta(days=180)

    def test_paired(self):
        s = selected_sets(self.train,self.test)
        est,ci,n = paired(s["schedule"],s["risk"])
        self.assertEqual(n,10)
        np.testing.assert_allclose(est,[3,1])
        np.testing.assert_allclose(ci,[[3,1],[3,1]])
        self.assertEqual(s["excess"].capped.mean(),3)

    def test_outcome_blind(self):
        a = selected_sets(self.train,self.test)
        b = selected_sets(self.train,self.test.assign(excess=0))
        for key in ("weighted","schedule","schedule3","risk"):
            self.assertEqual(a[key][KEY].tolist(),b[key][KEY].tolist())

    def test_time_check(self):
        with self.assertRaises(ValueError):
            selected_sets(self.test,self.train)

    def test_budget_check(self):
        with self.assertRaises(ValueError):
            s = selected_sets(self.train,self.test)["risk"]
            paired(s,s.iloc[1:])
