import unittest
from pathlib import Path
import pandas as pd
import numpy as np
from fibergrowth.model import analyze, rank

class TestModel(unittest.TestCase):
    def setUp(self):
        self.demo=pd.read_csv(Path(__file__).resolve().parents[1]/"data/demo_kecamatan.csv")
    def test_deterministic_and_numeric_ranking(self):
        a=analyze(self.demo,True);b=analyze(self.demo,True)
        pd.testing.assert_series_equal(a.cells.cluster_id,b.cells.cluster_id)
        r=rank(a.cells)
        self.assertTrue(r.rank_score.is_monotonic_decreasing)
        self.assertEqual(r.iloc[0]["rank"],1)
        self.assertEqual(r.iloc[0].priority,"Prioritas survei")
    def test_missing_excluded(self):
        self.demo.loc[0,"jumlah_kk"]=np.nan
        result=rank(analyze(self.demo,True).cells)
        self.assertTrue(pd.isna(result.loc[0,"rank"]))
        self.assertTrue(pd.isna(result.loc[0,"cluster_id"]))
    def test_small_and_homogeneous(self):
        with self.assertRaises(ValueError): analyze(self.demo.iloc[:2],True)
        for col in ("kepadatan_penduduk","jumlah_kk","jumlah_bts"):
            self.demo[col]=1
        with self.assertRaises(ValueError): analyze(self.demo,True)
    def test_network_changes_order_and_radius(self):
        cells=analyze(self.demo,True).cells
        baseline=rank(cells)
        d=pd.Series(100.,index=cells.index)
        d.loc[baseline.index[0]]=3500
        ranked=rank(cells,d,3000,.7)
        self.assertNotEqual(ranked.index[0],baseline.index[0])
        self.assertTrue(pd.isna(ranked.loc[baseline.index[0],"rank"]))
        self.assertEqual(ranked.loc[baseline.index[0],"priority"],"di luar radius")
    def test_h3_data_quality(self):
        df=pd.DataFrame(dict(h3_id=['a','b','c','d'],lat=[-7]*4,lon=[110]*4,
            population_density=[100,200,300,400],building_density=[10,12,100,200],
            road_density=[.5,3,4,7],population_est=[100,200,300,400],
            building_count_est=[10,12,100,200],coverage_ratio=[1,1,1,.3],data_quality=['ok','ok','ok','low']))
        r=rank(analyze(df).cells)
        self.assertTrue(pd.isna(r.loc[3,"rank"]))
        self.assertEqual(r.rank_score.notna().sum(),3)
    def test_no_network_does_not_invent_distance(self):
        r=rank(analyze(self.demo,True).cells)
        self.assertTrue(r.distance_m.isna().all())
        pd.testing.assert_series_equal(r.rank_score,r.market_score,check_names=False)
if __name__=="__main__": unittest.main()
