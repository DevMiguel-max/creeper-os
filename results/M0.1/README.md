# M0.1 · Memória após login no XFCE

ISO `creeper-os-m0.1-2026.12.15-x86_64.iso` com SHA-256 `5c92ad2504244dc3b0654c6bf9d05b41d9844aa6e3fd6b20b288ce2515157b35`.

QEMU emulator version 10.0.13 (Debian 1:10.0.13+ds-0+deb13u1), TCG, 2 vCPUs, 2048 MiB e VGA std. Boot frio sem rede, sem disco e sem aplicativos abertos.

| Firmware | 60 s | 65 s | 70 s | Pico | Margem até 500 MiB |
|---|---:|---:|---:|---:|---:|
| [BIOS](bios/serial.log) | 330 | 328 | 328 | **330** | 170 |
| [UEFI](uefi/serial.log) | 324 | 322 | 322 | **324** | 176 |

Valores em MiB de `free -m`. Os instantes são nominais a partir da detecção do painel. 
A margem é a distância até o limite, não a RAM disponível para o jogo.

## Serviços em execução

Leitura de `MemoryCurrent` em MiB por cgroup logo após a série. 
O serviço de medição termina em seguida. O traço indica ausência de leitura.

| Unidade | BIOS | UEFI |
|---|---:|---:|
| `creeper-baseline.service` | 3.85 | 3.82 |
| `dbus-broker.service` | 2.61 | 2.60 |
| `getty@tty1.service` | 3.18 | 3.21 |
| `systemd-journald.service` | 8.41 | 8.25 |
| `systemd-logind.service` | 1.87 | 1.84 |
| `systemd-udevd.service` | 18.67 | 18.39 |
| `systemd-userdbd.service` | 3.68 | 3.43 |
| `user@1000.service` | 10.77 | 10.74 |

Consultar os logs seriais para unidades habilitadas, processos por RSS, PSS e tempos de inicialização. 
As unidades não abrangem toda a memória do kernel e da sessão. Não somar a tabela para reproduzir o pico.

## Unidades habilitadas

**BIOS** · `creeper-baseline.service`, `getty@.service`, `systemd-userdbd.socket`

**UEFI** · `creeper-baseline.service`, `getty@.service`, `systemd-userdbd.socket`

O systemd também inicia unidades estáticas e sob demanda. Uma unidade habilitada pode estar inativa.

## PSS dos componentes gráficos

Amostra de smem em MiB após o ensaio. São valores proporcionais das páginas mapeadas pelos processos.

| Processo | BIOS | UEFI |
|---|---:|---:|
| `Xorg` | 83.83 | 83.45 |
| `xfwm4` | 17.78 | 17.63 |
| `xfsettingsd` | 27.17 | 26.40 |
| `xfce4-panel` | 20.11 | 19.97 |
| `xfconfd` | 1.33 | 1.35 |
| `bash` | 2.55 | 2.49 |

[Build e limitações](BUILD.md)

[Desktop BIOS](bios/desktop.png) · [Desktop UEFI](uefi/desktop.png) · [Pacotes](pkglist.txt)
