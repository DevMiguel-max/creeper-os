# Checklist de qualificação

Marcar apenas com evidência do artefato testado. Nova ISO exige nova série. Os detalhes de R estão no [PRD](PRD.md) e a execução em [Operação](OPERACAO.md).

## M0 · Imagem de referência

- [x] Validar XML, lista de pacotes, bootloaders, zram, credenciais e scripts com a suíte local.
- [x] Gerar ISO híbrida com mkarchiso. Guardar versão, pacote por pacote, SHA-256 e catálogo El Torito.
- [x] Fazer boot BIOS Legacy em QEMU com SeaBIOS até o XFCE.
- [x] Fazer boot UEFI em QEMU com OVMF sem Secure Boot até o XFCE.
- [x] Confirmar que a área de trabalho está livre de diálogos e aplicativos nas duas capturas.
- [x] Executar R em BIOS e UEFI, pico abaixo de 500 MiB nos dois, com somente /dev/zram0 em /proc/swaps.
- [x] Registrar os serviços habilitados, memória dos ativos, tempos do systemd, RSS e PSS.
- [x] Abrir um terminal por Ctrl+Alt+T. Verificar Win+D, Win+setas, Alt+F4 e botões à direita.

[Relatório e registros](../results/M0/README.md) · [Teste de teclado em BIOS](../results/M0/bios/terminal.png)

## M1–M4 · Instalação e manutenção

Usar discos virtuais dedicados. Reiniciar sem a mídia após cada instalação. Separar evidências por versão, firmware e perfil. Em todo item que exigir R, rejeitar pico de 500 MiB ou superior.

- [x] M1 · Verificar boas-vindas, XFCE e [R em BIOS e UEFI](../results/M1/README.md). Confirmar apenas zram, NetworkManager ativo, sockets PipeWire e consulta local pelo paru sem root.
- [x] M1 · Conferir [boot direto, terminal, Win+W, Win+N, DHCP e detecção de HDA](../results/M1/BUILD.md) em QEMU sem porta serial com rede isolada.
- [x] M1 · [Reiniciar o live em SeaBIOS](../results/M1/reinicio/reboot-130.png) e [medir os tons nos dois canais](../results/M1/audio/signal.json) da HDA virtual em ensaio separado.
- [ ] M1 · Investigar a falha intermitente na primeira reprodução. Verificar áudio físico, acesso externo à rede e boot no VirtualBox.
- [x] M1.1 · [Confirmar BIOS e UEFI abaixo de 500 MiB](../results/M1.1/README.md), UUID correto e arquivos de boot iguais na ESP e na árvore ISO.
- [x] M1.1 · Repetir em UEFI com SVGA virtual sem porta serial. Conferir [boas-vindas](../results/M1.1/svga/t180.png), Win+W, Ctrl+Alt+T, `nomodeset` e [ausência de falhas](../results/M1.1/svga/cmdline.png).
- [x] M1.1 · Confirmar o XFCE em BIOS no VirtualBox. O log registrou `ERROR desktop alterado` com o terminal aberto.
- [ ] M1.1 · Investigar `Unsupported` ao iniciar a entrada de vídeo nativo em UEFI no VirtualBox.
- [x] M1.2 preliminar · [Verificar retomada da medição após abrir o terminal em QEMU](../results/M1.2-pre/BUILD.md) e medições em BIOS e UEFI.
- [x] Protótipo M1.3 · [Verificar o teto em BIOS e UEFI](../results/M1.3/README.md), o painel e o comando `creeper-boot`.
- [x] Protótipo M1.3 · [Abrir Energia, cancelar e confirmar o reinício e o desligamento no QEMU](../results/M1.3/BUILD.md#energia), verificando dois boots e os eventos do convidado.
- [ ] M1.2 · Isolar a espera intermitente de encerramento da sessão live observada no primeiro reinício.
- [ ] M1.2 · No VirtualBox, anotar tempo desde ligar até o papel de parede, fotografar `creeper-boot` e verificar desligamento e reinício pelo menu Energia.
- [ ] M2 · Verificar se o instalador recusa a mídia live e um disco montado. Cancelar em CLI e GUI. Comparar a tabela de partições antes e depois usando `sfdisk --dump` no disco de teste inicializado.
- [ ] M2 · Testar instalação completa de Gamer e Dev nos dois firmwares. Conferir usuário, senha e ausência do autologin. Confirmar GRUB BIOS em MBR e UEFI com ESP. Rodar `findmnt -no SOURCE,FSTYPE,OPTIONS /`, `btrfs subvolume show /.snapshots`, `snapper -c root list` e `swapon --show`. Executar R no alvo.
- [ ] M3 · Gravar um arquivo sentinela em /etc e outro em /home. Registrar `pacman -Q`, `uname -r`, estado do boot e do perfil. Rodar `creeper-update` em uma VM com atualização disponível. Verificar snapshot, log e retorno. Simular falha de AUR. Garantir que uma falha de snapshot impede o pacman.
- [ ] M3 · Modificar as duas sentinelas. Pelo live, recuperar o estado anterior em raiz gravável e reiniciar sem mídia. O arquivo em /etc deve voltar, o de /home deve continuar modificado. Conferir versões do pacman, `/usr/lib/modules/$(uname -r)`, entrada de boot e uma segunda atualização. Executar R antes e depois.
- [ ] M4 · Testar Gamer → Dev → Gamer com pacote compartilhado, pacote preexistente e dados em home. Testar reaplicação e cancelamento. Capturar `systemctl list-sockets` e `systemctl --type=service --state=running` antes e depois de usar Docker e libvirt. Rodar R no login de cada perfil.
- [ ] M4 · Testar Vulkan 64/32, jogo com Proton-GE, gamepad, GameMode, kernel opcional, Dev Container e uma VM real.

## M5–M7 · Ferramentas e hardware

- [ ] M5 · Executar e cancelar cada tipo de teste. Verificar limpeza dos arquivos temporários, limites, duas amostras comparáveis e ausência de processos órfãos após fechar. Rodar R.
- [ ] M6 · Registrar governadores, nice, classe de I/O, serviços, brilho, volume e resolução. Verificar retorno exato após saída, erro, troca de modo e encerramento do processo monitorado. Repetir R.
- [ ] M6 · Medir três pares em bateria por máquina. Publicar dados brutos do powertop e porcentagem com condições do ensaio. Marcar como inconclusivo sem telemetria válida.
- [ ] M7 · Observar `cgroup.events` e `memory.stat`, testar perda e retomada de foco, travamento do controlador, chamada ativa, download e exceções do usuário. O sistema deve falhar com os grupos descongelados. Repetir R.
- [ ] M7 · Repetir boot e instalação no VirtualBox e KVM. Testar mídia gravada por Rufus/DD e balenaEtcher em equipamentos BIOS e UEFI. Conferir firmware gráfico e rede em cada máquina.
