import unittest
from quant_engine.engine import binomial_forecast,monte_carlo_forecast
from quant_engine.metrics import brier_score,log_loss,calibration_bins
from quant_engine.risk import binary_contract_edge,fractional_kelly

class QuantTests(unittest.TestCase):
 def test_binomial_atm_symmetry(self):
  f=binomial_forecast(spot=100,threshold=100,horizon_years=1/365,drift=0,volatility=.8,steps=100)
  self.assertAlmostEqual(f.probability_above,.5,delta=.04)
 def test_binomial_bounds(self):
  f=binomial_forecast(spot=100,threshold=105,horizon_years=1/365,drift=0,volatility=.8,steps=200)
  self.assertTrue(0<=f.probability_above<=1)
 def test_invalid_tree_probability_rejected(self):
  with self.assertRaises(ValueError): binomial_forecast(spot=100,threshold=100,horizon_years=1,drift=10,volatility=.01,steps=10)
 def test_monte_carlo_reproducible(self):
  a=dict(spot=100,threshold=100,horizon_years=1/365,drift=0,volatility=.8,paths=1000,seed=7)
  self.assertEqual(monte_carlo_forecast(**a),monte_carlo_forecast(**a))
 def test_mc_interval(self):
  f=monte_carlo_forecast(spot=100,threshold=100,horizon_years=1/365,drift=0,volatility=.8,paths=5000)
  self.assertLessEqual(f.ci95_low,f.probability_above); self.assertGreaterEqual(f.ci95_high,f.probability_above)
 def test_edge_costs(self):
  r=binary_contract_edge(.68,.58,.02,.01,.02)
  self.assertAlmostEqual(r["expected_net_value_per_contract"],.05)
 def test_kelly_cap(self):
  r=fractional_kelly(.9,.5,1000,fraction=.25,max_bankroll_fraction=.01)
  self.assertEqual(r["recommended_research_allocation"],10); self.assertFalse(r["execution_enabled"])
 def test_metrics(self):
  self.assertAlmostEqual(brier_score([.8,.2],[1,0]),.04)
  self.assertGreater(log_loss([.8,.2],[1,0]),0)
  self.assertEqual(sum(x["count"] for x in calibration_bins([.8,.2],[1,0])),2)

if __name__=="__main__": unittest.main()
