"""Deterministic MDP ZIP transport, independent of module and schema validation."""
from hashlib import sha256
from io import BytesIO
import json
import math
import re
import stat
import struct
import zipfile
import zlib

VERSION = "0.3.0"
MAX_BYTES = 128 * 1024 * 1024
MAX_JSON = 16 * 1024 * 1024
MAX_INDEX = 1024 * 1024
MAX_IDS = 2048
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
_HASH = re.compile(r"[0-9a-f]{64}")


def _check(ok, reason="invalid MDP container"):
 if not ok:
  raise ValueError(reason)


def _encode(value):
 try:
  return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                    separators=(",", ":")).encode("utf-8")
 except (TypeError, RecursionError, OverflowError) as exc:
  raise ValueError("invalid JSON") from exc


def _pairs(items):
 result = dict(items)
 _check(len(result) == len(items), "duplicate JSON member")
 return result


def _scalar_rules(value):
 if isinstance(value, dict):
  for key, child in value.items():
   _check(isinstance(key, str), "non-string object key")
   key.encode("utf-8")
   _scalar_rules(child)
 elif isinstance(value, list):
  for child in value:
   _scalar_rules(child)
 elif isinstance(value, str):
  value.encode("utf-8")
 elif isinstance(value, int):
  _check(abs(value) < 2**53, "integer outside portable range")
 elif isinstance(value, float):
  _check(math.isfinite(value), "non-finite number")
 else:
  _check(value is None, "non-JSON value")


def _decode(raw):
 value = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs)
 _check(isinstance(value, dict))
 _scalar_rules(value)
 return value


def _descriptor(raw):
 return {"sha256": sha256(raw).hexdigest(), "size": len(raw)}


def _key(key):
 _check(isinstance(key, str) and _ID.fullmatch(key), "invalid resource ID")


def dumps(package: dict, resources: dict[str, bytes] | None = None) -> bytes:
 """Serialize a JSON envelope and opaque resource bytes without changing either."""
 if resources is None:
  resources = {}
 _check(isinstance(package, dict) and isinstance(resources, dict))
 _check(len(resources) <= MAX_IDS, "too many resources")
 try:
  _scalar_rules(package)
 except RecursionError as exc:
  raise ValueError("excessive nesting") from exc
 manifest = _encode(package)
 _check(len(manifest) <= MAX_JSON, "manifest too large")
 members = {"manifest.json": manifest}
 index = {"container_version": VERSION, "manifest": _descriptor(manifest), "resources": {}}
 size = len(manifest)
 for key, raw in resources.items():
  _key(key)
  _check(isinstance(raw, bytes), "resource must be bytes")
  _check(len(raw) <= MAX_BYTES)
  descriptor = _descriptor(raw)
  path = "blobs/" + descriptor["sha256"]
  if path not in members:
   size += len(raw)
   _check(size <= MAX_BYTES, "payload too large")
   members[path] = raw
  index["resources"][key] = descriptor
 members["index.json"] = _encode(index)
 _check(len(members["index.json"]) <= MAX_INDEX and size + len(members["index.json"]) <= MAX_BYTES)
 output = BytesIO()
 with zipfile.ZipFile(output, "w", allowZip64=False) as archive:
  for name, raw in sorted(members.items()):
   entry = zipfile.ZipInfo(name)
   entry.create_system = 3
   entry.external_attr = (stat.S_IFREG | 0o644) << 16
   archive.writestr(entry, raw, compress_type=zipfile.ZIP_STORED)
 _check(output.tell() <= MAX_BYTES, "archive too large")
 return output.getvalue()


def _read(archive, name, descriptor, cache):
 _check(isinstance(descriptor, dict) and set(descriptor) == {"size", "sha256"})
 _check(type(descriptor["size"]) is int and descriptor["size"] >= 0)
 digest = descriptor["sha256"]
 _check(isinstance(digest, str) and _HASH.fullmatch(digest))
 path = name or "blobs/" + digest
 if path not in cache:
  raw = archive.read(path)
  _check(sha256(raw).hexdigest() == digest, "SHA-256 mismatch")
  cache[path] = raw
 _check(descriptor["size"] == len(cache[path]), "byte length mismatch")
 return cache[path]


def _load(blob):
 _check(isinstance(blob, bytes) and 22 <= len(blob) <= MAX_BYTES)
 # Bound the directory before ZipFile materializes its per-member objects.
 signature, disk, start, count, total, size, offset, comment = struct.unpack_from(
  "<4s4H2IH", blob, len(blob) - 22)
 _check(signature == b"PK\x05\x06" and disk == start == comment == 0)
 _check(count == total and 2 <= count <= MAX_IDS + 2)
 _check(size <= MAX_INDEX and offset + size + 22 == len(blob))
 with zipfile.ZipFile(BytesIO(blob)) as archive:
  names = set()
  expanded = 0
  for entry in archive.infolist():
   name = entry.orig_filename
   _check(name == entry.filename and name not in names, "invalid or duplicate path")
   _check(name in ("manifest.json", "index.json") or re.fullmatch(r"blobs/[a-f0-9]{64}", name))
   _check(stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG))
   _check(not entry.flag_bits & 1 and entry.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED))
   expanded += entry.file_size
   _check(expanded <= MAX_BYTES, "expanded payload too large")
   if name in ("index.json", "manifest.json"):
    _check(entry.file_size <= (MAX_INDEX if name == "index.json" else MAX_JSON))
   names.add(name)
  _check(len(names) == count)
  index = _decode(archive.read("index.json"))
  _check(set(index) == {"container_version", "manifest", "resources"})
  _check(index["container_version"] == VERSION)
  refs = index["resources"]
  _check(isinstance(refs, dict) and len(refs) <= MAX_IDS)
  cache = {}
  package = _decode(_read(archive, "manifest.json", index["manifest"], cache))
  resources = {}
  for key, descriptor in refs.items():
   _key(key)
   resources[key] = _read(archive, None, descriptor, cache)
  _check(names == set(cache) | {"index.json"}, "unreferenced member")
  return package, resources


def loads(blob: bytes) -> tuple[dict, dict[str, bytes]]:
 """Read in memory, checking structure, lengths and digests before returning."""
 try:
  return _load(blob)
 except (zipfile.BadZipFile, KeyError, OSError, EOFError, RuntimeError,
         struct.error, zlib.error, OverflowError) as exc:
  raise ValueError("invalid MDP container") from exc
