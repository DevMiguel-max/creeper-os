"""Ensaios locais de contrato. Nenhum dispositivo é montado ou modificado."""
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess as sp
import sys
import tempfile
import types
import unittest
from unittest.mock import patch, Mock
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "development"
sys.path.insert(0, str(LAB/"lib"))
import common as c
import install
import maintenance as m
import power
import single
import tools


def disk():
    return dict(path="/dev/vda", type="disk", size=80 * 2**30, rm=False, ro=False, diskseq="56",
                mountpoints=[None], **{"log-sec": 512})


class Installer(unittest.TestCase):
    def test_layout(self):
        for uefi in [True, False]:
            for profile in ["gamer", "dev"]:
                obj = install.configuration(disk(), profile, "linux", uefi)
                self.assertEqual(obj["bootloader_config"]["bootloader"], "Systemd-boot" if uefi else "Grub")
                self.assertIn(profile.title(), obj["profile_config"]["profile"]["main"])
                self.assertFalse(obj["silent"])
                self.assertNotIn("password", json.dumps(obj))
                device, = obj["disk_config"]["device_modifications"]
                self.assertEqual(device["device"], "/dev/vda")
                self.assertTrue(device["wipe"])
                boot, root = device["partitions"]
                self.assertEqual("esp" in boot["flags"], uefi)
                self.assertEqual(boot["start"]["value"] + boot["size"]["value"], root["start"]["value"])
                self.assertEqual(root["size"]["value"] + root["start"]["value"], 80 * 1024 - 1)
                self.assertEqual(root["fs_type"], "btrfs")
                self.assertIn({"name": "@", "mountpoint": "/"}, root["btrfs"])
                self.assertTrue(obj["swap"]["enabled"])

    def test_exclusions(self):
        for change in [{"type":"loop"}, {"tran":"usb"}, {"ro":True}, {"diskseq":None},
                       {"size":10}, {"mountpoints":["/"]}, {"fstype":"iso9660"},
                       {"children":[dict(disk(), type="part", mountpoints=["/run/archiso"])]},
                       {"children":[dict(disk(), type="part", children=[{}])]}, {"rm":True}]:
            self.assertFalse(install.eligible(disk() | change, True))
        self.assertFalse(install.eligible(disk() | {"size": 2**41}, False))

    def test_gpus(self):
        hybrid = c.resolve("gamer", "linux-zen", {"0x8086", "0x10de", "0x1002"}, True)
        self.assertTrue({"linux-zen-headers", "lib32-vulkan-intel", "vulkan-radeon", "nvidia-open-dkms",
                         "lib32-nvidia-utils", "steam"} <= set(hybrid["packages"]))
        with self.assertRaises(ValueError):
            c.resolve("gamer", "linux", {"0x10de"}, False)
        self.assertIn("vulkan-swrast", c.video(set(), "linux", False))
        self.assertEqual(set(c.resolve("dev", "linux", set(), False)["units"]),
                         {"libvirtd.socket", "docker.socket"})

    def test_lab_isolation(self):
        functions = runpy.run_path(str(LAB/"prepare-profile"))
        with tempfile.TemporaryDirectory() as work, patch("tempfile.mkdtemp", return_value=work):
            with contextlib.redirect_stdout(io.StringIO()):
                functions["prepare"]()
            dest = Path(work)
            iso = dest / "profiledef.sh"
            sp.run(["bash", "-n", iso], check=True)
            self.assertIn("creeper-os-lab", iso.read_text())
            self.assertIn("creeper-measure M2 live", (dest/"airootfs/etc/systemd/system/creeper-baseline.service").read_text())
            self.assertNotIn("archinstall", (ROOT/"archiso/packages.x86_64").read_text().split())
            self.assertIn("archinstall", (dest/"packages.x86_64").read_text().split())
            self.assertFalse((ROOT/"archiso/airootfs/etc/sudoers.d/creeper-live").exists())
            for src in (LAB/"bin").iterdir():
                sp.run(["bash", "-n", src], check=True)
                self.assertEqual(src.read_bytes(), (dest/"airootfs/usr/local/bin"/src.name).read_bytes())

    def test_profile_integration_with_fake_session(self):
        class Profile:
            def __init__(self, name, kind):
                self.name = name
        module = types.SimpleNamespace(Profile=Profile, ProfileType=types.SimpleNamespace(Custom=1))
        with patch.dict(sys.modules, {"archinstall.default_profiles.profile":module}):
            api = runpy.run_path(str(LAB/"lib/arch_profile.py"))
        with tempfile.TemporaryDirectory() as work:
            dest = Path(work)
            plan = c.resolve("dev", "linux", set(), False)
            session = Mock(target=dest)
            (dest / "boot/loader/entries").mkdir(parents=True)
            (dest / "boot/vmlinuz-linux").touch()
            entry = dest/"boot/loader/entries/test.conf"
            entry.write_text("title Arch Linux (linux)")
            original = Path.read_text
            def read(path, *args, **kwargs):
                if str(path) == "/run/creeper-install/plan.json":
                    return json.dumps(plan)
                return original(path, *args, **kwargs)
            copier = api["copy"]
            def copy(source, target):
                src = ROOT/"archiso/airootfs"/source.relative_to("/")
                if src.exists():
                    copier(src, target)
            profile = api["Dev"]()
            with patch.object(Path, "read_text", read), patch.object(c,"package"), patch.object(c,"output", return_value="docker"):
                with patch.dict(profile.install.__globals__, copy=copy):
                    profile.install(session)
            self.assertIn("Welcome to Creeper OS", entry.read_text())
            self.assertNotIn("docker", json.loads((dest/"var/lib/creeper/profile.json").read_text())["owned"])
            self.assertNotIn("Live XFCE", (dest/"etc/skel/.bashrc").read_text())
            self.assertFalse((dest/"etc/sudoers.d/creeper-live").exists())
            keys = next(dest.rglob("xfce4-keyboard-shortcuts.xml"))
            self.assertIn("<Super>F11", [k.get("name") for k in ET.parse(keys).iter("property")])
            session.enable_service.assert_called_with(["docker.socket", "libvirtd.socket"])


