"""Versioned MDP contracts and cross-reference checks."""
import hashlib
import json
import math
from copy import deepcopy
from pathlib import Path

from jsonschema import Draft202012Validator

V = "0.2.0"
MULTI = "0.3.0"
LEGACY = "0.1.0"
OLD = {"market", "scene", "recording", "notes", "anchors", "indicators", "range-policy"}
SCHEMA = json.loads(Path(__file__).with_name("core-0.2.schema.json").read_text(encoding="utf8"))
MULTI_SCHEMA = json.loads(Path(__file__).with_name("core-0.3.schema.json").read_text(encoding="utf8"))
MULTI_VALIDATOR = Draft202012Validator(MULTI_SCHEMA)
KNOWN = set(SCHEMA["properties"]["modules"]["properties"])
LEGACY_VALIDATOR = Draft202012Validator(json.loads(
 Path(__file__).with_name("core-0.1.schema.json").read_text(encoding="utf8")))
VALIDATOR = Draft202012Validator(SCHEMA)


def check(ok, why):
 if not ok:
  raise ValueError(why)


def digest(data):
 encoded = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
 return "sha256:" + hashlib.sha256(encoded.encode("utf8")).hexdigest()


def numbers(x):
 if isinstance(x, dict):
  for v in x.values():
   numbers(v)
 elif isinstance(x, list):
  for v in x:
   numbers(v)
 elif type(x) is float:
  check(math.isfinite(x), "nonfinite number")
 elif type(x) is int:
  check(abs(x) < 2**53, "unsafe integer")


def items(p, name):
 m = p["modules"].get("mdp." + name, {})
 return m["data"]["items"] if m.get("version") == p["core_version"] else []


def index(collection):
 result = {x["id"]: x for x in collection}
 check(len(result) == len(collection), "duplicate ID")
 return result


def find(collection, key):
 check(key in collection, "missing reference " + str(key))
 return collection[key]


def interval(pair, end=None):
 a, b = pair
 check(a < b and (end is None or b <= end), "invalid range")
 return a, b


def market_check(m, ids):
 windows = {}
 for b in m["series"]:
  a, z = interval(b["range_ms"])
  spans = windows.setdefault(b["tf"], [])
  check(all(z <= lo or a >= hi for lo, hi in spans), "overlapping segments")
  spans.append((a, z))
  mode = b["delivery"]
  check((mode == "embedded") == ("rows" in b), "delivery/rows")
  if mode == "reference":
   check(b.get("resource_key"), "reference missing key")
  if b["coverage"] == "complete":
   check(not b.get("gaps"),"complete with gaps")
   check(mode == "reference" or b.get("rows"), "false completeness")
  if b["coverage"] in ("empty", "missing"):
   check(not b.get("rows"), "unexpected rows")
  last = a - 1
  for t, o, h, l, c, v in b.get("rows", []):
   check(last < t < z and l <= min(o,c) <= max(o,c) <= h and (v is None or v >= 0), "OHLCV")
   last = t
  for gap in b.get("gaps", []):
   check(interval(gap,z)[0] >= a, "gap outside segment")
   ids.append(dict(market_id=m["id"], tf=b["tf"], range_ms=gap, reason="gap"))
  if b["coverage"] in ("missing","unknown","partial") and not b.get("gaps"):
   ids.append(dict(market_id=m["id"], tf=b["tf"], range_ms=[a,z], reason=b["coverage"]))


def check_layout(layout,cells):
 rects = layout["rects"]
 check(rects.keys() == cells.keys(), "layout must cover every cell ID")
 total = 0
 previous = []
 for x,y,w,h in rects.values():
  check(w>0 and h>0 and x+w<=1+1e-9 and y+h<=1+1e-9, "invalid rectangle")
  for a,b,u,v in previous:
   check(min(x+w,a+u)-max(x,a)<=1e-9 or min(y+h,b+v)-max(y,b)<=1e-9,"overlap")
  previous.append((x,y,w,h))
  total += w*h
 check(abs(total-1)<=1e-9,"incomplete tiling")


def check_view(cell):
 lo,hi = interval(cell["price_range"])
 start,end = interval(cell["range_ms"])
 anchor = cell["anchor"]
 check(start <= anchor["time_ms"] < end and lo <= anchor["price"] <= hi,"anchor outside view")
 check(cell["price_scale"] != "log" or lo>0,"invalid log range")
 check(cell["right_offset"]<cell["visible_bars"],"invalid right margin")


