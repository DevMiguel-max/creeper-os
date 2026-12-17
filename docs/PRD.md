# Creeper OS · Requisitos do produto

## M0 vem primeiro

O primeiro produto a validar é um live x86_64 com sessão XFCE utilizável, iniciado nos dois firmwares. O primeiro sinal de sucesso é conseguir abrir e fechar o terminal pelo teclado depois de medir a RAM. A imagem não modifica discos locais. O marco fecha com o registro de `free -m`, da sessão e da swap em cada firmware para a mesma ISO. A aprovação do live não certifica a instalação no SSD.

**Objetivo.** Maximizar a RAM disponível para o jogo ou aplicativo do usuário em um Arch atualizável. O público inicial inclui jogadores com pouca memória e desenvolvedores que alternam entre jogos, contêineres e máquinas virtuais. A escolha de perfil define software e serviços sob demanda. A escolha de modo é temporária e independente.

**Métrica principal.** A coluna `used` da linha `Mem:` de `LC_ALL=C free -m` inclui kernel, sessão, shell, serviços e a própria coleta. A unidade do comando é MiB. Para conciliar o teto de 500 e o pedido de ficar abaixo dele, o critério operacional é **pico < 500 MiB**. Registrar também total, disponível, swap e resolução. Não subtrair caches à mão, usar `drop_caches`, alterar a RAM da VM para forçar aprovação ou confundir RSS do QEMU no host com uso no convidado.

### Protocolo R obrigatório em cada marco

1. Começar em boot frio, com 2 vCPUs, 2.048 MiB de RAM, VGA padrão, imagem identificada por SHA-256 e firmware anotado. Repetir a série no equipamento-alvo quando indicado. Registrar separadamente hardware, driver, memória, versão do kernel e pacotes. Preservar as características da máquina ao comparar revisões.
2. Aguardar login, painel visível, xfsettingsd e Xfwm4 respondendo. Não interagir nem abrir apps. Aguardar 60 s e colher três amostras a intervalos de 5 s. Rejeitar a execução se houver diálogos, apps abertos, equipamento incomparável, falta de amostras, erro do desktop ou outra swap além da zram. Conferir a imagem da tela e os processos.
3. Guardar o maior valor. Após a série, registrar unidades e `MemoryCurrent` em bytes, tempo de boot com `systemd-analyze`, processos com `ps --sort=-rss` e PSS com `smem`. RSS soma páginas compartilhadas repetidas vezes. O tempo de ativação de uma unidade não mede RAM. Cgroups incluem cache e descendentes. Nenhuma dessas somas substitui `free`.
4. **Falha bloqueia a inclusão de pacotes ou serviços.** Verificar cópia da imagem para RAM, processos do usuário, cgroups, módulos de vídeo, tmpfs e autostart. Isolar uma mudança de cada vez e repetir a série. Registrar causa, alteração e resultado. Preferir a revisão de menor pico entre duas que passem nos mesmos testes funcionais.
5. Para sistemas instalados usar a mesma coleta como tarefa temporária de boot, indicando marco e usuário real. Retirar o coletor ao final da qualificação. Medir Gamer e Dev separadamente, incluindo sockets habilitados, antes de iniciar ações de usuário. A carga de trabalho de um jogo, Docker ou benchmark é outro ensaio. Medir novamente após desativar o modo e reiniciar. Nunca atribuir medidas de M0 aos demais marcos.

## Plano de aceite

As linhas a seguir são requisitos de entrega. O estado efetivo e as evidências ficam no README e no checklist.

| Marco | Produto verificável | Condições funcionais mínimas | RAM obrigatória |
|---|---|---|---|
| M0 · MVP | Perfil live Arch + XFCE mínimo | Mesma ISO em SeaBIOS e OVMF até painel visível, usuário comum, terminal pelo teclado, apenas zram, sem display manager | R nos dois boots, < 500 MiB |
| M1 · MVP | Identidade e base instalável | Fundo e botões originais, atalhos testados em janela real, rede controlada, áudio PipeWire, pacman e auxiliar AUR verificados, sem novo daemon ocioso injustificado | R live < 500 MiB |
| M2 · MVP | Instalador | Terminal e Zenity oferecem as mesmas escolhas. Cancelar preserva tabela de partições. Instalar e reiniciar sem mídia em disco descartável com Btrfs, Snapper e boot correspondente a cada firmware | R live e instalado < 500 MiB |
| M3 · MVP | Atualização e recuperação | Snapshot anterior, atualização completa, AUR sem root, log de erros, falha simulada e restauração offline. Versão do pacote, arquivo sentinela e kernel conferem após reboot | R antes e depois do retorno < 500 MiB |
| M4 · MVP | Gamer e Dev | Instalar cada perfil pelo archinstall. Alternar Gamer → Dev → Gamer duas vezes. Não remover pacotes preexistentes. Docker e libvirt só iniciam por demanda no Dev. Confirmar ICDs da GPU e escolha de kernel | R em cada perfil < 500 MiB |
| M5 · MVP | Creeper Tools | Sensores periódicos, testes com limite de tempo, cancelamento, resultados locais e comparação. Fechar interrompe a coleta. Volume de dados de I/O limitado | R após boot limpo < 500 MiB |
| M6 · MVP | Modos de energia | Atalho e interface, restauração após saída normal e erro, jogo via GameMode, consumo em bateria comparado com mesma carga e brilho documentado | R inicial e pós-reinício < 500 MiB |
| M7 · posterior ao MVP | Single-app e qualificação ampliada | Congelar somente grupo delegado elegível, retomar em foco e após falha. Provar continuidade de chamada e download. Validar USB, VirtualBox, KVM, Intel, AMD e NVIDIA | R em cada configuração homologada < 500 MiB |

