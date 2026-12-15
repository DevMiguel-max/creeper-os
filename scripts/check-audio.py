#!/usr/bin/env python3
"""Verifica saída HDA estéreo de uma ISO M1 em QEMU sem usar áudio físico."""
import argparse
from array import array
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import time
import wave

qemu = runpy.run_path(str(Path(__file__).with_name("verify-boot.py")))


def analyze(recording):
    """Conta janelas de 100 ms com o tom de 440 Hz isolado em cada canal."""
    windows = [0, 0]
    peaks = [0, 0]
    with wave.open(str(recording), "rb") as stream:
        if stream.getnchannels() != 2 or stream.getsampwidth() != 2:
            raise ValueError("Esperado WAV estéreo de 16 bits")
        rate = stream.getframerate()
        frames = stream.getnframes()
        for _ in range(frames // (rate // 10)):
            block = array("h", stream.readframes(rate // 10))
            if sys.byteorder != "little":
                block.byteswap()
            channels = [block[::2], block[1::2]]
            amplitudes = [max(map(abs, c)) for c in channels]
            for i, channel in enumerate(channels):
                peak = amplitudes[i]
                peaks[i] = max(peaks[i], peak)
                if peak < 100 or peak < 4 * amplitudes[1-i]:
                    continue
                rising = sum(a <= 0 < b for a, b in zip(channel, channel[1:]))
                if 42 <= rising <= 46:
                    windows[i] += 1
    with recording.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(rate_hz=rate, frames=frames, peaks=peaks, tone_windows_lr=windows, wav_sha256=digest)


def interact(proc, folder):
    def press(chord):
        keys = [{"type": "qcode", "data": key} for key in chord.split("-")]
        qemu["qmp"](proc, "send-key", keys=keys, **{"hold-time": 60})
        time.sleep(.13)

    def command(text, name, wait):
        mapping = {" ": "spc", "-": "minus", ".": "dot", "/": "slash", "_": "shift-minus"}
        for ch in text:
            press("shift-"+ch.lower() if ch.isupper() else mapping.get(ch, ch))
        press("ret")
        time.sleep(wait)
        qemu["screenshot"](proc, folder, name)

    press("ctrl-alt-t")
    time.sleep(11)
    command("wpctl status", "sink", 5)
    command("speaker-test -t sine -f 440 -c 2 -l 1 -b 100000 -p 25000", "stereo", 19)
    command("pw-play /usr/share/sounds/alsa/Front_Center.wav", "pw-play", 12)
    command("journalctl --user -u pipewire -n 9 --no-pager", "journal", 4)


def run(iso, folder):
    folder.mkdir(parents=True, exist_ok=False)
    serial = folder/"serial.log"
    flags = ["-machine", "pc", "-accel", "tcg", "-cpu", "max", "-smp", "2", "-m", "2048",
             "-vga", "std", "-nic", "none", "-display", "none", "-serial", "file:serial.log",
             "-no-reboot", "-boot", "order=d", "-qmp", "stdio", "-audiodev", "wav,id=audio,path=host.wav",
             "-device", "intel-hda", "-device", "hda-duplex,audiodev=audio", "-cdrom", iso.name]
    with iso.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    name = "qemu-system-x86_64"
    meta = dict(iso=iso.name, sha256=digest, flags=flags,
                qemu=subprocess.check_output([name, "--version"], text=True).splitlines()[0])
    (folder/"environment.json").write_text(json.dumps(meta, indent=2)+"\n")
    with (folder/"qemu.log").open("w") as errors, qemu["guest"](
            [name, *flags[:-1], str(iso)], errors, cwd=folder) as proc:
        if "QMP" not in qemu["message"](proc):
            raise RuntimeError("QMP indisponível")
        qemu["qmp"](proc, "qmp_capabilities")
        deadline = time.monotonic()+800
        while time.monotonic() < deadline:
            if serial.exists() and "CREEPER_END status=" in serial.read_text(errors="replace"):
                break
            if proc.poll() is not None:
                raise RuntimeError("QEMU encerrou cedo")
            time.sleep(2)
        qemu["verify"](serial.read_text(errors="replace"), "BIOS", "M1")
        interact(proc, folder)
        qemu["qmp"](proc, "quit")
        proc.wait(timeout=20)


def check(folder):
    report = analyze(folder/"host.wav")
    (folder/"signal.json").write_text(json.dumps(report, indent=2)+"\n")
    if min(report["tone_windows_lr"]) < 3:
        raise ValueError("Tom estéreo insuficiente. Confira o WAV e as capturas.")
    print("Tom detectado nos dois canais.", report)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("iso", type=Path)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    run(args.iso.resolve(), args.folder.resolve())
    check(args.folder)
