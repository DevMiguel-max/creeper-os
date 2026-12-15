from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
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
