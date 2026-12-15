[[ $- == *i* ]] || return
PS1='\[\e[1;32m\]▰ \u@creeper-os\[\e[0m\] \[\e[36m\]\w\[\e[0m\] \$ '
if [[ -n ${DISPLAY:-} && ${TERM:-dumb} != dumb ]]; then
    printf '\033]0;Creeper OS  ·  Terminal\007\n\033[1;32m  ▄▀▄  Welcome to Creeper OS\033[0m\n'
    printf '  Live XFCE  ·  sessão temporária\n\n'
fi
