import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from stamp_release import FILES, stamp


class ReleaseStampTests(unittest.TestCase):
    def test_manifest_matches_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            for name in FILES:
                (build / name).write_text(
                    '<meta name="espectro-build" content="development">'
                    if name == "index.html" else name, encoding="utf-8"
                )
            commit = "a" * 40
            result = stamp(build, commit, False)
            self.assertIn(commit, (build / "index.html").read_text())
            self.assertEqual(result, json.loads((build / "release.json").read_text()))
            for name in FILES:
                data = (build / name).read_bytes()
                self.assertEqual(result["files"][name]["sha256"],
                                 hashlib.sha256(data).hexdigest())
                self.assertEqual(result["files"][name]["bytes"], len(data))

    def test_missing_bundle_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                stamp(Path(tmp), "a" * 40, False)


if __name__ == "__main__":
    unittest.main()
