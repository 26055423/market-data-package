"""Pure sample projection. No media fetching, playback or trade execution."""
from copy import deepcopy
from math import isclose


def index(items):
 result = {item["id"]: item for item in items}
 if len(result) != len(items):
  raise ValueError("duplicate ID")
 return result


def check(condition):
 if not condition:
  raise ValueError("invalid track reference, timing or layout")


def project(package, lecture_id, ms=0, choices=None):
 module = package["modules"]["mdp.tracks"]
 check(module["version"] == "0.2.0")
 content = module["data"]
 markets = index(content["markets"])
 assets = index(content["assets"])
 scenes = index(content["scenes"])
 lectures = index(content["lectures"])
 index([*markets.values(), *assets.values(), *scenes.values(), *lectures.values(),
        *(cell for s in scenes.values() for cell in s["cells"]),
        *(track for lesson in lectures.values() for track in lesson["tracks"]),
        *(e["payload"] for lesson in lectures.values() for e in lesson["events"]
          if e["type"] == "drawing.create")])
 lesson = lectures[lecture_id]
 duration = lesson["duration_ms"]
 check(0 <= ms <= duration)
 scene = scenes[lesson["scene_id"]]
 cells = index(scene["cells"])
 layout = scene["layout"]
 check(len(cells) == len(layout["rows"]) * len(layout["columns"]))
 check(scene["active_cell"] in cells)
 for key in ("rows", "columns"):
  check(all(v > 0 for v in layout[key]) and isclose(sum(layout[key]), 1))
 bindings = {}
 for key, cell in cells.items():
  check(cell["market_id"] in markets)
  binding = markets[cell["market_id"]]
  check(("module" in binding) != ("data" in binding))
  if "module" in binding:
   check(binding["module"] == "mdp.market")
   source = package["modules"]["mdp.market"]["data"]
  else:
   source = binding["data"]
  check(any(block["tf"] == cell["tf"] for block in source["series"]))
  bindings[key] = (binding["id"], source["source"], source["symbol"])
 clock = lesson["initial_market_time_ms"]
 drawings = []
 previous = (-1, -1)
 for event in lesson["events"]:
  point = event["at_ms"], event["seq"]
  check(previous < point and 0 <= point[0] < duration)
  previous = point
  payload = event["payload"]
  if event["type"] == "drawing.create":
   check(payload["cell_id"] in cells)
   if point[0] <= ms:
    drawings.append(deepcopy(payload))
  elif event["type"] == "market.seek":
   if point[0] <= ms:
    clock = payload["market_time_ms"]
  else:
   raise ValueError("unsupported event")
 tracks = index(lesson["tracks"])
 selected = {**lesson["defaults"], **(choices or {})}
 media = {"voice": [], "effects": [], "subtitles": []}
 for role, key in selected.items():
  check(role in media)
  if key is None:
   continue
  check(key in tracks and tracks[key]["role"] == role)
  captions = role == "subtitles"
  for clip in tracks[key]["cues" if captions else "clips"]:
   start, end = clip["range_ms"]
   check(0 <= start < end <= duration)
   if not captions:
    check(clip["asset_id"] in assets)
    asset = assets[clip["asset_id"]]
    check(0 <= clip["in_ms"] <= asset["duration_ms"] - (end - start))
   if start <= ms < end:
    media[role].append(clip["text"] if captions else
                       (asset["id"], clip["in_ms"] + ms - start))
 return dict(scene=deepcopy(scene), bindings=bindings, market_ms=clock,
             drawings=drawings, media=media)
