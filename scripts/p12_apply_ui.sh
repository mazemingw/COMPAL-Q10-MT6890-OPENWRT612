set -eu
cd /
stage=/tmp/q12-ui
test "$(jsonfilter -i /etc/q10-build.json -e @.stage)" = PRODUCT11
(cd "$stage" && sha256sum -c live.sha256 >/dev/null)
backup=/etc/q10/ui-before-p12-$(date +%s)
mkdir -m700 "$backup"
while read -r hash path; do
 if [ -f "$path" ];then echo "$path";else echo "$path" >>"$backup/added";fi
done <"$stage/live.sha256" >"$backup/files"
tar -cf "$backup/original.tar" -T "$backup/files"
tar -tf "$backup/original.tar" >/dev/null
echo "$backup"
tar -xf "$stage/live.tar"
sha256sum -c "$stage/live.sha256" >/dev/null || { tar -xf "$backup/original.tar";exit 1; }
cp "$stage/live.sha256" "$backup/applied.sha256"
/etc/init.d/rpcd reload
sleep 2
if ! ubus -v list q10 | grep -q '"ports"';then /etc/init.d/rpcd restart;sleep 2;fi
ubus call q10 ports
ubus call q10 call_status | jsonfilter -e @.active
lua /usr/lib/q10/q10-radio.lua --collect >"$stage/radio.json"
jsonfilter -i "$stage/radio.json" -e @.qos
cp "$stage/radio.json" /tmp/q10/radio.json
cat /sys/class/udc/*/current_speed