class Recovery(unittest.TestCase):
    def test_profile_ownership(self):
        rm, add, owned = m.delta({"owned":["steam","git"]},
                                 {"packages":["docker","git"], "local":"devcontainer-cli"},
                                 {"steam","git","docker","other"})
        self.assertEqual(rm, ["steam"])
        self.assertEqual(add, ["devcontainer-cli"])
        self.assertEqual(owned, ["devcontainer-cli","git"])

    def test_failed_snapshot_blocks_pacman(self):
        with patch.dict(os.environ, SUDO_UID="1000"), patch.object(m.pwd, "getpwuid"), \
             patch.object(m, "exclusive", contextlib.nullcontext), patch.object(Path, "read_text", return_value='{"profile":"dev"}'), \
             patch.object(m, "snapshot", side_effect=RuntimeError), patch.object(c, "run") as run:
            with self.assertRaises(RuntimeError):
                m.update()
            run.assert_not_called()

    def test_aur_partial(self):
        with patch.dict(os.environ, SUDO_UID="1000"), patch.object(m.pwd, "getpwuid"), \
             patch.object(m, "exclusive", contextlib.nullcontext), patch.object(Path, "read_text", return_value='{"profile":"dev"}'), \
             patch.object(m, "snapshot"), patch.object(c, "run") as run, \
             patch.object(sp, "run", side_effect=sp.CalledProcessError(1, "paru")):
            with self.assertRaisesRegex(RuntimeError, "parcial"):
                m.update()
            run.assert_called_once_with("pacman", "-Syu")

    def test_fstab(self):
        text = "UUID=x / btrfs rw,subvolid=257,subvol=/@ 0 0\nUUID=x /home btrfs subvolid=258,subvol=/@home 0 0\n"
        self.assertEqual(m.named_root(text), text.replace("subvolid=257,", ""))
        with self.assertRaises(ValueError):
            m.named_root("UUID=x / btrfs subvolid=257 0 0")

    def test_rollback_in_scratch(self):
        for fail in [False, True]:
            with tempfile.TemporaryDirectory() as temp:
                top = Path(temp)
                current, boot = top/"@", top/"fat"
                boot.mkdir()
                (boot/"vmlinuz-linux").write_text("new")
                snap = current/".snapshots/1/snapshot"
                (snap/".snapshots").mkdir(parents=True)
                (snap/"etc").mkdir()
                (snap/"etc/fstab").write_text("UUID=x / btrfs subvol=@ 0 0\n")
                backup = snap/"var/lib/creeper/recovery"
                (backup/"boot").mkdir(parents=True)
                (backup/"boot/vmlinuz-linux").write_text("old")
                uuids = {"/": "foo", "/boot": "bar"}
                c.save(backup/"uuid.json", uuids)
                (current/"sentinel").touch()
                def fake(*cmd):
                    if cmd[:3] == ("btrfs","subvolume","snapshot"):
                        shutil.copytree(*cmd[-2:])
                    if cmd[0] == "rsync":
                        shutil.copytree(*cmd[-2:], dirs_exist_ok=True)
                        if fail and "recovery" in cmd[-2]:
                            raise OSError("simulated")
                with patch.object(c, "run", fake), patch.object(os, "sync"), contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(ValueError):
                        m.cutover(top, boot, 1, {})
                    if fail:
                        with self.assertRaises(OSError):
                            m.cutover(top, boot, 1, uuids)
                    else:
                        m.cutover(top, boot, 1, uuids)
                self.assertTrue(snap.is_dir())
                self.assertEqual((current/"sentinel").exists(), fail)
                self.assertEqual((boot/"vmlinuz-linux").read_text(), "new" if fail else "old")


