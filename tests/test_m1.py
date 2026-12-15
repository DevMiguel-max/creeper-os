from pathlib import Path
import json
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import test_m0

ROOT = Path(__file__).resolve().parents[1]
PROFILE = runpy.run_path(str(ROOT / "scripts/profile-m1"))


class LiveM1(unittest.TestCase):
    def test_compose(self):
        with tempfile.TemporaryDirectory() as dest:
            profile = Path(dest)
            live = PROFILE["compose"](profile)
            pkglist = (profile / "packages.x86_64").read_text().split()
            self.assertEqual(len(pkglist), len(set(pkglist)))
            self.assertTrue({"networkmanager", "pipewire", "pipewire-pulse", "wireplumber",
                             "pipewire-alsa", "python-gobject", "git", "base-devel"} <= set(pkglist))
            self.assertFalse({"docker", "libvirt", "archinstall"} & set(pkglist))
            self.assertFalse((live/"usr/local/share/man").exists())
            system = live/"etc/systemd/system"
            self.assertTrue((system/"multi-user.target.wants/NetworkManager.service").is_symlink())
            self.assertIn("M1 live", (system/"creeper-baseline.service").read_text())
            self.assertIn("creeper-welcome --login", (live/"etc/skel/.xinitrc").read_text())
            self.assertIn("creeper-os-m1", (profile/"profiledef.sh").read_text())
            xml = ET.parse(next((live/"etc/skel").rglob("xfce4-keyboard-shortcuts.xml")))
            keys = {item.get("name"):item.get("value") for item in xml.iter("property")}
            self.assertEqual(keys["<Super>w"], "creeper-welcome")
            self.assertIn("nmtui", keys["<Super>n"])
            self.assertEqual(keys["<Super>Left"], "tile_left_key")
            scripts = live/"usr/local/bin"
            for path in (profile/"profiledef.sh", live/"etc/skel/.xinitrc",
                         scripts/"creeper-measure", scripts/"creeper-check-session"):
                subprocess.run(["bash", "-n", path], check=True)
            compile((scripts/"creeper-welcome").read_bytes(), "creeper-welcome", "exec")
            self.assertNotIn("networkmanager", (ROOT/"archiso/packages.x86_64").read_text())

    def test_bad_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root/"untrusted.tar.zst"
            archive.write_bytes(b"not an official release")
            with self.assertRaises(ValueError):
                PROFILE["install_paru"](root, archive)
            self.assertFalse((root/"usr/local/bin/paru").exists())

    def test_measurement_requires_session_check(self):
        raw = test_m0.Gate.synthetic(350).replace("M0", "M1").replace(
            "XFCE_READY", "WELCOME_VISIBLE\nXFCE_READY").replace(
            "CREEPER_END", "SESSION_CHECK M1\nparu v2.2.1\nSESSION_CHECK OK\nCREEPER_END")
        self.assertEqual(test_m0.VERIFY(raw, "BIOS", "M1"), 350)
        for required in ("WELCOME_VISIBLE", "paru v2.2.1", "SESSION_CHECK OK"):
            with self.assertRaises(ValueError):
                test_m0.VERIFY(raw.replace(required, ""), "BIOS", "M1")


class ReleaseM1(unittest.TestCase):
    def setUp(self):
        self.publisher = runpy.run_path(str(ROOT/"scripts/publish-m1"))
        self.sums = self.publisher["expected"](self.publisher["SUMS"])
        self.release = {"tag_name": "v0.2.0-m1", "assets": [
            {"name": name, "digest": "sha256:"+digest, "state": "uploaded"}
            for name, digest in self.sums.items()
        ]}

    def test_detect_partial_upload(self):
        missing = self.publisher["missing"]
        self.assertEqual(missing(self.release, self.sums), [])
        self.release["assets"].pop(0)
        self.assertEqual(missing(self.release, self.sums), ["SHA256SUMS"])

    def test_reject_wrong_or_unfinished_asset(self):
        for change in ({"state": "starter"}, {"digest": None}, {"digest": "sha256:"+"0"*64}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                asset = self.release["assets"][1] | change
                self.publisher["missing"](self.release | {"assets": [asset]}, self.sums)

    def test_reject_wrong_tag(self):
        with self.assertRaises(ValueError):
            self.publisher["missing"](self.release | {"tag_name": "v0.1.0-m0"}, self.sums)

    def test_published_assets_are_read_only(self):
        main = self.publisher["main"]
        release = self.release | {"assets": [], "draft": False, "prerelease": True}
        with patch.dict(main.__globals__, gh=lambda *args: "12" if "--paginate" in args else json.dumps(release)):
            with self.assertRaisesRegex(ValueError, "rascunho"):
                main(ROOT)

    def test_refuse_corrupt_local_iso_before_upload(self):
        main = self.publisher["main"]
        release = self.release | {"assets": [], "draft": True, "prerelease": True}
        def read_only(*args):
            self.assertEqual(args[0], "api")
            return "12" if "--paginate" in args else json.dumps(release)
        with tempfile.TemporaryDirectory() as folder, patch.dict(main.__globals__, gh=read_only):
            iso = next(name for name in self.sums if name.endswith(".iso"))
            (Path(folder)/iso).write_bytes(b"incomplete")
            with self.assertRaisesRegex(ValueError, "local divergente"):
                main(Path(folder))


class AudioM1(unittest.TestCase):
    def test_stereo_tones(self):
        import math
        import struct
        import wave

        analyze = runpy.run_path(str(ROOT/"scripts/check-audio.py"))["analyze"]
        with tempfile.TemporaryDirectory() as tmp:
            recording = Path(tmp)/"test.wav"
            for frequency, channels, expected in [
                    (440, (0, 1), [5, 5]), (440, (0,), [5, 0]), (250, (0, 1), [0, 0])]:
                with self.subTest(frequency=frequency, channels=channels):
                    with wave.open(str(recording), "wb") as wav:
                        wav.setparams((2, 2, 44100, 0, "NONE", ""))
                        frames = bytearray()
                        for channel in channels:
                            for n in range(22050):
                                sample = int(4000*math.sin(2*math.pi*frequency*n/44100))
                                frames += struct.pack("<hh", sample if not channel else 0, sample if channel else 0)
                        wav.writeframes(frames)
                    self.assertEqual(analyze(recording)["tone_windows_lr"], expected)
