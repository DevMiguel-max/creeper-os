# Construção do M1

A imagem foi gerada por mkarchiso 92 em uma VM Arch Linux x86_64 separada, com QEMU TCG, bootstrap Arch de 1º de dezembro de 2026 e espelho local de pacotes de core e extra. O relógio da VM define a versão da ISO. A assinatura do bootstrap é descrita no [registro do M0](../M0/BUILD.md). O pacman verificou as assinaturas oficiais com o chaveiro Arch. O pacote perl-error correspondente ao índice da compilação foi recuperado do Arch Linux Archive e conferido com SHA-256 e assinatura. A lista de versões dos 398 pacotes consta no [manifesto](pkglist.txt).

O pacote filesystem controla o caminho /usr/local/share/man no Arch. A primeira tentativa encontrou um conflito nesse diretório antes de instalar pacotes no destino. Ajustei a receita para colocar os manuais do paru em /usr/share/man, atualizei a área de preparação e retomei a montagem. O [log de construção](build.log) registra a instalação e a criação da mídia. Para reproduzir do zero, consulte o [guia do M1](../../docs/M1.md).

O único auxiliar externo de pacotes nesta imagem é o paru 2.2.1 x86_64 pré-compilado, obtido da [release oficial](https://github.com/Morganamilo/paru/releases/tag/v2.2.1). O SHA-256 do arquivo tar.zst é `dca66fdd2b7c8e0ceff1133dbf5ba552cfa486af88f807170dd9b6ca0909d745`. A ferramenta é incluída pelo perfil e não aparece no manifesto do pacman. O binário informou libalpm 16.0.1 durante o teste.

O [catálogo híbrido](layout.txt) inclui Syslinux com boot direto em BIOS e GRUB em UEFI. O verificador conferiu as duas entradas, opções do kernel, pacotes diretos e [SHA-512 do EROFS](integrity.txt). O checksum [SHA256SUMS](SHA256SUMS) permite conferir a ISO baixada. Não há assinatura de distribuição do Creeper OS.

## Limites

O initramfs avisou sobre possíveis firmwares ausentes de determinados controladores de rede, armazenamento, som e USB, incluindo Renesas. O GRUB registrou níveis SBAT distintos. O cenário de teste usa UEFI sem Secure Boot. Os testes de VM não comprovam suporte a esses controladores físicos. O teste sem porta serial no [M0.1](../M0.1/BUILD.md) documenta a correção compartilhada do caminho BIOS. A ocorrência original no VirtualBox precisa ser conferida nesse hipervisor.

## Sessão e diagnóstico

A janela GTK aparece no [boot UEFI](uefi/welcome.png) e no [boot BIOS sem serial com SVGA virtual](sem-serial/t120.png). As primeiras capturas do modo de referência ocorreram antes do desenho da janela. A imagem de boas-vindas em UEFI foi selecionada entre as capturas periódicas da mesma execução. O verificador passou a salvar vários quadros dessa fase para facilitar a conferência.

O protocolo mede a base após o fechamento das boas-vindas. Só então o coletor faz consultas locais de pacotes, testa o NetworkManager e abre um cliente do PipeWire. Nenhuma unidade do sistema ou do usuário apareceu em falha nas duas séries de referência. O teste registrou dois avisos que afetam a interpretação.

- O mkarchiso remove os índices sincronizados de core e extra do live. As consultas locais funcionaram. Os testes não validam a instalação de um pacote remoto do AUR.
- A sessão não inclui RTKit. O PipeWire avisou que não recebeu permissões de tempo real. A reprodução em baixa latência e o desempenho em jogos precisam de medição própria.

Em um [terceiro boot com dispositivos](devices/serial.log) a mesma ISO registrou 348, 346 e 346 MiB em BIOS. O estado da rede ficou em `connected (site only)` com a rede externa bloqueada. O QEMU usou rede virtio com DHCP e uma placa HDA emulada. Essa série não participa da comparação sem rede. O teste do servidor PipeWire sozinho não comprova a existência de uma saída de áudio.

## Uso interativo sem porta serial

O [ensaio em SeaBIOS](sem-serial/environment.json) começou sem enviar teclas, com vídeo SVGA virtual, 2 GiB, rede isolada e HDA. A [área de trabalho](sem-serial/t180.png) apareceu sem intervenção no boot. Win+W [reabriu as boas-vindas](sem-serial/welcome-manual.png), Esc fechou a janela e Ctrl+Alt+T [abriu o terminal](sem-serial/terminal.png). Win+N [abriu o nmtui](sem-serial/network.png). O [terminal](sem-serial/hardware.png) mostrou o IPv4 10.0.2.15/24 e uma saída Intel HDA. O modelo de vídeo do QEMU foi `vmware`. A máquina de teste não executou VirtualBox.

O [primeiro speaker-test](sem-serial/playback.png) falhou ao configurar o dispositivo padrão. A consulta [wpctl status](sem-serial/pipewire.png) seguinte mostrou a saída analógica estéreo. O QEMU descarta a saída de som com `-audiodev none`, portanto o teste só permite avaliar a sessão de software, sem confirmação auditiva.

Em outra sessão, com a [mesma ISO](reinicio/environment.json), o [primeiro ensaio](reinicio/playback.png) e a [repetição após wpctl](reinicio/playback-ready.png) completaram os dois canais. A falha anterior foi intermitente. Se ocorrer silêncio na primeira tentativa, use `wpctl status` para conferir a presença da saída em *Sinks* e repita `speaker-test -t sine -c 2 -l 1` com o volume baixo. Não foi possível atribuir a falha inicial a um componente específico.

No mesmo teste de reinício, o comando `systemctl reboot` foi enviado pelo terminal da sessão live. O [SeaBIOS iniciou o kernel pela unidade óptica](reinicio/reboot-018.png) novamente, sem o menu do M0. A [área de trabalho voltou](reinicio/reboot-130.png) sem pressionar teclas no segundo boot.

## Sinal de áudio

Em nova VM com HDA e sem rede, o QEMU gravou a saída virtual em WAV. A [medição prévia](audio/serial.log) registrou 348, 349 e 349 MiB. O [speaker-test](audio/stereo.png) enviou tons separados de 440 Hz com buffer de 100 ms. O [analisador](../../scripts/check-audio.py) detectou o tom em [29 janelas de 100 ms à esquerda e 27 à direita](audio/signal.json). O arquivo WAV da execução fica no host de teste. Use o [procedimento do M1](../../docs/M1.md) para gerar uma gravação nova.

O [pw-play](audio/pw-play.png) também terminou sem mensagem de erro. O [journal do PipeWire](audio/journal.png) registrou os avisos de RTKit descritos acima. O [log do QEMU](audio/qemu.log) registra que o dispositivo virtual não oferece captura do microfone. O teste verifica apenas a saída virtual. A primeira reprodução em hardware físico e no VirtualBox continua pendente.
