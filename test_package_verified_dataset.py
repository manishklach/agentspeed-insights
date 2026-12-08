import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from tools import package_verified_dataset as packager


class PublicDatasetPackagingTests(unittest.TestCase):
    def test_bundle_is_deterministic_and_checksums_replay(self):
        first = packager.build_bundle()
        self.assertEqual(first, packager.build_bundle())
        with ZipFile(io.BytesIO(first)) as bundle:
            self.assertEqual(bundle.namelist(), [
                "DATASET_CARD.md", "SHA256SUMS", "attempts.jsonl", "provenance.json",
                "summary.json", "verified-browser-v1.schema.json",
            ])
            for entry in bundle.read("SHA256SUMS").decode().splitlines():
                expected, path = entry.split("  ", 1)
                self.assertEqual(hashlib.sha256(bundle.read(path)).hexdigest(), expected)
            summary = json.loads(bundle.read("summary.json"))
            provenance = json.loads(bundle.read("provenance.json"))
            self.assertEqual(provenance["attempt_count"], 30)
            self.assertFalse(provenance["uses_live_model"])
            self.assertEqual(provenance["trace_sha256"], packager.TRACE_SHA256)
            self.assertEqual(summary["byVariant"]["A"]["verifiedWithinBudget"], 10)
            self.assertEqual(summary["byVariant"]["B"]["verifiedWithinBudget"], 15)
            self.assertEqual(summary["modelCalls"], 0)

    def test_local_bundle_preserves_all_failed_model_trials(self):
        with ZipFile(io.BytesIO(packager.build_bundle("local-model"))) as bundle:
            provenance = json.loads(bundle.read("provenance.json"))
            summary = json.loads(bundle.read("summary.json"))
            self.assertTrue(provenance["uses_live_model"])
            self.assertEqual(provenance["attempt_count"], 6)
            self.assertEqual(summary["modelCalls"], 6)
            self.assertEqual([summary["byVariant"][v]["verifiedWithinBudget"] for v in "AB"], [0, 0])

    def test_unreviewed_log_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "not the reviewed synthetic archive"):
            packager.reviewed_trace(b'{"userData":"sensitive"}\n')

    def test_command_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "dataset.zip"
            cmd = [sys.executable, str(packager.ROOT / "tools/package_verified_dataset.py"), "--output", str(target)]
            first = subprocess.run(cmd, capture_output=True, check=True)
            self.assertIn(hashlib.sha256(target.read_bytes()).hexdigest().encode(), first.stdout)
            data = target.read_bytes()
            second = subprocess.run(cmd, capture_output=True)
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual(target.read_bytes(), data)
