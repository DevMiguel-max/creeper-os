# Creeper OS LAB · M1 a M7

**Apenas para VMs descartáveis.** O live M0 medido está em outro perfil. Nenhum script deste diretório está na ISO M0. As interfaces deste protótipo são executáveis, mas os testes realizados aqui são de lógica, arquivos de configuração e simulação local. Não há uma ISO LAB homologada, instalação física testada ou medição desta variante.

## Após o M1 · Montar o perfil de laboratório

Partir do ambiente Arch descrito em [Operação](../docs/OPERACAO.md). Para conferir a árvore sem chaves nem pacotes adicionais, executar na raiz do projeto.

```bash
python3 -B -m unittest discover -s tests -v
./development/prepare-profile --layout-only
```

O LAB de instalação é um protótipo separado do [live M1](../docs/M1.md). O gerador duplica o perfil mínimo em um novo `out/profile-lab-*`. Adiciona a lista `profiles/live.packages`, perfis nativos de archinstall, front-ends, uma autorização sudo exclusiva do live e ativação de NetworkManager. Montar uma ISO de instalação exige o conjunto de pacotes descrito abaixo. A opção de inspeção produz uma árvore sem esses pacotes. O instalador recusa essa árvore antes da operação de disco.

### Pacotes externos

O índice oficial consultado não fornece todos os componentes. A receita aceita três pacotes **pré-construídos e revisados**. Seus nomes internos devem ser `paru-bin`, `protonup-qt` e `devcontainer-cli`, com os executáveis `paru`, `pupgui2` e `devcontainer`. A origem pode ser uma receita AUR revisada ou empacotamento local. Confirmar resolução das dependências apenas com os repositórios ativos e ABI da libalpm atual. O formato de entrega é `.pkg.tar.zst`. Não estão incluídos binários, chaves privadas nem uma assinatura de publicação fictícia.

Para produzir cada pacote usando um PKGBUILD já inspecionado, iniciar em um diretório de receita separado, como usuário comum, em uma VM Arch limpa. Revisar fontes, checksums, patches e arquivos .install. Usar `makepkg --verifysource`, depois `makepkg -s` e `makepkg --packagelist`. Conferir o nome com `pacman -Qip ARQUIVO`. Nunca executar makepkg como root. O Creeper OS utiliza a toolchain oficial.

Em uma estação de lançamento confiável, definir as variáveis de caminho para os três arquivos e a impressão digital completa da chave local já conhecida. O script abaixo assina os pacotes em um novo diretório. Conferir a impressão digital pública por canal independente antes de usar um conjunto recebido de terceiros. A assinatura com chave incluída na própria mídia não autentica a origem da ISO.

```bash
bundle=$(./development/sign-bundle "$FINGERPRINT" "$PARU" "$PROTONUP" "$DEVCONTAINER")
gpg --show-keys --fingerprint "$bundle/publisher.gpg"
profile=$(./development/prepare-profile --bundle "$bundle")
work=$(mktemp -d "$PWD/out/work-lab-XXXXXXXX")
dest=$(mktemp -d "$PWD/out/iso-lab-XXXXXXXX")
sudo mkarchiso -v -w "$work" -o "$dest" "$profile"
(cd "$dest" && sha256sum ./*.iso >SHA256SUMS)
./scripts/check-iso.py "$dest"/*.iso
./scripts/verify-boot.py "$dest"/*.iso BIOS results/lab-m2/bios --milestone M2 --keyboard
./scripts/verify-boot.py "$dest"/*.iso UEFI results/lab-m2/uefi --milestone M2
```

O verificador de conteúdo confere os componentes diretos do M0. Conferir também a presença dos pacotes adicionais no manifesto. O instalador verifica nomes e assinaturas via gpgv antes de abrir archinstall e novamente no alvo. O auxiliar AUR do live é extraído do pacote verificado. No alvo, pacman instala os pacotes locais completos após a validação externa. A configuração padrão de arquivos locais do pacman precisa aceitar a cópia já validada sem a assinatura adjacente. Não enfraquecer políticas globais de assinatura.

**Pare se a coleta reprovar.** Para homologação sequencial, registrar R para M1, depois repetir para cada combinação ao promover M2–M7. O LAB reúne protótipos de marcos futuros para revisão. A inclusão na árvore não equivale a promoção.

## M2 · Instalação guiada

Usar somente um disco virtual vazio de 80 GiB, com a rede da VM em NAT conforme [Operação](../docs/OPERACAO.md). Desconectar outros discos. A sessão live LAB tem acesso administrativo pelo instalador guiado, inclusive ao chroot. Usá-la como mídia de confiança no ambiente de teste. O alvo não recebe as regras sudo do live.

