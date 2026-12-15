#!/bin/sh
export XDG_CURRENT_DESKTOP=XFCE XDG_SESSION_TYPE=x11
export DESKTOP_SESSION=xfce
if [ -r /etc/X11/xinit/xinitrc.d/50-systemd-user.sh ]; then
    . /etc/X11/xinit/xinitrc.d/50-systemd-user.sh
fi
dbus-update-activation-environment --systemd DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP
xfsettingsd --daemon
xsetroot -solid '#102921' -cursor_name left_ptr
xwallpaper --zoom /usr/local/share/creeper/serra.png
xfce4-panel --disable-wm-check &
exec xfwm4 --compositor=off
