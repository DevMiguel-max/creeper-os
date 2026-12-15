# Identidade do Creeper OS

A saudação pública é **Welcome to Creeper OS**. O sistema preserva a indicação de compatibilidade com Arch para ferramentas que consultam `ID_LIKE`. Nomes técnicos de pacotes, licenças e créditos dos componentes upstream permanecem intactos.

| Onde aparece | Implementação |
|---|---|
| Mídia e nome da ISO | `archiso/profiledef.sh` define nome, volume, publicador e aplicativo |
| Boot BIOS | `syslinux/syslinux.cfg` mostra a saudação em texto e inicia diretamente desde M0.1. A imagem M0 original usa um menu verde |
| Boot UEFI | `grub/grub.cfg` seleciona o live com a saudação e o esquema verde |
| Inicialização do Linux | `/etc/os-release` define NAME, PRETTY_NAME, ID, cor ANSI e logotipo. O systemd compõe a própria mensagem de boas-vindas |
| Console e login | `/etc/issue`, `/etc/hostname` e `/etc/motd` |
| Área de trabalho | Papel de parede Serra, logotipo Cristal e painel inferior configurado pelo xfconf |
| Terminal | Título, saudação e prompt do Bash, cores do xfce4-terminal e fonte monoespaçada |
| Controles | Tema escuro, bordas quadradas e realces verdes no GTK 3. Decoração Xfwm4 com os três botões à direita |

Os elementos gráficos são originais. A paisagem foi construída em uma grade de 480 × 270 com camadas de montanhas, floresta, água, reflexos e luzes. A tipografia em pixels no alto da cena é parte do fundo. A marca no botão do menu usa um cristal facetado de 16 × 16. Não há janela de boas-vindas residente, download de fonte, arte de terceiros, logo oficial ou personagem.

O M1 inclui uma [janela GTK de boas-vindas](../results/M1/uefi/welcome.png) com o cristal, título, atalhos, três ações rápidas e botão verde para entrar no desktop. Ela é aberta uma vez por sessão live e se encerra antes da medição. Win+W abre novamente sem temporizador.

A variante LAB estende a marca às entradas do systemd-boot, à identificação do GRUB, ao instalador, ao menu de ferramentas e ao diálogo de primeiro login **Welcome to Creeper OS**. O diálogo encerra ao concluir a escolha. Essas extensões ainda não passaram pelos ensaios de boot do M0.

A paleta usa o fundo profundo `#091327`, o painel `#111f20`, a folhagem `#408d61`, o foco `#84ee9b` e a luz `#eaffbd`. Para atualizar as imagens a partir do código-fonte, executar `node scripts/art.mjs` e repetir os testes. Os PNGs do perfil ficam prontos para o mkarchiso. O Node não faz parte do live.

![Welcome to Creeper OS](../archiso/airootfs/usr/local/share/creeper/serra.png)
