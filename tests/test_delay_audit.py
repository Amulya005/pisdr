import unittest
import pandas as pd
from pisdr.delay_audit import orders,compare,KEY,ACTUAL,PLAN


class DelayTests(unittest.TestCase):
    def sample(self):
        return pd.DataFrame({KEY:[1,1,2,3],"order_date":pd.to_datetime(["2017-01-01"]*3+["2017-01-02"]),
                             PLAN:[1,1,2,2],ACTUAL:[5,5,3,6],
                             "Delivery Status":["Late delivery"]*3+["Shipping canceled"]})

    def test_line_count(self):
        x=orders(self.sample(),[.1,.3,.7,.9])
        self.assertEqual(len(x),3)
        self.assertAlmostEqual(x.risk.iloc[0],.2)
        self.assertEqual(list(x.excess),[4,1,0])

    def test_conflict(self):
        f=self.sample()
        f.loc[0,ACTUAL]=6
        with self.assertRaises(ValueError):
            orders(f,[.1]*4)

    def test_equal_capacity(self):
        x=orders(self.sample(),[.1,.3,.7,.9])
        r=compare(x.assign(**{KEY:x[KEY]+10}),x)
        self.assertEqual({a["selected"] for a in r.values()},{2})
        self.assertEqual(r["risk"]["days"],1)
        self.assertEqual(r["oracle"]["mean"],2)
        self.assertEqual(r["risk"]["cancelled"],1)

    def test_overlap(self):
        x=orders(self.sample(),[.2]*4)
        with self.assertRaises(ValueError):
            compare(x,x)