def map_point(cell, opens, time_ms, price):
 """Return relative plot coordinates, or None if an exact bar binding is unavailable.

 opens is the ordered, unique list of bar opens for this cell's feed and timeframe.
 Coordinates outside [0,1] are deliberately not clamped.
 """
 from bisect import bisect_left
 anchor = cell["anchor"]
 at = bisect_left(opens,anchor["time_ms"])
 pos = bisect_left(opens,time_ms)
 if at == len(opens) or opens[at] != anchor["time_ms"] or pos == len(opens) or opens[pos] != time_ms:
  return None
 lo,hi = cell["price_range"]
 ref = anchor["price"]
 if cell["price_scale"] == "log":
  if price <= 0:
   return None
  lo,hi,price,ref = map(math.log,(lo,hi,price,ref))
 return (anchor["x"]+(pos-at)/cell["visible_bars"], anchor["y"]-(price-ref)/(hi-lo))


def apply_view(state,op,x,p):
 cells = state["cells"]
 if op == "layout.change":
  check_layout(x,cells)
  state["layout"] = x
 elif op == "cell.restore":
  check(state["maximized_cell"] is not None,"not maximized")
  state["maximized_cell"] = None
 elif op in ("cell.focus","cell.maximize"):
  key = x["cell_id"]
  find(cells,key)
  if op == "cell.maximize":
   state["maximized_cell"] = key
  check(state["maximized_cell"] in (None,key),"hidden focus")
  state["active_cell"] = key
 elif op in ("view.keyframe","timeframe.change"):
  cell = find(cells,x["cell_id"])
  check_view(x)
  if op == "timeframe.change":
   market = find(index(items(p,"markets")),cell["market_id"])
   check(x["tf"] in {s["tf"] for s in market["series"]},"unknown timeframe")
   if cell["tf"] != x["tf"]:
    cell.pop("indicator_ids",None)
   cell["tf"] = x["tf"]
  for name in ("range_ms","price_scale","price_range","visible_bars","right_offset","anchor"):
   cell[name] = x[name]
  cell.pop("bar_spacing",None)
 else:
  return False
 return True


def project(p, recording_id, ms, use_checkpoint=True):
 r = find(index(items(p,"recordings")), recording_id)
 check(0 <= ms <= r["duration_ms"], "time outside recording")
 scene = find(index(items(p,"scenes")), r["scene_id"])
 state = deepcopy(dict(market_time_ms=r["initial_market_time_ms"], cells=index(scene["cells"]),
                       notes=index(items(p,"notes")), drawings={k:find(index(items(p,"drawings")),k)
                       for k in scene.get("drawing_ids",[])}))
 multi = p["core_version"] == MULTI
 if multi:
  state.update(layout=deepcopy(scene["layout"]),active_cell=scene["active_cell"],maximized_cell=None)
 if multi and "note_ids" in r:
  state["notes"] = {k:find(state["notes"],k) for k in r["note_ids"]}
 start = 0
 if use_checkpoint:
  for cp in items(p,"checkpoints"):
   if cp["recording_id"] == recording_id and cp["at_ms"] <= ms and cp["next_event"] >= start:
    state, start = deepcopy(cp["state"]), cp["next_event"]
 for e in r["events"][start:]:
  if e["at_ms"] > ms:
   break
  op, x = e["type"], deepcopy(e["payload"])
  key = x.get("id")
  if multi and apply_view(state,op,x,p):
   continue
  if op == "market.seek":
   check(type(x.get("market_time_ms")) is int, "market time")
   state["market_time_ms"] = x["market_time_ms"]
  elif op in ("drawing.create","drawing.update","drawing.delete"):
   check((key in state["drawings"]) == (op != "drawing.create"), "drawing lifecycle")
   if op == "drawing.delete":
    if multi and "cell_id" in x:
     check(state["drawings"][key]["cell_id"]==x["cell_id"], "wrong drawing cell")
    del state["drawings"][key]
   else:
    check(not list(VALIDATOR.evolve(schema=SCHEMA["$defs"]["drawing"]).iter_errors(x)), "drawing")
    find(state["cells"],x["cell_id"])
    if multi and op == "drawing.update":
     check(state["drawings"][key]["cell_id"] == x["cell_id"], "drawing changed cell")
    state["drawings"][key] = x
  elif op in ("view.change","timeframe.change"):
   cell = find(state["cells"], x.get("cell_id"))
   if op == "view.change":
    interval(x["range_ms"])
    cell["range_ms"] = x["range_ms"]
   else:
    market = find(index(items(p,"markets")),cell["market_id"])
    check(x["tf"] in {s["tf"] for s in market["series"]}, "unknown timeframe")
    cell["tf"] = x["tf"]
  elif op == "note.edit":
   check(isinstance(x.get("body"),str), "note body")
   find(state["notes"],key)["body"] = x["body"]
  elif e.get("required",True):
   raise ValueError("unsupported event " + op)
 return state


