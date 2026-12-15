# M1 · Memória após login no XFCE

ISO `creeper-os-m1-2026.12.15-x86_64.iso` com SHA-256 `e53f2fa66e588f4fa9c83a8a2bee8968e8a0214d086cb8365f1fc825e5cf7f52`.

QEMU emulator version 10.0.13 (Debian 1:10.0.13+ds-0+deb13u1), TCG, 2 vCPUs, 2048 MiB e VGA std. Boot frio sem rede, sem disco e sem aplicativos abertos.

| Firmware | 60 s | 65 s | 70 s | Pico | Margem até 500 MiB |
|---|---:|---:|---:|---:|---:|
| [BIOS](bios/serial.log) | 332 | 330 | 330 | **332** | 168 |
| [UEFI](uefi/serial.log) | 328 | 326 | 326 | **328** | 172 |

Valores em MiB de `free -m`. A estabilização começa após fechar as boas-vindas e confirmar o painel.
A margem é a distância até o limite, não a RAM disponível para o jogo.

## Serviços em execução

Leitura de `MemoryCurrent` em MiB por cgroup logo após a série. 
O serviço de medição termina em seguida. O traço indica ausência de leitura.

| Unidade | BIOS | UEFI |
|---|---:|---:|
| `NetworkManager.service` | 8.75 | 8.52 |
| `creeper-baseline.service` | 3.96 | 3.70 |
| `dbus-broker.service` | 2.73 | 2.98 |
| `getty@tty1.service` | 3.16 | 3.15 |
| `systemd-journald.service` | 8.26 | 8.27 |
| `systemd-logind.service` | 1.89 | 1.87 |
| `systemd-udevd.service` | 18.77 | 18.79 |
| `systemd-userdbd.service` | 3.41 | 3.43 |
| `user@1000.service` | 10.85 | 10.88 |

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
| `Xorg` | 84.09 | 83.31 |
| `xfwm4` | 17.51 | 17.61 |
| `xfsettingsd` | 27.13 | 27.14 |
| `xfce4-panel` | 19.83 | 19.93 |
| `xfconfd` | 1.29 | 1.28 |
| `bash` | 2.53 | 2.55 |

[Build e limitações](BUILD.md) · [Saudação UEFI](uefi/welcome.png)

[Desktop BIOS](bios/desktop.png) · [Desktop UEFI](uefi/desktop.png) · [Pacotes](pkglist.txt)
