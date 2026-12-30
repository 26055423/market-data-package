"""MDP SDK. All I/O is local and explicit."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from time import time_ns
from uuid import uuid4

from . import container
from .model import V, MULTI, check, digest, find, index, items, map_point, project, validate

__version__ = "0.5.0"


def create(modules, *, core_version=V, revision_id=None, created_ms=None):
 """Create a 0.2 or 0.3 envelope from explicit module descriptors."""
 p = dict(format="MDP", core_version=core_version, revision_id=revision_id or str(uuid4()),
          parents=[], created_ms=time_ns()//1000000 if created_ms is None else created_ms,
          modules=deepcopy(modules))
 validate(p)
 return p


def inspect(package):
 return dict(revision_id=package["revision_id"], core_version=package["core_version"],
             modules=list(package["modules"]), **validate(package))


def _verify(package, resources):
 validate(package)
 for asset in items(package,"media"):
  if asset["delivery"] == "embedded":
   data = find(resources,asset["resource_key"])
   if "sha256" in asset:
    check(sha256(data).hexdigest()==asset["sha256"], "resource checksum")
 return package,resources


def loads(blob):
 """Read plain JSON or a complete container. Never extract files."""
 check(isinstance(blob,bytes) and len(blob)<=container.MAX_BYTES, "invalid input size")
 if blob.startswith(b"PK"):
  return _verify(*container.loads(blob))
 check(len(blob)<=container.MAX_JSON,"manifest too large")
 return _verify(container._decode(blob),{})


def load(path):
 with Path(path).open("rb") as file:
  return loads(file.read(container.MAX_BYTES+1))


def dumps(package, resources=None):
 check(not package.get("signatures"),"signature-preserving export unsupported")
 if resources is None:
  resources = {}
 _verify(package,resources)
 return container.dumps(package,resources)


def save(path, package, resources=None):
 """Create a new file. Never replace an existing version."""
 blob = dumps(package,resources)
 with Path(path).open("xb") as file:
  file.write(blob)


def add_segment(package, market_id, donor, donor_id, segment_index=0):
 """Take a complete, non-conflicting segment from a validated same-version donor."""
 for p in (package,donor):
  check(p["core_version"]==package["core_version"] in (V,MULTI) and not p.get("signatures"),"unsupported derivation")
  validate(p)
 left = find(index(items(package,"markets")),market_id)
 right = find(index(items(donor,"markets")),donor_id)
 def identity(p,m):
  inst = find(index(items(p,"instruments")),m["instrument_id"])
  return (m["source"],m["price_type"],m["volume_type"],
          {k:v for k,v in inst.items() if k not in ("id","sessions","spread_points")})
 check(identity(package,left)==identity(donor,right),"feed mismatch")
 check(0<=segment_index<len(right["series"]),"missing segment")
 block = deepcopy(right["series"][segment_index])
 check(block["delivery"]=="embedded" and block["coverage"]=="complete"
       and not block.get("gaps"),"expected complete embedded data")
 a,b = block["range_ms"]
 replace = None
 for i,old in enumerate(left["series"]):
  lo,hi = old["range_ms"]
  if block["tf"]!=old["tf"] or b<=lo or hi<=a:
   continue
  if old==dict(block,added_in=old["added_in"]):
   return deepcopy(package)
  check([a,b]==[lo,hi] and old["coverage"]=="missing" and old["delivery"]=="none"
        and not old.get("extensions"),"overlap or conflict")
  replace = i
 result = deepcopy(package)
 rid = str(uuid4())
 result.update(revision_id=rid, parents=list(dict.fromkeys([package["revision_id"],donor["revision_id"]])),
               created_ms=time_ns()//1000000)
 block["added_in"] = rid
 series = index(items(result,"markets"))[market_id]["series"]
 if replace is None:
  series.append(block)
 else:
  series[replace] = block
 modules = result["modules"]
 m = modules["mdp.markets"]
 if "checksum" in m:
  m["checksum"] = digest(m["data"])
 summary = modules.get("mdp.coverage")
 if summary and summary["version"]==package["core_version"]:
  del modules["mdp.coverage"]
  report = validate(result)
  summary["data"].update({k:report[k] for k in ("status","gaps","missing_assets")})
  if "checksum" in summary:
   summary["checksum"] = digest(summary["data"])
  modules["mdp.coverage"] = summary
 validate(result)
 return result


from .editions import edition

from .collaboration import project_collaboration