def validate(p):
 try:
  return _validate(p)
 except (KeyError, TypeError, IndexError, AttributeError) as exc:
  raise ValueError("invalid MDP: " + str(exc)) from exc


def _validate(p):
 numbers(p)
 check(p["format"] == "MDP" and p["core_version"] in (V,LEGACY,MULTI), "unsupported core")
 check(p["revision_id"] not in p["parents"], "self parent")
 modules = p["modules"]
 if p["core_version"] == LEGACY:
  check(LEGACY_VALIDATOR.is_valid(p), "invalid legacy envelope")
  for k,m in modules.items():
   check(isinstance(m["data"],dict) and type(m["required"]) is bool, "legacy module")
   if m["required"]:
    check(k in {"mdp."+s for s in OLD} and m["version"] == LEGACY, "unknown legacy module")
  return {"legacy":True,"status":"unknown"}
 version = p["core_version"]
 validator = MULTI_VALIDATOR if version == MULTI else VALIDATOR
 error = next(validator.iter_errors(p),None)
 if error:
  raise ValueError(error.json_path + ": " + error.message[:180])
 from .collaboration import NAME, supported
 unsupported = []
 for k,m in modules.items():
  collaboration = k == NAME and supported(p)
  if version == MULTI and k in KNOWN and m["version"] in (LEGACY,V):
   raise ValueError("mixed legacy module in Core 0.3: " + k)
  if not collaboration and (k not in KNOWN or m["version"] != version):
   check(not m["required"], "unsupported required module " + k)
   unsupported.append(k)
   continue
  for dep,v in m.get("dependencies",{}).items():
   check(dep in KNOWN and find(modules,dep)["version"] == v == version, "incompatible dependency")
  if "checksum" in m:
   check(digest(m["data"]) == m["checksum"], "module checksum")
 def group(name):
  return index(items(p,name))
 markets, instruments, scenes, drawings, notes, media, recs, trades, indicators = map(group,
  ("markets","instruments","scenes","drawings","notes","media","recordings","trades","indicators"))
 cells = index([c for s in scenes.values() for c in s["cells"]])
 all_ids = index([x for k in KNOWN - {"mdp.coverage","mdp.range-policy"} for x in items(p,k[4:])]
                 + list(cells.values()) + [t for r in recs.values() for t in r["tracks"]]
                 + [s for n in notes.values() for s in n.get("sections",[])])
 gaps = []
 for inst in instruments.values():
  for pair in inst["sessions"]:
   interval(pair)
 policy = modules.get("mdp.range-policy",{})
 if policy.get("version")==version:
  for rule in policy["data"]["periods"].values():
   if rule["mode"] in ("bar_count","adaptive"):
    check(rule["before"] + rule["after"] > 0,"empty policy")
   else:
    interval(rule["range_ms"])
 for m in markets.values():
  find(instruments,m["instrument_id"])
  market_check(m,gaps)
  ticks = m.get("ticks",[])
  check(all(q["ask"]>=q["bid"] for q in ticks),"negative spread")
  check(all(a["time_ms"]<=b["time_ms"] for a,b in zip(ticks,ticks[1:])),"tick order")
 for ind in indicators.values():
  feed = find(markets,ind["market_id"])
  check(any(b["tf"]==ind["tf"] for b in feed["series"]),"indicator timeframe")
  outputs = index(ind.get("outputs",[]))
  previous = (-1,-1)
  for e in ind.get("events",[]):
   at = e["at_ms"],e["seq"]
   check(previous < at and at[0] < find(recs,ind["recording_id"])["duration_ms"],"redraw time")
   previous = at
   if e["op"]=="delete":
    del outputs[e["id"]]
   else:
    key = e["output"]["id"]
    check((key in outputs)==(e["op"]=="update"),"redraw lifecycle")
    outputs[key] = e["output"]
  check("definition" in ind or "outputs" in ind, "indicator content")
 for d in drawings.values():
  find(cells,d["cell_id"])
 for s in scenes.values():
  layout = s["layout"]
  if version == MULTI:
   check_layout(layout,index(s["cells"]))
   for cell in s["cells"]:
    check_view(cell)
  else:
   check(len(s["cells"]) == len(layout["rows"])*len(layout["columns"]), "grid")
   for key in ("rows","columns"):
    check(min(layout[key])>0 and math.isclose(sum(layout[key]),1), "proportions")
  local = index(s["cells"])
  find(local,s["active_cell"])
  for key in s.get("drawing_ids",[]):
   find(local,find(drawings,key)["cell_id"])
  for c in s["cells"]:
   interval(c["range_ms"])
   check(c["tf"] in {b["tf"] for b in find(markets,c["market_id"])["series"]}, "cell timeframe")
   for key in c.get("indicator_ids",[]):
    ind = find(indicators,key)
    check((ind["market_id"],ind["tf"]) == (c["market_id"],c["tf"]), "indicator binding")
 for r in recs.values():
  if version == MULTI:
   for field,objects in (("note_ids",notes),("asset_ids",media),("trade_ids",trades)):
    for key in r.get(field,[]):
     find(objects,key)
  end = r["duration_ms"]
  prev = (-1,-1)
  for e in r["events"]:
   point = e["at_ms"],e["seq"]
   check(prev < point and point[0] < end, "event order")
   prev = point
  project(p,r["id"],end,False)
  track_ids = index(r["tracks"])
  for role,key in r["defaults"].items():
   check(find(track_ids,key)["role"] == role, "track role")
  for track in track_ids.values():
   role = track["role"]
   check(("cues" if role=="subtitles" else "samples" if role=="pointer" else "clips") in track,"track content")
   for cue in track.get("cues",[]):
    interval(cue["range_ms"],end)
   for point in track.get("samples",[]):
    check(point["at_ms"] < end, "pointer time")
    find(index(scenes[r["scene_id"]]["cells"]),point["cell_id"])
   for clip in track.get("clips",[]):
    a,z = interval(clip["range_ms"],end)
    check(clip["in_ms"]+z-a <= find(media,clip["asset_id"])["duration_ms"], "clip duration")
 for cp in items(p,"checkpoints"):
  rid,t = cp["recording_id"],cp["at_ms"]
  check(cp["next_event"] == sum(e["at_ms"]<=t for e in find(recs,rid)["events"]), "cursor")
  check(cp["state"]==project(p,rid,t,False),"checkpoint diverged")
 for a in items(p,"anchors"):
  find(all_ids,a["object_id"])
  interval(a["range_ms"],find(recs,a["recording_id"])["duration_ms"])
 for rel in items(p,"relations"):
  for k in ("from_id","to_id"):
   find(all_ids,rel[k])
 for n in notes.values():
  for annotation in n.get("annotations",[]):
   find(all_ids,annotation["target_id"])
 for trade in trades.values():
  find(markets,trade["market_id"])
  for kind in ("order","position"):
   if kind+"_id" in trade:
    related = find(trades,trade[kind+"_id"])
    check(related["kind"]==kind and related["market_id"]==trade["market_id"], "trade reference")
 from .collaboration import supported, validate_collaboration
 if supported(p):validate_collaboration(p)
 missing = [a["id"] for a in media.values() if a["delivery"]=="reference"]
 pending = any(b["delivery"]=="reference" for m in markets.values() for b in m["series"])
 report = dict(status="partial" if gaps or missing or pending else "unknown" if unsupported else "complete",
               gaps=gaps,missing_assets=missing)
 summary = modules.get("mdp.coverage",{})
 if summary.get("version")==version:
  for k,v in report.items():
   if k=="status" and v=="unknown" and summary["data"][k]=="complete":
    continue
   check(summary["data"][k]==v,"stale coverage: "+k)
 return dict(report,unsupported=unsupported)
