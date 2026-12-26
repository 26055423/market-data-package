import json
import tempfile
import unittest
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import mdp

ROOT=Path(__file__).resolve().parents[1]/"examples"


class SDK(unittest.TestCase):
 def setUp(self):
  self.p,_=mdp.load(ROOT/"composite.json")

 def test_versions(self):
  for name in ("lesson-a","lesson-b","indicators","tracks","composite"):
   p,_=mdp.load(ROOT/(name+".json"))
   self.assertEqual(mdp.loads(mdp.dumps(p)),(p,{}))

 def test_binary(self):
  raw=b"offline transcript"
  asset=dict(id="transcript",resource_key="text",mime="text/plain",
             delivery="embedded",sha256=sha256(raw).hexdigest())
  module=dict(version="0.2.0",required=True,data={"items":[asset]})
  p=mdp.create({"mdp.media":module})
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/"opaque.mdp"
   mdp.save(path,p,{"text":raw})
   self.assertEqual(mdp.load(path),(p,{"text":raw}))
   with self.assertRaises(FileExistsError):
    mdp.save(path,p,{"text":raw})
  for resources in ({},{"text":b"wrong"}):
   with self.assertRaises(ValueError):
    mdp.dumps(p,resources)

 def test_opaque_and_unknown(self):
  self.p["modules"]["org.example.x"]=dict(version="8.0.0",required=False,data={"x":[False,None]})
  self.assertEqual(mdp.loads(mdp.dumps(self.p))[0],self.p)
  self.p["signatures"]=[dict(algorithm="unknown",key_id="test",scope="whole",value="test")]
  with self.assertRaises(ValueError):
   mdp.dumps(self.p)

 def test_addition(self):
  d=deepcopy(self.p)
  d["revision_id"]="donor"
  series=mdp.items(d,"markets")[0]["series"]
  segment=deepcopy(series[0])
  rows=segment["rows"]
  segment.update(tf="M5",rows=[[rows[0][0],rows[0][1],max(r[2] for r in rows),
                               min(r[3] for r in rows),rows[-1][4],sum(r[5] for r in rows)]])
  series.append(segment)
  result=mdp.add_segment(self.p,"gold",d,"gold",1)
  self.assertEqual(result["parents"],["composite","donor"])
  self.assertEqual(len(mdp.items(self.p,"markets")[0]["series"]),1)
  self.assertEqual(mdp.add_segment(result,"gold",d,"gold",1),result)
  with self.assertRaises(ValueError):
   mdp.add_segment(self.p,"gold",d,"comparison")
  segment["rows"][0][5]+=1
  with self.assertRaises(ValueError):
   mdp.add_segment(result,"gold",d,"gold",1)

 def test_invalid_json(self):
  with self.assertRaises(ValueError):
   mdp.loads(b'{"format":"MDP","format":"MDP"}')
