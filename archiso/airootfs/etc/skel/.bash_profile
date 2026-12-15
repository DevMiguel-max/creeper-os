# shellcheck source=.bashrc
[[ -r ~/.bashrc ]] && . ~/.bashrc
if [[ -z ${DISPLAY:-} && $(tty) == /dev/tty1 ]]; then
    startx -- :0 -nolisten tcp || echo "Falha no Xorg. Consulte ~/.local/share/xorg/Xorg.0.log"
fi
