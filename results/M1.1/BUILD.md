# M1.1 · Investigação do boot em UEFI

A M1.1 é uma correção de mídia live. O objetivo era sair da tela de boot e abrir o terminal no XFCE com vídeo virtual e sem exigir uma porta serial.

## Reprodução

A [ISO M1](../M1/SHA256SUMS) exibia [a mesma mensagem inicial do GRUB](antes/console/t008.png) relatada no VirtualBox. No QEMU com OVMF e SVGA, a mensagem passou. O console parou de atualizar mais adiante. As capturas de [35 s](antes/console/t035.png) e [180 s](antes/console/t180.png) são idênticas. A última linha visível do systemd não identifica necessariamente o componente que parou.

Em outra execução com a porta serial habilitada, o [log](antes/svga/serial.log) registrou que o driver vmwgfx rejeitou o hardware SVGA emulado pelo QEMU com erro −38. O Linux iniciou o coletor, mas não sinalizou a sessão gráfica pronta em 400 segundos. A [captura ao encerrar](antes/svga/desktop.png) ainda mostra o console. Essa observação explica por que testar só o adaptador VGA padrão da VM era insuficiente. Ela não determina a causa exata no VirtualBox.

## O que mudou

- Em UEFI, o systemd-boot carrega diretamente o kernel e o initramfs da partição EFI. A opção padrão usa `nomodeset` e `console=tty0`. O modo de vídeo básico pode limitar resolução e aceleração. O vídeo nativo continua disponível no mesmo menu.
- A opção de diagnóstico usa `maxcpus=1`, mensagens detalhadas do kernel e depuração EFI. A seleção do menu expira em oito segundos. Em BIOS, o Syslinux conserva a entrada direta.
- Um [primeiro ensaio descartado](antes/ensaio/serial.log) encontrou uma falha de sistema em `systemd-loop@` ao tentar expor partições do CD emulado. A coleta do usuário em seguida informou zero falhas. O verificador antigo aceitava qualquer contagem zero. Agora ele rejeita a execução se qualquer contagem for diferente de zero.
- No live UEFI, a raiz já é localizada pelo UUID via archiso. Desativamos a descoberta adicional de GPT e a ativação de `systemd-loop@` durante esse boot. A montagem da raiz EROFS pelo initramfs continua funcionando. A mudança vale só para a mídia de teste.

## Construção e integridade

A imagem foi remontada a partir da versão M1 produzida por mkarchiso 92. O [script](../../scripts/repack-m1) conferiu a origem, extraiu os executáveis EFI do próprio pacote systemd 262.2, gerou uma nova partição FAT32 de 68 MiB e atualizou o UUID do volume. O [log](build.log) registra a execução com xorriso 1.5.6. O perfil completo também pode ser gerado com `./scripts/profile-m1 --m11`. Uma compilação limpa com pacotes atuais exige nova validação.

O [catálogo](layout.txt) inclui BIOS e UEFI. O [verificador](integrity.txt) comparou o kernel, o initramfs, o carregador x64 e as configurações da ESP com suas cópias na ISO. O SHA-512 da raiz é o mesmo da [M1](../M1/integrity.txt). Os 398 pacotes permanecem iguais. O desktop e os logs internos ainda usam a identificação M1. A M1.1 não trata o problema intermitente de áudio do [ensaio anterior](../M1/BUILD.md).

## Confirmação

O [relatório](README.md) usa os dois boots de referência. Em ambos, o único dispositivo de swap era zram. O sistema e a sessão do usuário informaram zero unidades em falha. Em uma terceira execução com UEFI, SVGA e sem porta serial, a VM abriu o [menu](svga/t008.png), iniciou o [Xorg](svga/t150.png), mostrou a [janela de boas-vindas](svga/t180.png) e chegou ao [desktop](svga/t205.png). Não houve tecla injetada até esse ponto. Win+W [reabriu a janela](svga/welcome-manual.png) e Ctrl+Alt+T [abriu o terminal](svga/cmdline.png), onde conferimos a linha de boot e o estado dos serviços. Esse teste por capturas não entra na série de RAM.

As execuções usaram QEMU TCG. O tempo de emulação varia com a carga do host. A validação em VirtualBox continua pendente. Veja o [procedimento de teste](../../docs/M1.1.md).

## Outras opções do menu UEFI

Testamos as duas alternativas pela seleção com as setas no systemd-boot. Cada log contém três leituras de `free -m`, zram como única swap, zero unidades em falha e diagnóstico completo. Os valores abaixo pertencem a ensaios separados da referência.

| Modo selecionado | Vídeo emulado | CPUs ativas no Linux | RAM em MiB | Tela final |
|---|---|---:|---|---|
| [Video nativo](native/selected.png) | VGA std | 2 | [334, 332, 332](native/serial.log) | [XFCE](native/desktop.png) |
| [Diagnostico](debug/selected.png) | SVGA vmware | 1 | [333, 331, 331](debug/serial.log) | [XFCE](debug/desktop.png) |

O QEMU ofereceu duas vCPUs em ambos os testes. Em diagnóstico a opção `maxcpus=1` limita as CPUs que o Linux inicializa.
