#!/usr/bin/env python3
"""Gera Markdown somente para medições verificadas da mesma ISO."""
import argparse
import json
from pathlib import Path
import re
import runpy
import sys

verify = runpy.run_path(str(Path(__file__).with_name("verify-boot.py")))["verify"]


def parse(folder, firmware):
    directory = folder/firmware.lower()
    info = json.loads((directory/"environment.json").read_text())
    raw = (directory/"serial.log").read_text(errors="replace")
    milestone = info.get("milestone", "M0")
    peak = verify(raw, firmware, milestone)
    data = raw.split("CREEPER_BEGIN")[-1].split("CREEPER_END")[0]
    units = dict(re.findall(r"^(\S+\.service) (\d+|\[not set\])$", data, re.M))
    if not units or info["firmware"] != firmware:
        raise ValueError(f"{firmware} sem leitura de serviços ou com metadados incoerentes")
    enabled = set(re.findall(r"^(\S+\.(?:socket|service|timer))\s+enabled\s", data, re.M))
    pss = {}
    for name, value in re.findall(r"^\s*\d+\s+\S+\s+(\S+)\s+\d+\s+(\d+)\s+\d+\s*$", data, re.M):
        pss[name] = pss.get(name, 0) + int(value)
    return dict(peak=peak, enabled=enabled, pss=pss, samples=re.findall(r"^SAMPLE index=\d+ used_mib=(\d+)", data, re.M),
                units=units, environment=info)


def report(folder):
    bios, efi = [parse(folder, m) for m in ("BIOS", "UEFI")]
    info = bios["environment"]
    for field in ["iso", "sha256", "vcpus", "vga", "cpu", "accelerator", "icount", "ram_mib", "qemu"]:
        if info[field] != efi["environment"][field]:
            raise ValueError(f"Ambientes diferentes em {field}")
    if any(run["environment"].get("entry", "default") != "default" for run in (bios, efi)):
        raise ValueError("A medição de referência exige a entrada padrão")
    if info.get("devices") or efi["environment"].get("devices"):
        raise ValueError("Mantenha o teste de periféricos separado da medição de referência")
    if (info["ram_mib"], info["vcpus"], info["vga"]) != (2048, 2, "std"):
        raise ValueError("Fora da configuração de referência")
    milestone = info.get("milestone", "M0")
    if milestone != efi["environment"].get("milestone", "M0"):
        raise ValueError("Os dois boots devem medir o mesmo marco")
    version = "M0.1" if "creeper-os-m0.1-" in info["iso"] else milestone
    if milestone == "M1" and "creeper-os-m1.1-" in info["iso"]:
        version = "M1.1"
    if milestone == "M1" and "creeper-os-m1.2-" in info["iso"]:
        version = "M1.2"
    if milestone == "M1" and "creeper-os-m1.3-" in info["iso"]:
        version = "M1.3"
    yield f"# {version} · Memória após login no XFCE\n"
    yield f"ISO `{info['iso']}` com SHA-256 `{info['sha256']}`.\n"
    yield (f"{info['qemu']}, {info['accelerator'].upper()}, {info['vcpus']} vCPUs, "
           f"{info['ram_mib']} MiB e VGA {info['vga']}. "
           "Boot frio sem rede, sem disco e sem aplicativos abertos.\n")
    if info.get("icount") is not None:
        yield (f"TCG com relógio virtual icount shift={info['icount']}. "
               "Os intervalos foram medidos pelo relógio do convidado. "
               "Não usar os tempos de boot como referência de velocidade de hardware.\n")
    yield "| Firmware | 60 s | 65 s | 70 s | Pico | Margem até 500 MiB |"
    yield "|---|---:|---:|---:|---:|---:|"
    for run in [bios, efi]:
        label = run["environment"]["firmware"]
        yield (f"| [{label}]({label.lower()}/serial.log) | " + " | ".join(run["samples"])
               + f" | **{run['peak']}** | {500-run['peak']} |")
    if milestone == "M1":
        yield "\nValores em MiB de `free -m`. A estabilização começa após fechar as boas-vindas e confirmar o painel."
    else:
        yield "\nValores em MiB de `free -m`. Os instantes são nominais a partir da detecção do painel. "
    yield "A margem é a distância até o limite, não a RAM disponível para o jogo.\n"
    yield "## Serviços em execução\n"
    yield "Leitura de `MemoryCurrent` em MiB por cgroup logo após a série. "
    yield "O serviço de medição termina em seguida. O traço indica ausência de leitura.\n"
    yield "| Unidade | BIOS | UEFI |"
    yield "|---|---:|---:|"
    for name in sorted(bios["units"].keys() | efi["units"].keys()):
        def value(run):
            n = run["units"].get(name, "")
            return f"{int(n)/2**20:.2f}" if n.isdigit() else "—"
        yield f"| `{name}` | {value(bios)} | {value(efi)} |"
    yield "\nConsultar os logs seriais para unidades habilitadas, processos por RSS, PSS e tempos de inicialização. "
    yield "As unidades não abrangem toda a memória do kernel e da sessão. Não somar a tabela para reproduzir o pico.\n"
    yield "## Unidades habilitadas\n"
    for run in (bios, efi):
        names = ", ".join(f"`{n}`" for n in sorted(run["enabled"]))
        yield f"**{run['environment']['firmware']}** · {names or 'ver log'}\n"
    yield "O systemd também inicia unidades estáticas e sob demanda. Uma unidade habilitada pode estar inativa.\n"
    yield "## PSS dos componentes gráficos\n"
    yield "Amostra de smem em MiB após o ensaio. São valores proporcionais das páginas mapeadas pelos processos.\n"
    yield "| Processo | BIOS | UEFI |"
    yield "|---|---:|---:|"
    for name in ("Xorg", "xfwm4", "xfsettingsd", "xfce4-panel", "xfconfd", "bash"):
        def memory(run):
            n = run["pss"].get(name)
            return f"{n/1024:.2f}" if n is not None else "—"
        yield f"| `{name}` | {memory(bios)} | {memory(efi)} |"
    links = ["[Build e limitações](BUILD.md)"]
    for mode in ("BIOS", "UEFI"):
        capture = f"{mode.lower()}/welcome.png"
        if (folder/capture).exists():
            links.append(f"[Saudação {mode}]({capture})")
    if (folder/"svga/t180.png").exists():
        links.append("[Boas-vindas em SVGA](svga/t180.png)")
    yield "\n" + " · ".join(links) + "\n"
    yield "[Desktop BIOS](bios/desktop.png) · [Desktop UEFI](uefi/desktop.png) · [Pacotes](pkglist.txt)"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("results", type=Path)
    args = cli.parse_args()
    try:
        print("\n".join(line.rstrip(" ") for line in report(args.results)))
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(str(exc))
