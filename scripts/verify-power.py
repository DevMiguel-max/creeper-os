#!/usr/bin/env python3
"""Testa Win+X, reinício e desligamento dentro de um QEMU sem disco nem rede."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import select
import time

QEMU = runpy.run_path(str(Path(__file__).with_name("verify-boot.py")))


def run(iso, out):
    command = ["qemu-system-x86_64", "-machine", "pc", "-accel", "tcg", "-cpu", "max",
               "-smp", "2", "-m", "2048", "-vga", "std", "-display", "none", "-qmp",
               "stdio", "-nic", "none", "-boot", "order=d", "-serial", "file:serial.log",
               "-cdrom"]
    with iso.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    out.mkdir()
    meta = dict(command=command+[iso.name], sha256=digest)
    (out/"environment.json").write_text(json.dumps(meta, indent=2)+"\n")
    with (out/"qemu.log").open("w") as log, QEMU["guest"](command+[str(iso)], log, cwd=out) as vm:
        if "QMP" not in QEMU["message"](vm):
            raise RuntimeError("Monitor QMP indisponível")
        QEMU["qmp"](vm, "qmp_capabilities")

        def keys(*names):
            QEMU["qmp"](vm, "send-key", keys=[dict(type="qcode", data=name) for name in names])
            time.sleep(.5)

        def wait_event(name, reason):
            start = time.monotonic()
            while time.monotonic()-start < 200:
                if select.select([vm.stdout], [], [], 1)[0]:
                    line = vm.stdout.readline()
                    if not line:
                        break
                    msg = json.loads(line)
                    with (out/"events.jsonl").open("a") as f:
                        f.write(json.dumps(msg)+"\n")
                    if msg.get("event") == name and msg["data"].get("reason") == reason:
                        print(name, round(time.monotonic()-start, 1), "s", flush=True)
                        return
            raise RuntimeError(f"Evento {name} ausente")

        for index, operation in enumerate(["reboot", "poweroff"], 1):
            deadline = time.monotonic()+600
            while time.monotonic() < deadline:
                if (out/"serial.log").read_text(errors="replace").count("XFCE_READY") == index:
                    break
                time.sleep(2)
            else:
                raise TimeoutError("XFCE não ficou pronto")
            time.sleep(6)
            QEMU["screenshot"](vm, out, f"session-{index}")
            keys("meta_l", "x")
            time.sleep(9)
            QEMU["screenshot"](vm, out, operation+"-menu")
            for _ in range(index):
                keys("tab")
            keys("ret")
            time.sleep(2)
            QEMU["screenshot"](vm, out, operation+"-confirm")
            keys("tab")
            keys("ret")
            wait_event("RESET" if index == 1 else "SHUTDOWN",
                       "guest-reset" if index == 1 else "guest-shutdown")
        if vm.wait(timeout=30):
            raise RuntimeError("Saída anormal do QEMU")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("iso", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    run(args.iso.resolve(), args.output.resolve())
