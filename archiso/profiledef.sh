#!/usr/bin/env bash
# shellcheck disable=SC2034
iso_name="creeper-os-m0"
iso_version="$(date -u --date="@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%Y.%m.%d)"
iso_label="CREEPER_${iso_version//./}"
iso_publisher="Creeper OS"
iso_application="Creeper OS | M0 XFCE live"
install_dir="creeper"
bootmodes=('bios.syslinux' 'uefi.grub')
pacman_conf="pacman.conf"
airootfs_image_type="erofs"
airootfs_image_tool_options=('-zlz4')
file_permissions=(
  ["/etc/shadow"]="0:0:400"
  ["/etc/gshadow"]="0:0:400"
  ["/etc/skel/.xinitrc"]="0:0:755"
  ["/usr/local/bin/creeper-measure"]="0:0:755"
  ["/usr/local/bin/smem"]="0:0:755"
)
