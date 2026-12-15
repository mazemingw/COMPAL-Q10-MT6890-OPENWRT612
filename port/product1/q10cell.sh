#!/bin/sh
[ -n "$INCLUDE_ONLY" ] || { . /lib/functions.sh;. ../netifd-proto.sh;init_proto "$@"; }
proto_q10cell_init_config() {
 no_device=1;available=1
 proto_config_add_string apn username password
 proto_config_add_int auth iptype simauto
 proto_config_add_defaults
}
proto_q10cell_setup() {
 local interface="$1" simauto picked apn username password auth iptype ifname addr mask mtu cid result nw n=0
 json_get_vars apn username password auth iptype simauto
 case "$apn" in ''|*[!a-zA-Z0-9._-]*) proto_notify_error "$interface" INVALID_APN;proto_block_restart "$interface";return 1;;esac
 auth=${auth:-0};iptype=${iptype:-3}
 case "$auth:$iptype" in [0-3]:[1-3]) ;; *) proto_notify_error "$interface" INVALID_PDP_OPTIONS;return 1;;esac
 while [ "$(cat /sys/kernel/ccci/boot 2>/dev/null | cut -c5)" != 4 ];do n=$((n+1));[ "$n" -le 90 ] || { proto_notify_error "$interface" MODEM_NOT_READY;return 1; };sleep 2;done
 q10-cell-cli --cei_init_ril_db >/dev/null 2>&1 || true
 if [ "$simauto" = 1 ];then
  for retry in 1 2 3; do
   picked=$(q10-sim-apn)
   [ -n "$picked" ] && break
   sleep 1
  done
  if [ -n "$picked" ];then apn=$picked;username=;password=;auth=0;fi
 fi
 q10-cell-cli --check_ia "$apn" 21 "$iptype" "$iptype" "$username" "$password" "$auth" >/dev/null
 q10-cell-cli --nw_radio_state_set 1 >/dev/null
 # Restore IMS capabilities before activating Internet, so asynchronous
 # IMS initialization cannot race the new PDP context.
 if [ -x /usr/sbin/q10-ims-up ];then /usr/sbin/q10-ims-up >/tmp/q10/ims.log 2>&1 || logger -t q10 'IMS preparation failed; continuing Internet setup';fi
 n=0
 while :;do
  nw=$(q10-cell-cli --check_nw_status)
  case "$nw" in *MIPC_NW_REGISTER_STATE_HOME*|*MIPC_NW_REGISTER_STATE_ROAMING*) break;;esac
  n=$((n+1));[ "$n" -le 40 ] || { proto_notify_error "$interface" NOT_REGISTERED;return 1; };sleep 3
 done
 json_init;json_add_string apn "$apn";json_add_int ip_type "$iptype";json_add_int roaming_type "$iptype";json_add_int auth_type "$auth";json_add_string user "$username";json_add_string password "$password";json_add_int mtu 1500;json_add_int mode 1;json_add_string interface wan;json_add_string nw_status MIPC_NW_REGISTER_STATE_HOME
 mkdir -p /tmp/q10
 q10-cell-cli --data_call_act "$(json_dump)" >/tmp/q10/data-call.json || { proto_notify_error "$interface" DIAL_FAILED;return 1; }
 json_load "$(cat /tmp/q10/data-call.json)";json_get_vars ifname v4_addr v4_mask v4_mtu cid result
 [ "$result" = 0 ] || { proto_notify_error "$interface" DATA_CALL_REJECTED;return 1; }
 case "$ifname" in ccmni[0-9]|ccmni1[0-9]|ccmni20) ;; *) return 1;;esac
 ip link set "$ifname" mtu "${v4_mtu:-1500}" up
 echo 2 >"/proc/sys/net/ipv6/conf/$ifname/accept_ra"
 # The modem supplies the PDP link-local address; use it for IPv6 RS/SLAAC.
 local v6_addr
 json_get_var v6_addr v6_addr
 case "$v6_addr" in fe80:*) ip -6 addr replace "$v6_addr/64" dev "$ifname";;esac
 proto_init_update "$ifname" 1
 if [ -n "$v4_addr" ] && [ "$v4_addr" != 0.0.0.0 ];then
  proto_add_ipv4_address "$v4_addr" "$v4_mask"
  proto_add_ipv4_route 0.0.0.0 0
 fi
 local dns1 dns2
 dns1=$(jsonfilter -i /tmp/q10/data-call.json -e '@.v4_dns1');dns2=$(jsonfilter -i /tmp/q10/data-call.json -e '@.v4_dns2')
 [ -n "$dns1" ] && proto_add_dns_server "$dns1";[ -n "$dns2" ] && proto_add_dns_server "$dns2"
 proto_add_data;json_add_int cid "$cid";json_add_string apn "$apn";proto_close_data
 proto_send_update "$interface"
 echo ready >/tmp/q10/state
}
proto_q10cell_teardown() {
 local interface="$1" cid
 cid=$(jsonfilter -i /tmp/q10/data-call.json -e '@.cid' 2>/dev/null)
 case "$cid" in ''|*[!0-9]*) ;; *) q10-cell-cli --data_call_deact "$cid" >/tmp/q10/redial.log 2>&1 || true;;esac
 rm -f /tmp/q10/data-call.json /tmp/q10/radio.json /tmp/q10/phone.json
 proto_init_update '*' 0;proto_send_update "$interface"
}
[ -n "$INCLUDE_ONLY" ] || add_protocol q10cell
