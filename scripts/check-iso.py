#!/usr/bin/env python3
"""Confere a mídia de boot e o SHA-512 interno sem montar a ISO."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def require(ok, why):
    if not ok:
        raise ValueError(why)


def inspect(iso, milestone="M0"):
    def xorriso(*args):
        return subprocess.run(["xorriso", "-indev", str(iso), *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout

    def read_member(member):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp, "data")
            xorriso("-osirrox", "on", "-extract", member, str(dest))
            return dest.read_text()

    info = xorriso("-report_el_torito", "plain", "-report_system_area", "plain")
    require("MBR isohybrid" in info and "GPT" in info, "MBR híbrido ou GPT ausente")
    for mode, conf in (("BIOS", "/boot/syslinux/syslinux.cfg"),
                       ("UEFI", "/boot/grub/grub.cfg")):
        require(re.search(r"boot img .*\b"+mode+r"\s+y", info), f"Entrada {mode} ausente")
        cfg = read_member(conf)
        for key in ("Welcome to Creeper OS", "copytoram=n", "rootdelay=90", "systemd.firstboot=no",
                    "/creeper/boot/x86_64/vmlinuz-linux", "/creeper/boot/x86_64/initramfs-linux.img"):
            require(key in cfg, f"{mode} sem {key}")
        require("%ARCHISO_UUID%" not in cfg, "UUID sem substituição")
        if mode == "BIOS" and milestone == "M1":
            require("PROMPT 0" in cfg and "DEFAULT creeper" in cfg, "Sem boot direto")
            require(not re.search(r"^(SERIAL|UI|MENU)\s", cfg, re.M), "Menu ou serial no BIOS")
        print(mode, "OK")
    installed = {r.split()[0] for r in read_member("/creeper/pkglist.x86_64.txt").splitlines()}
    profile = Path(__file__).resolve().parents[1]/"archiso/packages.x86_64"
    required = set(profile.read_text().split())
    if milestone == "M1":
        required.update((profile.parents[1]/"versions/m1/packages.extra").read_text().split())
    missing = required-installed
    require(not missing, f"Pacotes diretos ausentes: {sorted(missing)}")
    print(f"{len(installed)} pacotes, todos os componentes diretos presentes")
    expected = read_member("/creeper/x86_64/airootfs.sha512").split()[0]
    layout = xorriso("-find", "/creeper/x86_64/airootfs.erofs", "-exec", "report_lba")
    parts = re.findall(r"^File data lba:\s*\d+\s*,\s*(\d+)\s*,\s*\d+\s*,\s*(\d+)", layout, re.M)
    require(len(parts) == 1, "Esperado um único segmento EROFS")
    start, size = map(int, parts[0])
    digest = hashlib.sha512()
    with iso.open("rb") as stream:
        stream.seek(start*2048)
        while size:
            chunk = stream.read(min(size, 1024*1024))
            require(chunk, "ISO truncada")
            digest.update(chunk)
            size -= len(chunk)
    require(digest.hexdigest() == expected, "SHA-512 da raiz divergente")
    print("EROFS SHA-512 OK", expected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("--milestone", choices=["M0", "M1"], default="M0")
    args = parser.parse_args()
    try:
        inspect(args.iso, args.milestone)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
