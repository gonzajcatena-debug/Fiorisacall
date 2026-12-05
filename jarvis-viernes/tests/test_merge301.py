import unittest
from pathlib import Path
from router300 import PAID_PRODUCTION_ENABLED
ROOT=Path(__file__).resolve().parents[1]
class Merge301(unittest.TestCase):
 def test_budget_and_suspend(self):
  s=(ROOT/'nube213.js').read_text()
  for v in ('INTERVALO_REPOSO = 50','INTERVALO_ACTIVO = 25','clearTimeout(timer)','cancelAnimationFrame(frame)','document.hidden || pausado()','f !== ACTUAL[otro]'):self.assertIn(v,s)
 def test_ui_route(self):
  s=(ROOT/'app.js').read_text()
  for v in ('function selectedAgent()',"routed==='viernes'",'core(J,j);core(V,v)',"publish('typing',selectedAgent())"):self.assertIn(v,s)
  self.assertNotIn("if(planMode&&run?.route300_used!=='viernes')",s)
 def test_paid_off(self):self.assertFalse(PAID_PRODUCTION_ENABLED)