## Requisitos por fluxo

### Instalar e voltar ao estado anterior

- O live oferece `creeper-install` em terminal e em modo gráfico. Exibir modelo, tamanho, caminho e número de série do disco. Excluir a origem do live, discos em uso e dispositivo ambíguo. Exigir intenção explícita antes de apagar. Nenhuma senha em argumento, relatório ou repositório. Cancelar antes da confirmação não grava dados.
- Na M2, pedir nome de usuário e senha com confirmação nos fluxos de terminal e gráfico. Testar o login com a nova conta depois de reiniciar sem a mídia. Delegar particionamento, usuário e boot ao archinstall com versão testada, perfil próprio e listas resolvidas antes da instalação. UEFI usa ESP e systemd-boot ou GRUB. BIOS em GPT requer partição BIOS Boot para GRUB. Secure Boot fica fora do MVP. O alvo não herda autologin, credenciais ou hooks do live.
- Btrfs separa raiz, home, snapshots e dados volumosos. Preservar /var/lib/pacman junto à raiz. Um snapshot não inclui subvolumes aninhados nem ESP. A recuperação deve restaurar o par kernel e módulos, regenerar initramfs quando necessário e preservar /home. Reversão offline a partir do live antes de testar falhas reais. Snapshots não substituem backup.
- `creeper-update` registra data, perfil, snapshot, transação oficial completa com `pacman -Syu`, resultado AUR via paru ou yay no usuário e qualquer erro. Bloquear operações simultâneas. Nenhuma transação se o snapshot falhar. Uma falha AUR após o pacman deve aparecer como sucesso parcial. Não prometer atomicidade do conteúdo do usuário ou de bancos de dados.

### Perfis mutáveis

- Gamer inclui mesa, lib32-mesa, vulkan-icd-loader e o conjunto de ICDs de 64 e 32 bits das GPUs instaladas, inclusive híbridas. Para NVIDIA verificar geração e compatibilidade dos módulos com o kernel, em vez de presumir que um único pacote cobre todas. Validar com vulkaninfo e um jogo de 32 bits. Oferecer linux-zen com cabeçalhos e módulos compatíveis.
- Instalar steam, wine, winetricks, lutris, gamemode, lib32-gamemode, mangohud, gamescope e ananicy-cpp. ProtonUp-Qt instala Proton-GE no contexto do jogador. Confirmar que a versão aparece no Steam. Evitar dois controladores simultâneos das mesmas prioridades.
- Dev inclui docker, distrobox, docker-compose, libvirt, virt-manager, qemu-full, code, git, github-cli, zsh, starship, mise, direnv, tmux e lazygit. O pacote Arch `code` fornece Code - OSS. Validar CLI de Dev Containers com projeto descartável. Homebrew é opcional no primeiro login, sem privilégio automático ou execução silenciosa de script baixado.
- `creeper profile gamer|dev` apresenta alterações, cria snapshot e só remove itens cuja inclusão registrou. Manter dependências compartilhadas e dados. Dev ativa os sockets systemd necessários por padrão. Não iniciar máquinas ou contêineres em repouso. Acesso ao socket Docker equivale a privilégios administrativos. Sair do Dev com cargas ativas exige confirmação e parada controlada.

### Medição e energia

- Creeper Tools mostra `sensors`, RAM usada agora e última linha de base com data e identificação, separadamente. Permitir stress-ng para CPU, memória e cache, sysbench para CPU, memória e arquivos temporários em SSD e iperf3 para um servidor autorizado. Preservar comando, parâmetros, hardware, data, duração, saída, código e unidades. Gravar em XDG_STATE_HOME. Nunca gravar em bloco bruto. Comparar ensaios equivalentes.
- Gamer pede `performance` se suportado, deixa a coordenação da sessão com gamemoded, ajusta nice e classe de I/O somente do jogo e secundários indicados e suspende apenas unidades não essenciais previamente ativas. Preservar rede, áudio, entrada e serviços críticos. Capturar estado antes e restaurar ao fim do último jogo, inclusive em erro. Evitar classe de tempo real que possa impedir o funcionamento do desktop.
- Economia usa `powersave`, reduz brilho, volume e resolução quando o hardware admitir e restaura o estado. No XFCE X11 usar xrandr. Não inferir melhoria pelo nome do governor. Meta inicial de engenharia proposta de redução mediana de **10%** em watts, ainda sem resultado. Medir bateria descarregando com powertop em três pares A/B, 5 min de estabilização e 10 min por coleta, alternando ordem. Fixar tarefa, rede e carga térmica. Registrar brilho, resolução, volume e versão, inclusive resultados negativos. Calcular `100 × (W_base − W_economia) / W_base` por par. Sem bateria ou estimativas válidas, marcar inconclusivo. Não projetar horas de autonomia.
- M7 usa `xdotool getactivewindow` e `_NET_WM_PID` apenas como pistas. Confirmar identidade, proprietário e grupo da aplicação. Só congelar cgroups v2 próprios e isolados com opt-in. Nunca congelar PipeWire, WirePlumber, sessão, downloads, chamadas, processos da lista do usuário nem candidatos ambíguos. Se a detecção não for confiável, permanecer descongelado. Conferir `cgroup.events`, solicitar `memory.reclaim` limitada apenas com zram exclusiva, aceitar recuperação parcial e restaurar imediatamente em foco. O kernel decide quais páginas descartar ou comprimir. Congelamento também pode causar timeouts de rede. Usar supervisor independente com descongelamento em falha.
- **Fora do MVP** ficam congelamento automático, Wayland com wlr-randr, undervolt, overclock, manutenção de toolchain própria, arquitetura imutável e suporte universal a GPUs antigas. Não aplicar valores de tensão genéricos em notebooks.
