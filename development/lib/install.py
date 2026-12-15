"""Seleção não destrutiva e delegação ao archinstall 4.5."""
import argparse
import json
import logging
import os
from pathlib import Path
import re
import subprocess as sp
import uuid

import common as c

MIB = 1 << 20
RUNTIME = Path("/run/creeper-install")


def eligible(d, uefi):
    if d["type"] != "disk" or d["ro"] or d["rm"] or d.get("tran") == "usb":
        return False
    if not re.fullmatch(r"/dev/(?:[vs]d[a-z]+|nvme\d+n\d+|mmcblk\d+)", d["path"]):
        return False
    if d["size"] < 32 * 1024 * MIB or (not uefi and d["size"] >= (2 << 40)):
        return False
    if d["log-sec"] not in [512, 4096] or not d.get("diskseq"):
        return False
    for part in [d, *d.get("children", [])]:
        if part.get("children") and part is not d:
            return False
        if part["ro"] or any(part["mountpoints"] or []) or part.get("fstype") in ("iso9660", "udf"):
            return False
        if part["type"] not in ("part", "disk"):
            return False
    return True


def disks(uefi):
    cols = "PATH,TYPE,MODEL,SERIAL,SIZE,RO,RM,TRAN,MOUNTPOINTS,LOG-SEC,FSTYPE"
    devices = json.loads(c.output("lsblk", "-Jb", "--tree", "-o", cols))["blockdevices"]
    available = {}
    for d in devices:
        node = Path("/sys/class/block") / Path(d["path"]).name
        if not (node / "diskseq").is_file() or any((node / "holders").iterdir()):
            continue
        d["diskseq"] = (node / "diskseq").read_text().strip()
        if eligible(d, uefi):
            available[d["path"]] = d
    return available


def configuration(d, profile, kernel, uefi):
    if not eligible(d, uefi):
        raise ValueError("Disco em uso ou incompatível")
    def size(n):
        return {"value": n, "unit": "MiB", "sector_size": {"unit": "B", "value": d["log-sec"]}}
    def part(start, length, fs, mount=None, flags=(), sub=()):
        return dict(status="create", type="primary", start=size(start), size=size(length),
                    obj_id=str(uuid.uuid4()), dev_path=None, flags=list(flags), fs_type=fs,
                    mountpoint=mount, mount_options=["compress=zstd"] if sub else [],
                    btrfs=[dict(name=n, mountpoint=m) for n, m in sub])
    partitions = [
        part(1, 1024, "fat32", "/boot", ["boot", "esp"] if uefi else ["boot"]),
        part(1025, d["size"] // MIB - 1026, "btrfs",
             sub=[("@", "/"), ("@home", "/home"), ("@log", "/var/log"),
                  ("@pkg", "/var/cache/pacman/pkg"), ("@docker", "/var/lib/docker"),
                  ("@vm", "/var/lib/libvirt/images")])]
    return {
        "hostname": "creeper-os", "kernels": [kernel], "script": "guided", "silent": False,
        "bootloader_config": {"bootloader": "Systemd-boot" if uefi else "Grub",
                              "uki": False, "removable": False},
        "disk_config": {"config_type": "default_layout", "device_modifications": [
            {"device": d["path"], "wipe": True, "partitions": partitions}]},
        "network_config": {"type": "nm"}, "swap": {"enabled": True, "algorithm": "zstd"},
        "mirror_config": {"optional_repositories": ["multilib"],
                          "custom_servers": [{"url": "https://geo.mirror.pkgbuild.com/$repo/os/$arch"}]},
        "profile_config": {"profile": {"main": "Creeper " + profile.title(), "details": [],
                                       "path": str(c.LIB / "arch_profile.py")}}}


def select(title, options, gui):
    if not options:
        raise ValueError("Sem disco interno elegível de pelo menos 32 GiB")
    if gui:
        rows = [x for k, v in options.items() for x in (k, v)]
        proc = sp.run(["zenity", "--list", "--title=Welcome to Creeper OS", "--width=770",
                       "--text=" + title, "--column=Opção", "--column=Detalhes", *rows],
                      stdout=sp.PIPE, text=True)
        answer = proc.stdout.strip()
    else:
        print(title)
        for key, detail in options.items():
            print(key, detail)
        answer = input("Opção ou Enter para cancelar > ").strip()
    if answer not in options:
        raise SystemExit("Cancelado")
    return answer


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--gui", action="store_true")
    p.add_argument("--preview", action="store_true", help="Apenas mostrar plano")
    p.add_argument("--execute", nargs=5, help=argparse.SUPPRESS)
    args = p.parse_args()
    uefi = Path("/sys/firmware/efi").is_dir()
    devices = disks(uefi)
    if not args.execute:
        if args.gui and not os.getuid():
            raise ValueError("Abra a interface como usuário live")
        options = {key: f'{d["size"]//(1024*MIB)} GiB  {d["model"]}  série {d["serial"] or "indisponível"}  seq {d["diskseq"]}'
                   for key, d in devices.items()}
        disk = select("Welcome to Creeper OS · Disco inteiro", options, args.gui)
        profile = select("Perfil", {"gamer": "Jogos", "dev": "Desenvolvimento"}, args.gui)
        kernel = select("Kernel", {"linux": "Arch", "linux-zen": "Zen"}, args.gui)
        nv = "nao"
        if profile == "gamer" and "0x10de" in c.gpu_vendors():
            nv = select("Confirme que TODAS as NVIDIA suportam nvidia-open",
                        {"sim": "Turing ou mais recente"}, args.gui)
        if args.preview:
            print(json.dumps(configuration(devices[disk], profile, kernel, uefi), indent=2))
            return
        c.run("sudo", "/usr/local/bin/creeper-install", "--execute", disk,
              str(devices[disk]["diskseq"]), profile, kernel, nv)
        return
    if os.geteuid() or not Path("/run/archiso").is_dir():
        raise ValueError("Instalação disponível apenas no live de laboratório")
    os.umask(0o077)
    disk, seq, profile, kernel, nv = args.execute
    d = devices.get(disk)
    if not d or str(d["diskseq"]) != seq:
        raise ValueError("O dispositivo mudou")
    if not re.match(r"archinstall 4\.5(?:[.-]|$)", c.output("pacman", "-Q", "archinstall")):
        raise ValueError("Revalidar o formato para esta versão de archinstall")
    choice = c.resolve(profile, kernel, c.gpu_vendors(), nv == "sim")
    config = configuration(d, profile, kernel, uefi)
    for pkg in c.THIRD.values():
        c.package(pkg)
    print("Welcome to Creeper OS ·", choice, config["bootloader_config"])
    print(disk, d["model"], d["serial"], d["size"], "bytes. Todos os dados serão perdidos.")
    print("No archinstall crie um usuário com sudo. Revise e preserve o layout e o perfil.")
    if input(f"Digite APAGAR {disk} para continuar > ") != "APAGAR " + disk:
        raise SystemExit("Cancelado")
    if disks(uefi).get(disk) != d:
        raise ValueError("O disco mudou durante a confirmação")
    RUNTIME.mkdir(mode=0o700, exist_ok=True)
    c.save(RUNTIME / "plan.json", choice)
    c.save(RUNTIME / "config.json", config)
    logging.info("Iniciando %s %s %s", disk, profile, kernel)
    c.run("pacman-key", "--init")
    c.run("pacman-key", "--populate", "archlinux")
    c.run("archinstall", "--config", str(RUNTIME / "config.json"))
    logging.info("archinstall encerrou com código zero. Conferir resultado no log nativo.")
