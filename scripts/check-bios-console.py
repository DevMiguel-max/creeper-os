#!/usr/bin/env python3
"""Captura o boot em SeaBIOS ou OVMF sem porta serial ou disco rígido. Rede opcional isolada."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import tempfile
import subprocess
import time

qemu = runpy.run_path(str(Path(__file__).with_name("verify-boot.py")))


def interact(guest, folder, reboot, terminal_only=False):
    def press(chord):
        keys = [{"type": "qcode", "data": key} for key in chord.split("-")]
        qemu["qmp"](guest, "send-key", keys=keys, **{"hold-time": 60})
        time.sleep(.13)

    def capture(name, seconds):
        time.sleep(seconds)
        qemu["screenshot"](guest, folder, name)

    def enter(command):
        for ch in command:
            press({" ": "spc", "-": "minus", ".": "dot", "/": "slash"}.get(ch, ch))
        press("ret")

    press("meta_l-w")
    capture("welcome-manual", 12)
    press("esc")
    time.sleep(3)
    press("ctrl-alt-t")
    capture("terminal", 16)
    if terminal_only:
        enter("cat /proc/cmdline")
        time.sleep(1)
        enter("systemctl --failed --no-pager")
        capture("cmdline", 6)
        return
    enter("nmcli -t -f ip4.address device show")
    time.sleep(3)
    enter("aplay -l")
    capture("hardware", 5)
    enter("speaker-test -t sine -c 2 -l 1")
    capture("playback", 21)
    enter("wpctl status")
    capture("pipewire", 5)
    # O primeiro cliente ALSA pode ter aberto antes de o WirePlumber
    # publicar a saída HDA. Guardar as duas tentativas separadamente.
    enter("clear")
    enter("speaker-test -t sine -c 2 -l 1")
    capture("playback-ready", 23)
    press("alt-f4")
    time.sleep(2)
    press("meta_l-n")
    capture("network", 12)
    if reboot:
        press("alt-f4")
        time.sleep(3)
        press("ctrl-alt-t")
        time.sleep(12)
        enter("systemctl reboot")
        for seconds, delay in [(5, 5), (18, 13), (40, 22), (80, 40), (130, 50), (180, 50)]:
            capture(f"reboot-{seconds:03}", delay)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--seconds", type=int, default=180)
    parser.add_argument("--vga", choices=["std", "vmware"], default="std")
    parser.add_argument("--firmware", choices=["BIOS", "UEFI"], default="BIOS")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--terminal", action="store_true", help="Conferir a linha de boot sem rede ou placa HDA")
    mode.add_argument("--interactive", action="store_true", help="Testar atalhos, rede isolada e HDA após o boot")
    parser.add_argument("--reboot", action="store_true", help="Reiniciar o live pela sessão de teste")
    args = parser.parse_args()
    if args.reboot and not args.interactive:
        parser.error("--reboot exige --interactive")
    if (args.interactive or args.terminal) and args.seconds < 180:
        parser.error("Aguarde ao menos 180 s antes da interação")
    folder = args.folder.resolve()
    folder.mkdir(exist_ok=False, parents=True)
    flags = ["-machine", "pc", "-accel", "tcg", "-cpu", "max", "-smp", "2", "-m", "2048",
             "-vga", args.vga, "-nic", "none", "-display", "none", "-serial", "none",
             "-no-reboot", "-boot", "order=d", "-qmp", "stdio", "-cdrom", args.iso.name]
    if args.reboot:
        flags.remove("-no-reboot")
    if args.interactive:
        flags[flags.index("-nic")+1] = "user,model=virtio-net-pci,restrict=on"
        flags[0:0] = ["-audiodev", "none,id=silent", "-device", "intel-hda",
                      "-device", "hda-duplex,audiodev=silent"]
    with args.iso.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    name = "qemu-system-x86_64"
    meta = dict(sha256=digest, firmware=args.firmware, iso=args.iso.name, flags=flags,
                qemu=subprocess.check_output([name, "--version"], text=True).splitlines()[0])
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [name, *flags[:-1], str(args.iso.resolve())]
        if args.firmware == "UEFI":
            code, template = qemu["ovmf"]()
            variables = shutil.copyfile(template, Path(tmp, "vars.fd"))
            cmd.extend(["-drive", f"if=pflash,format=raw,unit=0,readonly=on,file={code}",
                        "-drive", f"if=pflash,format=raw,unit=1,file={variables}"])
            meta.update(ovmf_code_sha256=hashlib.sha256(code.read_bytes()).hexdigest(),
                        ovmf_vars_sha256=hashlib.sha256(template.read_bytes()).hexdigest())
        capture_boot(folder, meta, cmd, args)


def capture_boot(folder, meta, cmd, args):
    (folder/"environment.json").write_text(json.dumps(meta, indent=2) + "\n")
    with (folder/"qemu.log").open("w") as errors, qemu["guest"](cmd, errors) as guest:
        if "QMP" not in qemu["message"](guest):
            raise RuntimeError("Monitor indisponível")
        qemu["qmp"](guest, "qmp_capabilities")
        start = time.monotonic()
        moments = [4, 12, 25, 60, 120, args.seconds]
        if args.firmware == "UEFI":
            moments += [8, 10, 14, 16, 18, 20, 22, 30, 35, 45, 55, 70, 85, 100, 150, 180]
        for when in sorted({x for x in moments if x <= args.seconds}):
            time.sleep(max(0, start + when - time.monotonic()))
            qemu["screenshot"](guest, folder, f"t{when:03}")
        if args.interactive or args.terminal:
            interact(guest, folder, args.reboot, args.terminal)
    print("Inspecione as capturas em", folder, "antes de aprovar. Este teste não mede RAM.")


if __name__ == "__main__":
    main()
