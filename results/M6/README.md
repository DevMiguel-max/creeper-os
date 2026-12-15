# M6 · Energia em bateria

**Sem medição em hardware.** A VM de referência não possui bateria. A meta proposta de 10% de redução mediana de potência ainda não foi avaliada. O consumo em watts é uma medida de potência. O ganho de autonomia depende também da capacidade útil da bateria e da carga de trabalho.

Em cada equipamento, guardar em uma pasta própria modelo, CPU, GPU, kernel, bateria, perfil, tarefa repetível, rede, temperatura, volume, brilho e resolução efetivos por série. Desconectar a fonte e verificar que a bateria está descarregando. Desligar carregamento USB externo. Não usar autotune. Alternar pares AB, BA, AB. A representa o estado normal e B representa Economia. Aguardar cinco minutos em cada estado, registrar dez minutos e restaurar entre séries. Exemplo para uma das seis coletas em máquina real.

```bash
sudo powertop --time=600 --csv=par1-base.csv
```

Guardar os seis arquivos brutos, revisar os dados antes de compartilhar e transcrever as taxas de descarga em W para um arquivo `pares.csv` ao lado deles. Usar ponto decimal. Cada linha corresponde a um par, com o cabeçalho abaixo.

```csv
ordem,base_w,economia_w,base_csv,economia_csv
```

Executar `python3 development/battery.py results/M6/MAQUINA/pares.csv` na raiz do projeto. O programa confere os arquivos e calcula a mediana das três reduções percentuais. Ele não extrai nem autentica a telemetria. Se o PowerTOP não fornecer potência válida, registrar ensaio inconclusivo.
