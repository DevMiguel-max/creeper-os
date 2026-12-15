"""Creeper Tools · sensores, benchmarks com duração limitada e modos de energia."""
import argparse
import datetime
import difflib
import json
import os
from pathlib import Path
import platform
import re
import signal
import sys
import subprocess as sp
import tempfile
import time
import uuid

import common as c

HISTORY = Path(os.environ.get("XDG_STATE_HOME", Path.home()/".local/state")) / "creeper"
TESTS = {
    "stress-cpu": ["stress-ng", "--cpu", "2"],
    "stress-ram": ["stress-ng", "--vm", "1", "--vm-bytes", "256M"],
    "stress-cache": ["stress-ng", "--cache", "1"],
    "cpu": ["sysbench", "cpu", "--threads=2", "--time=20", "run"],
    "memoria": ["sysbench", "memory", "--memory-total-size=16G", "--time=20", "run"],
    "ssd": ["sysbench", "fileio", "--file-num=4", "--file-total-size=128M",
            "--file-test-mode=rndrd", "--file-extra-flags=direct", "--time=20", "run"],
    "rede": ["iperf3", "-t", "10", "-c"]}


def zen(*args, title="Creeper Tools"):
    result = sp.run(["zenity", "--title=" + title, "--width=620", *args], text=True, stdout=sp.PIPE)
    if result.returncode:
        raise SystemExit(0)
    return result.stdout.strip()


def show(text):
    sp.run(["zenity", "--text-info", "--title=Creeper Tools", "--width=800", "--height=520"],
           text=True, input=text, check=False)


def welcome():
    if not os.getuid():
        raise ValueError("Abra como usuário comum")
    plan = json.loads((c.STATE / "profile.json").read_text())
    stamp = HISTORY / ("welcome-" + plan["profile"])
    if stamp.exists() and "--again" not in sys.argv:
        return
    HISTORY.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp.touch()
    dev = plan["profile"] == "dev"
    action = "Instalar Homebrew" if dev else "Abrir ProtonUp-Qt"
    choice = zen("--list", "--text=XFCE  ·  Win+Espaço abre o menu  ·  Win+F11 abre o Creeper Tools",
                 "--column=Primeiros passos", action, "Creeper Tools", "Continuar no desktop",
                 title="Welcome to Creeper OS")
    if choice == "Creeper Tools":
        c.run("xfce4-terminal", "-x", "creeper-tools")
    if choice != action:
        return
    if dev:
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "homebrew.sh"
            c.run("curl", "--proto", "=https", "--fail", "--show-error", "--max-time", "45",
                  "-o", str(script), "https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh")
            zen("--text-info", "--filename=" + str(script), "--height=580",
                "--checkbox=Revisei e autorizo executar este script do Homebrew")
            c.run("xfce4-terminal", "--disable-server", "-x", "bash", str(script))
    else:
        zen("--info", "--text=No ProtonUp-Qt, selecione Steam, Adicionar versão e GE-Proton. Reinicie o Steam após a instalação.")
        c.run("pupgui2")


def memory():
    used = c.output("free", "-m").splitlines()[1].split()[2]
    last = "sem amostra nesta inicialização"
    for path in sorted(Path("/run").glob("creeper-M?-*.log"), key=lambda x: x.stat().st_mtime, reverse=True):
        text = path.read_text(errors="replace")
        peak = re.search(r"PEAK used_mib=(\d+)", text)
        if peak and "CREEPER_END status=0" in text:
            last = f"{path.stem} · {text.splitlines()[1]} · {peak[1]} MiB"
            break
    return f"RAM agora, com aplicativos: {used} MiB  |  teto da base: 500 MiB\nBase aprovada: {last}"


def sensors():
    with sp.Popen(["zenity", "--text-info", "--auto-scroll", "--title=Creeper OS · Sensores",
                   "--width=690", "--height=480"], text=True, stdin=sp.PIPE) as view:
        while view.poll() is None:
            report = sp.run(["sensors"], stdout=sp.PIPE, stderr=sp.STDOUT, text=True, timeout=5)
            try:
                print(time.ctime(), memory(), report.stdout, sep="\n", file=view.stdin, flush=True)
            except BrokenPipeError:
                break
            time.sleep(2)


