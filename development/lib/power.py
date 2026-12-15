"""Controlador de modo em primeiro plano. Ctrl+C restaura a sessão."""
import argparse
import contextlib
import fcntl
import json
import logging
import os
from pathlib import Path
import re
import signal
import shutil
import subprocess as sp
import sys
import time

import common as c

CPU = Path("/sys/devices/system/cpu/cpufreq")
STATE = Path("/run/creeper-power.json")
PAUSE = ("tracker-miner-fs-3.service", "kde-baloo.service", "plasma-baloorunner.service",
         "creeper-update.timer")


def identity(pid, uid):
    path = Path("/proc") / str(pid)
    if pid <= 1 or path.stat().st_uid != uid:
        raise ValueError("Selecione um PID do próprio usuário")
    return (path/"stat").read_text().rsplit(")", 1)[1].split()[19]


def priority(pid, uid):
    stamp = identity(pid, uid)
    io = c.output("ionice", "-p", str(pid))
    level = {"none": "0", "realtime": "1", "best-effort": "2", "idle": "3"}[io.split(":")[0]]
    data = io.split()[-1] if level in ("1", "2") else "0"
    return [pid, stamp, os.getpriority(os.PRIO_PROCESS, pid), level, data]


def set_priority(row, uid, nice, level, data):
    pid, stamp = row[:2]
    if identity(pid, uid) != stamp:
        raise ValueError("PID reutilizado")
    os.setpriority(os.PRIO_PROCESS, pid, int(nice))
    cmd = ["ionice", "-c", level]
    if level in ("1", "2"):
        cmd += ["-n", str(data)]
    if identity(pid, uid) != stamp:
        raise ValueError("PID reutilizado")
    c.run(*cmd, "-p", str(pid))


def restore(state):
    errors = []
    for row in reversed(state["priorities"]):
        try:
            if identity(row[0], state["uid"]) == row[1]:
                set_priority(row, state["uid"], *row[2:])
        except (FileNotFoundError, ProcessLookupError):
            pass
        except Exception as exc:
            errors.append(str(exc))
    for name, governor in state["governors"].items():
        try:
            (CPU / name / "scaling_governor").write_text(governor)
        except OSError as exc:
            errors.append(str(exc))
    if errors:
        raise RuntimeError("Restauro incompleto. Use sudo creeper-power recover. " + str(errors))
    STATE.unlink(missing_ok=True)