class Runtime(unittest.TestCase):
    def test_xrandr(self):
        x = "eDP-1 connected primary 1920x1080+0+0\n   1920x1080   60.01*+\n   1280x720   59.98\n"
        self.assertEqual(power.resolution(x), ("eDP-1", "1920x1080", "60.01", "1280x720"))
        self.assertIsNone(power.resolution(x + x))

    def test_priority_restore(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(power, "CPU", Path(tmp)), \
             patch.object(power, "STATE", Path(tmp)/"state"), patch.object(power, "identity", return_value="new"), \
             patch.object(power, "set_priority") as restore:
            pol = Path(tmp)/"policy0"
            pol.mkdir()
            power.restore({"priorities":[[456, "old", 0, "0", "0"]], "uid":1000, "governors":{"policy0":"schedutil"}})
            restore.assert_not_called()
            self.assertEqual((pol/"scaling_governor").read_text(), "schedutil")

    def test_single_app(self):
        for app in ("pipewire", "wireplumber", "firefox", "discord", "wget", "transmission-gtk"):
            self.assertTrue(single.BLOCKED.search(app))
        with patch.object(c, "output", side_effect=["123", "_NET_WM_PID(CARDINAL) = 456"]):
            self.assertEqual(single.focus(), 456)
        with patch.object(c, "output", side_effect=["123", "missing"]):
            with self.assertRaises(ValueError):
                single.focus()

    def test_history_and_arguments(self):
        with self.assertRaises(ValueError):
            tools.benchmark("rede", "--option")
        with tempfile.TemporaryDirectory() as tmp, patch.object(tools, "HISTORY", Path(tmp)):
            for n in range(2):
                c.save(Path(tmp)/f"cpu-{n}.json", {"status":0, "command":["cpu"], "output":str(n)})
            self.assertIn("+1", tools.compare("cpu"))


class Qualification(unittest.TestCase):
    def test_active_dev_blocks_switch(self):
        with patch.object(sp, "call", return_value=0):
            with self.assertRaisesRegex(ValueError, "docker.service"):
                m.ensure_inactive({"profile":"dev"})

    def test_battery_median_and_invalid(self):
        compare = runpy.run_path(str(LAB / "battery.py"))["compare"]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for report in ("a.csv", "b.csv"):
                (root/report).write_text("synthetic")
            path = root/"pairs.csv"
            path.write_text("ordem,base_w,economia_w,base_csv,economia_csv\n"
                            "AB,10,9,a.csv,b.csv\nBA,10,12,a.csv,b.csv\nAB,10,8,a.csv,b.csv\n")
            gains, median = compare(path)
            self.assertEqual(gains, [10,-20,20])
            self.assertEqual(median, 10)
            path.write_text(path.read_text().replace("10,9","0,9"))
            with self.assertRaises(ValueError):
                compare(path)

    def test_reclaim_only_zram(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(Path, "read_text", return_value="header\n/dev/zram0 partition\n/dev/vda3 partition\n"):
                single.reclaim(Path(tmp))
            file = Path(tmp)/"memory.reclaim"
            self.assertFalse(file.exists())
            with patch.object(Path, "read_text", return_value="header\n/dev/zram0 partition\n"):
                single.reclaim(Path(tmp))
            self.assertEqual(file.read_text(), "16M swappiness=200")
