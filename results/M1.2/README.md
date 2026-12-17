# M1.2 · Memória após login no XFCE

ISO `creeper-os-m1.2-2026.12.17-x86_64.iso` com SHA-256 `90e5e5699805a58d892f5312dd3c0e95f6c6ffee1fbd6b9a7c38909813963be1`.

QEMU emulator version 10.0.13 (Debian 1:10.0.13+ds-0+deb13u1), TCG, 2 vCPUs, 2048 MiB e VGA std. Boot frio sem rede, sem disco e sem aplicativos abertos.

| Firmware | 60 s | 65 s | 70 s | Pico | Margem até 500 MiB |
|---|---:|---:|---:|---:|---:|
| [BIOS](bios/serial.log) | 334 | 332 | 333 | **334** | 166 |
| [UEFI](uefi/serial.log) | 328 | 326 | 326 | **328** | 172 |

Valores em MiB de `free -m`. A estabilização começa após fechar as boas-vindas e confirmar o painel.
A margem é a distância até o limite, não a RAM disponível para o jogo.

## Serviços em execução

Leitura de `MemoryCurrent` em MiB por cgroup logo após a série.
O serviço de medição termina em seguida. O traço indica ausência de leitura.

| Unidade | BIOS | UEFI |
|---|---:|---:|
| `NetworkManager.service` | 8.52 | 8.52 |
| `creeper-baseline.service` | 4.18 | 4.06 |
| `dbus-broker.service` | 3.24 | 2.99 |
| `getty@tty1.service` | 3.15 | 3.14 |
| `systemd-journald.service` | 8.28 | 8.29 |
| `systemd-logind.service` | 1.88 | 1.87 |
| `systemd-udevd.service` | 18.70 | 14.77 |
| `systemd-userdbd.service` | 3.42 | 3.42 |
| `user@1000.service` | 10.86 | 10.84 |

Consultar os logs seriais para unidades habilitadas, processos por RSS, PSS e tempos de inicialização.
As unidades não abrangem toda a memória do kernel e da sessão. Não somar a tabela para reproduzir o pico.

## Unidades habilitadas

**BIOS** · `NetworkManager.service`, `creeper-baseline.service`, `getty@.service`, `systemd-userdbd.socket`

**UEFI** · `NetworkManager.service`, `creeper-baseline.service`, `getty@.service`, `systemd-userdbd.socket`

O systemd também inicia unidades estáticas e sob demanda. Uma unidade habilitada pode estar inativa.

## PSS dos componentes gráficos

Amostra de smem em MiB após o ensaio. São valores proporcionais das páginas mapeadas pelos processos.

| Processo | BIOS | UEFI |
|---|---:|---:|
| `Xorg` | 84.09 | 84.36 |
| `xfwm4` | 17.69 | 17.38 |
| `xfsettingsd` | 26.96 | 26.82 |
| `xfce4-panel` | 19.97 | 19.81 |
| `xfconfd` | 1.27 | 1.28 |
| `bash` | 2.58 | 2.53 |

[Build e limitações](BUILD.md)

[Desktop BIOS](bios/desktop.png) · [Desktop UEFI](uefi/desktop.png) · [Pacotes](pkglist.txt)
