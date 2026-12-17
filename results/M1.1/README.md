# M1.1 · Memória após login no XFCE

ISO `creeper-os-m1.1-2026.12.17-x86_64.iso` com SHA-256 `035153e3dddfaf9dece7d24579659b5fdc888976186cca27ec08074bedd931ba`.

QEMU emulator version 10.0.13 (Debian 1:10.0.13+ds-0+deb13u1), TCG, 2 vCPUs, 2048 MiB e VGA std. Boot frio sem rede, sem disco e sem aplicativos abertos.

| Firmware | 60 s | 65 s | 70 s | Pico | Margem até 500 MiB |
|---|---:|---:|---:|---:|---:|
| [BIOS](bios/serial.log) | 339 | 337 | 337 | **339** | 161 |
| [UEFI](uefi/serial.log) | 341 | 339 | 339 | **341** | 159 |

Valores em MiB de `free -m`. A estabilização começa após fechar as boas-vindas e confirmar o painel.
A margem é a distância até o limite, não a RAM disponível para o jogo.

## Serviços em execução

Leitura de `MemoryCurrent` em MiB por cgroup logo após a série.
O serviço de medição termina em seguida. O traço indica ausência de leitura.

| Unidade | BIOS | UEFI |
|---|---:|---:|
| `NetworkManager.service` | 8.76 | 9.03 |
| `creeper-baseline.service` | 3.96 | 3.80 |
| `dbus-broker.service` | 2.75 | 2.75 |
| `getty@tty1.service` | 3.15 | 3.16 |
| `systemd-journald.service` | 8.22 | 8.27 |
| `systemd-logind.service` | 2.12 | 2.11 |
| `systemd-udevd.service` | 18.65 | 15.02 |
| `systemd-userdbd.service` | 3.67 | 3.68 |
| `user@1000.service` | 10.88 | 10.84 |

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
| `Xorg` | 83.53 | 83.61 |
| `xfwm4` | 17.94 | 17.37 |
| `xfsettingsd` | 26.93 | 26.64 |
| `xfce4-panel` | 19.58 | 19.39 |
| `xfconfd` | 1.28 | 1.27 |
| `bash` | 2.48 | 2.56 |

[Build e limitações](BUILD.md) · [Boas-vindas em SVGA](svga/t180.png)

[Desktop BIOS](bios/desktop.png) · [Desktop UEFI](uefi/desktop.png) · [Pacotes](pkglist.txt)
