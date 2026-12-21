#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "$(cat /etc/q10/features-version)" in P14|P15) ;; *) echo 'Require Q10 P14 or P15';exit 1;; esac
[ "$(uname -r)" = 6.12.118-q10-openwrt-product2 ] && [ -x /usr/bin/ttyd ] && [ -x /usr/bin/timeout ] || exit 1
sha256sum -c SHA256SUMS
sh -n q10-terminal
a=/etc/init.d/q10-terminal
b=/www/luci-static/resources/view/q10/terminal.js
[ -f "$a" ] && [ -f "$b" ] || exit 1
dir=/etc/q10/pre-http-terminal
mkdir -p "$dir"
if [ ! -f "$dir/q10-terminal" ];then
 cp -p "$a" "$dir/q10-terminal"
 cp -p "$b" "$dir/terminal.js"
 cp -p /etc/config/uhttpd "$dir/uhttpd"
fi
cp q10-terminal "$a.new"
chmod 755 "$a.new"
cp terminal.js "$b.new"
chmod 644 "$b.new"
mv "$b.new" "$b"
mv "$a.new" "$a"
uci set uhttpd.main.redirect_https=0
uci commit uhttpd
sync
echo 'Q10_TTYD_HTTP_OK - reopen LuCI via HTTP, refresh the page and click Start.'
/etc/init.d/uhttpd reload
