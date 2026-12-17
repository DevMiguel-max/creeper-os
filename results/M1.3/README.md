# M1.3 · Memória após login no XFCE

ISO `creeper-os-m1.3-2026.12.17-x86_64.iso` com SHA-256 `d12a7e714311bf32f621bd83106ccf964354a789c2ba0ceaa9d11de16edca21f`.

QEMU emulator version 10.0.13 (Debian 1:10.0.13+ds-0+deb13u1), TCG, 2 vCPUs, 2048 MiB e VGA std. Boot frio sem rede, sem disco e sem aplicativos abertos.

| Firmware | 60 s | 65 s | 70 s | Pico | Margem até 500 MiB |
|---|---:|---:|---:|---:|---:|
| [BIOS](bios/serial.log) | 341 | 337 | 337 | **341** | 159 |
| [UEFI](uefi/serial.log) | 336 | 332 | 332 | **336** | 164 |

Valores em MiB de `free -m`. A estabilização começa após fechar as boas-vindas e confirmar o painel.
A margem é a distância até o limite, não a RAM disponível para o jogo.

## Serviços em execução

Leitura de `MemoryCurrent` em MiB por cgroup logo após a série.
O serviço de medição termina em seguida. O traço indica ausência de leitura.

| Unidade | BIOS | UEFI |
|---|---:|---:|
| `NetworkManager.service` | 33.65 | 33.89 |
| `creeper-baseline.service` | 4.79 | 4.61 |
| `dbus-broker.service` | 3.20 | 3.20 |
| `getty@tty1.service` | 5.35 | 5.35 |
| `systemd-journald.service` | 8.26 | 8.28 |
| `systemd-logind.service` | 1.89 | 1.87 |
| `systemd-udevd.service` | 18.77 | 15.01 |
| `systemd-userdbd.service` | 3.43 | 3.36 |
| `user@1000.service` | 10.93 | 10.93 |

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
| `Xorg` | 83.94 | 83.97 |
| `xfwm4` | 17.44 | 17.24 |
| `xfsettingsd` | 26.70 | 26.86 |
| `xfce4-panel` | 20.33 | 20.05 |
| `xfconfd` | 1.29 | 1.29 |
| `bash` | 2.62 | 2.60 |

[Build e limitações](BUILD.md)

[Desktop BIOS](bios/desktop.png) · [Desktop UEFI](uefi/desktop.png) · [Pacotes](pkglist.txt)
