import unittest
import numpy as np,pandas as pd
from main import graph,ripple
class Core(unittest.TestCase):
 def setUp(self):
  rng=np.random.default_rng(4); x=rng.normal(0,.01,500); self.r=pd.DataFrame({'A':x,'B':2*x,'C':-x})
 def test_graph(self):
  self.assertEqual(len(graph(self.r,.9)['edges']),3)
 def test_shock(self):
  out=ripple(self.r,'A',-10,5,'sensitivity')['results']; self.assertAlmostEqual(out[0]['response'],-19); self.assertAlmostEqual(out[1]['response'],100/9)
 def test_zero(self):
  self.assertAlmostEqual(ripple(self.r,'A',0,5,'sensitivity')['results'][0]['response'],0)
 def test_var(self):
  rng=np.random.default_rng(5); x=np.zeros((500,2));
  for i in range(1,len(x)): x[i]=np.array([[.6,.1],[.3,.4]])@x[i-1]+rng.normal(0,.01,2)
  out=ripple(pd.DataFrame(x,columns=['A','B']),'A',-10,5,'var'); self.assertEqual(len(out['results'][1]['path']),5)
if __name__=='__main__': unittest.main()
