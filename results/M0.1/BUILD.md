# M0.1 · Boot direto em BIOS

A captura do VirtualBox mostrava o contador de três segundos do Syslinux. Esta revisão elimina essa etapa em BIOS. Usa a entrada padrão diretamente, com a saudação “Welcome to Creeper OS”, sem menu.c32, leitura de teclado obrigatória ou inicialização da UART pelo Syslinux. O console do kernel em BIOS é tty0. O coletor continua enviando medições pela porta serial quando disponível. O caminho UEFI com GRUB ficou intacto.

O artefato de referência é uma cópia do M0 gerado por mkarchiso, com apenas a extensão do arquivo /boot/syslinux/syslinux.cfg substituída. O script valida o SHA-256 de origem e conserva o tamanho do arquivo, o UUID de procura do live e todos os outros bytes da mídia. O [SHA-512 do EROFS](integrity.txt) é idêntico ao do M0. O perfil em archiso incorpora a alteração para futuras compilações limpas.

Para reproduzir, com a ISO original em out/ e sem arquivo de saída preexistente, execute na raiz do projeto.

```bash
./scripts/fix-m0-bios.py out/creeper-os-m0-2026.12.15-x86_64.iso
(cd out/m0.1 && sha256sum -c ../../results/M0.1/SHA256SUMS)
./scripts/check-iso.py out/m0.1/*.iso
./scripts/verify-boot.py out/m0.1/*.iso BIOS out/teste-bios
./scripts/verify-boot.py out/m0.1/*.iso UEFI out/teste-uefi
./scripts/check-bios-console.py out/m0.1/*.iso out/teste-sem-serial --seconds 170
```

## Evidências

A [medição completa](README.md) em QEMU passou em BIOS e UEFI. Os logs mostram M0 porque o coletor faz parte da raiz preservada. A execução adicional sem porta serial e sem injeção de teclas permite comparar o [menu anterior](controle-m0/t004.png) com o [carregamento direto](sem-serial/t004.png) e a [inicialização do systemd](sem-serial/t025.png). O controle M0 também avançou no QEMU. Não foi possível reproduzir o travamento específico do VirtualBox nem determinar a causa nessa máquina. A [orientação para VirtualBox](../../docs/OPERACAO.md) inclui o caminho alternativo UEFI.

A [captura aos 60 segundos](sem-serial/t060.png) confirma que o XFCE apareceu sem intervenção nessa execução.
