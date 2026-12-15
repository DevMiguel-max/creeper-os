"""M7 experimental. Um único programa X11 isolado e sem rede por chamada."""
import argparse
import contextlib
import logging
import os
from pathlib import Path
import re
import select
import shutil
import signal
import subprocess as sp
import sys
import time
import uuid

import common as c

ROOT = Path("/sys/fs/cgroup")
BLOCKED = re.compile(r"pipewire|wireplumber|pulse|gamemoded|dbus|systemd|xfce|xfwm|discord|zoom|teams|"
                     r"firefox|chrome|chromium|steam|telegram|signal|skype|meet|curl|wget|aria2|torrent|"
                     r"rsync|download|transmission|webex|obs|jitsi|thunderbird", re.I)


def focus():
    win = c.output("xdotool", "getactivewindow")
    prop = c.output("xprop", "-id", win, "_NET_WM_PID")
    match = re.fullmatch(r"_NET_WM_PID\(CARDINAL\) = (\d+)", prop)
    if not match:
        raise ValueError("Foco incerto")
    return int(match[1])


def allowed(group, uid, app, extra):
    pids = [int(x) for x in (group / "cgroup.procs").read_text().split()]
    if not pids:
        return False
    found = False
    for pid in pids:
        proc = Path("/proc") / str(pid)
        binary = (proc / "exe").resolve(strict=True)
        name = binary.name
        if proc.stat().st_uid != uid or name in extra or BLOCKED.search(name):
            return False
        if name == "bwrap":
            continue
        # O programa deve estar em namespace de rede privado, sem filhos desconhecidos.
        if binary != app or os.readlink(proc / "ns/net") == os.readlink("/proc/self/ns/net"):
            return False
        found = True
    return found


def freeze(group, on):
    (group / "cgroup.freeze").write_text("1" if on else "0")
    for _ in range(20):
        if f"frozen {int(on)}" in (group / "cgroup.events").read_text().splitlines():
            return
        time.sleep(.01)
    raise RuntimeError("Transição de cgroup não confirmada")


def reclaim(group):
    swaps = [line.split()[0] for line in Path("/proc/swaps").read_text().splitlines()[1:]]
    if swaps == ["/dev/zram0"]:
        try:
            (group / "memory.reclaim").write_text("16M swappiness=200")
        except OSError as exc:
            logging.warning("Reclamação parcial ou indisponível %s", exc)


def guard(unit, app):
    uid = int(os.environ.get("SUDO_UID", "0"))
    if os.geteuid() or uid < 1000 or not re.fullmatch("creeper-offline-[a-f0-9]{32}.scope", unit):
        raise ValueError("Escopo inválido")
    group = ROOT / f"user.slice/user-{uid}.slice/user@{uid}.service/app.slice" / unit
    if not (group / "cgroup.freeze").exists() or not (group / "memory.current").exists():
        raise ValueError("Escopo isolado indisponível")
    frozen = False
    try:
        while group.exists():
            ready, _, _ = select.select([sys.stdin], [], [], 1.5)
            if not ready:
                break
            line = sys.stdin.readline()
            if line not in ("freeze\n", "thaw\n"):
                break
            want = line == "freeze\n" and allowed(group, uid, app, set())
            if frozen != want:
                freeze(group, want)
                frozen = want
                if frozen:
                    reclaim(group)
    finally:
        if group.exists():
            freeze(group, False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--guard", help=argparse.SUPPRESS)
    p.add_argument("application", help="Executável gráfico em /usr/bin")
    args = p.parse_args()
    app = Path(shutil.which(args.application) or "").resolve(strict=True)
    if app.parent != Path("/usr/bin") or not app.is_file() or BLOCKED.search(app.name):
        raise ValueError("O aplicativo não é elegível")
    for sig in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, lambda *_: sys.exit(1))
    if args.guard:
        guard(args.guard, app)
        return
    if not os.getuid() or not (ROOT/"cgroup.controllers").exists():
        raise ValueError("Use a sessão X11 normal com cgroup v2")
    config = Path.home()/".config/creeper/never-freeze"
    def whitelist():
        return set(config.read_text().split()) if config.exists() else set()
    if app.name in whitelist():
        raise ValueError("Este aplicativo está protegido")
    c.run("sudo", "-v")
    unit = "creeper-offline-" + uuid.uuid4().hex + ".scope"
    auth = os.environ.get("XAUTHORITY", str(Path.home()/".Xauthority"))
    # Nenhum /home, /run, socket de áudio, rede externa ou barramento da sessão no sandbox.
    command = ["systemd-run", "--user", "--scope", "--slice=app.slice", "--unit="+unit,
               "-p", "MemoryAccounting=yes", "bwrap", "--unshare-net", "--die-with-parent",
               "--clearenv", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib",
               "--symlink", "usr/lib", "/lib64", "--symlink", "usr/bin", "/bin",
               "--ro-bind", "/etc", "/etc", "--dev", "/dev", "--proc", "/proc",
               "--tmpfs", "/tmp", "--ro-bind", "/tmp/.X11-unix", "/tmp/.X11-unix",
               "--ro-bind", auth, "/tmp/auth", "--setenv", "HOME", "/tmp",
               "--setenv", "DISPLAY", os.environ["DISPLAY"], "--setenv", "XAUTHORITY", "/tmp/auth",
               "--chdir", "/tmp", str(app)]
    proc = sp.Popen(command)
    for _ in range(60):
        rel = sp.run(["systemctl", "--user", "show", "-p", "ControlGroup", "--value", unit],
                     capture_output=True, text=True).stdout.strip()
        if rel.endswith("/" + unit):
            break
        time.sleep(.1)
    else:
        raise ValueError("Grupo ausente, aplicação segue sem congelamento")
    group = ROOT / rel.lstrip("/")
    with sp.Popen(["sudo", "-n", "/usr/local/bin/creeper-single", "--guard", unit, str(app)],
                  stdin=sp.PIPE, text=True) as supervisor:
        seen = False
        while proc.poll() is None and supervisor.poll() is None:
            pause = False
            try:
                pid = focus()
                members = (group / "cgroup.procs").read_text().split()
                seen |= str(pid) in members
                pause = (seen and str(pid) not in members and Path(f"/proc/{pid}").stat().st_uid == os.getuid()
                         and app.name not in whitelist())
            except (OSError, ValueError, sp.CalledProcessError):
                pass
            print("freeze" if pause else "thaw", file=supervisor.stdin, flush=True)
            time.sleep(.25)
        if supervisor.poll() not in (0, None):
            raise RuntimeError("Monitor interrompido. Verifique o escopo.")
    with contextlib.suppress(ChildProcessError):
        proc.wait()
