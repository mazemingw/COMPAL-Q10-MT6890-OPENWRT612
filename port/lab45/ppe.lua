-- Lab45. No writable controls, addresses, subscriber IDs or raw modem output.
local json=require('luci.jsonc')
local function read(path)
 local f=io.open(path,'r')
 if not f then return '' end
 local s=f:read(16384) or '';f:close();return s
end
local function decode(s)
 local ok,v=pcall(json.parse,s)
 if ok and type(v)=='table' then return v end
 return {}
end
local function query(cmd)
 local f=io.popen(cmd)
 if not f then return {} end
 local v=decode(f:read(32768) or '');f:close();return v
end
local function stats(r,dev,prefix)
 for _,k in ipairs({'rx_bytes','tx_bytes','rx_errors','tx_errors','rx_dropped','tx_dropped'}) do
  r[prefix..k]=tonumber(read('/sys/class/net/'..dev..'/statistics/'..k))
 end
end
local r={t=tonumber(read('/proc/uptime'):match('^([%d.]+)'))}
r.md=tonumber(read('/sys/kernel/ccci/boot'):match('md1:(%d+)'))
r.ppe=0
local function fields(path,names)
 local text=read(path)
 for k in names:gmatch('%S+') do
  r[k]=tonumber((' '..text):match('%s'..k..'=([%-]?%d+)'))
 end
 return text
end
local status=fields('/proc/q10_ppe_status',[[lab ppe_ip_bytes usb_ip_bytes wifi_ip_bytes ext_ip_bytes ppe_l2_bytes v6_ip_bytes udp_ip_bytes ct_ip_bytes tail_ack_ok tail_data_ok tail_extended tail_ack_expired tail_data_expired repeat_seq repeat_ack probe_reject probe_state probe_policy probe_tuple bind_changed bind_recheck bind_no_wait profile tcp_age udp_age udp_grace udp_zero_reject udp_length_reject tcp_closed_drop tcp_drain_drop cooldown_tx cooldown_burst udp_gaps tcp_retry tcp_rebound retry_sw ext_tagged ext_bound ext_queued udp_bound udp_queued v6_bound v6_queued up_seen up_sw tcp_checks non443_bound non443_queued wait_timeout wait_cancel bound_lost established_return flow_stalls sw_wait sw_return sw_conflict rx_rate rx_tag bridge_seen large tag_failed tls_checks ct_lookup ct_tuple skipped ct_miss state_miss stage errno med_ready usb_ifindex bridge_ifindex wifi_bound usb_bound wifi_tagged wifi_queued lan_queued peer_fail lan_tagged binding_enabled paused med_consumed med_rejected nonhost bid_mismatch usb_tagged rate_hits eligible attempted bind_reject bind_transitions ct_synced fin_seen tail_queued stale_drop soft_drop hard_drop cooldown tail_control tail_unsynced tail_expired tail_limit tx_pressure recoveries_started first_code first_key first_len first_path first_foe first_tcp first_flags first_remaining drop_code drop_key drop_len drop_path drop_foe drop_tcp drop_flags drop_remaining last_foe last_tcp last_flags last_crsn last_sp last_ring last_idx last_len last_key last_path last_late edma_rx usb_queued edma_drops bad_meta bad_foe bad_output mdma_ctx mdma_done fdma_done pit_rd pit_wr rd wr]])
if r.stage then r.ppe=1 end
r.tables=status:match('tables=(%d+/%d+)')
if (r.lab==6 or r.lab==45) and (r.stage or 0)>=2 and r.med_ready==1 then
 fields('/proc/q10_ppe_snapshot','ssr0_wr ssr0_rd ssr0_tx_wr ssr0_tx_rd ssr1_wr ssr1_rd bat_wr bat_rd pit2 pit3 ul2 ul23')
end
local net=query('ifstatus cellular 2>/dev/null')
local call=decode(read('/tmp/q10/data-call.json'))
r.result=tonumber(call.result)
if type(net.up)=='boolean' then r.up=net.up and 1 or 0 end
local dev=net.l3_device or call.ifname
if type(dev)=='string' and dev:match('^ccmni%d%d?$') and #dev<=7 then
 r.dev=dev;stats(r,dev,'cell_')
end
stats(r,'usb0','usb_')
stats(r,'uap0','ap5_')
stats(r,'muap0','ap2_')
if r.ap5_tx_bytes or r.ap2_tx_bytes then
 r.wifi_tx_bytes=(r.ap5_tx_bytes or 0)+(r.ap2_tx_bytes or 0)
end
r.flow=tonumber((read('/etc/config/firewall'):match("option%s+flow_offloading%s+['\"]?([01])") or '0'))
local radio=query('/usr/sbin/q10-radio-status 2>/dev/null')
r.act=tonumber(radio.act);r.sinr=tonumber(radio.sinr);r.rsrp=tonumber(radio.rsrp)
if tonumber(radio.sampled_at) then r.radio_age=os.time()-tonumber(radio.sampled_at) end
print(json.stringify(r))
