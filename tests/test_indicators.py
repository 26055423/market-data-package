import json
from pathlib import Path
import unittest

from tools.indicators import outputs_at, select_lines
from tools.reference import read, data

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class Indicators(unittest.TestCase):
 def setUp(self):
  package = read((EXAMPLES / "indicators.json").read_text(encoding="utf8"))
  self.ema, self.ob = package["modules"]["mdp.indicators"]["data"]["items"]
  self.rows = data(package, "market")["series"][0]["rows"]
  self.track = data(package, "recording")

 def test_verified(self):
  self.assertEqual(select_lines(self.ema, self.rows)[0], "original")
  mode, lines = select_lines(self.ema, self.rows, True)
  self.assertEqual(mode, "verified")
  self.assertEqual([line["id"] for line in lines],
                   ["ema12", "ema144", "ema169", "ema576", "ema676"])

 def test_conflict(self):
  self.rows[-1][4] += 1
  self.assertEqual(select_lines(self.ema, self.rows, True), ("mismatch", self.ema["outputs"]))

 def test_no_seed_or_no_algorithm(self):
  del self.ema["initial_state"]
  self.assertEqual(select_lines(self.ema, self.rows, True)[0], "incompatible")
  del self.ema["outputs"]
  self.assertEqual(select_lines(self.ema, self.rows, True), ("unavailable", None))
  self.assertNotIn("definition", self.ob)

 def test_no_output(self):
  del self.ema["outputs"]
  self.assertEqual(select_lines(self.ema, self.rows, True)[0], "unverified")

 def test_repaint_seek(self):
  def seek(ms):
   return outputs_at(self.ob, self.track, ms)
  self.assertEqual(seek(9999), [])
  self.assertEqual(seek(15000)[0]["points"][1][1], 2650.25)
  self.assertEqual(seek(25000), [])
  self.assertEqual(seek(12000), seek(10000))
  self.assertEqual(seek(12000)[0]["points"][1][1], 2650.2)
  self.assertEqual(self.ob["outputs"], [])

 def test_bad_track(self):
  with self.assertRaises(ValueError):
   outputs_at(self.ob, dict(self.track, id="other"), 5000)

 def test_presets(self):
  policy = json.loads((EXAMPLES / "range-policy.json").read_text(encoding="utf8"))
  periods = policy["data"]["periods"]
  self.assertEqual(set(periods), {"M1", "M5", "M15", "M30", "H1", "H4", "D1"})
  self.assertEqual(sum(p["before"] + p["after"] for p in periods.values()), 9600)
