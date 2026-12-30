"""Materialize standalone Core 0.3 editions without any parent file lookup."""
from copy import deepcopy
from time import time_ns
from uuid import uuid4

from .model import MULTI, check, index, items, validate
from . import _verify


def _selection(records, keep, remove):
 check((keep is None) != (remove is None), "choose either keep or remove")
 source = keep if keep is not None else remove
 check(not isinstance(source, str), "expected a collection of recording IDs")
 selected = set(source)
 check(selected <= records.keys(), "unknown recording")
 if remove is not None:
  selected = records.keys() - selected
 check(selected, "empty recording selection")
 return [r for key,r in records.items() if key in selected]


def edition(package, resources, *, keep=None, remove=None):
 """Return a new manifest and bytes. No in-place edits or external dependencies."""
 check(package["core_version"] == MULTI and not package.get("signatures"), "unsigned Core 0.3 required")
 report = validate(package)
 check(not report["unsupported"], "cannot safely trim unknown modules")
 records = index(items(package,"recordings"))
 chosen = _selection(records,keep,remove)
 keep_ids = {r["id"] for r in chosen}
 selected = {"recordings":keep_ids, "scenes":{r["scene_id"] for r in chosen}}
 for field,name in (("note_ids","notes"),("asset_ids","media"),("trade_ids","trades")):
  if name!="media" and items(package,name):
   check(all(field in r for r in chosen), "explicit "+field+" required")
  selected[name] = {key for r in chosen for key in r.get(field,[])}
 for record in chosen:
  for track in record["tracks"]:
   selected["media"].update(c["asset_id"] for c in track.get("clips",[]))
  for event in record["events"]:
   check(event["type"] in {"market.seek","drawing.create","drawing.update","drawing.delete",
          "view.keyframe","timeframe.change","cell.focus","cell.maximize","cell.restore",
          "layout.change","note.edit"}, "unsupported event in selection")

 def kept(name):
  return [x for x in items(package,name) if x["id"] in selected[name]]
 scenes = kept("scenes")
 cells = [c for scene in scenes for c in scene["cells"]]
 selected["drawings"] = {k for s in scenes for k in s.get("drawing_ids",[])}
 selected["indicators"] = {k for c in cells for k in c.get("indicator_ids",[])}
 for ind in kept("indicators"):
  check("recording_id" not in ind or ind["recording_id"] in keep_ids,"indicator belongs to another recording")
 selected["markets"] = {c["market_id"] for c in cells} | {t["market_id"] for t in kept("trades")}
 selected["instruments"] = {m["instrument_id"] for m in kept("markets")}
 for market in kept("markets"):
  check(all(s["delivery"]!="reference" for s in market["series"]), "resolve market reference first")
 for asset in kept("media"):
  check(asset["delivery"]=="embedded", "resolve media reference first")
 ids = set().union(*selected.values())
 ids.update(c["id"] for c in cells)
 ids.update(t["id"] for r in chosen for t in r["tracks"])
 ids.update(s["id"] for n in kept("notes") for s in n.get("sections",[]))
 selected["anchors"] = {a["id"] for a in items(package,"anchors")
                        if a["recording_id"] in keep_ids and a["object_id"] in ids}
 ids.update(selected["anchors"])
 selected["relations"] = {r["id"] for r in items(package,"relations")
                          if r["from_id"] in ids and r["to_id"] in ids}
 # Never copy cached projections: old checkpoints may contain every student's notes.
 modules = {}
 for name,keys in selected.items():
  if keys:
   data = deepcopy(kept(name))
   modules["mdp."+name] = dict(version=MULTI,required=True,data={"items":data})
 result = dict(format="MDP",core_version=MULTI,revision_id=str(uuid4()),
               parents=[package["revision_id"]],created_ms=time_ns()//1000000,modules=modules)
 output = {}
 for asset in kept("media"):
  key = asset["resource_key"]
  check(key in resources, "missing embedded resource")
  output[key] = resources[key]
 from .collaboration import trim_collaboration
 trim_collaboration(package,result)
 return _verify(result,output)
