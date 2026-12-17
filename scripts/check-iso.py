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


def verify_options(text, uuid, mode):
    options = re.findall(r"^options\s+(.+)$", text, re.M)
    require(len(options) == 1, f"{mode} sem opções únicas")
    args = options[0].split()
    required = {"copytoram=n", "rootdelay=90", "systemd.firstboot=no", "archisobasedir=creeper",
                f"archisosearchuuid={uuid}", "console=tty0", "systemd.show_status=yes",
                "systemd.gpt_auto=no", "systemd.mask=systemd-loop@.service"}
    require(required <= set(args), f"{mode} sem {required-set(args)}")
    require([a for a in args if a.startswith("console=")] == ["console=tty0"], "Console extra em UEFI")
    require([a for a in args if a.startswith("archisosearchuuid=")] == ["archisosearchuuid="+uuid],
            "UUID inesperado ou repetido")
    require(("nomodeset" in args) == (mode != "native"), f"Vídeo incorreto em {mode}")
    if mode == "debug":
        require({"maxcpus=1", "efi=debug", "loglevel=7"} <= set(args), "Diagnóstico incompleto")
    for key, filename in [("linux", "vmlinuz-linux"), ("initrd", "initramfs-linux.img")]:
        require(re.findall(rf"^{key}\s+(.+)$", text, re.M) == ["/creeper/boot/x86_64/"+filename],
                f"{mode} sem {key}")


def verify_esp(iso, info, read_bytes):
    # O firmware lê o FAT anexado. Conferir só a cópia da árvore ISO não detecta divergências.
    match = re.search(r"^El Torito boot img :.*?\bUEFI\s+y.+?\s(\d+)\s*$", info, re.M)
    require(match, "LBA da imagem EFI ausente")
    offset = int(match[1])*2048
    with iso.open("rb") as stream:
        stream.seek(16*2048+813)
        stamp = stream.read(16).decode("ascii")
    require(stamp.isnumeric(), "Data ISO 9660 inválida")
    uuid = "-".join([stamp[:4]] + [stamp[i:i+2] for i in range(4, 16, 2)])
    require("archisosearchuuid="+uuid in read_bytes("/boot/syslinux/syslinux.cfg").decode(), "UUID BIOS incorreto")
    entries = [("01-creeper", "basic"), ("02-native", "native"), ("03-debug", "debug")]
    paths = ["/loader/loader.conf", "/EFI/BOOT/BOOTx64.EFI", "/creeper/boot/x86_64/vmlinuz-linux",
             "/creeper/boot/x86_64/initramfs-linux.img"]
    paths += [f"/loader/entries/{name}.conf" for name, _ in entries]
    for path in paths:
        member = read_bytes(path)
        fat = subprocess.check_output(["mcopy", "-i", f"{iso}@@{offset}", "::"+path, "-"])
        require(member and member == fat, "FAT e ISO divergentes em "+path)
        if path.endswith("loader.conf"):
            require(re.findall(r"^default\s+(.+)$", member.decode(), re.M) == ["01-creeper.conf"],
                    "Entrada de compatibilidade não é o padrão")
        elif path.endswith(".conf"):
            verify_options(member.decode(), uuid, dict(entries)[Path(path).stem])
        elif path.endswith(".EFI"):
            require(member.startswith(b"MZ") and b"systemd-boot" in member, "systemd-boot ausente")
    print("ESP e ISO consistentes, UUID", uuid)


def inspect(iso, milestone="M0"):
    def xorriso(*args):
        return subprocess.run(["xorriso", "-no_rc", "-indev", str(iso), *args], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout

    def read_bytes(member):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp, "data")
            xorriso("-osirrox", "on", "-extract", member, str(dest))
            return dest.read_bytes()

    def read_member(member):
        return read_bytes(member).decode()

    info = xorriso("-report_el_torito", "plain", "-report_system_area", "plain")
    require("MBR isohybrid" in info and "GPT" in info, "MBR híbrido ou GPT ausente")
    uefi = "/boot/grub/grub.cfg"
    if milestone in {"M1.1", "M1.2", "M1.3"}:
        verify_esp(iso, info, read_bytes)
        uefi = "/loader/entries/01-creeper.conf"
    for mode, conf in (("BIOS", "/boot/syslinux/syslinux.cfg"), ("UEFI", uefi)):
        require(re.search(r"boot img .*\b"+mode+r"\s+y", info), f"Entrada {mode} ausente")
        cfg = read_member(conf)
        for key in ("Welcome to Creeper OS", "copytoram=n", "rootdelay=90", "systemd.firstboot=no",
                    "/creeper/boot/x86_64/vmlinuz-linux", "/creeper/boot/x86_64/initramfs-linux.img"):
            require(key in cfg, f"{mode} sem {key}")
        require("%ARCHISO_UUID%" not in cfg, "UUID sem substituição")
        if mode == "BIOS" and milestone in {"M1", "M1.1", "M1.2", "M1.3"}:
            require("PROMPT 0" in cfg and "DEFAULT creeper" in cfg, "Sem boot direto")
            require(not re.search(r"^(SERIAL|UI|MENU)\s", cfg, re.M), "Menu ou serial no BIOS")
        print(mode, "OK")
    installed = {r.split()[0] for r in read_member("/creeper/pkglist.x86_64.txt").splitlines()}
    profile = Path(__file__).resolve().parents[1]/"archiso/packages.x86_64"
    required = set(profile.read_text().split())
    if milestone in {"M1", "M1.1", "M1.2", "M1.3"}:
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
    parser.add_argument("--milestone", choices=["M0", "M1", "M1.1", "M1.2", "M1.3"], default="M0")
    args = parser.parse_args()
    try:
        inspect(args.iso, args.milestone)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
