from io import BytesIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

from mdp import container


def rewrite(blob, modify):
 with ZipFile(BytesIO(blob)) as z:
  entries = {key: z.read(key) for key in z.namelist()}
 modify(entries)
 out = BytesIO()
 with ZipFile(out, "w", compression=ZIP_DEFLATED) as z:
  for key, raw in entries.items():
   z.writestr(key, raw)
 return out.getvalue()


class ContainerTests(unittest.TestCase):
 def setUp(self):
  self.package = json.loads((Path(__file__).resolve().parents[1] / "examples" /
                             "lesson-a.json").read_text(encoding="utf-8"))
  self.resources = {"voice": b"shared", "track.b": b"shared", "clip-2": b"123"}
  self.blob = container.dumps(self.package, self.resources)

 def test_roundtrip_and_content_dedup(self):
  self.assertEqual(container.loads(self.blob), (self.package, self.resources))
  self.assertEqual(container.loads(container.dumps(self.package)), (self.package, {}))
  with ZipFile(BytesIO(self.blob)) as z:
   self.assertEqual(len(z.namelist()), 4)
  again = container.dumps(self.package, dict(reversed(list(self.resources.items()))))
  self.assertEqual(self.blob, again)
  self.assertEqual(container.loads(rewrite(self.blob, lambda files: None)),
                   (self.package, self.resources))

 def test_tamper_and_missing(self):
  with ZipFile(BytesIO(self.blob)) as z:
   key = next(name for name in z.namelist() if name.startswith("blobs/"))
  for change in (lambda files: files.update({key: b"modified"}),
                 lambda files: files.update({"manifest.json": b"{}"}),
                 lambda files: files.pop(key),
                 lambda files: files.update({"../escape": b""}),
                 lambda files: files.update({"blobs/" + "0" * 64: b""}),
                 lambda files: files.update({"index.json": b'{"a":1,"a":2}'})):
   with self.assertRaises(ValueError):
    container.loads(rewrite(self.blob, change))

 def test_invalid_inputs(self):
  for invalid in (b"", b"short", self.blob[:-1], self.blob + b"trailing"):
   with self.assertRaises(ValueError):
    container.loads(invalid)
  for key in ("", ".", "..", "../x", "a/b", "a\\b", "C:x", "a\x00b"):
   with self.assertRaises(ValueError):
    container.dumps({}, {key: b"0"})
  for value in (float("nan"), float("inf"), 2**53, {1: 2}):
   with self.assertRaises(ValueError):
    container.dumps({"value": value})

 def test_expanded_limit(self):
  compressed = rewrite(container.dumps({}, {"sample": b"A" * 20000}), lambda _: None)
  self.assertLess(len(compressed), 4096)
  with patch.object(container, "MAX_BYTES", 4096):
   with self.assertRaisesRegex(ValueError, "expanded"):
    container.loads(compressed)
