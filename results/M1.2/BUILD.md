# Creeper OS M1.2 · Energia e inicialização

A M1.2 reúne a retomada da medição de RAM e o menu Energia do protótipo identificado como M1.3. O [SHA-256 desta ISO](SHA256SUMS) substitui o da compilação preliminar de mesmo nome. O menu UEFI, as boas-vindas, o terminal e o rótulo da mídia usam a versão M1.2.

Use **Win+X** ou clique em **Energia** ao lado do relógio para reiniciar ou desligar. Esc cancela. No VirtualBox com erro de EFI, use BIOS. Rode `creeper-boot` para medir o tempo até o papel de parede. A conta live é temporária.

[Relatório desta imagem](README.md) · [Integridade](integrity.txt) · [Construção](build.log) · [Pacotes](pkglist.txt)

O [teste de energia do protótipo](../M1.3/BUILD.md#energia) registrou uma espera intermitente ao reiniciar. O tempo de inicialização no VirtualBox continua em investigação. A ISO foi remontada a partir da M1 publicada, mantendo os 398 pacotes.

```bash
./scripts/repack-m1 --m12 out/m1/*.iso out/m1.2
(cd out/m1.2 && sha256sum -c SHA256SUMS)
./scripts/verify-boot.py out/m1.2/*.iso BIOS out/bios12 --milestone M1 --icount 2
./scripts/verify-boot.py out/m1.2/*.iso UEFI out/uefi12 --milestone M1 --icount 2
```

Para uma nova compilação no Arch, use `sudo ./scripts/build M1.2` e repita os testes.
