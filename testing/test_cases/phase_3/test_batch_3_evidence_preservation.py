"""
Regression test verifying that running the Phase 3 Batch 3 suite never mutates
pre-existing tracked evidence logs under testing/evidence/phase_3/batch_3/.
"""

import hashlib
import os
import subprocess
import sys
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from testing.test_cases.baseline_regression.evidence_guard import validate_evidence_directory

BATCH_3_EVIDENCE_DIR = os.path.join(REPO_ROOT, "testing", "evidence", "phase_3", "batch_3")


def _snapshot_directory_hashes(directory):
    """Return {relative_path: sha256_hexdigest} for all files inside directory."""
    hashes = {}
    for root, _, files in os.walk(directory):
        for name in sorted(files):
            full_path = os.path.join(root, name)
            rel_path = os.path.relpath(full_path, directory).replace("\\", "/")
            h = hashlib.sha256()
            with open(full_path, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    h.update(chunk)
            hashes[rel_path] = h.hexdigest()
    return hashes


class TestBatch3EvidencePreservation(unittest.TestCase):
    """Ensure Batch 3 suite execution preserves historical tracked evidence logs."""

    def test_validate_evidence_directory_refuses_populated_batch3_dir(self):
        """Existing populated batch_3 evidence dir must fail closed by default."""
        with self.assertRaises(FileExistsError):
            validate_evidence_directory(BATCH_3_EVIDENCE_DIR, allow_existing=False)

    def test_running_batch3_suite_does_not_modify_tracked_logs(self):
        """Running test_batch_3_factor_scaling leaves all tracked batch_3 files byte-identical."""
        before = _snapshot_directory_hashes(BATCH_3_EVIDENCE_DIR)
        expected_files = {
            "tc_reg_cap_stiffener_buckling.log",
            "tc_reg_geo_girder_count_alignment.log",
            "tc_reg_rpt_exec_summary_status.log",
            "pre_check/tc_reg_a01_factor_scaling.log",
            "post_check/tc_reg_a01_factor_scaling.log",
        }
        self.assertTrue(
            expected_files.issubset(before.keys()),
            f"Missing expected tracked logs: {sorted(expected_files - set(before.keys()))}",
        )

        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "testing.test_cases.phase_3.test_batch_3_factor_scaling"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Batch 3 suite failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )

        after = _snapshot_directory_hashes(BATCH_3_EVIDENCE_DIR)
        self.assertEqual(
            after,
            before,
            "Tracked files in testing/evidence/phase_3/batch_3/ were mutated during test execution.",
        )


if __name__ == "__main__":
    unittest.main()