1. No terminal do LAB, configurar rede com `sudo nmtui` e verificar relógio e conectividade. Usar `creeper-install --preview` para revisar o plano sem gravação. `creeper-install` abre o fluxo em terminal e `creeper-install --gui` usa Zenity na seleção inicial. As duas rotas terminam na mesma interface guiada do archinstall 4.5. Uma mudança de versão exige rever o esquema.
2. Escolher o disco pelo modelo, série, tamanho e sequência do kernel. O filtro rejeita USB, mídia removível, partições montadas, dispositivos virtuais empilhados, disco de menos de 32 GiB e, em BIOS, a partir de 2 TiB. A verificação não substitui a identificação humana do disco. Selecionar Gamer ou Dev e linux ou linux-zen.
3. Conferir o dispositivo antes de digitar a confirmação de apagamento. Em archinstall, criar a conta administrativa com senha e sudo. Conferir perfil, kernel, hostname, layout e bootloader novamente. O modo guiado permite alterações. Se algo divergir, cancelar e reiniciar o fluxo. Nunca salvar credenciais no projeto. A instalação **apaga o disco inteiro**.
4. UEFI usa GPT, ESP FAT32 de 1 GiB em /boot e systemd-boot. O fluxo BIOS da versão 4.5 usa MBR e GRUB. A raiz Btrfs usa compressão zstd e subvolumes por nome. `@home`, `@log`, `@pkg`, `@docker` e `@vm` ficam fora de `@`. Snapper cria o subvolume aninhado `@/.snapshots`. A base de dados do pacman acompanha a raiz. Não selecionar outro layout ou outro gerenciador de snapshots.
5. Conferir a instalação antes de remover a mídia. Registrar `/var/log/creeper/creeper-install.log` e revisar os logs nativos de archinstall sem divulgar segredos. Remover a ISO, reiniciar e autenticar na tty1. O Bash inicia X11 automaticamente após autenticação. A primeira sessão abre **Welcome to Creeper OS**. Para repetir, executar `creeper-welcome --again`.

Os perfis são classes em `lib/arch_profile.py`. O archinstall instala as listas resolvidas durante a instalação, configura zram, serviços e Snapper e provisiona as preferências da sessão. Apenas os arquivos selecionados passam do live para o alvo. O instalador trata a senha e a criação de usuários.

### Repetir a medição no alvo

Depois da configuração inicial, rodar `sudo creeper-qualify M2 "$USER"`, reiniciar e fazer login sem abrir aplicativos. Aguardar ao menos 70 segundos depois do painel. Conferir `/run/creeper-M2-*.log`, a imagem da tela, swap e unidades com falha antes de desligar. Copiar o registro para uma pasta de resultados do marco e perfil. Desabilitar com `sudo creeper-qualify off`. Substituir M2 por M3 a M7 conforme o ensaio. Repetir o processo após cada mudança. Critério de aprovação em todas as configurações é pico menor que 500 MiB.

## M3 · Atualização e retorno

Executar `creeper-update` no usuário com sudo. É necessário espaço livre para duplicar /boot em cada snapshot. O programa valida as montagens, usa um bloqueio de manutenção, copia o boot e UUIDs para dentro de @, cria e verifica o snapshot do Snapper, remove a cópia temporária da raiz ativa e executa `pacman -Syu`. A etapa `paru -Sua` usa o usuário de origem. Conferir a revisão dos PKGBUILDs. Ver logs por execução em `/var/log/creeper/update-*`, eventos em `creeper.log` e transações em `/var/log/pacman.log`. Registrar o número do snapshot fora da VM. Não executar outros gerenciadores concorrentes. Monitorar espaço com `btrfs filesystem usage /` e remover snapshots obsoletos deliberadamente após testar a volta.

A recuperação offline usa o live LAB em disco de teste com as duas partições desmontadas. Confirmar caminhos e UUIDs em `lsblk -f`. O comando abaixo é um exemplo para o snapshot 12 de uma VM virtio. Ele substitui @ e o conteúdo da FAT após confirmação explícita.

```bash
sudo creeper-rollback /dev/vda2 /dev/vda1 12
```

O recuperador confere os dois UUIDs, mantém a raiz e o boot atuais em `@previous-DATA` e `boot-previous-DATA`, cria um clone gravável, remove um ID de raiz obsoleto do fstab, transfere a árvore de snapshots e restaura os arquivos da FAT. O par de operações em sistemas de arquivos diferentes não é atômico. Uma queda de energia pode exigir reparo pelo live. A recuperação depende da mesma tabela de partições e das entradas de firmware existentes. Não restaura MBR, NVRAM, dados do usuário, volumes independentes ou bancos de dados. Guardar backup externo e cópia fria da VM.

## M4 · Troca de perfis

```bash
creeper profile dev --preview
creeper profile dev
creeper profile gamer --preview
creeper profile gamer
```

