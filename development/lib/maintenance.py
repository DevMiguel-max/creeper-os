"""Manutenção de uma instalação Creeper OS com raiz @ e /boot separado."""
import argparse
import contextlib
import datetime
import fcntl
import json
import logging
import os
from pathlib import Path
import pwd
import re
import shutil
import subprocess as sp
import tempfile

import common as c

PROFILE = c.STATE / "profile.json"
PENDING = c.STATE / "pending.json"


@contextlib.contextmanager
def exclusive():
    if os.geteuid():
        raise ValueError("Use sudo para modificar o sistema")
    with open("/run/creeper-maintenance.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if Path("/var/lib/pacman/db.lck").exists():
            raise ValueError("Há uma transação pacman em andamento")
        yield


def snapshot(reason):
    if c.output("findmnt", "-no", "FSTYPE,FSROOT", "-M", "/").split() != ["btrfs", "/@"]:
        raise ValueError("Layout diferente do esperado")
    if c.output("findmnt", "-no", "FSTYPE", "-M", "/boot") != "vfat":
        raise ValueError("Monte a partição FAT de boot")
    if c.output("findmnt", "-no", "FSROOT", "-T", str(c.STATE)) != "/@":
        raise ValueError("O estado precisa estar dentro de @")
    if not list(Path("/boot").glob("vmlinuz-*")):
        raise ValueError("Kernel ausente em /boot")
    backup = c.STATE / "recovery"
    backup.mkdir(mode=0o700)
    try:
        ids = {mp: c.output("findmnt", "-no", "UUID", "-M", mp) for mp in ("/", "/boot")}
        if not all(ids.values()):
            raise ValueError("UUID ausente")
        c.save(backup / "uuid.json", ids)
        c.run("rsync", "-rt", "/boot/", str(backup / "boot"))
        ident = c.output("snapper", "-c", "root", "create", "--type", "single",
                         "--print-number", "--description", "Creeper OS " + reason)
        if not ident.isdecimal() or not (Path("/.snapshots") / ident /
                "snapshot/var/lib/creeper/recovery/uuid.json").is_file():
            raise ValueError("Snapshot não confirmado. Transação cancelada.")
        logging.info("Snapshot %s, %s", ident, reason)
        print("Snapshot", ident, flush=True)
        return ident
    finally:
        shutil.rmtree(backup)


def update():
    uid = int(os.environ.get("SUDO_UID", "0"))
    if uid < 1000:
        raise ValueError("Execute creeper-update como usuário comum com acesso a sudo")
    user = pwd.getpwuid(uid)
    with exclusive():
        if PENDING.exists():
            raise ValueError("Há uma troca de perfil incompleta. Confira pending.json.")
        plan = json.loads(PROFILE.read_text())
        snapshot("atualização " + plan["profile"])
        c.run("pacman", "-Syu")
        logging.info("pacman finalizado")
        try:
            sp.run(["runuser", "-u", user.pw_name, "--", "env", "-u", "SUDO_UID",
                    "-u", "SUDO_USER", "-u", "SUDO_GID", "HOME=" + user.pw_dir,
                    "USER=" + user.pw_name, "paru", "-Sua"], check=True, cwd=user.pw_dir)
        except (sp.CalledProcessError, OSError) as exc:
            raise RuntimeError("Sucesso parcial. Pacman terminou, AUR falhou.") from exc
        logging.info("AUR finalizado")


def local(name):
    if os.geteuid() or name not in c.THIRD.values():
        raise ValueError("Pacote não autorizado")
    src = c.package(name)
    # Importar a chave de lançamento no chaveiro Arch tornaria a confiança global.
    # gpgv já validou a assinatura com o chaveiro dedicado.
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        package = Path(tmp) / src.name
        shutil.copyfile(src, package)
        c.run("pacman", "-U", "--needed", "--noconfirm", str(package))


def delta(old, plan, installed):
    wanted = set(plan["packages"]) | {plan["local"]}
    owned = set(old["owned"])
    return sorted((owned & installed) - wanted), sorted(wanted - installed), sorted(wanted & (owned | (wanted - installed)))


def ensure_inactive(old):
    if old["profile"] == "dev":
        for unit in ["docker.service", "containerd.service", "libvirtd.service",
                     "virtqemud.service", "virtlogd.service"]:
            if sp.call(["systemctl", "is-active", "--quiet", unit]) == 0:
                raise ValueError("Preserve as cargas e encerre o serviço antes da troca: " + unit)



def switch(args):
    old = json.loads(PROFILE.read_text())
    plan = c.resolve(args.name, old["kernel"], c.gpu_vendors(), args.nvidia_open)
    installed = set(c.output("pacman", "-Qq").split())
    remove, add, plan["owned"] = delta(old, plan, installed)
    print("Adicionar", add, "\nRemover", remove, "\nAtivar", plan["units"])
    if args.preview:
        return
    if PENDING.exists():
        raise ValueError("Transação interrompida. Confira pending.json e o snapshot antes de continuar.")
    if input("Digite o nome do perfil para confirmar > ") != args.name:
        raise SystemExit("Cancelado")
    if plan["local"] in add:
        c.package(plan["local"])
    if old["profile"] != plan["profile"]:
        ensure_inactive(old)
    ident = snapshot("perfil " + args.name)
    c.save(PENDING, {"previous": old, "next": plan, "snapshot": ident})
    c.run("pacman", "-Syu", "--needed", *plan["packages"])
    if plan["local"] in add:
        local(plan["local"])
    if old["profile"] != plan["profile"]:
        ensure_inactive(old)
        c.run("systemctl", "disable", "--now", *old["units"])
    if remove:
        # Nunca usar -Rns ou --nodeps. Recusar dependências externas.
        c.run("pacman", "-R", "--", *remove)
    c.run("systemctl", "enable", "--now", *plan["units"])
    c.save(PROFILE, plan)
    PROFILE.chmod(0o644)
    PENDING.unlink()
    logging.info("Perfil %s aplicado", args.name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="op", required=True)
    profile = sub.add_parser("profile")
    profile.add_argument("name", choices=["gamer", "dev"])
    profile.add_argument("--nvidia-open", action="store_true", help="Confirma suporte da GPU")
    profile.add_argument("--preview", action="store_true")
    sub.add_parser("update")
    pkg = sub.add_parser("local")
    pkg.add_argument("name", choices=list(c.THIRD.values()))
    args = p.parse_args()
    if args.op == "local":
        local(args.name)
    elif args.op == "update":
        update()
    elif args.preview:
        switch(args)
    else:
        with exclusive():
            switch(args)


@contextlib.contextmanager
def mount(dev, path, opts):
    path.mkdir()
    c.run("mount", "-o", "nosuid,nodev,noexec," + opts, dev, str(path))
    try:
        yield
    finally:
        c.run("umount", str(path))


def device(dev, fs):
    if not re.fullmatch(r"/dev/[a-zA-Z0-9]+", dev):
        raise ValueError("Informe uma partição pelo caminho direto")
    obj = json.loads(c.output("lsblk", "-J", "-o", "TYPE,PKNAME,FSTYPE,UUID,MOUNTPOINTS,RO", dev))["blockdevices"][0]
    if (obj["type"] != "part" or obj["ro"] or obj["fstype"] != fs or not obj["uuid"]
            or any(obj["mountpoints"]) or not obj["pkname"] or obj.get("children")):
        raise ValueError("Use partições desmontadas do disco de teste")
    return obj


def named_root(text):
    rows = text.splitlines(keepends=True)
    found = 0
    for index, row in enumerate(rows):
        fields = row.split()
        if row.lstrip().startswith("#") or len(fields) < 4 or fields[1] != "/":
            continue
        opts = fields[3].split(",")
        if fields[2] != "btrfs" or not {"subvol=@", "subvol=/@"}.intersection(opts):
            raise ValueError("Raiz precisa estar montada por nome @")
        found += 1
        rows[index] = row.replace(fields[3], ",".join(x for x in opts if not x.startswith("subvolid=")))
    if found != 1:
        raise ValueError("Raiz ausente ou ambígua no fstab")
    return "".join(rows)


def cutover(top, boot, ident, uuids):
    current = top / "@"
    snaps = current / ".snapshots"
    source = snaps / str(ident) / "snapshot"
    backup = source / "var/lib/creeper/recovery"
    for path in (current, snaps, source, backup):
        if path.resolve() != path:
            raise ValueError("Layout contém link simbólico")
    if json.loads((backup / "uuid.json").read_text()) != uuids:
        raise ValueError("Partições não correspondem ao snapshot")
    if not list((backup / "boot").glob("vmlinuz-*")):
        raise ValueError("Backup incompleto")
    original = (source / "etc/fstab").read_text()
    updated = named_root(original)
    c.run("btrfs", "subvolume", "show", str(snaps))
    c.run("btrfs", "subvolume", "show", str(source))
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    saved, stage = top / ("@previous-" + stamp), top / ("@restore-" + stamp)
    spare = top / ("boot-previous-" + stamp)
    if any(path.exists() for path in (stage, saved, spare)):
        raise ValueError("Já existe recuperação com esta data")
    spare.mkdir(mode=0o700)
    c.run("rsync", "-rt", str(boot) + "/", str(spare))
    c.run("btrfs", "subvolume", "snapshot", str(source), str(stage))
    (stage / "etc/fstab").write_text(updated)
    staged_backup = stage / "var/lib/creeper/recovery"
    # Snapshots de subvolumes Btrfs aninhados contêm um diretório vazio.
    if (stage / ".snapshots").exists():
        (stage / ".snapshots").rmdir()
    try:
        c.run("rsync", "-rct", "--delete", str(staged_backup / "boot") + "/", str(boot))
        staged_backup.rename(top / ("boot-restored-" + stamp))
        snaps.rename(stage / ".snapshots")
        current.rename(saved)
        stage.rename(current)
    except BaseException:
        if saved.exists() and not current.exists():
            saved.rename(current)
        if (stage / ".snapshots").exists():
            (stage / ".snapshots").rename(snaps)
        c.run("rsync", "-rct", "--delete", str(spare) + "/", str(boot))
        raise
    print("Raiz e boot anteriores preservados em", saved.name, spare.name)
    os.sync()


def rollback():
    p = argparse.ArgumentParser(description="Recuperação offline no live LAB")
    p.add_argument("root")
    p.add_argument("boot")
    p.add_argument("snapshot", type=int)
    args = p.parse_args()
    if not Path("/run/archiso").is_dir() or args.snapshot <= 0:
        raise ValueError("Use o live LAB e um snapshot positivo")
    with exclusive():
        root, boot = device(args.root, "btrfs"), device(args.boot, "vfat")
        if root["pkname"] != boot["pkname"]:
            raise ValueError("As duas partições devem pertencer ao mesmo disco")
        msg = f"RESTAURAR {args.root} {args.boot} {args.snapshot}"
        if input(f"Substituir a raiz e o conteúdo da FAT. Digite {msg} > ") != msg:
            raise SystemExit("Cancelado")
        if device(args.root, "btrfs") != root or device(args.boot, "vfat") != boot:
            raise ValueError("As partições mudaram")
        # Nunca limpar recursivamente um diretório que possa continuar montado.
        folder = Path(tempfile.mkdtemp(dir="/run"))
        with mount(args.root, folder/"top", "subvolid=5"), mount(args.boot, folder/"fat", "rw"):
            cutover(folder/"top", folder/"fat", args.snapshot, {"/": root["uuid"], "/boot": boot["uuid"]})
        logging.info("Recuperação concluída %s", msg)
