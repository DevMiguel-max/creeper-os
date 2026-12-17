from pathlib import Path
import runpy
import tempfile
import unittest

import test_m0

ROOT = Path(__file__).resolve().parents[1]
CHECK = runpy.run_path(str(ROOT/"scripts/check-iso.py"))
PACK = runpy.run_path(str(ROOT/"scripts/repack-m1"))
PROFILE = runpy.run_path(str(ROOT/"scripts/profile-m1"))
PUBLISH = runpy.run_path(str(ROOT/"scripts/publish-m1"))
LOADER = ROOT/"versions/m1.1/efiboot/loader"


class BootM11(unittest.TestCase):
    def test_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            profile = Path(folder)
            PROFILE["compose"](profile, compatibility=True)
            script = (profile/"profiledef.sh").read_text()
            self.assertIn("uefi.systemd-boot", script)
            self.assertIn("bios.syslinux", script)
            self.assertIn("creeper-os-m1.1", script)
            self.assertNotIn("uefi.grub", script)
            conf = (profile/"efiboot/loader/loader.conf").read_text()
            self.assertIn("default 01-creeper.conf", conf.splitlines())
            self.assertIn("timeout 8", conf.splitlines())
            self.assertEqual(len(list((profile/"efiboot/loader/entries").glob("*.conf"))), 3)

    def test_options(self):
        uuid = PACK["UUID"]
        for name, mode in [("01-creeper", "basic"), ("02-native", "native"), ("03-debug", "debug")]:
            text = (LOADER/f"entries/{name}.conf").read_text()
            text = text.replace("%ARCHISO_UUID%", uuid).replace("%INSTALL_DIR%", "creeper").replace("%ARCH%", "x86_64")
            CHECK["verify_options"](text, uuid, mode)
            for broken in [text.replace(uuid, "wrong"), text.replace("console=tty0", "console=ttyS0 console=tty0"),
                           text.replace("vmlinuz-linux", "missing"), text+"options nomodeset\n",
                           text.replace("systemd.mask=systemd-loop@.service", "")]:
                with self.assertRaises(ValueError):
                    CHECK["verify_options"](broken, uuid, mode)
            with self.assertRaises(ValueError):
                CHECK["verify_options"](text, uuid, "native" if mode != "native" else "basic")

    def test_repack_rejects_other_image(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder)/"other.iso"
            out = Path(folder)/"out"
            src.write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                PACK["main"](src, out)
            self.assertFalse(out.exists())
            self.assertEqual(src.read_bytes(), b"invalid")

    def test_failed_unit_cannot_be_hidden_by_clean_user_session(self):
        text = test_m0.Gate.synthetic(340).replace("0 loaded units listed.",
                                                    "1 loaded units listed.\n0 loaded units listed.")
        with self.assertRaisesRegex(ValueError, "unidades"):
            test_m0.VERIFY(text, "BIOS")

    def test_separate_manifests(self):
        path = ROOT/"results/M1.1/SHA256SUMS"
        self.assertIn(PACK["ISO"], PUBLISH["expected"](path, "M1.1"))
        with self.assertRaises(ValueError):
            PUBLISH["expected"](path)
        with self.assertRaises(ValueError):
            PUBLISH["missing"]({"tag_name": "v0.2.0-m1", "assets": []}, {}, "v0.2.1-m1.1")