O registro em `/var/lib/creeper/profile.json` relaciona perfil, kernel e pacotes adicionados diretamente. O comando preserva pacotes preexistentes, evita remoção recursiva e deixa ao pacman a proteção de dependências. Dependências órfãs podem permanecer em disco. Se houver interrupção, inspecionar `/var/lib/creeper/pending.json`, estado dos pacotes e serviços. A recuperação recomendada em laboratório é pelo snapshot indicado. A imagem preserva o conjunto assinado para trocas. Atualizar e revalidar esse conjunto antes que fique incompatível com a distribuição rolling.

- Gamer detecta fabricantes PCI, une os drivers Intel e AMD em máquinas híbridas e propõe renderização por software em VM. NVIDIA exige confirmar compatibilidade com nvidia-open em todas as GPUs NVIDIA e usar `--nvidia-open` na troca. O fabricante sozinho não determina a geração. Testar o kernel escolhido, Vulkan de 32 e 64 bits e permissões do Steam. O serviço ananicy-cpp está habilitado nesse perfil. Verificar regras de prioridades em cada máquina. Abrir o Steam uma vez e usar o ProtonUp-Qt nas boas-vindas para instalar GE-Proton na conta do jogador.
- Dev disponibiliza Docker e libvirt por `docker.socket` e `libvirtd.socket`. A CLI de Dev Containers usa o Docker por demanda e não tem daemon próprio. O acesso ao Docker é equivalente a root. Não conceder o grupo automaticamente. Conferir permissões antes de usar `devcontainer up --workspace-folder DIRETORIO` com projeto confiável. Encerrar VMs, contêineres e serviços ativos antes da troca. O pacote code é Code - OSS. Homebrew só executa se o usuário escolher e revisar o script na primeira sessão Dev.

## M5 · Creeper Tools

Win+F11 ou `creeper-tools` abre o menu por Zenity. `creeper-tools ram` separa RAM atual e última amostra válida do boot. `creeper-tools sensores` atualiza a cada dois segundos. Testes diretos aceitam `stress-cpu`, `stress-ram`, `stress-cache`, `cpu`, `memoria`, `ssd` e `rede --server HOST_AUTORIZADO`. Ctrl+C cancela no terminal. O teste de I/O usa leitura aleatória direta de quatro arquivos temporários, total de 128 MiB. Confirmar que XDG_STATE_HOME fica no SSD de interesse e suporta I/O direto.

Os JSONs ficam em `$XDG_STATE_HOME/creeper` ou `~/.local/state/creeper`. `creeper-tools comparar --test cpu` mostra as diferenças entre as duas saídas bem-sucedidas mais recentes. Conferir hardware e condições equivalentes antes de interpretar as diferenças.

## M6 · Modos temporários

- Win+F9 solicita o PID do jogo. Também é possível usar `creeper-power gamer PID --secondary OUTRO_PID`. Aceita secundários explícitos do próprio usuário. Usa nice −20 e I/O best-effort 0 para o jogo, nice 19 e I/O idle para secundários. Não atribui escalonamento de tempo real. Iniciar um jogo com `gamemoderun COMANDO` para ativar GameMode. `--gamemode` explicita a delegação do governador em caso de detecção inconclusiva. O controlador pausa somente unidades de usuário conhecidas e ativas. Continua até a saída do PID ou Ctrl+C.
- Win+F10 ou `creeper-power eco` solicita powersave, brilho a 65% e volume a 60% dos valores originais e resolução inferior de mesma proporção em monitor único. Os controles dependem do hardware. A sessão assume XFCE X11. Ver [protocolo de bateria](../results/M6/README.md).
- Encerrar pelo terminal com Ctrl+C antes de mudar de modo. O controlador restaura os valores capturados. Se o auxiliar privilegiado falhar, verificar o log e usar `sudo creeper-power recover` para o estado de CPU e prioridades em /run. Interrupções forçadas do controlador gráfico podem exigir restaurar manualmente brilho, resolução, volume ou unidades de usuário.

## M7 · Experimento opcional após o MVP

Durante Economia, em outro terminal, `creeper-single EXECUTAVEL` abre uma aplicação X11 de teste de /usr/bin em um scope systemd próprio, via bubblewrap sem rede externa, pasta pessoal ou socket de áudio. Não usar para editar arquivos importantes. A aplicação deve ser compatível com esse isolamento. A política protege processos fora do escopo, nomes conhecidos e nomes adicionais em `~/.config/creeper/never-freeze`, separados por espaços ou linhas.

O monitor espera ver o PID em foco antes de permitir a primeira pausa. Perda de foco reconhecida pode acionar `cgroup.freeze`. O supervisor só admite o binário autorizado em namespace de rede separado e solicita até 16 MiB de `memory.reclaim` quando zram é a única swap. Falhas de foco, processos desconhecidos e interrupção do fluxo de controle solicitam descongelamento. Validar o watchdog e a latência em VM antes de ampliar o escopo. Se o próprio supervisor for encerrado à força, usar `systemctl --user thaw NOME.scope`. Não há classificação automática confiável de chamadas ou downloads arbitrários. Nenhum processo já aberto é movido por inferência a partir do X11.
