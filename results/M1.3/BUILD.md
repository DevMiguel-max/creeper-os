> Histórico do protótipo. Para a versão de distribuição, consulte a [M1.2](../M1.2/BUILD.md).

# Creeper OS M1.3 · Energia e diagnóstico do boot

## Usar no VirtualBox

1. Desligue a VM de teste antes de substituir a mídia no leitor óptico. Retomar uma sessão salva não inicia a ISO nova. Para a VM em que a entrada UEFI retornou `Unsupported`, use **BIOS com EFI desabilitado**, VMSVGA, 128 MiB de vídeo e 3D desligado. A M1.3 mantém o carregador UEFI da M1.1. O ensaio em OVMF não confirma compatibilidade com o EFI do VirtualBox.
2. Cronometre desde ligar a VM até aparecer a paisagem. A sessão usa a conta temporária `live`. Não é preciso esperar a medição de memória para usar o sistema. Feche o [Welcome to Creeper OS](power/welcome-clean.png) com Esc ou **Entrar no desktop**. A janela inicial fecha sozinha após dez segundos. Win+W a abre novamente.
3. Pressione Ctrl+Alt+T e rode `creeper-boot`. O [diagnóstico](power/boot-result.png) mostra quanto tempo passou desde o início do kernel até o login no console e até o retorno de xwallpaper. As linhas seguintes mostram o tempo de ativação dos serviços. Eles executam em paralelo e seus tempos não devem ser somados. Se ainda houver uma espera de minutos, registre também a versão do VirtualBox e a última linha antes da pausa.
4. Para encerrar a sessão, clique em **Energia** à esquerda do relógio, no botão das boas-vindas ou use **Win+X**. Escolha **Desligar** ou **Reiniciar**, salve antes os dados importantes fora do live e confirme. Esc cancela. A conta e a senha permanentes fazem parte da M2.

## Resultados

O [relatório de RAM](README.md) usa o protocolo R com 2 GiB e duas vCPUs. As duas séries passaram com zram, três amostras e zero unidades em falha. O novo menu GTK só roda quando solicitado. Não há novo daemon nem pacotes adicionais. O medidor considera a janela Energia uma interrupção, assim como o terminal e as boas-vindas. Após o fechamento, o repouso começa de novo. Os comandos abaixo mostram o resultado da série em BIOS.

```bash
grep -E 'WAIT|RESUME|SAMPLE|PEAK|ERROR|SKIP|CREEPER_END' /run/creeper-M1-BIOS.log
systemctl --failed --no-pager
```

Em UEFI o arquivo termina em `-UEFI.log`. O prazo do coletor de RAM não bloqueia o login. Se a sessão continuar ocupada por tempo demais, o resultado é inconclusivo. Veja [o protocolo de retomada da M1.2](../M1.2-pre/BUILD.md).

## Tempo até o papel de parede

Uma execução de cada versão com BIOS, 4 GiB, duas vCPUs e SVGA emulado em QEMU TCG. Os quadros foram capturados aproximadamente a cada dois segundos, contados pelo relógio do host desde a partida do QEMU. O tempo do systemd é medido dentro do convidado.

| Indicador | M1.1 | M1.3 |
|---|---:|---:|
| Último quadro sem papel de parede | [36 s](before/t036.png) | [34 s](after/t034.png) |
| Primeiro quadro com papel de parede | [38 s](before/t038.png) | [36 s](after/t036.png) |
| Inicialização segundo systemd-analyze | [26,132 s](before/serial.log) | [23,810 s](after/serial.log) |
| ldconfig.service | 5,407 s | 0,174 s |
| Pico de RAM em repouso | 406 MiB | 407 MiB |

A diferença entre os primeiros quadros é da ordem do intervalo entre capturas. Não permite prometer uma redução de tempo em outro equipamento. A espera de cinco minutos no VirtualBox continua sem causa confirmada. As medições de 4 GiB são complementares. A configuração oficial de referência continua com 2 GiB.

O live reaproveita o cache de bibliotecas empacotado. O serviço ainda roda se o cache estiver ausente ou vazio, ou se a raiz não for do archiso. A ISO mostra o progresso do systemd em BIOS e evita a detecção redundante de partições do CD, como em UEFI. O menu UEFI agora aguarda três segundos. O tempo de procura da mídia foi preservado para não prejudicar dispositivos USB lentos.

## Energia

Em QEMU, o clique no [painel](power/menu.png) abriu o diálogo. Selecionar [Reiniciar](power/restart-confirm.png) e usar Esc [cancelou a operação](power/cancel.png). Depois, o botão das [boas-vindas](power/welcome-power.png) abriu o mesmo diálogo. Ao [confirmar o reinício](power/confirm-reboot.png), o systemd [aguardou a sessão live por pelo menos 87 segundos](power/phase5.png) antes do [reset](power/events.jsonl). O [XFCE voltou](power/desktop-again.png) e o [atalho Win+X](power/win-x.png) permitiu [confirmar o desligamento](power/shutdown-confirm.png). O processo do QEMU terminou com código zero. O [log do ensaio interativo](power/serial.log) cobre dois boots interrompidos de propósito e não integra a série em repouso.

Em uma segunda execução, o [teste automático](../../scripts/verify-power.py) usou apenas Win+X, sem abrir aplicativos antes. O monitor do QEMU [registrou RESET e SHUTDOWN solicitados pelo convidado](cycle/events.jsonl). O tempo observado entre o fim do envio das teclas de confirmação e o evento foi de 4,3 s ao [reiniciar](cycle/reboot-confirm.png) e 5,4 s ao [desligar](cycle/poweroff-confirm.png). A [segunda sessão](cycle/session-2.png) chegou ao XFCE antes do desligamento. Esses intervalos excluem a inicialização da sessão seguinte. A demora no primeiro ensaio foi intermitente e sua causa permanece em investigação.

O aplicativo chama systemctl como usuário local, sem sudo, sem forçar encerramento e sem desabilitar as proteções de sessão. Em caso de recusa, mostra o erro e mantém a opção de cancelar.

## Construção e repetição

A ISO de teste foi remontada a partir da ISO M1 de hash conhecido. A remontagem aplica o perfil sobre uma cópia temporária do EROFS. Verifica integridade, proprietário do diretório pessoal e dos arquivos alterados, cache de bibliotecas, UUID, catálogo de boot e arquivos na ESP. Os 398 pacotes são os mesmos da M1.

[SHA-256](SHA256SUMS) · [Pacotes](pkglist.txt) · [Construção](build.log) · [Integridade](integrity.txt) · [Catálogo](layout.txt)

```bash
./scripts/repack-m1 --m13 out/m1/*.iso out/m1.3
(cd out/m1.3 && sha256sum -c SHA256SUMS)
./scripts/check-iso.py out/m1.3/*.iso --milestone M1.3
./scripts/verify-boot.py out/m1.3/*.iso BIOS out/bios-13 --milestone M1
./scripts/verify-boot.py out/m1.3/*.iso UEFI out/uefi-13 --milestone M1
./scripts/boot-timing.py out/m1.1/*.iso out/tempo-11
./scripts/boot-timing.py out/m1.3/*.iso out/tempo-13
./scripts/verify-power.py out/m1.3/*.iso out/energia-13
```

Use diretórios de saída novos. As dependências da remontagem são as mesmas da [M1.2](../M1.2-pre/BUILD.md). Para construir uma imagem nova pelo mkarchiso em Arch Linux, execute `sudo ./scripts/build M1.3` e qualifique novamente a ISO gerada. O resultado pode variar com as versões dos pacotes.
