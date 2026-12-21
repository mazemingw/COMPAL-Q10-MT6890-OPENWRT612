RAMFS_COPY_BIN="/usr/libexec/q10-image sha256sum sync mkdir mount umount tar"
platform_check_image() {
 [ "$1" = /tmp/q10-update/image.ubi ] && [ -f /tmp/q10-update/approved ] || return 74
 local stamp
 stamp=$(/usr/libexec/q10-image verify) || return 74
 [ "${stamp#* }" = "$(cat /tmp/q10-update/approved)" ] || return 74
}
platform_do_upgrade() {
 [ "$1" = /tmp/q10-update/image.ubi ] || return 1
 /usr/libexec/q10-image write || return $?
 mkdir -p /newroot || return 90
 mount -t ubifs ubi0:rootfs /newroot || return 90
 [ -x /newroot/sbin/init ] && [ -s /newroot/lib/q10/q10-cell-common.tar.gz ] || return 90
 if [ -s /tmp/q10-update/config.tgz ]; then
  tar xzf /tmp/q10-update/config.tgz -C /newroot || return 90
 fi
 sync
 umount /newroot || return 90
 echo Q10_UPGRADE_COMPLETE >/dev/console
}
