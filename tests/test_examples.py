"""Executable examples for the draft, using only local synthetic data."""
import json
from pathlib import Path
import re
import unittest

from tools.reference import VERSION, active_notes, add_period, data, read, state_at

ROOT = Path(__file__).resolve().parents[1]


def load(name):
 return read((ROOT / "examples" / f"lesson-{name}.json").read_text(encoding="utf8"))


class Examples(unittest.TestCase):
 def setUp(self):
  self.a = load("a")
  self.b = load("b")
  self.feed = data(self.b, "market")
  self.m15 = self.feed["series"][-1]

 def enrich(self, package):
  return add_period(package, self.feed, self.m15, "lesson-b", self.b["created_ms"])

 def test_envelope_fields_match_schema(self):
  schema = json.loads((ROOT / "schemas/core.schema.json").read_text(encoding="utf8"))
  self.assertEqual(schema["properties"]["core_version"]["const"], VERSION)
  modules = schema["properties"]["modules"]
  for package in (self.a, self.b):
   self.assertTrue(set(schema["required"]) <= package.keys())
   self.assertNotIn(package["revision_id"], package["parents"])
   for key, module in package["modules"].items():
    self.assertRegex(key, modules["propertyNames"]["pattern"])
    contract = modules["additionalProperties"]
    self.assertTrue(set(contract["required"]) <= module.keys())
    self.assertRegex(module["version"], contract["properties"]["version"]["pattern"])
    self.assertIs(type(module["required"]), bool)
    self.assertIsInstance(module["data"], dict)

 def test_add_m15_offline_roundtrip(self):
  derived = self.enrich(self.a)
  self.assertEqual(self.a, load("a"))
  self.assertEqual(read(json.dumps(derived)), self.b)
  self.assertEqual(self.enrich(derived), derived)
  for package, count in ((self.a, 73), (derived, 77)):
   self.assertEqual(sum(len(s["rows"]) for s in data(package, "market")["series"]), count)

 def test_candles_in_synthetic_hour(self):
  series = self.feed["series"]
  minutes = series[0]["rows"]
  for block in series:
   period = {"M1": 1, "M5": 5, "M15": 15, "H1": 60}[block["tf"]] * 60000
   start, end = block["range_ms"]
   self.assertEqual([r[0] for r in block["rows"]], list(range(start, end, period)))
   for t, first, high, low, last, volume in block["rows"]:
    group = [r for r in minutes if t <= r[0] < t + period]
    self.assertEqual((first, last), (group[0][1], group[-1][4]))
    self.assertEqual((high, low), (max(r[2] for r in group), min(r[3] for r in group)))
    self.assertEqual(volume, sum(r[5] for r in group))

 def test_conflicting_prices_and_foreign_source(self):
  with self.assertRaises(ValueError):
   add_period(self.a, {**self.feed, "source": "other"}, self.m15, "x", 1)
  conflict = {**self.m15, "rows": []}
  with self.assertRaises(ValueError):
   add_period(self.b, self.feed, conflict, "x", 1)

 def test_unknown_optional_values_survive(self):
  def extension(package):
   return json.dumps(package["modules"]["org.example.lesson"], sort_keys=True)
  self.assertEqual(extension(self.a), extension(read(json.dumps(self.enrich(self.a)))))

 def test_unknown_required_fails_closed(self):
  self.a["modules"]["org.example.lesson"]["required"] = True
  with self.assertRaisesRegex(ValueError, "unsupported required"):
   read(json.dumps(self.a))

 def test_duplicate_keys_rejected(self):
  with self.assertRaisesRegex(ValueError, "duplicate key"):
   read('{"format":"MDP","format":"MDP"}')

 def test_market_only(self):
  self.a["modules"] = {"mdp.market": self.a["modules"]["mdp.market"]}
  restored = self.enrich(read(json.dumps(self.a)))
  self.assertEqual(list(restored["modules"]), ["mdp.market"])

 def test_double_clock_and_seek(self):
  earlier = state_at(self.b, 25000)
  later = state_at(self.b, 50000)
  self.assertEqual(list(earlier[1]), ["line", "support"])
  self.assertEqual(list(later[1]), ["line", "support", "ob", "plan", "entry"])
  self.assertEqual(later[0] - earlier[0], 300000)
  self.assertEqual(state_at(self.b, 25000), earlier)
  self.assertEqual(state_at(self.a, 25000), earlier)
  self.assertEqual(state_at(self.a, 0)[1], {})

 def test_half_open_anchors(self):
  for at, expected in ((29999, "levels"), (30000, "area"), (39999, "area"), (40000, "setup")):
   self.assertEqual([note["id"] for note in active_notes(self.b, at)], [expected])
  self.assertEqual(active_notes(self.b, 60000), [])

 def test_invalid_event_order_and_unknown_event(self):
  events = data(self.a, "recording")["events"]
  events[-1], events[-2] = events[-2], events[-1]
  with self.assertRaisesRegex(ValueError, "order"):
   state_at(self.a, 50000)
  data(self.b, "recording")["events"][0]["type"] = "future.action"
  with self.assertRaisesRegex(ValueError, "unsupported replay"):
   state_at(self.b, 50000)

 def test_document_links(self):
  for path in [ROOT / "README.md", *(ROOT / "spec").glob("*.md")]:
   for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf8")):
    self.assertTrue((path.parent / link).is_file(), link)
