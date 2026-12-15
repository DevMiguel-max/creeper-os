#!/usr/bin/env python3
"""Captura o boot em SeaBIOS sem porta serial, rede ou disco rígido."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import time

qemu = runpy.run_path(str(Path(__file__).with_name("verify-boot.py")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--seconds", type=int, default=180)
    parser.add_argument("--vga", choices=["std", "vmware"], default="std")
    args = parser.parse_args()
    folder = args.folder.resolve()
    folder.mkdir(exist_ok=False, parents=True)
    flags = ["-machine", "pc", "-accel", "tcg", "-cpu", "max", "-smp", "2", "-m", "2048",
             "-vga", args.vga, "-nic", "none", "-display", "none", "-serial", "none",
             "-no-reboot", "-boot", "order=d", "-qmp", "stdio", "-cdrom", args.iso.name]
    with args.iso.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    name = "qemu-system-x86_64"
    meta = dict(sha256=digest, flags=flags,
                qemu=subprocess.check_output([name, "--version"], text=True).splitlines()[0])
    (folder/"environment.json").write_text(json.dumps(meta, indent=2) + "\n")
    with (folder/"qemu.log").open("w") as errors, qemu["guest"](
            [name, *flags[:-1], str(args.iso.resolve())], errors) as guest:
        if "QMP" not in qemu["message"](guest):
            raise RuntimeError("Monitor indisponível")
        qemu["qmp"](guest, "qmp_capabilities")
        start = time.monotonic()
        for when in sorted({x for x in [4, 12, 25, 60, 120, args.seconds] if x <= args.seconds}):
            time.sleep(max(0, start + when - time.monotonic()))
            qemu["screenshot"](guest, folder, f"t{when:03}")
    print("Inspecione as capturas em", folder, "antes de aprovar. Este teste não mede RAM.")


if __name__ == "__main__":
    main()
