# Registro de construção · Creeper OS M0

A máquina de trabalho Debian não tinha KVM. O mkarchiso rodou em uma VM Arch Linux x86_64 temporária, via QEMU TCG. Usei o bootstrap oficial Arch Linux de 2026-12-01, SHA-256 `9aae9261f3cbbbec396f73ca0173834f0f451e33679ad753f1a80a0dec7eeb0c`. A assinatura conferiu com a chave `3E80 CA1A 8B89 F69C BA57 D98A 76A5 EF90 5444 9A5C` do chaveiro do próprio bootstrap. A chave não foi autenticada por um canal independente.

Usei archiso 92-1, GRUB 2:2.16-1 e mkinitcpio-archiso 73-1. Os pacotes vieram do espelho oficial do Arch. O pacman validou assinaturas ao instalar de uma cópia local de core e extra. A versão de cada pacote do live consta em [pkglist.txt](pkglist.txt). O live mantém 316 pacotes na imagem. A data de build usa o relógio da VM. A verificação do conteúdo e do catálogo é independente da data.

A primeira tentativa excedeu o espaço disponível na VM de build. A limpeza do cache duplicado permitiu finalizar. Nas iterações de identidade e boot preservei os pacotes, kernel e initramfs da mesma árvore de trabalho. Apliquei os arquivos do perfil à árvore, atualizei o diretório do usuário live e refiz a identificação, menus, imagem EROFS e ISO com mkarchiso. O [log](build.log) registra essa etapa final. Para uma nova compilação, o script do repositório sempre começa com diretório limpo.

## Decisões tomadas durante os testes

- Desativei o serviço e socket systemd-nsresourced no live após observar bloqueio de inicialização e timeout da zram. A mídia de referência não executa contêineres. Essa máscara não deve ser copiada para o perfil instalado Dev.
- O live carrega zram antecipadamente, define UTC, dispensa o assistente interativo de primeiro boot do systemd e controla os presets para evitar serviços de rede, homed e atualizadores em repouso.
- O tempo de busca da mídia passou a 90 segundos para acomodar dispositivos lentos. `copytoram=n` mantém a raiz na mídia. A medição descarta qualquer sessão em que o terminal já esteja aberto.
- O initramfs avisou sobre firmwares opcionais ausentes para alguns controladores, incluindo Renesas USB, SCSI e Fibre Channel. Não há pacote geral linux-firmware no M0 de referência para VM. A cobertura de hardware real permanece aberta.
- O GRUB avisou que o nível SBAT do arquivo instalado difere do nível usado na compilação. O alvo de teste é UEFI sem Secure Boot. Não afirmar suporte a Secure Boot.
- A validação automática confirma os dois caminhos El Torito, MBR híbrido, GPT, presença da saudação, parâmetros de boot, pacotes declarados e SHA-512 interno da raiz. Ver [layout.txt](layout.txt), [integrity.txt](integrity.txt) e [SHA256SUMS](SHA256SUMS).
