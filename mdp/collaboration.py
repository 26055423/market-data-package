"""Optional author/layer attribution; never a room identity or permission grant."""
from copy import deepcopy
import json
from pathlib import Path
from jsonschema import Draft202012Validator

NAME = "mdp.collaboration"
VERSION = "0.1.0"
SCHEMA = json.loads(Path(__file__).with_name("collaboration-0.1.schema.json").read_text(encoding="utf8"))
VALIDATOR = Draft202012Validator(SCHEMA)


def supported(package):
 return package.get("modules",{}).get(NAME,{}).get("version") == VERSION


def validate_collaboration(package):
 from .model import check, find, index, items
 module = package["modules"][NAME]
 check(package["core_version"] == "0.3.0", "collaboration requires Core 0.3")
 error = next(VALIDATOR.iter_errors(module),None)
 check(error is None, "invalid collaboration module" + (": "+error.message[:160] if error else ""))
 for name in ("mdp.scenes","mdp.recordings"):
  check(module["dependencies"].get(name)=="0.3.0", "collaboration dependency missing")
 data = module["data"]
 authors = index(data["authors"])
 layers = index(data["layers"])
 scenes = index(items(package,"scenes"))
 records = index(items(package,"recordings"))
 drawings = index(items(package,"drawings"))
 # IDs of drawings created later still have an author after they are deleted.
 locations = {}
 for scene in scenes.values():
  for key in scene.get("drawing_ids",[]):
   find(drawings,key)
   locations.setdefault(key,set()).add(scene["id"])
 for record in records.values():
  for event in record["events"]:
   if event["type"] in ("drawing.create","drawing.update"):
    locations.setdefault(event["payload"]["id"],set()).add(record["scene_id"])
 for layer in layers.values():
  find(authors,layer["author_id"])
  find(scenes,layer["scene_id"])
 bound = set()
 for binding in data["drawing_bindings"]:
  key = binding["drawing_id"]
  check(key not in bound,"duplicate drawing attribution")
  bound.add(key)
  layer = find(layers,binding["layer_id"])
  check(locations.get(key)=={layer["scene_id"]},"drawing attribution crosses scenes or is missing")
 bound = set()
 for binding in data["voice_bindings"]:
  key = tuple(binding[k] for k in ("recording_id","track_id","asset_id"))
  check(key not in bound,"duplicate voice attribution")
  bound.add(key)
  find(authors,binding["author_id"])
  recording = find(records,binding["recording_id"])
  track = find(index(recording["tracks"]),binding["track_id"])
  check(track["role"]=="voice" and any(c["asset_id"]==binding["asset_id"] for c in track.get("clips",[])),"voice attribution missing clip")
 return data


def project_collaboration(package, recording_id, at_ms, *, hidden_layers=(), muted_authors=()):
 """Overlay the shared scene, then apply local presentation choices. No file I/O."""
 from .model import check, find, index, items, project, validate
 validate(package)
 state = project(package,recording_id,at_ms)
 data = validate_collaboration(package) if supported(package) else dict(authors=[],layers=[],drawing_bindings=[],voice_bindings=[])
 record = find(index(items(package,"recordings")),recording_id)
 layers = {r["id"]:r for r in data["layers"] if r["scene_id"]==record["scene_id"]}
 authors = index(data["authors"])
 check(set(hidden_layers)<=layers.keys(),"unknown layer selection")
 check(set(muted_authors)<=authors.keys(),"unknown author selection")
 bindings = {r["drawing_id"]:r["layer_id"] for r in data["drawing_bindings"]}
 state["drawings"] = {key:{**row,**({"layer_id":bindings[key],"author_id":layers[bindings[key]]["author_id"]} if key in bindings else {})}
                      for key,row in state["drawings"].items() if bindings.get(key) not in hidden_layers}
 voices = {(r["recording_id"],r["track_id"],r["asset_id"]):r["author_id"] for r in data["voice_bindings"]}
 selected = record.get("defaults",{}).get("voice")
 active = []
 for track in record["tracks"]:
  if track["id"]!=selected or track["role"]!="voice":continue
  for clip in track.get("clips",[]):
   author = voices.get((recording_id,track["id"],clip["asset_id"]))
   if clip["range_ms"][0]<=at_ms<clip["range_ms"][1] and author not in muted_authors:
    active.append(dict(asset_id=clip["asset_id"],track_id=track["id"],author_id=author,
                       offset_ms=clip["in_ms"]+at_ms-clip["range_ms"][0]))
 state.update(authors=deepcopy(data["authors"]),layers=deepcopy(list(layers.values())),voices=active)
 return state


def trim_collaboration(source, result):
 """Keep attribution reachable from the selected recordings/scenes, without secrets."""
 if not supported(source):return
 from .model import items
 data = source["modules"][NAME]["data"]
 scenes = {s["id"] for s in items(result,"scenes")}
 records = {r["id"] for r in items(result,"recordings")}
 drawings = {k for s in items(result,"scenes") for k in s.get("drawing_ids",[])}
 drawings.update(e["payload"]["id"] for r in items(result,"recordings") for e in r["events"] if e["type"] in ("drawing.create","drawing.update"))
 layers = [r for r in data["layers"] if r["scene_id"] in scenes]
 ids = {r["id"] for r in layers}
 bindings = [r for r in data["drawing_bindings"] if r["layer_id"] in ids and r["drawing_id"] in drawings]
 voices = [r for r in data["voice_bindings"] if r["recording_id"] in records]
 authors = {r["author_id"] for r in layers+voices}
 result["modules"][NAME] = dict(version=VERSION,required=False,dependencies={"mdp.scenes":"0.3.0","mdp.recordings":"0.3.0"},
                               data=deepcopy(dict(authors=[r for r in data["authors"] if r["id"] in authors],layers=layers,drawing_bindings=bindings,voice_bindings=voices)))
