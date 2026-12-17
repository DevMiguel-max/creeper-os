# Creeper OS

![Welcome to Creeper OS](results/M1.3/power/welcome-clean.png)

## M1.3 · Energia e diagnóstico de inicialização

[Versões no GitHub](https://github.com/DevMiguel-max/creeper-os/releases) · [SHA-256](results/M1.3/SHA256SUMS) · [Guia e testes](results/M1.3/BUILD.md) · [RAM por serviço](results/M1.3/README.md)

Abra **Energia** ao lado do relógio, na tela de boas-vindas ou com **Win+X**. Escolha **Desligar** ou **Reiniciar** e confirme. Esc cancela. Salve seus arquivos em outro local antes de encerrar a sessão. O live usa a conta temporária `live`. A criação de usuário e senha no disco está prevista para o instalador da M2.

Na VM do VirtualBox em que a M1.1 mostrou `Unsupported`, mantenha EFI desligado e inicie a ISO pelo leitor óptico. Após o login, use Ctrl+Alt+T e rode `creeper-boot` para ver os tempos do login e do papel de parede. A medição de RAM roda em segundo plano. Você pode usar o computador imediatamente.

O [ajuste da M1.2](results/M1.2/BUILD.md) retoma a coleta após fechar o terminal. Na M1.3, os picos de RAM em QEMU com 2 GiB foram **341 MiB em BIOS** e **336 MiB em UEFI**. A demora de cinco minutos relatada no VirtualBox não foi reproduzida no QEMU.

## M1.1 · Correção em teste para UEFI

[Guia do VirtualBox](docs/M1.1.md) · [Menu de boot](results/M1.1/uefi/boot-menu.png) · [SHA-256](results/M1.1/SHA256SUMS) · [Medições](results/M1.1/README.md)

Se a M1 parar em **Booting**, desligue a VM por completo e monte a ISO **M1.1**. Use EFI sem Secure Boot e deixe selecionada a primeira opção, **Video basico**. O menu usa systemd-boot e oferece também vídeo nativo e diagnóstico. O caminho BIOS continua iniciando diretamente. O sistema é live, sem instalador e sem persistência.

No QEMU, o login no XFCE funcionou em BIOS e em UEFI, com picos de **339 MiB** e **341 MiB**. A mesma configuração de SVGA virtual que deixou a M1 sem desktop agora chegou ao [terminal](results/M1.1/svga/cmdline.png). O VirtualBox chegou ao XFCE em BIOS. A entrada UEFI de vídeo nativo retornou `Unsupported`. Consulte o [registro da correção](results/M1.1/BUILD.md) antes de publicar a nova imagem.

## M1 · XFCE Live

[Versões no GitHub](https://github.com/DevMiguel-max/creeper-os/releases) · [Guia de boot e compilação](docs/M1.md) · [SHA-256](results/M1/SHA256SUMS) · [Medições por serviço](results/M1/README.md)

O M1 inicia direto em BIOS, mantém GRUB em UEFI sem Secure Boot e recebe você com **Welcome to Creeper OS**. Use Win+W para abrir novamente, Win+N para configurar a rede ou Ctrl+Alt+T para abrir o terminal. O live traz NetworkManager, PipeWire, WirePlumber e paru. A sessão é temporária e não há instalador nesta versão.

| QEMU · 2 GiB e 2 vCPUs | 60 s | 65 s | 70 s | Pico após login |
|---|---:|---:|---:|---:|
| [BIOS](results/M1/bios/desktop.png) | 332 | 330 | 330 | **332 MiB** |
| [UEFI](results/M1/uefi/desktop.png) | 328 | 326 | 326 | **328 MiB** |

Os dois boots ficaram abaixo de 500 MiB após o fechamento das boas-vindas. A coleta precede o teste de áudio e a abertura de aplicativos. Para gerar o M1, use `sudo ./scripts/build M1`. No VirtualBox, desligue completamente a VM e substitua o disco óptico antigo antes de iniciar a nova ISO.

O [teste de reinício e áudio](results/M1/BUILD.md) confirmou o retorno ao XFCE e sinal nos dois canais de áudio virtual. A primeira reprodução falhou em uma sessão. Se houver silêncio, confira a saída com `wpctl status` e tente novamente. A validação no VirtualBox permanece pendente.

## M0.1 · Correção do boot BIOS

O [M0.1](results/M0.1/BUILD.md) entra diretamente no kernel em BIOS. Foi testado com e sem porta serial em QEMU. A [nova série](results/M0.1/README.md) registrou picos de 330 MiB em BIOS e 324 MiB em UEFI. No VirtualBox, desligue a VM antes de trocar o disco óptico e evite restaurar uma sessão salva do menu antigo. [Instruções](docs/OPERACAO.md).

## M0 · Live x86_64

**Aprovado no QEMU TCG com 2 GiB, duas vCPUs e VGA padrão.** [Resultados por serviço](results/M0/README.md) e [registro da construção](results/M0/BUILD.md).

| Boot | 60 s | 65 s | 70 s | Pico de RAM |
|---|---:|---:|---:|---:|
| [SeaBIOS](results/M0/bios/desktop.png) | 326 | 324 | 324 | **326 MiB** |
| [OVMF UEFI](results/M0/uefi/desktop.png) | 319 | 316 | 316 | **319 MiB** |

O limite é de 500 MiB conforme `free -m`. As duas sessões usaram apenas zram para swap. [Welcome no boot](results/M0/uefi/welcome.png) e [terminal](results/M0/bios/terminal.png).

**M2–M7 estão em desenvolvimento.** Os [scripts experimentais](development/README.md) ficam separados da imagem testada. As medições da tabela do M0 valem apenas para aquela ISO.

O M0 é uma imagem de teste de XFCE mínimo em Arch Linux. Inicia por BIOS ou UEFI sem Secure Boot. O live usa uma sessão temporária, sem acesso administrativo por senha e sem instalador, e não grava em discos locais. Não há persistência. Mantenha a mídia conectada até desligar.

Para abrir o terminal, use Ctrl+Alt+T. Para o menu, Win+Espaço. Win+R abre o lançador, Win+D alterna a exibição da área de trabalho, Win+setas encaixam a janela e Alt+F4 fecha. Para medir RAM, não interaja até a coleta terminar. O resultado fica em `/run/creeper-M0-BIOS.log` ou `/run/creeper-M0-UEFI.log`.

## Como reproduzir a base mínima

Em Arch atualizado, instale as dependências descritas no [guia de operação](docs/OPERACAO.md) e execute na raiz do projeto.

```bash
python3 -B -m unittest discover -s tests -v
sudo ./scripts/build
```

O script gera um diretório novo em `out/`, calcula o hash e verifica o catálogo híbrido, as entradas de boot, o manifesto e o SHA-512 do EROFS. Para testar no QEMU use o caminho da ISO gerada e diretórios novos.

```bash
iso=out/iso-XXXXXXXX/creeper-os-m0-AAAA.MM.DD-x86_64.iso
./scripts/verify-boot.py "$iso" BIOS results/novo/bios --keyboard
./scripts/verify-boot.py "$iso" UEFI results/novo/uefi
./scripts/report.py results/novo
```

## Documentação

- [PRD, fases do MVP, limites e critérios de aceite](docs/PRD.md)
- [Arquitetura do live e contratos do sistema instalado](docs/ARQUITETURA.md)
- [Identidade visual e “Welcome to Creeper OS”](docs/IDENTIDADE.md)
- [Construção, QEMU, USB e disco descartável](docs/OPERACAO.md)
- [Checklist de validação](docs/VALIDACAO.md)
- [Registro do M0](results/M0/README.md)

O código-fonte inclui o perfil archiso, os scripts, a arte, os testes e os registros. A ISO é um artefato separado. Para refazer o pacote de fontes em Linux, use `./scripts/package-source`. Extraia com `tar -xzf creeper-os-fontes.tar.gz` em um sistema de arquivos que preserve os links simbólicos.
