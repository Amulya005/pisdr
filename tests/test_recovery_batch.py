import itertools
import random
import unittest
from pisdr.recovery import Offer, plan, evaluate


class RecoveryTests(unittest.TestCase):
    a = Offer("a", 40, 50, .75, 3, 10)
    p = {"a": {"late_probability": .8}}

    def test_partial(self):
        self.assertAlmostEqual(evaluate(self.a,.8)["net"], .8*.75*820/6-50)
        self.assertAlmostEqual(evaluate(self.a,.8)["days"], 1.5)
        self.assertAlmostEqual(evaluate(self.a,.8)["three_plus"], .4)

    def test_expired(self):
        self.assertFalse(plan([Offer("a",40,1,1,5,0)],self.p,slots=1,budget=50)["selected"])

    def test_id_join(self):
        for rows in ([], [self.a,self.a]):
            with self.assertRaises(ValueError):
                plan(rows,self.p,slots=1,budget=50)

    def test_invalid(self):
        for p in (-.1,1.1,True,float("nan")):
            with self.assertRaises(ValueError):
                evaluate(self.a,p)

    def test_limits(self):
        for slots,budget in [(0,50),(1,49)]:
            self.assertIsNone(plan([self.a],self.p,slots=slots,budget=budget)["days_per_selection"])

    def test_no_outcome_leakage(self):
        more = {"a":dict(self.p["a"],actual_delay=5)}
        self.assertEqual(plan([self.a],self.p,slots=1,budget=50),
                         plan([self.a],more,slots=1,budget=50))

    def test_brute_force(self):
        rng = random.Random(927)
        for _ in range(100):
            offers = [Offer(str(i),rng.randint(5,45),rng.randint(1,60),rng.random(),
                            rng.randint(1,5),rng.randint(-1,6)) for i in range(8)]
            pred = {o.shipment:{"late_probability":rng.random()} for o in offers}
            for goal in ("net","days","three_plus"):
                scores = [evaluate(o,pred[o.shipment]["late_probability"])[goal] for o in offers]
                best = max(sum(scores[i] for i in ix) for k in range(4)
                           for ix in itertools.combinations(range(8),k)
                           if sum(offers[i].fee for i in ix)<=70 and all(offers[i].hours_left>0 for i in ix))
                result = plan(offers,pred,slots=3,budget=70,objective=goal)
                self.assertAlmostEqual(best,result["expected_totals"][goal])
                self.assertLessEqual(result["spend"],70)
                self.assertLessEqual(len(result["selected"]),3)

    def test_simulator_parity(self):
        from pisdr.simulator import expected_avertable_cost
        values = expected_avertable_cost(list(range(1,56)))
        for i, value in enumerate(values,1):
            self.assertAlmostEqual(evaluate(Offer("a",i,1,1,6,1),1)["net"]+1,value)
