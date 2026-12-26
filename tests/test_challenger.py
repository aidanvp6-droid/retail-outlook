import unittest
import pandas as pd
import numpy as np
from src.forecast import OUT,select_weight,wape,blend

class Challenger(unittest.TestCase):
    def test_validation_selection_and_outputs(self):
        val=pd.read_csv(OUT/'validation.csv')
        test=pd.read_csv(OUT/'backtest.csv')
        future=pd.read_csv(OUT/'outlook.csv')
        weight=select_weight(val)
        self.assertEqual(weight,0.4)
        self.assertLessEqual(val.month.max(),test.origin.min())
        for frame in (val,test,future):
            np.testing.assert_allclose(frame.blend,blend(frame,weight),atol=.000002)
            np.testing.assert_allclose(frame.forecast,frame.ridge)
        self.assertTrue((test.blend_low<test.blend_high).all())
        self.assertEqual(round(wape(test,'blend')*100,2),2.90)
