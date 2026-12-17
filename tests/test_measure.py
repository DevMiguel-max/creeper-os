"""Exercita o coletor real com relógio, desktop e free simulados."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
VERIFY = runpy.run_path(str(ROOT/"scripts/verify-boot.py"))["verify"]
SOURCE = (ROOT/"archiso/airootfs/usr/local/bin/creeper-measure").read_text()
LOOP = SOURCE[SOURCE.index("busy() {"):SOURCE.index("cat /proc/swaps")]


def measure(start=0, end=0, used=410, desktop=0):
    stubs = """
set -Eeuo pipefail
unset SECONDS
SECONDS=0
uid=1000
sleep() { SECONDS=$((SECONDS+$1)); }
pgrep() { ((SECONDS >= start && SECONDS < end)); }
ready() { return "$desktop"; }
diagnose() { echo DIAGNOSTICO; }
free() { printf 'Mem: 2000 %s 0 0 0 0 t=%s\n' "$fake_used" "$SECONDS"; }
"""
    args = f"start={start} end={end} fake_used={used} desktop={desktop}\n"
    return subprocess.run(["bash", "-c", args + stubs + LOOP + 'exit "$status"'],
                          capture_output=True, text=True, timeout=5)


class Measurement(unittest.TestCase):
    def test_clean_session(self):
        proc = measure()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("WAIT", proc.stdout)
        self.assertIn("t=60", proc.stdout)
        self.assertIn("t=70", proc.stdout)
        self.assertEqual(proc.stdout.count("SAMPLE "), 3)

    def test_interruptions_restart_full_series(self):
        for start in (0, 62):
            with self.subTest(start=start):
                proc = measure(start, 70)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(proc.stdout.count("WAIT "), 1)
                self.assertEqual(proc.stdout.count("RESUME "), 1)
                self.assertNotIn("t=60", proc.stdout)
                for t in (130, 135, 140):
                    self.assertIn(f"t={t}", proc.stdout)
                self.assertEqual(proc.stdout.count("SAMPLE "), 3)

    def test_inconclusive_is_not_a_pass(self):
        proc = measure(0, 350)
        self.assertEqual(proc.returncode, 75, proc.stderr)
        self.assertNotIn("PEAK", proc.stdout)
        with self.assertRaisesRegex(ValueError, "inconclusiva"):
            VERIFY("CREEPER_BEGIN milestone=M1 firmware=BIOS\n" + proc.stdout +
                   "CREEPER_END status=75\n", "BIOS", "M1")

    def test_over_budget_survives_interruption(self):
        proc = measure(62, 90, used=500)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("PEAK used_mib=500", proc.stdout)
        self.assertIn("ERROR RAM", proc.stdout)

    def test_real_failure(self):
        proc = measure(desktop=1)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("ERROR desktop\nDIAGNOSTICO", proc.stdout)

    def test_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            profile = Path(folder)
            runpy.run_path(str(ROOT/"scripts/profile-m1"))["compose"](profile, m12=True)
            unit = (profile/"airootfs/etc/systemd/system/creeper-baseline.service").read_text()
            self.assertIn("creeper-measure M1 live", unit)
            self.assertIn("SuccessExitStatus=75", unit.splitlines())
            self.assertIn("creeper-os-m1.2", (profile/"profiledef.sh").read_text())
            self.assertIn("M1.2", (profile/"efiboot/loader/entries/01-creeper.conf").read_text())
