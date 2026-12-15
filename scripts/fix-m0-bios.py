#!/usr/bin/env python3
"""Cria uma cópia M0.1 somente a partir da mídia publicada do M0."""
from pathlib import Path
import hashlib
import argparse
import os
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = "6ddc94a4222e1037e16eecdf6861fa837243dabd2ee38e254a9c04fdb3bdbe06"
# Extensão da configuração identificada por xorriso no M0 com este SHA-256.
OFFSET = 927 * 2048
LENGTH = 690
OUTPUT = "creeper-os-m0.1-2026.12.15-x86_64.iso"


def direct_config(original):
    uuid = re.search(rb"archisosearchuuid=([0-9-]{22,24}) ", original)
    if not uuid or not original.startswith(b"SERIAL 0 115200\nUI menu.c32\n"):
        raise ValueError("Configuração de origem inesperada")
    template = (ROOT / "archiso/syslinux/syslinux.cfg").read_bytes()
    fixed = template.replace(b"%INSTALL_DIR%", b"creeper").replace(b"%ARCH%", b"x86_64")
    fixed = fixed.replace(b"%ARCHISO_UUID%", uuid[1])
    if len(fixed) > LENGTH - 2 or b"%" in fixed:
        raise ValueError("Tamanho ou campos de configuração incompatíveis")
    return fixed + b"#" + b" " * (LENGTH - len(fixed) - 2) + b"\n"


def create(source, folder):
    path = folder / OUTPUT
    with source.open("rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != EXPECTED:
            raise ValueError("Este reparo requer a ISO M0 original e íntegra")
        src.seek(OFFSET)
        fixed = direct_config(src.read(LENGTH))
        folder.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as dst:
            src.seek(0)
            dst.write(src.read(OFFSET))
            dst.write(fixed)
            src.seek(OFFSET+LENGTH)
            shutil.copyfileobj(src, dst, length=2**20)
            dst.flush()
            os.fsync(dst.fileno())
    with path.open("rb") as dst:
        checksum = hashlib.file_digest(dst, "sha256").hexdigest()
    (folder/"SHA256SUMS").write_text(f"{checksum}  {path.name}\n")
    print(checksum, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path, nargs="?", default=ROOT/"out/m0.1")
    args = parser.parse_args()
    create(args.source, args.folder)
