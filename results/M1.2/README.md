# M1.2 · Memória após login no XFCE

ISO `creeper-os-m1.2-2026.12.17-x86_64.iso` com SHA-256 `d73b7d85e9cbdaf446cc2ac466165a2d39d807f9568d175691c9f6fe84324091`.

QEMU emulator version 10.0.13 (Debian 1:10.0.13+ds-0+deb13u1), TCG,THREAD=SINGLE, 2 vCPUs, 2048 MiB e VGA std. Boot frio sem rede, sem disco e sem aplicativos abertos.

TCG com relógio virtual icount shift=2. Os intervalos foram medidos pelo relógio do convidado. Não usar os tempos de boot como referência de velocidade de hardware.

| Firmware | 60 s | 65 s | 70 s | Pico | Margem até 500 MiB |
|---|---:|---:|---:|---:|---:|
| [BIOS](bios/serial.log) | 333 | 329 | 330 | **333** | 167 |
| [UEFI](uefi/serial.log) | 333 | 329 | 329 | **333** | 167 |

Valores em MiB de `free -m`. A estabilização começa após fechar as boas-vindas e confirmar o painel.
A margem é a distância até o limite, não a RAM disponível para o jogo.

## Serviços em execução

Leitura de `MemoryCurrent` em MiB por cgroup logo após a série.
O serviço de medição termina em seguida. O traço indica ausência de leitura.

| Unidade | BIOS | UEFI |
|---|---:|---:|
| `NetworkManager.service` | 33.87 | 34.12 |
| `creeper-baseline.service` | 4.61 | 4.58 |
| `dbus-broker.service` | 3.18 | 3.19 |
| `getty@tty1.service` | 5.36 | 5.37 |
| `systemd-journald.service` | 8.25 | 8.26 |
| `systemd-logind.service` | 1.88 | 2.11 |
| `systemd-udevd.service` | 18.77 | 14.88 |
| `systemd-userdbd.service` | 3.42 | 3.43 |
| `user@1000.service` | 10.93 | 10.91 |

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
| `Xorg` | 83.12 | 83.07 |
| `xfwm4` | 17.09 | 17.76 |
| `xfsettingsd` | 27.12 | 26.98 |
| `xfce4-panel` | 20.54 | 20.12 |
| `xfconfd` | 1.29 | 1.30 |
| `bash` | 2.58 | 2.58 |

[Build e limitações](BUILD.md) · [Saudação BIOS](bios/welcome.png)

[Desktop BIOS](bios/desktop.png) · [Desktop UEFI](uefi/desktop.png) · [Pacotes](pkglist.txt)
