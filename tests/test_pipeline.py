import unittest
import sqlite3
import numpy as np
import pandas as pd
from src.forecast import DATA,OUT,check,frame,features,wape,predict

class ForecastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=pd.read_csv(DATA/'census.csv')
        with sqlite3.connect(':memory:') as cx:
            cls.panel=frame(cx,cls.raw)

    def test_missing_and_duplicate(self):
        check(self.raw)
        for bad in (self.raw.iloc[1:],pd.concat([self.raw,self.raw.iloc[:1]])):
            with self.assertRaises(ValueError):
                check(bad)

    def test_cutoff(self):
        with self.assertRaises(ValueError):
            predict(self.panel,'2024-01-01',self.panel.month.eq('2024-01-01'))

    def test_mutating_future_does_not_change_features(self):
        raw=self.raw.copy()
        raw.loc[raw.month>'2023-10-01','sales_millions']*=3
        with sqlite3.connect(':memory:') as cx:
            other=frame(cx,raw)
        past=self.panel.origin<='2023-10-01'
        pd.testing.assert_frame_equal(features(self.panel)[past],features(other)[past])
        self.assertFalse(other.loc[past,'actual'].equals(self.panel.loc[past,'actual']))

    def test_baseline(self):
        actual=self.raw.set_index(['series','month']).sales_millions
        for r in self.panel.itertuples():
            prev=str(int(r.month[:4])-1)+r.month[4:]
            self.assertEqual(r.seasonal,actual.loc[(r.series,prev)])

    def test_scorecard(self):
        t=pd.read_csv(OUT/'backtest.csv')
        self.assertEqual(len(t),612)
        self.assertEqual(t.groupby(['series','month']).size().min(),3)
        self.assertTrue((t.lower<t.upper).all())
        self.assertFalse(t.duplicated(['month','series','horizon']).any())
        self.assertTrue((t.origin<t.month).all())
        self.assertTrue(np.isclose(wape(t,'forecast'),.0291852722,atol=1e-5))
        self.assertEqual(len(pd.read_csv(OUT/'outlook.csv')),18)

if __name__=='__main__':
    unittest.main()
