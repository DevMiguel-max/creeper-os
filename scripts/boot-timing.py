#!/usr/bin/env python3
"""Ensaio separado de boot BIOS com capturas periódicas até a sessão ficar pronta."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import time

QEMU = runpy.run_path(str(Path(__file__).with_name("verify-boot.py")))


def main(iso, output):
    args = ["qemu-system-x86_64", "-machine", "pc", "-accel", "tcg", "-cpu", "max",
            "-smp", "2", "-m", "4096", "-vga", "vmware", "-display", "none", "-qmp",
            "stdio", "-no-reboot", "-nic", "none", "-boot", "order=d",
            "-serial", "file:serial.log", "-cdrom"]
    with iso.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    output.mkdir()
    meta = dict(command=args+[iso.name], sha256=digest,
                qemu=subprocess.check_output([args[0], "--version"], text=True).splitlines()[0])
    start = time.monotonic()
    with (output/"qemu.log").open("w") as log, QEMU["guest"](args+[str(iso)], log, cwd=output) as proc:
        if "QMP" not in QEMU["message"](proc):
            raise RuntimeError("Monitor QMP indisponível")
        QEMU["qmp"](proc, "qmp_capabilities")
        while time.monotonic()-start < 900:
            time.sleep(2)
            data = (output/"serial.log").read_text(errors="replace")
            elapsed = round(time.monotonic()-start, 2)
            for marker in ("CREEPER_BEGIN", "WELCOME_VISIBLE", "XFCE_READY", "CREEPER_END"):
                if marker in data and marker not in meta:
                    meta[marker] = elapsed
                    (output/"environment.json").write_text(json.dumps(meta, indent=2)+"\n")
            if "CREEPER_END" in data:
                QEMU["screenshot"](proc, output, "desktop")
                peak = QEMU["verify"](data, "BIOS", "M1")
                print(f"Pico de {peak} MiB. Confira o primeiro quadro com o papel de parede em {output}.")
                return
            if "XFCE_READY" not in data:
                QEMU["screenshot"](proc, output, f"t{round(elapsed):03d}")
    raise TimeoutError("Boot ou medição incompleta")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("iso", type=Path)
    cli.add_argument("output", type=Path)
    opts = cli.parse_args()
    main(opts.iso.resolve(), opts.output.resolve())
