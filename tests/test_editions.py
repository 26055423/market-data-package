from pathlib import Path
import unittest
from copy import deepcopy
import mdp


class Editions(unittest.TestCase):
 def setUp(self):
  self.p,self.r=mdp.load(Path(__file__).resolve().parents[1]/"examples"/"classroom.mdp")

 def test_independent(self):
  original=deepcopy(self.p)
  p,r=mdp.edition(self.p,self.r,remove=["s02"])
  self.assertEqual(len(mdp.items(p,"recordings")),11)
  self.assertEqual(mdp.items(p,"relations"),[])
  self.assertNotIn("file-s02",r)
  self.assertIn("file-s02-v2",r)
  self.assertIn("bell",r)
  self.assertLess(len(mdp.dumps(p,r)),len(mdp.dumps(self.p,self.r)))
  self.assertEqual(mdp.project(p,"s02-v2",4000),mdp.project(self.p,"s02-v2",4000))
  mdp.items(p,"recordings")[0]["author"]="different"
  self.assertEqual(original,self.p)

 def test_editions(self):
  for count in (0,2,3,5):
   keep=["teacher"]+["s02-v2" if i==2 else f"s{i:02}" for i in range(1,count+1)]
   p,r=mdp.edition(self.p,self.r,keep=keep)
   p,r=mdp.loads(mdp.dumps(p,r))
   self.assertEqual(set(r),{"bell"}|{"file-"+k for k in keep})
   self.assertEqual({n["id"] for n in mdp.items(p,"notes")},{"note-"+k for k in keep})
   self.assertEqual({x["id"] for x in mdp.items(p,"recordings")},set(keep))
   self.assertEqual(len(mdp.items(p,"markets")),1)
   for key in keep:
    self.assertEqual(set(mdp.project(p,key,4000)["notes"]),{"note-"+key})
   self.assertNotIn("metadata",p)

 def test_no_ambiguous_deletion(self):
  for kw in (dict(keep=[]),dict(remove=["typo"]),dict(keep=["teacher"],remove=["s01"])):
   with self.assertRaises(ValueError):
    mdp.edition(self.p,self.r,**kw)
  del mdp.items(self.p,"recordings")[0]["note_ids"]
  with self.assertRaises(ValueError):
   mdp.edition(self.p,self.r,keep=["teacher"])

 def test_external_dependency(self):
  self.r.pop("file-teacher")
  with self.assertRaises(ValueError):
   mdp.edition(self.p,self.r,keep=["teacher"])
