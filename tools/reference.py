"""Illustrative reader for the MDP 0.1.0 fixtures, not a general file validator."""
from copy import deepcopy
import json

VERSION = "0.1.0"
KNOWN = {"mdp.market", "mdp.scene", "mdp.recording", "mdp.notes", "mdp.anchors"}
FEED = ("source", "symbol", "price_type", "digits", "offset_sec", "volume_type", "columns")


def unique_keys(items):
 result = {}
 for key, value in items:
  if key in result:
   raise ValueError(f"duplicate key: {key}")
  result[key] = value
 return result


def read(text):
 package = json.loads(text, object_pairs_hook=unique_keys)
 if package["format"] != "MDP" or package["core_version"] != VERSION:
  raise ValueError("unsupported core")
 for name, module in package["modules"].items():
  if module["required"] and (name not in KNOWN or module["version"] != VERSION):
   raise ValueError(f"unsupported required module: {name}")
 return package


def data(package, name):
 module = package["modules"]["mdp." + name]
 if module["version"] != VERSION or "mdp." + name not in KNOWN:
  raise ValueError(f"unsupported module: {name}")
 return module["data"]


def add_period(package, feed, block, revision_id, created_ms):
 """Add one previously absent, independent period to these synthetic examples."""
 market = data(package, "market")
 if any(market[key] != feed[key] for key in FEED):
  raise ValueError("different feed or alignment")
 if block["delivery"] != "embedded" or block["coverage"] != "complete":
  raise ValueError("expected a complete embedded period")
 for current in market["series"]:
  if current["tf"] == block["tf"]:
   if current == {**block, "added_in": current["added_in"]}:
    return deepcopy(package)
   raise ValueError("period already exists with different data")
 if revision_id == package["revision_id"] or not revision_id:
  raise ValueError("new revision ID required")
 result = deepcopy(package)
 result.update(parents=[package["revision_id"]], revision_id=revision_id, created_ms=created_ms)
 data(result, "market")["series"].append({**deepcopy(block), "added_in": revision_id})
 return result


def state_at(package, elapsed_ms):
 """Project an illustrative recording onto data only, without a renderer or broker."""
 recording = data(package, "recording")
 scene = data(package, "scene")
 if scene["id"] != recording["scene_id"] or not 0 <= elapsed_ms <= recording["duration_ms"]:
  raise ValueError("invalid scene or time")
 objects = {item["id"]: deepcopy(item) for item in scene["drawings"]}
 market_ms = recording["initial_market_time_ms"]
 previous = (-1, -1)
 for event in recording["events"]:
  point = (event["at_ms"], event["seq"])
  if point <= previous or not 0 <= point[0] < recording["duration_ms"]:
   raise ValueError("invalid event order or time")
  previous = point
  if point[0] > elapsed_ms:
   continue
  kind, item = event["type"], event["payload"]
  if kind == "market.seek":
   market_ms = item["market_time_ms"]
  elif kind in {"drawing.create", "plan.create", "marker.create"}:
   if item["id"] in objects:
    raise ValueError("duplicate object ID")
   objects[item["id"]] = deepcopy(item)
  else:
   raise ValueError(f"unsupported replay event: {kind}")
 return market_ms, objects


def active_notes(package, elapsed_ms):
 recording_id = data(package, "recording")["id"]
 notes = {item["id"]: item for item in data(package, "notes")["items"]}
 result = []
 for anchor in data(package, "anchors")["items"]:
  start, end = anchor["range_ms"]
  if anchor["recording_id"] == recording_id and start <= elapsed_ms < end:
   result.append(deepcopy(notes[anchor["object_id"]]))
 return result
