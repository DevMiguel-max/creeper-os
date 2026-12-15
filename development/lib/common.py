"""Contratos compartilhados entre archinstall e a troca de perfil."""
import json
import os
import subprocess as sp
from pathlib import Path

LIB = Path(__file__).resolve().parent
CONF = LIB.parent / "profiles"
STATE = Path("/var/lib/creeper")
BUNDLE = LIB.parent / "bundle"
THIRD = {"base": "paru-bin", "gamer": "protonup-qt", "dev": "devcontainer-cli"}


def read(name):
    return (CONF / name).read_text().split()


def output(*cmd):
    return sp.check_output(cmd, text=True, env={**os.environ, "LC_ALL": "C"}).strip()


def run(*cmd):
    sp.run(cmd, check=True)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".new")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(path)


def gpu_vendors():
    return {(d / "vendor").read_text().strip() for d in Path("/sys/bus/pci/devices").iterdir()
            if (d / "class").read_text().startswith("0x03")}


def video(vendors, kernel, nvidia_ok):
    packages = []
    if "0x8086" in vendors:
        packages += ["vulkan-intel", "lib32-vulkan-intel"]
    if "0x1002" in vendors:
        packages += ["vulkan-radeon", "lib32-vulkan-radeon"]
    if "0x10de" in vendors:
        if not nvidia_ok:
            raise ValueError("Confirme suporte ao nvidia-open (Turing ou mais recente).")
        packages += ["nvidia-open-dkms", kernel + "-headers", "nvidia-utils", "lib32-nvidia-utils"]
    return packages or ["vulkan-swrast", "lib32-vulkan-swrast"]


def resolve(profile, kernel, vendors, nvidia_ok):
    if profile not in ("gamer", "dev") or kernel not in ("linux", "linux-zen"):
        raise ValueError("Perfil ou kernel desconhecido")
    group = read(profile + ".packages")
    if profile == "gamer":
        group = video(vendors, kernel, nvidia_ok) + group
    return {"profile": profile, "kernel": kernel, "packages": group,
            "local": THIRD[profile], "units": read(profile + ".units")}


def package(name):
    path = BUNDLE / (name + ".pkg.tar.zst")
    run("gpgv", "--keyring", str(BUNDLE / "publisher.gpg"), str(path) + ".sig", str(path))
    if output("pacman", "-Qqp", str(path)) != name:
        raise ValueError("Pacote local incompatível com o manifesto")
    return path
