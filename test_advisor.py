from advisor import Plan,plan
import unittest
class AdvisorTests(unittest.TestCase):
 def test_budget(self):
  d=plan(Plan(salary=50000,expenses=18000,emi=5000,card_due=4000,savings=8000,cost=12000,bank=30000,reserve=20000,card_limit=50000,outstanding=10000,apr=0))
  self.assertEqual(d['monthly_surplus'],15000);self.assertEqual(d['monthly_after_purchase'],3000);self.assertEqual(d['emi'],1000);self.assertFalse(d['within_unreserved_cash']);self.assertEqual(d['available_credit'],40000)
 def test_interest(self):
  d=plan(Plan(salary=50000,expenses=0,cost=10000,apr=12,months=12));self.assertGreater(d['total_financed_cost'],10000)
