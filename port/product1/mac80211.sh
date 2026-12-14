#!/bin/sh
# Q10 NXP fullmac: retain firmware-created AP interfaces and let netifd own them.
. /lib/netifd/netifd-wireless.sh
init_wireless_driver "$@"
drv_mac80211_init_device_config() { config_add_string phy dev_ifname country; }
drv_mac80211_init_iface_config() { config_add_string ifname; config_add_boolean isolate; }
drv_mac80211_init_vlan_config() { :; }
drv_mac80211_init_station_config() { :; }
drv_mac80211_cleanup() { :; }
q10_stop_owned_ap() {
 # The current ucode netifd has PROCESS_ADD, but no legacy PROCESS_KILL_ALL.
 # Signal only this radio's hostapd, matched by executable and exact config arg.
 local proc pid n executable config_path="/var/run/q10-$interface.conf"
 executable=$(readlink -f /usr/sbin/hostapd)
 for proc in /proc/[0-9]*;do
  [ "$(cat "$proc/comm" 2>/dev/null)" = hostapd ] || continue
  [ "$(readlink -f "$proc/exe" 2>/dev/null)" = "$executable" ] || continue
  tr '\000' '\n' <"$proc/cmdline" 2>/dev/null | grep -Fxq "$config_path" || continue
  pid=${proc##*/};kill -TERM "$pid" 2>/dev/null || continue
  n=0
  while kill -0 "$pid" 2>/dev/null;do
   n=$((n+1));[ "$n" -le 10 ] || return 1;sleep 1
  done
 done
}
q10_vif() {
 local section="$1" ssid key encryption isolate
 json_select config;json_get_vars ssid key encryption isolate;json_select ..
 [ "${#ssid}" -le 32 ] && [ -n "$ssid" ] || return 1
 printf '%s%s' "$ssid" "$key" | LC_ALL=C grep -q '[[:cntrl:]]' && return 1
 case "$encryption" in
  psk2|psk2+ccmp|psk2+aes) [ "${#key}" -ge 8 ] && [ "${#key}" -le 63 ] || return 1;;
  none) ;;
  *) wireless_setup_failed UNSUPPORTED_ENCRYPTION; return 1;;
 esac
 {
  printf 'interface=%s\ndriver=nl80211\nctrl_interface=/var/run/q10-hostapd-%s\nssid=%s\ncountry_code=%s\nieee80211d=1\nhw_mode=%s\nchannel=%s\nwmm_enabled=1\nieee80211n=1\n' "$dev_ifname" "$interface" "$ssid" "$country" "$hw_mode" "$channel"
  [ -n "$network_bridge" ] && printf 'bridge=%s\n' "$network_bridge"
  [ "$isolate" = 1 ] && echo ap_isolate=1
  case "$htmode" in *40|*80)
   if [ "$band" = 2g ];then
    [ "$channel" -le 7 ] && echo 'ht_capab=[HT40+][SHORT-GI-20][SHORT-GI-40]' || echo 'ht_capab=[HT40-][SHORT-GI-20][SHORT-GI-40]'
   else
    case "$channel" in 36|44|52|60|149|157) echo 'ht_capab=[HT40+][SHORT-GI-20][SHORT-GI-40]';; *) echo 'ht_capab=[HT40-][SHORT-GI-20][SHORT-GI-40]';;esac
   fi;;
   *) echo 'ht_capab=[SHORT-GI-20]';;
  esac
  if [ "$band" = 5g ];then
   echo ieee80211ac=1
   echo 'vht_capab=[SHORT-GI-80]'
   case "$htmode" in *80)
    case "$channel" in 36|40|44|48) center=42;;52|56|60|64) center=58;;149|153|157|161) center=155;; *) return 1;;esac
    echo vht_oper_chwidth=1;echo "vht_oper_centr_freq_seg0_idx=$center";;
    *) echo vht_oper_chwidth=0;;
   esac
   case "$channel" in 52|56|60|64) echo ieee80211h=1;;esac
   case "$htmode" in HE*) echo ieee80211ax=1;[ -n "$center" ] && { echo he_oper_chwidth=1;echo "he_oper_centr_freq_seg0_idx=$center"; };;esac
  fi
  case "$encryption" in psk2*) printf 'wpa=2\nwpa_key_mgmt=WPA-PSK\nrsn_pairwise=CCMP\nwpa_passphrase=%s\n' "$key";;esac
 } >"$config"
 ip link set "$dev_ifname" up
 hostapd -B -P "$pidfile" -f "$logfile" "$config" || return 1
 wireless_add_vif "$section" "$dev_ifname"
 wireless_add_process "$(cat "$pidfile")" /usr/sbin/hostapd 1
}
drv_mac80211_setup() {
 local phy dev_ifname country band channel htmode hw_mode config pidfile logfile center
 json_select config;json_get_vars phy dev_ifname country band channel htmode;json_select ..
 country=${country:-CN};case "$country" in CN) ;; *) wireless_setup_failed COUNTRY_NOT_CONFIGURED;return 1;;esac
 case "$dev_ifname" in uap0) band=5g;hw_mode=a;;muap0) band=2g;hw_mode=g;; *) wireless_setup_failed UNKNOWN_Q10_INTERFACE;return 1;;esac
 case "$channel" in auto|0|'') [ "$band" = 5g ] && channel=149 || channel=1;;esac
 case "$channel" in *[!0-9]*|'') return 1;;esac
 local n=0
 while ! mkdir /var/lock/q10-wifi-driver 2>/dev/null;do n=$((n+1));[ "$n" -lt 15 ] || return 1;sleep 1;done
 q10-wifi-driver-up >/tmp/q10-wifi-driver.log 2>&1;local result=$?
 rmdir /var/lock/q10-wifi-driver
 [ "$result" = 0 ] || { wireless_setup_failed DRIVER_START_FAILED;return 1; }
 iw reg reload 2>/dev/null || true;iw reg set "$country"
 case "$dev_ifname" in uap0) ip link set "$dev_ifname" address 02:6c:c1:3e:cb:4d;;muap0) ip link set "$dev_ifname" address 02:6c:c1:3e:cb:4f;;esac
 config=/var/run/q10-$interface.conf;pidfile=/var/run/q10-$interface.pid;logfile=/tmp/q10-$interface.log
 q10_stop_owned_ap || { wireless_setup_failed OLD_AP_NOT_STOPPED;return 1; }
 umask 077
 wireless_set_data "phy=$phy" "dev_ifname=$dev_ifname"
 q10_ap_failed=0
 for_each_interface ap q10_start_vif
 [ "$q10_ap_failed" = 0 ] || { wireless_setup_failed AP_START_FAILED;return 1; }
 wireless_set_up
}
q10_start_vif() { q10_vif "$@" || q10_ap_failed=1; }
drv_mac80211_teardown() { q10_stop_owned_ap; }
add_driver mac80211
