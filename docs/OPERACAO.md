# Construção e testes do M0

## Ambiente de referência

Usar um host ou VM Arch x86_64 atualizado, com conexão HTTPS, relógio correto, chaveiro válido e ao menos 10 GiB livres em um sistema Linux que preserve permissões e links simbólicos. Copiar o projeto preservando os links. Uma VM de compilação pode usar 4 GiB de RAM. As VMs de **medição** usam 2 GiB. Não executar os scripts de construção em um checkout que não tenha sido revisado. O mkarchiso carrega o perfil como código de shell.

```bash
sudo pacman -Syu --needed archiso grub libisoburn qemu-desktop edk2-ovmf python
pacman -Q archiso grub
python3 -B -m unittest discover -s tests -v
sudo ./scripts/build
```

O script executa `mkarchiso -v -w DIRETORIO_NOVO -o DESTINO_NOVO archiso`, preserva o log e confere o catálogo El Torito com xorriso. O pacote GRUB fica no host e o Syslinux entra na imagem. Não misturar configurações de versões antigas de archiso com a sintaxe de boot do 92. Cada compilação cria diretórios próprios para evitar reaproveitar passos de outra revisão.

Anote o diretório mostrado pelo script. Ajuste `build` no exemplo. Verifique a assinatura da origem quando disponível. O hash local detecta corrupção e não autentica o autor.

```bash
build=out/iso-XXXXXXXX
(cd "$build" && sha256sum -c SHA256SUMS)
iso=$(realpath "$build"/*.iso)
xorriso -indev "$iso" -report_el_torito plain -report_system_area plain
```

O catálogo deve ter uma imagem BIOS e outra UEFI. Conferir a presença de MBR híbrido e partição EFI. Um catálogo válido ainda exige os testes abaixo.

## Boot sem acesso a discos do host

```bash
./scripts/verify-boot.py "$iso" BIOS results/ensaio-bios --keyboard
./scripts/verify-boot.py "$iso" UEFI results/ensaio-uefi
```

Requer Python 3.11+, QEMU com suporte PNG, SeaBIOS e OVMF sem Secure Boot. O teste usa KVM quando acessível, senão TCG. Se o pacote de firmware usar outro caminho, defina `OVMF_CODE` e `OVMF_VARS` com o par compatível da mesma variante. A NVRAM é uma cópia temporária. A VM não recebe disco, rede nem pastas compartilhadas. Cada saída deve apontar para uma pasta nova.

O programa encerra o convidado após o ensaio. Use `--show` para acompanhar a janela ou `--timeout 1500` em emulação lenta. O limite de tempo por padrão é 900 segundos. O teste guarda `serial.log`, metadados de ambiente, log do QEMU e `desktop.png`. A opção `--keyboard` abre o terminal, envia Win+setas, Win+D duas vezes e Alt+F4 após a medição. Conferir visualmente a sequência de capturas. O código de saída atesta telemetria, e não a geometria das janelas.

Em caso de falha, verificar a última fase do log serial, `desktop.png` e, no live, `~/.local/share/xorg/Xorg.0.log` e `/run/creeper-M0-{BIOS,UEFI}.log`. Não abrir o terminal antes do fim da coleta. Para explorar a sessão manualmente após a validação, iniciar outra VM.

```bash
qemu-system-x86_64 -machine pc -accel tcg -cpu max -smp 2 -m 2048 \
  -vga std -nic none -boot order=d -cdrom "$iso" -serial file:manual.log
```

## VirtualBox e o contador do BIOS

Se a ISO M0 antiga parar em “Automatic boot in 3 seconds”, desligue a VM por completo e descarte o estado salvo dessa sessão Live, se houver. Uma sessão restaurada continua executando o código antigo. Em **Configurações → Armazenamento**, retire a imagem antiga e selecione a ISO nova na unidade óptica. Em **Sistema → Placa-mãe**, confira a ordem do boot. Use 2 núcleos, 2 GiB de RAM, Linux de 64 bits, VMSVGA com 128 MiB de vídeo e aceleração 3D desligada no primeiro teste.

A partir da M0.1 o caminho BIOS inicia o kernel diretamente. Se voltar a aparecer o contador verde do Syslinux, confira de novo a mídia e o estado salvo. Para testar o outro caminho, desligue e marque **Habilitar EFI** sem Secure Boot. O menu UEFI usa GRUB. O firmware da máquina física não precisa ser alterado. A verificação experimental em SeaBIOS está documentada [no relatório M0.1](../results/M0.1/BUILD.md).

