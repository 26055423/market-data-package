import json
from pathlib import Path
import unittest

from tools.reference import read
from tools.tracks import project


class Tracks(unittest.TestCase):
 def setUp(self):
  path = Path(__file__).resolve().parents[1] / "examples" / "tracks.json"
  self.p = read(path.read_text(encoding="utf8"))
  self.d = self.p["modules"]["mdp.tracks"]["data"]

 def test_shared_market(self):
  a, b = project(self.p, "a"), project(self.p, "b")
  self.assertEqual(a["bindings"]["pane0"], b["bindings"]["focus"])
  self.assertNotIn("data", self.d["markets"][0])
  self.assertEqual(len(a["bindings"]), 4)
  self.assertEqual(len(set(a["bindings"].values())), 3)

 def test_switch_languages_and_effects(self):
  a = project(self.p, "a", 10250)
  b = project(self.p, "a", 10250, dict(voice="a-voice-en", effects="a-click",
                                          subtitles="a-text-en"))
  self.assertEqual(a.pop("media")["effects"], [("bell", 250)])
  self.assertEqual(b.pop("media"), dict(voice=[("a-en", 10250)], effects=[("click", 250)],
                                        subtitles=["Support 2650.10"]))
  self.assertEqual(a, b)

 def test_independent_clocks(self):
  self.assertEqual(project(self.p, "b", 10250)["drawings"], [])
  self.assertNotEqual(project(self.p, "b", 16000)["market_ms"],
                      project(self.p, "a", 16000)["market_ms"])
  self.assertEqual(project(self.p, "b", 20250)["media"]["effects"], [("bell", 250)])
  project(self.p, "a", 50000)
  with self.assertRaises(ValueError):
   project(self.p, "b", 50000)

 def test_boundaries_and_mute(self):
  self.assertEqual(project(self.p, "a", 10500)["media"]["effects"], [])
  self.assertEqual(project(self.p, "a", 10000, {"voice": None})["media"]["voice"], [])
  self.assertEqual(project(self.p, "a", 60000)["media"]["subtitles"], [])

 def test_reject_foreign_or_wrong_role(self):
  for choice in ("b-voice-zh", "a-bell"):
   with self.assertRaises(ValueError):
    project(self.p, "a", 0, {"voice": choice})

 def test_bad_clip(self):
  self.d["assets"][0]["duration_ms"] = 12
  with self.assertRaises(ValueError):
   project(self.p, "a")

 def test_legacy_roundtrip(self):
  original = json.dumps(self.p)
  view = project(self.p, "a", 13000)
  view["drawings"].clear()
  self.assertEqual(json.dumps(read(json.dumps(self.p))), original)
