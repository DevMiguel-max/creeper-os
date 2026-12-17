#!/usr/bin/env python3
"""Inicializa uma ISO isolada no QEMU, captura o monitor e valida a telemetria."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import select
import subprocess as sp
import sys
import tempfile
import time


def verify(text, firmware, milestone="M0"):
    start = f"CREEPER_BEGIN milestone={milestone} firmware={firmware}"
    if text.count(start) != 1:
        raise ValueError("Firmware ou marco diferente do esperado")
    data = text.split(start)[1].replace("\r", "")
    if "CREEPER_END status=75" in data or "SKIP " in data:
        raise ValueError("Medição inconclusiva, sessão ocupada")
    if "XFCE_READY settle_seconds=60" not in data or "CREEPER_END status=0" not in data:
        raise ValueError("Desktop ou diagnóstico incompleto")
    rows = re.findall(r"^Mem:\s+\d+\s+(\d+)\s", data, re.M)
    samples = re.findall(r"^SAMPLE index=(\d+) used_mib=(\d+)$", data, re.M)
    if len(rows) != 3 or samples != [(str(i), v) for i, v in enumerate(rows, 1)]:
        raise ValueError("Amostras inconsistentes com free -m")
    peak = max(map(int, rows))
    if min(map(int, rows)) <= 0 or peak >= 500 or f"PEAK used_mib={peak} ceiling_mib=500" not in data:
        raise ValueError("Teto excedido ou valor inválido")
    if not re.search(r"^/dev/zram0\s", data, re.M) or "UNIT memory_current_bytes" not in data:
        raise ValueError("Falta telemetria de zram ou serviços")
    # O diagnóstico do usuário pode mostrar zero falhas mesmo com falhas do sistema.
    counts = re.findall(r"^(\d+) loaded units? listed\.", data, re.M)
    if not counts or any(int(count) for count in counts):
        raise ValueError("Há unidades em falha ou o diagnóstico não foi concluído")
    if not re.search(r"^\s*PID\s+User\s+Name\s+USS\s+PSS\s+RSS", data, re.M):
        raise ValueError("Diagnóstico smem ausente")
    if not re.search(r"^Startup finished in ", data, re.M):
        raise ValueError("Diagnóstico systemd-analyze ausente")
    if milestone == "M1":
        markers = ("WELCOME_VISIBLE", "XFCE_READY", "PEAK used_mib=", "SESSION_CHECK M1", "SESSION_CHECK OK")
        positions = [data.find(key) for key in markers]
        if min(positions) < 0 or positions != sorted(positions):
            raise ValueError("Boas-vindas, medição ou diagnóstico da sessão M1 incompletos")
        if not re.search(r"^paru v?2\.2\.1\b", data, re.M | re.I):
            raise ValueError("Versão inesperada do paru")
    return peak


def ovmf():
    custom = os.environ.get("OVMF_CODE"), os.environ.get("OVMF_VARS")
    if all(custom):
        return [Path(p) for p in custom]
    for base, suffix in [("/usr/share/edk2/x64", ".4m"), ("/usr/share/OVMF", "_4M"),
                         ("/usr/share/edk2/x64", ""), ("/usr/share/OVMF", "")]:
        pair = [Path(base, f"OVMF_{p}{suffix}.fd") for p in ("CODE", "VARS")]
        if all(p.is_file() for p in pair):
            return pair
    raise FileNotFoundError("Defina OVMF_CODE e OVMF_VARS para o par de arquivos do OVMF")


@contextmanager
def guest(cmd, errors, cwd=None):
    with sp.Popen(cmd, stdin=sp.PIPE, stdout=sp.PIPE, bufsize=0, stderr=errors, cwd=cwd) as proc:
        try:
            yield proc
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except sp.TimeoutExpired:
                    proc.kill()


def message(proc):
    if not select.select([proc.stdout], [], [], 30)[0]:
        raise RuntimeError("Tempo esgotado na leitura do monitor do QEMU")
    return json.loads(proc.stdout.readline())


def qmp(proc, command, **args):
    proc.stdin.write(json.dumps(dict(execute=command, arguments=args)).encode()+b"\n")
    while True:
        response = message(proc)
        if "error" in response:
            raise RuntimeError(response)
        if "return" in response:
            return response["return"]


def screenshot(proc, out, name):
    qmp(proc, "screendump", filename=str(out/(name+".png")), format="png")


def shortcuts(proc, out):
    # As teclas só são injetadas depois de encerrar a coleta.
    cases = [
        ("ctrl-alt-t", 36, "terminal"),
        ("meta_l-left", 5, "left"), ("meta_l-right", 5, "right"),
        ("meta_l-up", 5, "up"), ("meta_l-down", 5, "down"),
        ("meta_l-d", 5, "hidden"), ("meta_l-d", 5, "restored"),
        ("alt-f4", 4, "closed"),
    ]
    for keys, delay, label in cases:
        qmp(proc, "send-key", keys=[{"type":"qcode", "data":k} for k in keys.split("-")])
        time.sleep(delay)
        screenshot(proc, out, label)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("iso", type=Path)
    cli.add_argument("firmware", choices=["BIOS", "UEFI"])
    cli.add_argument("output", type=Path, help="Diretório novo de evidências")
    cli.add_argument("--milestone", choices=["M"+str(i) for i in range(8)], default="M0")
    cli.add_argument("--timeout", type=int, default=900)
    cli.add_argument("--show", action="store_true", help="Exibir o convidado durante o teste")
    cli.add_argument("--vga", choices=("std", "vmware"), default="std")
    cli.add_argument("--entry", choices=("native", "debug"), help="Selecionar outra entrada UEFI da M1.1 ou M1.2")
    cli.add_argument("--devices", action="store_true", help="Ensaio separado com DHCP isolado e áudio Intel HDA")
    cli.add_argument("--keyboard", action="store_true", help="Capturar atalhos para inspeção após medir")
    cli.add_argument("--icount", type=int, choices=range(0, 8), help="Relógio virtual do TCG para hosts lentos")
    cli.add_argument("--ram", type=int, default=2048)
    args = cli.parse_args()
    if args.entry and (args.firmware != "UEFI" or args.milestone != "M1"):
        cli.error("--entry requer UEFI e --milestone M1")
    out = args.output.resolve()
    with args.iso.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    out.mkdir(parents=True, exist_ok=False)
    serial = out / "serial.log"
    accel, cpu = ("kvm", "host") if os.access("/dev/kvm", os.R_OK | os.W_OK) else ("tcg", "max")
    if args.icount is not None:
        accel, cpu = "tcg,thread=single", "max"
    cmd = ["qemu-system-x86_64", "-accel", accel, "-cpu", cpu, "-machine", "pc",
           "-m", str(args.ram), "-smp", "2", "-vga", args.vga, "-nic", "none", "-no-reboot",
           "-boot", "order=d", "-cdrom", str(args.iso.resolve()), "-serial", f"file:{serial}"]
    if args.devices:
        cmd[cmd.index("-nic")+1] = "user,model=virtio-net-pci,restrict=on"
        cmd += ["-audiodev", "none,id=silent", "-device", "intel-hda", "-device", "hda-duplex,audiodev=silent"]
    if args.icount is not None:
        cmd.extend(["-icount", f"shift={args.icount},sleep=off", "-rtc", "clock=vm"])
    if not args.show:
        cmd.extend(["-display", "none"])
    with tempfile.TemporaryDirectory() as temp:
        cmd.extend(["-qmp", "stdio"])
        if args.firmware == "UEFI":
            code, template = ovmf()
            nvram = shutil.copyfile(template, Path(temp, "vars.fd"))
            cmd.extend(["-drive", f"if=pflash,format=raw,unit=0,readonly=on,file={code}",
                        "-drive", f"if=pflash,format=raw,unit=1,file={nvram}"])
        version = sp.check_output([cmd[0], "--version"], text=True).splitlines()[0]
        meta = dict(milestone=args.milestone, devices=args.devices, iso=args.iso.name, sha256=digest, ram_mib=args.ram, firmware=args.firmware,
                    accelerator=accel, icount=args.icount, cpu=cpu, vcpus=2, vga=args.vga, qemu=version, entry=args.entry or "default")
        if args.firmware == "UEFI":
            meta["ovmf_sha256"] = hashlib.sha256(code.read_bytes()).hexdigest()
        (out/"environment.json").write_text(json.dumps(meta, indent=2)+"\n")
        deadline = time.monotonic()+args.timeout
        next_preview = time.monotonic()+20
        with (out/"qemu.log").open("w") as errors, guest(cmd, errors) as proc:
            if "QMP" not in message(proc):
                raise RuntimeError("QMP indisponível")
            qmp(proc, "qmp_capabilities")
            menu = False
            next_welcome = 0
            frames = 0
            while True:
                if proc.poll() is not None:
                    raise RuntimeError(f"QEMU encerrou cedo. Consulte {out}/qemu.log")
                text = serial.read_text(errors="replace") if serial.exists() else ""
                if not menu and "Welcome to Creeper OS" in text:
                    screenshot(proc, out, "boot-menu")
                    if args.entry:
                        if not re.search(r"Welcome to Creeper OS M1\.[12]", text):
                            raise RuntimeError("Esperado menu da M1.1 ou M1.2")
                        for _ in range(1 if args.entry == "native" else 2):
                            qmp(proc, "send-key", keys=[{"type": "qcode", "data": "down"}])
                            time.sleep(.5)
                        screenshot(proc, out, "selected")
                        qmp(proc, "send-key", keys=[{"type": "qcode", "data": "ret"}])
                    menu = True
                # O mapeamento X11 e a primeira pintura do GTK podem atrasar em TCG.
                if ("WELCOME_VISIBLE" in text and "XFCE_READY" not in text
                        and frames < 12 and time.monotonic() >= next_welcome):
                    frames += 1
                    screenshot(proc, out, f"login-{frames:02d}")
                    next_welcome = time.monotonic() + 3
                if "CREEPER_END status=" in text or time.monotonic() > deadline:
                    break
                if time.monotonic() >= next_preview:
                    screenshot(proc, out, "starting")
                    next_preview = time.monotonic()+20
                time.sleep(2)
            screenshot(proc, out, "desktop")
            if frames:
                # Selecionar uma candidata à inspeção. A aprovação visual é manual.
                candidate = max(out.glob("login-*.png"), key=lambda path: path.stat().st_size)
                shutil.copyfile(candidate, out/"welcome.png")
            if args.entry and not menu:
                raise RuntimeError("Menu não detectado para a opção pedida")
            peak = verify(text, args.firmware, args.milestone)
            if args.devices and args.milestone == "M1":
                session = text.split("SESSION_CHECK M1")[-1]
                if not re.search(r"(?m)^connected( |$)", session) or "Audio" not in session:
                    raise ValueError("Rede ou áudio ausente no teste de dispositivos")
            if args.keyboard:
                shortcuts(proc, out)
            print(f"{args.firmware} {args.milestone} OK | pico {peak} MiB | {out}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        sys.exit(str(exc))
