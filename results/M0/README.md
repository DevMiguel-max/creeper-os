# M0 · Memória após login no XFCE

ISO `creeper-os-m0-2026.12.15-x86_64.iso` com SHA-256 `6ddc94a4222e1037e16eecdf6861fa837243dabd2ee38e254a9c04fdb3bdbe06`.

QEMU emulator version 10.0.13 (Debian 1:10.0.13+ds-0+deb13u1), TCG, 2 vCPUs, 2048 MiB e VGA std. Boot frio sem rede, sem disco e sem aplicativos abertos.

| Firmware | 60 s | 65 s | 70 s | Pico | Margem até 500 MiB |
|---|---:|---:|---:|---:|---:|
| [BIOS](bios/serial.log) | 326 | 324 | 324 | **326** | 174 |
| [UEFI](uefi/serial.log) | 319 | 316 | 316 | **319** | 181 |

Valores em MiB de `free -m`. Os instantes são nominais a partir da detecção do painel. 
A margem é a distância até o limite, não a RAM disponível para o jogo.

## Serviços em execução

Leitura de `MemoryCurrent` em MiB por cgroup logo após a série. 
O serviço de medição termina em seguida. O traço indica ausência de leitura.

| Unidade | BIOS | UEFI |
|---|---:|---:|
| `creeper-baseline.service` | 3.95 | 3.84 |
| `dbus-broker.service` | 2.84 | 2.61 |
| `getty@tty1.service` | 3.17 | 3.16 |
| `systemd-journald.service` | 8.21 | 8.54 |
| `systemd-logind.service` | 1.88 | 1.84 |
| `systemd-udevd.service` | 18.31 | 18.52 |
| `systemd-userdbd.service` | 3.45 | 3.67 |
| `user@1000.service` | 10.76 | 10.76 |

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
| `Xorg` | 84.57 | 83.37 |
| `xfwm4` | 17.68 | 17.81 |
| `xfsettingsd` | 27.02 | 26.22 |
| `xfce4-panel` | 20.06 | 20.06 |
| `xfconfd` | 1.34 | 1.32 |
| `bash` | 2.57 | 2.50 |

[Build e limitações](BUILD.md) · [Saudação BIOS](bios/welcome.png) · [Saudação UEFI](uefi/welcome.png)

[Desktop BIOS](bios/desktop.png) · [Desktop UEFI](uefi/desktop.png) · [Pacotes](pkglist.txt)
