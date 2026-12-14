"""Small fixtures exercise timing and allocation without downloading any data."""
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

import study


class CohortTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with duckdb.connect() as con:
            con.execute("""
            CREATE TABLE registrations AS SELECT * FROM (VALUES
                ('A','2013B',1,0,28), ('B','2013B',1,0,35), ('A','2014J',1,0,35),
                ('A','2013B',2,0,27), ('A','2013J',2,27,55),
                ('A','2013B',3,0,56), ('A','2013B',4,0,NULL),
                ('A','2013B',5,NULL,42), ('A','2013B',6,28,40)
            ) r(code_module,code_presentation,id_student,date_registration,date_unregistration);
            CREATE TABLE activity AS SELECT * FROM (VALUES
                ('A','2013B',1,-1,800), ('A','2013B',1,0,2), ('A','2013B',1,27,4),
                ('A','2013B',1,27,6), ('A','2013B',1,28,900), ('B','2013B',1,3,60),
                ('A','2014J',1,7,80), ('A','2013B',4,4,0)
            ) a(code_module,code_presentation,id_student,date,sum_click);
            """)
            cls.rows = con.sql((study.ROOT / "cohort.sql").read_text()).df().set_index("id_student")

    def test_first_eligible_registration(self):
        self.assertEqual(sorted(self.rows.index), [1, 2, 3, 4])
        self.assertEqual(self.rows.loc[1, "code_module"], "A")
        self.assertEqual(self.rows.loc[2, "code_presentation"], "2013J")

    def test_horizon_inclusive(self):
        self.assertEqual(self.rows.event.to_dict(), {1: 1, 2: 1, 3: 0, 4: 0})

    def test_only_in_window_module_activity(self):
        row = self.rows.loc[1]
        self.assertEqual((row.gap, row.clicks, row.active_days, row.recent_clicks), (0, 12, 2, 10))
        self.assertEqual((row.week1, row.week2, row.week3, row.week4), (1, 0, 0, 1))

    def test_keep_inactive(self):
        self.assertEqual(self.rows.loc[4, "gap"], 28)
        self.assertEqual(self.rows.loc[3, "active_days"], 0)

    def test_prediction_inputs(self):
        x = study.features(self.rows.reset_index())
        self.assertEqual(list(x), ["gap", "week1", "week2", "week3", "week4",
                                   "log_clicks", "log_recent"])
        self.assertTrue(np.isfinite(x).all().all())


class RankingTests(unittest.TestCase):
    def test_ties(self):
        self.assertEqual(study.order([3, 3, 5], [2, 0, 1]).tolist(), [2, 1, 0])

    def test_quota_and_order(self):
        test = pd.DataFrame({"code_module": list("ABBCCC")})
        ranks = np.arange(6)[::-1]
        for k in range(7):
            self.assertEqual(study.proportional_list(test, ranks, k).sum(), k)
        self.assertEqual(np.where(study.proportional_list(test, ranks, 4))[0].tolist(), [0, 2, 4, 5])

    def test_reject_changed_data(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.zip"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("studentRegistration.csv", "unexpected")
            with self.assertRaises(ValueError):
                study.verify(path)

    def test_published_totals(self):
        summary = json.loads((study.ROOT / "results/summary.json").read_text())
        test = summary["test"]
        table = pd.read_csv(study.ROOT / "results/capacity.csv")
        self.assertEqual(len(table.drop_duplicates(["pct", "method"])), 90)
        self.assertEqual(len(table), 90)
        self.assertEqual(sum(group["events"] for group in summary["overlap"].values()), test["events"])
        self.assertEqual(sum(group["n"] for group in summary["overlap"].values()), test["n"])
        self.assertEqual(sum(m["proportional"] for m in summary["modules"]), 760)
        for row in table.itertuples():
            self.assertEqual(row.k, study.size(test["n"], row.pct))
            for value in (row.hits, row.proportional_hits):
                self.assertTrue(0 <= value <= min(row.k, test["events"]))
        at_ten = table[table.pct == 10].set_index("method")
        self.assertEqual(at_ten.loc[test["selected"], "proportional_hits"], summary["proportional_hits"])
        self.assertEqual(at_ten.hits.to_dict(), {"recency": 49, "logistic": 51, "boosting": 45})
