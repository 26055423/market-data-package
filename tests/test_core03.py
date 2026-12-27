import json
import unittest
from copy import deepcopy
from pathlib import Path

import mdp
from jsonschema import Draft202012Validator
from mdp.model import MULTI_SCHEMA

BASE = Path(__file__).resolve().parents[1] / "examples"


class PortableScene(unittest.TestCase):
 def setUp(self):
  self.p = json.loads((BASE / "three-pane.json").read_text(encoding="utf8"))
  self.scene = mdp.items(self.p,"scenes")[0]
  self.events = mdp.items(self.p,"recordings")[0]["events"]

 def seek(self, t):
  return mdp.project(self.p,"lesson",t)

 def test_versions(self):
  Draft202012Validator.check_schema(MULTI_SCHEMA)
  for name in ("lesson-a.json","lesson-b.json","composite.mdp","three-pane.json"):
   p,resources = mdp.load(BASE / name)
   self.assertEqual(mdp.loads(mdp.dumps(p,resources)),(p,resources))
  self.assertEqual(mdp.create(self.p["modules"],core_version="0.3.0")["core_version"],"0.3.0")

 def test_coordinates(self):
  bars = next(b for b in mdp.items(self.p,"markets")[0]["series"] if b["tf"]=="M5")
  times = [row[0] for row in bars["rows"]]
  before = self.seek(9999)
  after = self.seek(10000)
  for key in ("h1","m1"):
   self.assertEqual(before["cells"][key],after["cells"][key])
  for state,ratio,n in ((before,.5,24),(after,.25,16)):
   c = state["cells"]["m5"]
   self.assertEqual((c["visible_bars"],c["right_offset"]),(n,2))
   t,price = state["drawings"]["line-m5"]["points"][0]
   x,y = mdp.map_point(c,times,t,price)
   self.assertEqual((x,y),(ratio,.5))
   for width,height in ((960,540),(2220,1320)):
    self.assertEqual((width*x,height*y),(ratio*width,height/2))
   self.assertAlmostEqual(mdp.map_point(c,times,t+300000,price)[0]-x,1/n)
   self.assertIsNone(mdp.map_point(c,[],t,price))
   self.assertIsNone(mdp.map_point(c,times,t+1,price))
   log = dict(c,price_scale="log",price_range=[1,100],anchor=dict(c["anchor"],price=10))
   self.assertAlmostEqual(mdp.map_point(log,times,t,100)[1],0)
   self.assertIsNone(mdp.map_point(log,times,t,0))

 def test_round_trip(self):
  original = deepcopy(self.p)
  begin = self.seek(0)
  self.assertEqual(begin["active_cell"],"h1")
  self.assertEqual(self.seek(8000)["active_cell"],"m5")
  self.assertEqual(begin["layout"]["rects"]["h1"][2],.6)
  restored = self.seek(18000)
  self.assertEqual(restored["layout"]["rects"]["h1"][2],.5)
  self.assertIsNone(restored["maximized_cell"])
  self.assertEqual(self.seek(14000)["maximized_cell"],"m5")
  self.assertEqual({d["cell_id"] for d in restored["drawings"].values()},set(begin["cells"]))
  self.assertEqual(begin,self.seek(0))
  self.assertEqual(self.p,original)

 def test_checkpoint_in_maximize(self):
  cp = dict(id="cp",recording_id="lesson",at_ms=14000,next_event=7,state=self.seek(14000))
  self.p["modules"]["mdp.checkpoints"]=dict(version="0.3.0",required=True,data=dict(items=[cp]))
  mdp.validate(self.p)
  for t in (20000,0,14500,18000,9999):
   self.assertEqual(self.seek(t),mdp.project(self.p,"lesson",t,False))
  cp["state"]["active_cell"]="m1"
  with self.assertRaises(ValueError):
   mdp.validate(self.p)

 def test_cell_ownership(self):
  obj = dict(self.events[0]["payload"],cell_id="m1")
  self.events.append(dict(type="drawing.update",payload=obj,seq=9,at_ms=19000))
  with self.assertRaises(ValueError):
   mdp.validate(self.p)

 def test_bad_input(self):
  for ix,key,value in ((4,"visible_bars",0),(4,"right_offset",17),(4,"price_range",[3,2]),
                       (4,"cell_id","lost"),(3,"cell_id","ghost"),(5,"rects",{})):
   p=deepcopy(self.p)
   mdp.items(p,"recordings")[0]["events"][ix]["payload"][key]=value
   with self.assertRaises(ValueError):
    mdp.validate(p)
  for rect in ([0,0,.8,1],[0,0,.4,1],[0,0,1.01,1]):
   self.scene["layout"]["rects"]["h1"]=rect
   with self.assertRaises(ValueError):
    mdp.validate(self.p)

 def test_reorder_and_unknown(self):
  baseline = self.seek(18000)
  self.scene["cells"].reverse()
  event = dict(type="future.action",at_ms=19000,seq=9,payload={},required=False)
  self.events.append(event)
  mdp.validate(self.p)
  self.assertEqual(self.seek(19000),baseline)
  event["required"]=True
  with self.assertRaises(ValueError):
   mdp.validate(self.p)

 def test_timeframe_and_hidden_focus(self):
  view = dict(self.events[4]["payload"],tf="H1")
  self.events[4].update(type="timeframe.change",payload=view)
  mdp.validate(self.p)
  self.assertEqual(self.seek(12000)["cells"]["m5"]["tf"],"H1")
  self.events.insert(-1,dict(type="cell.focus",at_ms=16000,seq=7,payload={"cell_id":"h1"}))
  with self.assertRaises(ValueError):
   mdp.validate(self.p)
