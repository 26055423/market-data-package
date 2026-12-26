"""Reference projection for the continuous synthetic M1 example only."""
from copy import deepcopy
from math import isclose


def select_lines(item, rows, research=False):
 original = item.get("outputs")

 def fallback(reason):
  return (reason, deepcopy(original)) if original is not None else ("unavailable", None)

 if not research and original is not None:
  return fallback("original")
 definition = item.get("definition", {})
 state = item.get("initial_state", {})
 periods = definition.get("periods", [])
 seeds = state.get("values", [])
 if (definition.get("algorithm") != "ema.close.v1" or item["tf"] != "M1"
     or not rows or not periods or len(periods) != len(seeds)
     or any(type(n) is not int or n <= 0 for n in periods)
     or len(set(periods)) != len(periods)
     or state.get("previous_open_ms") != rows[0][0] - 60000
     or any(row[0] != rows[0][0] + i * 60000 for i, row in enumerate(rows))):
  return fallback("incompatible")
 lines = []
 for n, value in zip(periods, seeds):
  points = []
  for row in rows:
   value += (row[4] - value) * 2 / (n + 1)
   points.append([row[0], value])
  lines.append(dict(type="line", id=f"ema{n}", points=points))
 if original is None:
  return "unverified", lines
 if len(original) != len(lines):
  return fallback("mismatch")
 for expected, line in zip(original, lines):
  if (expected["type"] != "line" or expected["id"] != line["id"]
      or len(expected["points"]) != len(rows)):
   return fallback("mismatch")
  for (t, y), (u, z) in zip(expected["points"], line["points"]):
   if t != u or not isclose(y, z, rel_tol=0, abs_tol=1e-8):
    return fallback("mismatch")
 return "verified", lines


def outputs_at(item, recording, elapsed_ms):
 if (item["recording_id"] != recording["id"]
     or not 0 <= elapsed_ms <= recording["duration_ms"]):
  raise ValueError("wrong recording or time")
 current = {obj["id"]: obj for obj in item["outputs"]}
 previous = (-1, -1)
 for event in item["events"]:
  key = event["at_ms"], event["seq"]
  if key <= previous or not 0 <= key[0] < recording["duration_ms"]:
   raise ValueError("invalid event order or time")
  previous = key
  if key[0] > elapsed_ms:
   continue
  op = event["op"]
  if op == "delete":
   if event["id"] not in current:
    raise ValueError("missing output")
   del current[event["id"]]
  elif op in ("create", "update"):
   obj = event["output"]
   if (obj["id"] in current) != (op == "update"):
    raise ValueError("invalid object lifecycle")
   current[obj["id"]] = obj
  else:
   raise ValueError("unknown event")
 return deepcopy(list(current.values()))
