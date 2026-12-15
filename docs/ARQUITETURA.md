# Arquitetura do Creeper OS

## Caminho de boot do M0

```text
pacman.conf + packages.x86_64 + airootfs
                │ mkarchiso 92
                ▼
ISO híbrida ────┬─ BIOS → Syslinux
                └─ UEFI → GRUB
                        │ linux + initramfs archiso
                        ▼
EROFS somente leitura + overlay temporário → systemd → multi-user.target
  ├─ zram-generator → /dev/zram0
  ├─ getty@tty1 → login PAM (live) → Bash → startx → Xorg
  │    ├─ xfsettingsd + xfconfd
  │    ├─ xwallpaper (aplica o fundo e termina)
  │    ├─ xfce4-panel (menu, tarefas, separador, relógio, mostrar desktop)
  │    └─ xfwm4 sem compositor
  └─ creeper-baseline → espera pela sessão → amostras → diagnóstico → saída
```

O perfil é autocontido. A imagem adota o kernel e a toolchain empacotados pelo Arch. O parâmetro `copytoram=n` evita que uma mídia USB seja copiada inteira para tmpfs na inicialização. A RAM da área de escrita cresce com as alterações do usuário e é descartada no reboot. O sistema instalado usa Btrfs em lugar desse overlay.

O gerador GPT automático está mascarado no live para evitar a descoberta de swap ou montagens do computador de teste. A configuração de zram dimensiona o espaço lógico em metade da RAM, limitado a 4.096 MiB, com Zstandard e prioridade 100. A alocação física depende dos dados escritos e de sua compressibilidade. Não criar partição ou arquivo de swap. O projeto não prevê hibernação nesse arranjo.

O alvo multi-user evita display manager. O autologin é local e restrito a tty1. As contas de senha bloqueada não recebem sudo no M0. Xorg não escuta TCP. O painel oferece um terminal por menu e Ctrl+Alt+T, o lançador por Win+R e o menu por Win+Espaço. A composição de desktop usa os componentes XFCE separadamente, sem xfdesktop nem gerenciador de sessão. Não há ícones de arquivos sobre a área de trabalho, restauração de aplicativos ou gerenciador de energia residente. A arte é gerada por `node scripts/art.mjs` com Node 22+ e os PNGs prontos já estão no perfil.

### Inventário operacional

| Componente | Ativação e custo a medir |
|---|---|
| systemd, udevd, journald, logind | Inicialização, dispositivos, logs e sessão local. Capturar também PID 1 por PSS |
| D-Bus e gerenciador systemd do usuário | Ativados para a sessão e comunicação entre componentes XFCE |
| getty@tty1 | Instancia o login. A sessão pode ser atribuída a um scope separado |
| zram-generator | Gerador e configuração transitória. Verificar `zramctl` para páginas ocupadas |
| creeper-baseline.service | Executado uma vez por boot live. Termina após registrar o resultado |
| Demais unidades dos pacotes | Anotar a lista efetivamente ativa e os serviços ativados por socket. Remover os não essenciais antes de homologar novos serviços |

A lista de links de systemd sozinha não representa todos os custos. Para cada ensaio usar o inventário real em `results/`. O script obtém MemoryCurrent **após** as amostras, quando ainda está ativo. Unidades encerradas antes dessa fase ficam sem leitura de memória residente. Comparar processos em KiB de PSS, sem somar serviços e processos contabilizados duas vezes. O serviço registra a saída em /run e no journal, e em ttyS0 para VM com porta serial. O console serial não oferece shell.

### Origem de dependências

Os pacotes são assinados e vêm de core e extra. A receita de build requer o chaveiro Arch atualizado. A instalação experimental habilita multilib nos dois perfis para permitir a troca para Gamer. O ambiente de build pode usar um espelho local com os mesmos arquivos assinados. A versão rolling implica que duas compilações em dias diferentes podem ter pacotes distintos. Guardar manifestos e hashes.

O executável de diagnóstico `usr/local/bin/smem` é o script Python 3 sem alterações do [smem 1.5-3](https://packages.debian.org/trixie/smem), Matt Mackall, GPL-2.0-or-later. Foi extraído do pacote all por falta de um pacote nos índices Arch consultados. Nenhuma biblioteca ou binário nativo Debian é instalado no live. O hash fica no teste automatizado e os avisos de licença em `/usr/local/share/licenses/smem`. O script só executa após a amostragem.

## Versão M1

O gerador `scripts/profile-m1` combina o perfil mínimo e os arquivos de `versions/m1` no diretório de saída. O auxiliar paru vem de uma versão binária oficial do projeto, com hash fixado. O login inicia a janela GTK e o coletor espera pelo encerramento dela antes de iniciar a estabilização. NetworkManager inicia no boot e os sockets do usuário atendem à primeira solicitação de áudio. O diagnóstico posterior aciona os serviços do PipeWire e consulta o estado do WirePlumber. Ver [inventário e consumo](../results/M1/README.md).

## Contratos do produto instalado

Os contratos abaixo orientam M1–M7. A ISO M0 serve de referência para comparar o custo de cada incremento.

| Fronteira | Responsabilidade e regra de isolamento |
|---|---|
| Perfil archiso e pacote de configuração | Levar os manifestos, ferramentas e configurações em versões compatíveis. Separar os arquivos exclusivos do live dos padrões reutilizados no alvo |
| Front-end do instalador | Obter escolhas e confirmar destino. Delegar a operação de disco ao archinstall. O perfil recebe apenas os dados validados e seleciona pacotes antes da instalação |
| Sistema instalado | Btrfs montado por nome de subvolume. `@` inclui /etc, /usr e banco pacman. `@home`, `@log`, `@pkg` e o subvolume aninhado `@/.snapshots` são independentes. A partição FAT de /boot, ESP no UEFI, é protegida por cópia coordenada. A escolha de bootloader define os arquivos a recuperar |
| Perfis | Manifestos base, Gamer e Dev. Registro local de propriedade de pacotes. Em dispositivos híbridos unir os provedores gráficos detectados. Aplicar mudança sob bloqueio com snapshot prévio e salvar estado só ao concluir |
| Atualizações | Transação oficial completa e log do estado da raiz, boot e AUR. Scripts de build de terceiros somente como usuário. Reversão offline pelo live que origina uma nova raiz gravável a partir do snapshot selecionado |
| Sessão do usuário | GTK, sensores, benchmarking, áudio, brilho e tela. A interface não executa como root. Solicitar privilégio somente para operações delimitadas |
| Energia | Uma sessão de modo por vez. Identificar processos por UID, PID e instante de criação. Guardar o estado anterior em /run, tratar sinais e restaurar somente os recursos alterados. Perfis não ativam modos automaticamente |
| Economia avançada | Usar escopos separados por aplicação, opt-in e capacidade de descongelamento externa. Rejeitar cgroups compartilhados com processos protegidos. Não mover PIDs aleatórios a partir de propriedades X11 não confiáveis |

## Decisões de compatibilidade

O Arch permanece mutável. Docker e libvirt entram no Dev por ativação de sockets, inclusive a dependência containerd somente sob demanda. O conteúdo de desenvolvimento inspirado no Bluefin não implica OSTree. Os limites de energia são definidos pela máquina. Governadores ausentes, hardware sem controle de brilho, resolução fixa ou máquina virtual sem bateria devem gerar indicação de indisponibilidade. Não afirmar que a bateria dura mais sem as séries de medição.
