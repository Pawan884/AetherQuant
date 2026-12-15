import unittest
import numpy as np,pandas as pd
from main import monte_calc,MonteInput
class MonteTests(unittest.TestCase):
 def test_constant(self):
  r=pd.DataFrame({'A':np.zeros(100),'B':np.zeros(100)});q=MonteInput(symbols=['A','B'],simulations=100,horizon=3)
  d=monte_calc(r,q);self.assertEqual(d['metrics']['Expected terminal value'],100000);self.assertEqual(d['metrics']['VaR 95% loss'],0)
 def test_reproducible(self):
  r=pd.DataFrame(np.random.default_rng(1).normal(0,.01,(100,2)),columns=['A','B']);q=MonteInput(symbols=['A','B'],simulations=100,horizon=3,model='gbm');a=monte_calc(r,q);self.assertEqual(a,monte_calc(r,q));self.assertGreaterEqual(a['metrics']['CVaR 95% loss'],a['metrics']['VaR 95% loss'])