def privileged(args):
    uid = int(os.environ.get("SUDO_UID", "0"))
    if os.geteuid() or uid < 1000:
        raise ValueError("Requer sudo a partir de uma sessão de usuário")
    with open("/run/creeper-power.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.mode == "recover":
            restore(json.loads(STATE.read_text()))
            return
        if STATE.exists():
            raise ValueError("Restauração pendente. Use sudo creeper-power recover")
        parent = identity(args.parent, uid)
        rows = []
        if args.game:
            ids = [args.game] + args.secondary
            if len(set(ids)) != len(ids):
                raise ValueError("PIDs duplicados")
            rows = [priority(pid, uid) for pid in ids]
        governors = {}
        desired = "performance" if args.game else "powersave"
        policies = list(CPU.glob("policy[0-9]*"))
        if args.gamemode:
            print("Governor delegado a gamemoded", flush=True)
        elif policies and all(desired in (p/"scaling_available_governors").read_text().split() for p in policies):
            governors = {p.name: (p/"scaling_governor").read_text().strip() for p in policies}
        else:
            print("Governor indisponível neste hardware", flush=True)
        state = dict(governors=governors, priorities=rows, uid=uid)
        c.save(STATE, state)
        try:
            if governors:
                c.run("cpupower", "frequency-set", "-g", desired)
            for i, row in enumerate(rows):
                set_priority(row, uid, 19 if i else -20, "3" if i else "2", "0")
            logging.info("Modo %s, jogo %s", desired, args.game)
            print("Modo ativo. Ctrl+C para restaurar.", flush=True)
            while identity(args.parent, uid) == parent:
                if rows and identity(args.game, uid) != rows[0][1]:
                    break
                time.sleep(0.5)
        except (FileNotFoundError, ProcessLookupError) as exc:
            if not str(getattr(exc, "filename", "")).startswith("/proc/") and not isinstance(exc, ProcessLookupError):
                raise
        finally:
            restore(state)
            logging.info("Estado de CPU e prioridades restaurado")


def resolution(text):
    screens = re.split(r"(?m)^(?=\S+ connected )", text)[1:]
    if len(screens) != 1:
        return None
    screen = screens[0].split(" disconnected ")[0]
    current = re.search(r"(?m)^\s+(\d+)x(\d+)\s+[^\n]*?(\d+\.\d+)\*", screen)
    if not current:
        return None
    w, h, hz = current.groups()
    options = [(int(a), int(b)) for a, b in re.findall(r"(?m)^\s+(\d+)x(\d+)\s", screen)
               if 720 <= int(b) < int(h) and int(a)*int(h) == int(b)*int(w)]
    if options:
        x, y = min(options)
        return screen.split()[0], f"{w}x{h}", hz, f"{x}x{y}"


def tune(stack, read, write):
    try:
        old, new = read()
        stack.callback(write, old)
        write(new)
    except (ValueError, OSError, sp.CalledProcessError) as exc:
        logging.warning("Controle indisponível %s", exc)


def eco(stack):
    def light():
        value = int(c.output("brightnessctl", "get"))
        return str(value), str(max(1, int(value * 0.65)))
    def volume():
        value = float(c.output("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@").split()[1])
        return str(value), str(value * 0.6)
    tune(stack, light, lambda v: c.run("brightnessctl", "set", v))
    tune(stack, volume, lambda v: c.run("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", v))
    screen = resolution(c.output("xrandr", "--current"))
    if screen:
        output, old, rate, new = screen
        base = ["xrandr", "--output", output, "--mode"]
        stack.callback(c.run, *base, old, "--rate", rate)
        c.run(*base, new)
    else:
        print("Sem resolução menor compatível em tela única")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    game = sub.add_parser("gamer")
    game.add_argument("pid", type=int, help="PID do jogo em execução")
    game.add_argument("--secondary", action="append", type=int, default=[])
    game.add_argument("--gamemode", action="store_true", help="Jogo aberto via gamemoderun")
    sub.add_parser("eco")
    sub.add_parser("recover")
    helper = sub.add_parser("apply", help=argparse.SUPPRESS)
    helper.add_argument("parent", type=int)
    helper.add_argument("--game", type=int)
    helper.add_argument("--secondary", type=int, action="append", default=[])
    helper.add_argument("--gamemode", action="store_true")
    args = p.parse_args()
    for sig in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, lambda *_: sys.exit(1))
    if args.mode in ("apply", "recover"):
        privileged(args)
        return
    if not os.getuid():
        raise ValueError("Abra na sua sessão XFCE sem sudo")
    c.run("sudo", "-v")
    with contextlib.ExitStack() as stack:
        lock = stack.enter_context(open(Path(os.environ["XDG_RUNTIME_DIR"]) / "creeper-mode.lock", "a"))
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        cmd = ["sudo", "/usr/local/bin/creeper-power", "apply", str(os.getpid())]
        if args.mode == "eco":
            eco(stack)
        else:
            identity(args.pid, os.getuid())
            cmd += ["--game", str(args.pid)]
            for pid in args.secondary:
                cmd += ["--secondary", str(pid)]
            active = sp.run(["gamemoded", "-s"], capture_output=True, text=True,
                            env={**os.environ, "LC_ALL": "C"}) if shutil.which("gamemoded") else None
            if args.gamemode or (active and "gamemode is active" in active.stdout.lower()):
                cmd.append("--gamemode")
            for unit in PAUSE:
                if sp.call(["systemctl", "--user", "is-active", "--quiet", unit]) == 0:
                    stack.callback(c.run, "systemctl", "--user", "start", unit)
                    c.run("systemctl", "--user", "stop", unit)
        c.run(*cmd)
