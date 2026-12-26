import json
from pathlib import Path
import unittest
from jsonschema import Draft202012Validator
from mdp.model import SCHEMA, validate, project, digest

BASE = Path(__file__).resolve().parents[1] / "examples"


class Core(unittest.TestCase):
 def setUp(self):
  self.p = json.loads((BASE / "composite.json").read_text(encoding="utf8"))
  self.modules = self.p["modules"]

 def test_contract(self):
  Draft202012Validator.check_schema(SCHEMA)
  self.assertEqual(len(self.modules),14)
  self.assertEqual(len(validate(self.p)["missing_assets"]),5)

 def test_legacy(self):
  for name in ("lesson-a","lesson-b","indicators","tracks"):
   self.assertTrue(validate(json.loads((BASE / (name+".json")).read_text(encoding="utf8")))["legacy"])

 def test_seek(self):
  for t in (0,10000,20000,30000,35000,45000):
   self.assertEqual(project(self.p,"a",t),project(self.p,"a",t,False))
  self.assertIn("support-a",project(self.p,"a",20000)["drawings"])
  self.assertNotIn("support-a",project(self.p,"a",35000)["drawings"])
  self.assertEqual(len(project(self.p,"b",15000)["cells"]),1)
  self.assertEqual(len(project(self.p,"a",15000)["cells"]),4)

 def test_bad_checkpoint(self):
  self.modules["mdp.checkpoints"]["data"]["items"][0]["next_event"]=1
  with self.assertRaises(ValueError):
   validate(self.p)

 def test_dependency(self):
  del self.modules["mdp.instruments"]
  with self.assertRaises(ValueError):
   validate(self.p)

 def test_checksum(self):
  m=self.modules["mdp.markets"]
  m["checksum"]=digest(m["data"])
  validate(self.p)
  m["data"]["items"][0]["source"]="x"
  with self.assertRaisesRegex(ValueError,"checksum"):
   validate(self.p)

 def test_unsupported(self):
  self.modules["org.example.extra"]=dict(version="1.0.0",required=False,data={})
  self.assertTrue(validate(self.p)["unsupported"])
  self.modules["org.example.extra"]["required"]=True
  with self.assertRaises(ValueError):
   validate(self.p)
