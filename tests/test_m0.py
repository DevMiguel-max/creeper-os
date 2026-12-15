import hashlib
from pathlib import Path
import runpy
import subprocess
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT/"archiso"
LIVE = PROFILE/"airootfs"
VERIFY = runpy.run_path(str(ROOT/"scripts/verify-boot.py"))["verify"]


class Profile(unittest.TestCase):
    def test_shell(self):
        for path in [ROOT/"scripts/build", PROFILE/"profiledef.sh",
                     LIVE/"usr/local/bin/creeper-measure", LIVE/"etc/skel/.bash_profile",
                     LIVE/"etc/skel/.xinitrc"]:
            subprocess.run(["bash", "-n", path], check=True)

    def test_packages(self):
        packages = (PROFILE/"packages.x86_64").read_text().splitlines()
        self.assertEqual(len(packages), len(set(packages)))
        self.assertTrue({"base", "linux", "syslinux", "mkinitcpio-archiso",
                         "zram-generator", "xfwm4", "xfce4-settings", "xfce4-panel",
                         "xorg-xinit", "xorg-server", "python", "xdotool"} <= set(packages))
        self.assertFalse({"lightdm", "sddm", "docker", "libvirt", "openssh"} & set(packages))
        self.assertIn("SigLevel = Required DatabaseOptional", (PROFILE/"pacman.conf").read_text())

    def test_boot_and_login(self):
        for path in ("syslinux/syslinux.cfg", "grub/grub.cfg"):
            data = (PROFILE/path).read_text()
            for word in ("vmlinuz-linux", "initramfs-linux.img", "copytoram=n",
                         "archisosearchuuid=%ARCHISO_UUID%", "%INSTALL_DIR%"):
                self.assertIn(word, data)
        system = LIVE/"etc/systemd/system"
        self.assertEqual((system/"multi-user.target.wants/creeper-baseline.service").resolve(),
                         system/"creeper-baseline.service")
        self.assertIn("--autologin live", (system/"getty@tty1.service.d/autologin.conf").read_text())
        self.assertTrue(all(r.split(":")[1] in ("!", "*") for r in
                            (LIVE/"etc/shadow").read_text().splitlines()))
        self.assertIn("[zram0]", (LIVE/"etc/systemd/zram-generator.conf").read_text())

    def test_identity(self):
        self.assertIn('PRETTY_NAME="Creeper OS"', (LIVE/"etc/os-release").read_text())
        self.assertIn("ID_LIKE=arch", (LIVE/"etc/os-release").read_text())
        for path in [LIVE/"etc/issue", LIVE/"etc/motd", LIVE/"etc/skel/.bashrc",
                     PROFILE/"grub/grub.cfg", PROFILE/"syslinux/syslinux.cfg"]:
            self.assertIn("Welcome to Creeper OS", path.read_text())
        self.assertEqual((LIVE/"usr/share/pixmaps/creeper-os.png").read_bytes(),
                         (LIVE/"usr/local/share/creeper/cristal.png").read_bytes())

    def test_desktop(self):
        config = LIVE/"etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml"
        channels = {p.stem: ET.parse(p) for p in config.glob("*.xml")}
        for name, doc in channels.items():
            self.assertEqual(doc.getroot().get("name"), name)
        self.assertEqual(channels["xfwm4"].find(".//property[@name='button_layout']").get("value"), "O|HMC")
        keys = {p.get("name"):p.get("value") for p in
                channels["xfce4-keyboard-shortcuts"].iter("property")}
        for side in ("Left", "Right", "Up", "Down"):
            self.assertEqual(keys["<Super>"+side], f"tile_{side.lower()}_key")
        self.assertEqual(keys["<Alt>F4"], "close_window_key")
        self.assertEqual(keys["<Super>d"], "show_desktop_key")
        for name in ["serra", "cristal"]:
            self.assertEqual((LIVE/f"usr/local/share/creeper/{name}.png").read_bytes()[:8],
                             bytes.fromhex("89504e470d0a1a0a"))

    def test_bios_direct_boot(self):
        cfg = (PROFILE/"syslinux/syslinux.cfg").read_text()
        directives = [line.split()[0] for line in cfg.splitlines() if line and not line.startswith("#")]
        self.assertFalse({"SERIAL", "UI", "MENU"} & set(directives))
        for expected in ["PROMPT 0", "DEFAULT creeper", "LABEL creeper", "SAY Welcome to Creeper OS"]:
            self.assertIn(expected, cfg)
        self.assertNotIn("ttyS0", cfg)
        fix = runpy.run_path(str(ROOT/"scripts/fix-m0-bios.py"))
        original = b"SERIAL 0 115200\nUI menu.c32\nAPPEND archisosearchuuid=2026-12-15-13-15-52-00 console=tty0"
        patch = fix["direct_config"](original)
        self.assertEqual(len(patch), fix["LENGTH"])
        self.assertIn(b"archisosearchuuid=2026-12-15-13-15-52-00", patch)
        self.assertNotIn(b"%", patch)
        with self.assertRaises(ValueError):
            fix["direct_config"](b"invalid")

    def test_smem(self):
        self.assertEqual(hashlib.sha256((LIVE/"usr/local/bin/smem").read_bytes()).hexdigest(),
                         "9925b244c6219902fe780c2f227517a4ec367f6647e5f52bfb7d500e19cb97cf")


class Gate(unittest.TestCase):
    @staticmethod
    def synthetic(peak):
        rows = ["CREEPER_BEGIN milestone=M0 firmware=BIOS", "XFCE_READY settle_seconds=60"]
        for i, n in enumerate((301, peak, 320), 1):
            rows += [f"Mem:  2000  {n}  1000  20  100  1500", f"SAMPLE index={i} used_mib={n}"]
        rows += [f"PEAK used_mib={peak} ceiling_mib=500", "/dev/zram0 partition 1024 0 100",
                 "UNIT memory_current_bytes", "Startup finished in 2.0s", "PID User Name USS PSS RSS",
                 "0 loaded units listed.", "CREEPER_END status=0"]
        return "\r\n".join(rows)

    def test_wrong_firmware_or_milestone(self):
        with self.assertRaises(ValueError):
            VERIFY(self.synthetic(410), "UEFI")
        with self.assertRaises(ValueError):
            VERIFY(self.synthetic(410), "BIOS", "M1")

    def test_boundary(self):
        self.assertEqual(VERIFY(self.synthetic(499), "BIOS"), 499)
        for invalid in (500, 501):
            with self.assertRaises(ValueError):
                VERIFY(self.synthetic(invalid), "BIOS")

    def test_incomplete_or_inconsistent(self):
        for what in ("XFCE_READY", "firmware=BIOS", "SAMPLE index=3", "/dev/zram0",
                     "CREEPER_END status=0", "Mem:", "UNIT memory_current_bytes", "PEAK", "0 loaded units listed.",
                     "USS PSS RSS", "Startup finished in "):
            with self.subTest(what=what), self.assertRaises(ValueError):
                VERIFY(self.synthetic(400).replace(what, "", 1), "BIOS")
