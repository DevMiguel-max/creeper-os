from pathlib import Path
import configparser
import runpy
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = runpy.run_path(str(ROOT/"scripts/profile-m1"))["compose"]


class LivePower(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.profile = Path(tmp.name)
        self.live = COMPOSE(self.profile, m12=True)
        self.xfce = self.live/"etc/skel/.config/xfce4"
        self.channels = self.xfce/"xfconf/xfce-perchannel-xml"

    def test_panel_launches_power_menu(self):
        panel = ET.parse(self.channels/"xfce4-panel.xml")
        launcher = panel.find(".//property[@value='launcher']")
        name = launcher.get("name")
        ids = panel.findall(".//property[@name='plugin-ids']/value")
        self.assertIn(name.split("-")[1], [i.get("value") for i in ids])
        self.assertEqual(launcher.find("property[@name='show-label']").get("value"), "true")
        desktop = launcher.find("property[@name='items']/value").get("value")
        path = self.xfce/"panel"/name.replace("plugin", "launcher")/desktop
        self.assertEqual(path.read_bytes(), (self.live/"usr/share/applications"/desktop).read_bytes())
        cfg = configparser.ConfigParser()
        cfg.read(path)
        self.assertEqual(cfg["Desktop Entry"]["Name"], "Energia")
        self.assertEqual(cfg["Desktop Entry"]["Exec"], "/usr/local/bin/creeper-power")

    def test_session_shortcut_and_welcome(self):
        keys = ET.parse(self.channels/"xfce4-keyboard-shortcuts.xml")
        shortcut = keys.find(".//property[@name='<Super>x']")
        self.assertEqual(shortcut.get("value"), "creeper-power")
        for name in ("creeper-power", "creeper-welcome"):
            file = self.live/"usr/local/bin"/name
            compile(file.read_bytes(), name, "exec")
        welcome = (self.live/"usr/local/bin/creeper-welcome").read_text()
        self.assertIn('Gtk.Button(label="Energia")', welcome)
        self.assertIn("Win + X", welcome)
        self.assertIn("self.remaining = 10", welcome)
        measure = (self.live/"usr/local/bin/creeper-measure").read_text()
        self.assertIn("creeper-(welcome|power)", measure)
        self.assertIn("XFCE_READY settle_seconds=60", measure)

    def test_live_boot(self):
        self.assertIn("timeout 3", (self.profile/"efiboot/loader/loader.conf").read_text().splitlines())
        self.assertIn("systemd.show_status=yes", (self.profile/"syslinux/syslinux.cfg").read_text())
        for name in ("creeper-boot", "creeper-power"):
            self.assertIn(f'file_permissions["/usr/local/bin/{name}"]="0:0:755"',
                          (self.profile/"profiledef.sh").read_text())
        for name in ("etc/skel/.bash_profile", "etc/skel/.xinitrc", "usr/local/bin/creeper-boot",
                     "usr/local/bin/creeper-measure"):
            subprocess.run(["bash", "-n", self.live/name], check=True)
        self.assertIn("creeper-boot.log", (self.live/"etc/skel/.xinitrc").read_text())
        self.assertIn("creeper-boot.log", (self.live/"etc/skel/.bash_profile").read_text())

    def test_ldconfig_fallback(self):
        dropin = self.live/"etc/systemd/system/ldconfig.service.d/creeper-live.conf"
        command = dropin.read_text().split("ExecCondition=")[1].strip()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache = root/"cache"
            flag = root/"flag"
            cmd = command.replace("/etc/ld.so.cache", str(cache)).replace("/run/archiso", str(flag))
            def check():
                return subprocess.run(["sh", "-c", cmd]).returncode

            flag.mkdir()
            self.assertEqual(check(), 0)
            cache.touch()
            self.assertEqual(check(), 0)
            cache.write_bytes(b"cache")
            self.assertEqual(check(), 1)
            flag.rmdir()
            self.assertEqual(check(), 0)
