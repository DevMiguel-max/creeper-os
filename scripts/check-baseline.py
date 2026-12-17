#!/usr/bin/env python3
"""Abra e feche o terminal durante a estabilização de uma sessão live M1."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import time

BOOT = runpy.run_path(str(Path(__file__).with_name("verify-boot.py")))


def check(text, original):
    if original:
        if "ERROR desktop alterado" not in text or "CREEPER_END status=2" not in text:
            raise ValueError("A falha original não foi reproduzida")
        return "Falha da M1.1 reproduzida"
    markers = ["XFCE_READY", "WAIT ", "RESUME ", "SAMPLE index=1", "CREEPER_END status=0"]
    positions = [text.find(marker) for marker in markers]
    if min(positions) < 0 or positions != sorted(positions):
        raise ValueError("Retomada da coleta incompleta")
    peak = BOOT["verify"](text, "BIOS", "M1")
    return f"Retomada confirmada. Pico de {peak} MiB"


def run(iso, out, original):
    command = ["qemu-system-x86_64", "-machine", "pc", "-accel", "tcg", "-cpu", "max",
               "-smp", "2", "-m", "4096", "-vga", "vmware", "-display", "none", "-qmp",
               "stdio", "-no-reboot", "-nic", "none", "-boot", "order=d",
               "-serial", "file:serial.log", "-cdrom"]
    with iso.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    out.mkdir()
    info = dict(command=command+[iso.name], sha256=digest)
    (out/"environment.json").write_text(json.dumps(info, indent=2)+"\n")
    with (out/"qemu.log").open("w") as log, BOOT["guest"](command+[str(iso)], log, cwd=out) as vm:
        if "QMP" not in BOOT["message"](vm):
            raise RuntimeError("Falha na conexão QMP")
        BOOT["qmp"](vm, "qmp_capabilities")

        def key(*keys):
            BOOT["qmp"](vm, "send-key", keys=[dict(type="qcode", data=k) for k in keys])

        opened = closed = False
        deadline = time.monotonic()+900
        while time.monotonic() < deadline:
            time.sleep(2)
            data = (out/"serial.log").read_text(errors="replace")
            if not opened and "XFCE_READY" in data:
                key("ctrl", "alt", "t")
                opened = True
            if opened and not closed and ("WAIT " in data or "ERROR desktop" in data):
                if "WAIT " in data:
                    time.sleep(18)
                BOOT["screenshot"](vm, out, "terminal")
                key("alt", "f4")
                closed = True
            if "CREEPER_END" in data:
                BOOT["screenshot"](vm, out, "end")
                return check(data, original)
        raise TimeoutError("Medição não finalizada")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("iso", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--original", action="store_true", help="Exigir o erro da M1.1")
    args = cli.parse_args()
    print(run(args.iso.resolve(), args.output.resolve(), args.original))