## Pendrive

**A gravação apaga o dispositivo de destino inteiro.** Fazer backup, retirar outras mídias removíveis e confirmar fabricante, tamanho e série. Não gravar a imagem sobre um sistema montado. No Windows, selecionar a ISO e o pendrive no Rufus e escolher modo DD quando oferecido. No balenaEtcher, escolher arquivo e destino, iniciar a gravação e aguardar a validação. Não abrir ou formatar partições sugeridas pelo sistema depois da gravação.

No Linux, consultar `lsblk -p -o NAME,TYPE,TRAN,SIZE,MODEL,SERIAL,MOUNTPOINTS` e `ls -l /dev/disk/by-id/usb-*`. Desmontar cada partição montada do pendrive correto. Usar o caminho estável do **disco inteiro** sem sufixo de partição. O exemplo interativo falha antes da escrita se o alvo não passar nas verificações.

```bash
(
  set -eu
  test -f "$iso"
  read -r -p 'Caminho completo /dev/disk/by-id/usb-... do pendrive: ' usb
  [[ $usb = /dev/disk/by-id/usb-* && -L $usb ]]
  disk=$(readlink -e "$usb")
  [[ -b $disk && $(lsblk -dnro TYPE "$disk") = disk && $(lsblk -dnro TRAN "$disk") = usb ]]
  lsblk -p -o NAME,SIZE,TYPE,MODEL,SERIAL,MOUNTPOINTS "$disk"
  [[ -z $(lsblk -nr -o MOUNTPOINTS "$disk" | tr -d '[:space:]') ]]
  [[ $(lsblk -bdnro SIZE "$disk") -ge $(stat -c %s "$iso") ]]
  read -r -p "Digite APAGAR $disk para confirmar: " confirm
  [[ $confirm = "APAGAR $disk" && $(readlink -e "$usb") = "$disk" ]]
  sudo dd if="$iso" of="$disk" bs=4M conv=fsync status=progress
  sudo cmp -n "$(stat -c %s "$iso")" "$iso" "$disk"
)
```

Ejetar com segurança. Iniciar via menu da máquina em UEFI ou Legacy/CSM. Manter o pendrive conectado durante toda a sessão. O live usa a imagem em leitura sob demanda. O M0 não instala um sistema em disco.

## Instalação de teste quando houver mídia com instalador

Criar dois discos virtuais novos. Nunca passar um dispositivo do host como disco de teste. Para BIOS, por exemplo, em uma pasta vazia, com ISO absoluta definida na variável `iso` e KVM disponível, usar os comandos abaixo.

```bash
test ! -e bios.qcow2 && qemu-img create -f qcow2 bios.qcow2 80G
qemu-system-x86_64 -enable-kvm -cpu host -m 4096 -smp 2 -vga std \
  -drive file=bios.qcow2,if=virtio,format=qcow2 -nic user,model=virtio-net-pci \
  -cdrom "$iso" -boot once=d
```

Para UEFI usar outro disco e adicionar o par de drives pflash como no verificador, mantendo a cópia da NVRAM para o segundo boot. Testar cancelamento antes de instalar, desconectar a ISO, voltar para 2.048 MiB e registrar o login do sistema instalado. No VirtualBox usar Linux de 64 bits, dois núcleos, controlador gráfico VMSVGA e repetir com EFI ligado e desligado. Isolar cada combinação em disco descartável. Um ensaio live não conclui esse item.

A referência usou TCG padrão sem contagem de instruções. Para investigar timeouts em um host lento, é possível criar uma série **separada** com `--icount 2`. Essa opção mantém duas CPUs virtuais e serializa a execução delas em uma thread TCG por VM. Os timers seguem o relógio de instruções do convidado, que pode se afastar substancialmente do tempo real. O objetivo é evitar que o agendamento no host gere falsos timeouts durante a inicialização. Não usar essa configuração para medir desempenho, autonomia ou tempo real de boot.

```bash
./scripts/verify-boot.py "$iso" BIOS results/nova-serie/bios --icount 2 --keyboard
./scripts/verify-boot.py "$iso" UEFI results/nova-serie/uefi --icount 2
xorriso -osirrox on -indev "$iso" -extract /creeper/pkglist.x86_64.txt results/nova-serie/pkglist.txt
./scripts/report.py results/nova-serie >results/nova-serie/README.md
```
