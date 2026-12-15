"""Perfis nativos carregados por archinstall, nunca por um hook de pós-boot."""
import json
from pathlib import Path
import shutil
import sys

from archinstall.default_profiles.profile import Profile, ProfileType

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as c


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_symlink():
        dst.unlink()
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        shutil.copy2(src, dst)


class Creeper(Profile):
    def __init__(self, variant):
        super().__init__("Creeper " + variant.title(), ProfileType.Custom)
        self.variant = variant

    def install(self, install_session):
        target = install_session.target
        plan = json.loads(Path("/run/creeper-install/plan.json").read_text())
        if plan["profile"] != self.variant or not (target / ("boot/vmlinuz-" + plan["kernel"])).is_file():
            raise ValueError("O plano do Creeper OS mudou")
        install_session.add_additional_packages(c.read("base.packages"))
        before = set(c.output("pacman", "--sysroot", str(target), "-Qq").split())
        install_session.add_additional_packages(plan["packages"])
        for rel in ["etc/systemd/zram-generator.conf", "etc/modules-load.d/creeper.conf",
                    "usr/local/share/creeper", "usr/local/share/licenses/smem",
                    "usr/local/lib/creeper", "usr/share/pixmaps/creeper-os.png",
                    "usr/share/applications/creeper-tools.desktop", "etc/os-release",
                    "etc/skel/.config/xfce4", "etc/skel/.config/gtk-3.0",
                    "etc/skel/.bash_profile", "etc/skel/.bashrc", "etc/skel/.xinitrc"]:
            copy(Path("/") / rel, target / rel)
        for name in ("creeper", "creeper-qualify", "creeper-update", "creeper-tools", "creeper-measure",
                     "creeper-power", "creeper-single", "creeper-welcome", "smem"):
            copy(Path("/usr/local/bin") / name, target / "usr/local/bin" / name)
        for name in (c.THIRD["base"], plan["local"]):
            c.package(name)
            install_session.arch_chroot(f"/usr/local/bin/creeper local {name}")
        # Nenhum preset, máscara, conta ou autorização sudo do live chega ao usuário.
        release = target / "etc/os-release"
        release.write_text(release.read_text().replace("Creeper OS Live", "Creeper OS Desktop")
                           .replace("VARIANT_ID=live", "VARIANT_ID=desktop"))
        for entry in (target/"boot/loader/entries").glob("*.conf"):
            entry.write_text(entry.read_text().replace("Arch Linux (", "Welcome to Creeper OS ("))
        grub = target / "etc/default/grub"
        if grub.is_file():
            with grub.open("a") as config:
                config.write('\nGRUB_DISTRIBUTOR="Creeper OS"\n')
            install_session.arch_chroot("grub-mkconfig -o /boot/grub/grub.cfg")
        (target / "etc/gamemode.ini").write_text("[general]\ndesiredgov=performance\nrenice=0\nioprio=off\n")
        (target / "etc/issue").write_text("Welcome to Creeper OS\n")
        (target / "etc/motd").write_text("Welcome to Creeper OS · Win+Espaço abre o menu\n")
        skel = target / "etc/skel"
        shell = skel / ".bashrc"
        shell.write_text(shell.read_text().replace("Live XFCE  ·  sessão temporária", "XFCE  ·  Creeper Tools"))
        xinit = skel / ".xinitrc"
        xinit.write_text(xinit.read_text().replace("exec xfwm4", "creeper-welcome &\nexec xfwm4"))
        keys = skel / ".config/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml"
        keys.write_text(keys.read_text().replace('</property>', '''
      <property name="&lt;Super&gt;F9" type="string" value="xfce4-terminal -x creeper-tools gamer"/>
      <property name="&lt;Super&gt;F10" type="string" value="xfce4-terminal -x creeper-power eco"/>
      <property name="&lt;Super&gt;F11" type="string" value="xfce4-terminal -x creeper-tools"/>
    </property>''', 1))
        install_session.arch_chroot("snapper --no-dbus -c root create-config /")
        install_session.enable_service(plan["units"])
        plan["owned"] = sorted((set(plan["packages"]) | {plan["local"]}) - before)
        state = target / "var/lib/creeper/profile.json"
        c.save(state, plan)
        state.parent.chmod(0o755)
        state.chmod(0o644)

    def provision(self, install_session, users):
        target = install_session.target
        for user in users:
            home = target / "home" / user.username
            if not home.is_dir() or home.is_symlink():
                raise ValueError("Home incompatível")
            owner = home.stat()
            for rel in [".bash_profile", ".bashrc", ".xinitrc", ".config/xfce4", ".config/gtk-3.0"]:
                dest = home / rel
                copy(target / "etc/skel" / rel, dest)
                for path in [dest, *dest.rglob("*")]:
                    shutil.chown(path, owner.st_uid, owner.st_gid)
            shutil.chown(home / ".config", owner.st_uid, owner.st_gid)


class Gamer(Creeper):
    def __init__(self):
        super().__init__("gamer")


class Dev(Creeper):
    def __init__(self):
        super().__init__("dev")
