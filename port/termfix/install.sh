#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS >/dev/null
v=$(uname -r)
case "$v" in 6.12.118-q10-openwrt-nvmex-P19|6.12.118-q10-openwrt-nvmex-P20) ;; *) echo "Requires Q10 P19 or P20";exit 1;; esac
res=/www/luci-static/resources
view=$res/view/q10/terminal.js
[ -f "$view" ] && [ -x /bin/ash ] && [ -c /dev/ptmx ]
grep -q ' /dev/pts devpts ' /proc/mounts || exit 1
backup=/etc/q10/terminal-before-fix
mkdir -p "$backup" "$res/q10-term"
[ -f "$backup/terminal.js" ] || cp -p "$view" "$backup/terminal.js"
replace(){
 cp "$1" "$2.new.$$"
 chmod "$3" "$2.new.$$"
 mv -f "$2.new.$$" "$2"
}
replace q10-pty /usr/libexec/q10-pty 700
replace q10-pty-admin.json /usr/share/rpcd/acl.d/q10-pty-admin.json 644
replace q10term /usr/libexec/rpcd/q10term 700
for f in q10-term/*;do replace "$f" "$res/$f" 644;done
replace terminal.js "$view" 644
if [ -x /etc/init.d/q10-terminal ]; then /etc/init.d/q10-terminal stop 2>/dev/null || true;fi
/etc/init.d/rpcd reload
sleep 1
ubus list q10term | grep -qx q10term
echo "Q10 terminal updated. Refresh LuCI."
