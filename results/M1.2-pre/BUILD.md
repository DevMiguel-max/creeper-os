> Build intermediário. Use a [M1.2 com Energia](../M1.2/BUILD.md) e confira o novo SHA-256.

# M1.2 · Medição de RAM após interromper o repouso

## VirtualBox

Na M1.1, o XFCE iniciou em BIOS. A captura do terminal mostrou 490 MiB usados em 3905 MiB e uma unidade em falha, `creeper-baseline.service`. Com o terminal aberto, essa leitura não representa a série em repouso. O log da sessão confirmou `ERROR desktop alterado` e saída 2, sem registrar pico de RAM. A entrada UEFI de vídeo nativo retornou `Unsupported`. A M1.2 mantém o caminho de boot da M1.1.

Para repetir o teste, desligue a VM por completo, monte a ISO M1.2 e mantenha EFI desabilitado na VM de teste. Aguarde cerca de dois minutos depois de fechar as boas-vindas, com o painel visível e sem abrir aplicativos. Use Ctrl+Alt+T para conferir o resultado.

```bash
grep -E 'WAIT|RESUME|SAMPLE|PEAK|ERROR|SKIP|CREEPER_END' /run/creeper-M1-BIOS.log
systemctl --failed --no-pager
```

Em UEFI, use `/run/creeper-M1-UEFI.log`. A aprovação exige três amostras, pico abaixo de 500 MiB, `CREEPER_END status=0` e nenhuma unidade em falha. Se ainda houver apenas `WAIT`, feche o terminal e aguarde novamente. Os logs em /run se perdem ao desligar.

## Comportamento do coletor

A estabilização começa após as boas-vindas e a confirmação do painel XFCE. Se detectar o terminal XFCE ou as boas-vindas durante a espera ou a coleta, o medidor aguarda o fechamento, descarta a série parcial e reinicia os 60 segundos. Mantém as três leituras de `free -m` a intervalos de cinco segundos. O teste pressupõe que o usuário deixou os demais aplicativos fechados.

O prazo total é de cinco minutos a partir de `XFCE_READY`. Se o tempo acabar sem série válida, o serviço registra `SKIP` e sai com código 75. O systemd aceita esse término, mas o verificador rejeita a medição. Reinicie o live para uma nova série. Um pico já registrado de 500 MiB ou mais continua reprovado mesmo se o terminal abrir em seguida. Uma falha do desktop também gera diagnóstico.

## Construção

A ISO de teste usa os mesmos 398 pacotes da M1. A remontagem verifica o SHA-256 da M1 original, atualiza a cópia temporária do EROFS com o medidor, a unidade e as boas-vindas, confere os três arquivos, regenera o SHA-512 e monta as entradas BIOS e UEFI. Requer Python 3.11+, xorriso, dosfstools, mtools e erofs-utils com suporte a `--incremental=data`.

```bash
./scripts/repack-m1 --m12 out/m1/*.iso out/m1.2
(cd out/m1.2 && sha256sum -c SHA256SUMS)
./scripts/check-iso.py out/m1.2/*.iso --milestone M1.2
```

Para uma compilação nova em Arch Linux, use `sudo ./scripts/build M1.2` e repita as medições para o novo hash. O comando mkarchiso completo não foi usado nesta remontagem.

[Construção](build.log) · [Integridade](integrity.txt) · [Layout](layout.txt) · [SHA-256](SHA256SUMS) · [Relatório em repouso](README.md)

## Reprodução em QEMU

Use pastas de saída novas. Os dois primeiros testes usam 2 GiB, duas vCPUs e VGA padrão. Os dois últimos usam BIOS, 4 GiB, duas vCPUs e SVGA emulado. O teste injeta Ctrl+Alt+T assim que o painel está pronto e Alt+F4 após detectar a interrupção.

```bash
./scripts/verify-boot.py out/m1.2/*.iso BIOS out/ensaio-bios --milestone M1
./scripts/verify-boot.py out/m1.2/*.iso UEFI out/ensaio-uefi --milestone M1
./scripts/check-baseline.py --original out/m1.1/*.iso out/ensaio-antes
./scripts/check-baseline.py out/m1.2/*.iso out/ensaio-depois
```

Na M1.1, [abrir o terminal](before/terminal.png) reproduziu [ERROR desktop alterado e código 2](before/serial.log). Na M1.2, a [mesma interrupção](after/terminal.png) gerou [WAIT e RESUME](after/serial.log).

Após fechar o terminal, a série registrou 409, 409 e 410 MiB. O diagnóstico terminou com código 0. As duas execuções de referência também passaram. A validação da M1.2 no VirtualBox segue pendente.