def benchmark(name, server=None):
    command = TESTS[name].copy()
    if name.startswith("stress-"):
        command += ["--timeout", "20s", "--metrics-brief"]
    if name == "rede":
        if not server or not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9.:-]{0,252}", server):
            raise ValueError("Informe um servidor iperf3 autorizado")
        command.append(server)
    HISTORY.mkdir(mode=0o700, parents=True, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc)
    result = HISTORY / f"{name}-{now:%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:5]}.json"
    data = dict(command=command, utc=now.isoformat(), kernel=platform.release(),
                cpu=c.output("lscpu"), storage=c.output("findmnt", "-no", "SOURCE,FSTYPE", "-T", str(HISTORY)),
                output="", status="interrompido")
    start = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(dir=HISTORY) as scratch:
            todo = [command[:-1] + ["prepare"], command] if name == "ssd" else [command]
            for step in todo:
                with sp.Popen(step, cwd=scratch, start_new_session=True, text=True, stdout=sp.PIPE,
                              stderr=sp.STDOUT, env={**os.environ, "LC_ALL": "C"}) as proc:
                    try:
                        out, _ = proc.communicate(timeout=45)
                    except BaseException:
                        os.killpg(proc.pid, signal.SIGKILL)
                        out, _ = proc.communicate()
                        data["output"] += out
                        raise
                    data["output"] += out
                    if proc.returncode:
                        break
            data["status"] = proc.returncode
    finally:
        data["seconds"] = round(time.monotonic() - start, 3)
        c.save(result, data)
        print(result, flush=True)
    return data


def compare(name):
    files = sorted(HISTORY.glob(name + "-*.json"), key=lambda p: p.stat().st_mtime)
    valid = [(p, json.loads(p.read_text())) for p in files]
    valid = [(p, d) for p, d in valid if d["status"] == 0]
    if len(valid) < 2:
        raise ValueError("Execute o mesmo teste com sucesso duas vezes")
    (a, old), (b, new) = valid[-2:]
    if old["command"] != new["command"]:
        raise ValueError("Os parâmetros dos dois últimos testes diferem")
    return "\n".join(difflib.unified_diff(old["output"].splitlines(), new["output"].splitlines(),
                                           a.name, b.name, lineterm="")) or "Resultados idênticos"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", nargs="?", choices=[*TESTS, "gamer", "eco", "sensores", "ram", "comparar"])
    parser.add_argument("--server")
    parser.add_argument("--test", choices=TESTS)
    args = parser.parse_args()
    if not os.getuid():
        raise ValueError("Abra como usuário comum")
    if args.task == "ram":
        print(memory())
        return
    signal.signal(signal.SIGTERM, lambda *_: exit_signal())
    signal.signal(signal.SIGHUP, lambda *_: exit_signal())
    action = args.task or zen("--list", "--text=" + memory(), "--height=540", "--column=Ferramenta",
                              "sensores", "gamer", "eco", *TESTS, "comparar")
    if action == "sensores":
        sensors()
    elif action == "gamer":
        pid = zen("--entry", "--text=PID do jogo em execução")
        if pid.isdecimal():
            c.run("creeper-power", "gamer", pid)
    elif action == "eco":
        c.run("creeper-power", "eco")
    elif action == "comparar":
        name = args.test or zen("--list", "--column=Comparar as últimas execuções", *TESTS)
        text = compare(name)
        print(text) if args.test else show(text)
    else:
        server = args.server
        if action == "rede" and not server:
            server = zen("--entry", "--text=Servidor iperf3 autorizado")
        print("Ctrl+C para cancelar", flush=True)
        data = benchmark(action, server)
        if args.task:
            print(data["output"])
        else:
            show(data["output"])
        raise SystemExit(data["status"])


def exit_signal():
    raise SystemExit(130)
