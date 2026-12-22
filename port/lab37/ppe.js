'use strict';
'require view';
'require rpc';
'require poll';
'require q10layout as q';
const get=rpc.declare({object:'q10',method:'ppe_sample',expect:{}});
function delta(a,b,k){
 return a && b.t>a.t && b.t-a.t<16 && a.dev===b.dev &&
 Number.isFinite(a[k]) && b[k]>=a[k] ? b[k]-a[k] : null;
}
function label(x){return x==null?'—':String(x);}
function reason(code){
 return ['无','收尾控制包','连接尚未同步','收尾超时','尾包超过额度','表项已释放','发送失败或内存不足','连接或路径不符','其他校验异常','UDP 零校验和','UDP 长度异常','TCP 已关闭','TCP 已关闭且跟踪已释放'][code]||'—';
}
function locked(b) {
 return b.errno || b.med_rejected || b.nonhost || b.bid_mismatch || b.hard_drop ||
  (b.edma_drops || 0) > (b.soft_drop || 0);
}
function classify(b,quiet){
 if(!b.ppe)return '未检测到 PPE 接口，仅记录接口流量。';
 if(locked(b))return '新增绑定已锁定，请先导出诊断记录。';
 if(b.cooldown>0)return '暂时回退软件，距重试约 '+b.cooldown+' 秒。';
 if(b.up===0)return '蜂窝接口未连接，请检查数据呼叫结果。';
 if(b.stage<2)return '正在等待 MED 就绪。';
 if(quiet>=20)return '连续 '+Math.round(quiet)+' 秒有上行、未见蜂窝下行和 MED 增量。请核对下载是否仍在进行。';
 if(b.paused && b.binding_enabled)return '已暂停新增绑定，已有流可能仍在。';
 if(b.edma_rx>0 && b.bind_transitions>0 && b.lan_queued>0)return '已观察到硬件回包和网桥入队，请核对客户端收包。';
 if(b.binding_enabled)return b.paused?'已暂停新增绑定，已有流可能仍在。':'已启用 PPE，请结合实际下载和回包计数判断。';
 return '普通转发 · 硬件绑定关闭';
}
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){
  let records=[],prev=null,quiet=0;
  const link=E('a',{href:L.url('admin/network/q10-flow')},['前往网络 → 流量加速设置 PPE']);
  const title=E('strong',{},['读取中…']), hint=q.note('每 5 秒采样一次'), body=E('div'), recent=E('div',{style:'overflow-x:auto'});
  const save=q.btn('导出记录',()=>{
   const url=URL.createObjectURL(new Blob([JSON.stringify({format:'q10-ppe-20',samples:records},null,1)],{type:'application/json'}));
   const link=document.createElement('a');link.href=url;link.download='Q10-PPE-'+Date.now()+'.json';document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
  },true);
  save.disabled=true;
  const line=(k,v)=>E('div',{style:'display:flex;justify-content:space-between;gap:16px;padding:9px 0;border-bottom:1px solid var(--q-line);flex-wrap:wrap'},[E('span',{},[k]),E('strong',{},[v])]);
  function remember(r){records.push(r);if(records.length>360)records.shift();save.disabled=false;}
  async function tick(){
   try{
    const b=await get();
    if(!Number.isFinite(b.t))throw Error('采样失败');
    const rx=delta(prev,b,'cell_rx_bytes'),tx=delta(prev,b,'cell_tx_bytes'),med=delta(prev,b,'med_consumed');
    quiet=tx>0 && rx===0 && med===0 && b.up===1 ? quiet+b.t-prev.t : 0;
    const fields=(...keys)=>keys.map(k=>label(b[k])).join(' / ');
    const rat=({7:'LTE',10:'LTE',11:'NR SA',12:'NR',13:'NR NSA'})[b.act]||'—';
    const dt=prev?b.t-prev.t:0;
    const speed=n=>n==null?'—':(n*8/dt/1e6).toFixed(2);
    const version=b.lab?'PPE Lab'+b.lab:b.ppe?'PPE':'P20';
    title.textContent=version+'  ·  '+classify(b,quiet);
    const usb=delta(prev,b,'usb_tx_bytes'),wifi=delta(prev,b,'wifi_tx_bytes');
    remember(Object.assign({at:new Date().toISOString(),med_delta:med,rx_delta:rx,tx_delta:tx},b));prev=b;
    hint.textContent='开机 '+Math.floor(b.t)+' 秒 · 已记录 '+records.length+' 次 · 最近 '+new Date().toLocaleTimeString();
    const rows=[
     ['蜂窝接口',label(b.dev)+' · '+(b.up===1?'已连接':b.up===0?'未连接':'未知')],
     ['基带状态 / 最近拨号结果',fields('md','result')],
     ['无线制式 / SINR / 缓存秒数',rat+' / '+label(b.sinr)+' dB / '+label(b.radio_age)],
     ['下行 / 上行  Mbps',speed(rx)+' / '+speed(tx)],
     ['USB / Wi-Fi 发送 Mbps',speed(usb)+' / '+speed(wifi)],
     ['USB 发送错误 / 丢弃',fields('usb_tx_errors','usb_tx_dropped')]];
    if(b.ppe) rows.push(
     ['阶段 / 错误码 / 双表',fields('stage','errno','tables')],
     ['MED 累计 / 本次增量',fields('med_consumed')+' / '+label(med)],
     ['拒绝 / 非 HOST / BID 错配',fields('med_rejected','nonhost','bid_mismatch')],
     ['MDMA 提交 / 完成 · FDMA 完成',fields('mdma_ctx','mdma_done')+' · '+fields('fdma_done')],
     ['HOST 写 / 读 · PIT NAT 写 / 读',fields('wr','rd')+' · '+fields('pit_wr','pit_rd')],
     ['已调整 TCP 窗口检查的连接数',fields('ct_synced')],
     ['绑定 / EDMA 接收 / 丢弃',fields('bind_transitions','edma_rx','edma_drops')],
     ['发现 FIN 表项 / 延迟包入队 / 表项失效丢弃',fields('fin_seen','tail_queued','stale_drop')],
     ['已有连接停滞事件',label(b.flow_stalls)],
     ['临时拒收 / 锁定错误 / 等待秒数',fields('soft_drop','hard_drop','cooldown')],
     ['USB 标记 / 绑定 / 入队',fields('usb_tagged','usb_bound','usb_queued')],
     ['Wi-Fi 标记 / 绑定 / 入队',fields('wifi_tagged','wifi_bound','wifi_queued')],
     ['基带达标 / 已标记 / 网桥见到标记',fields('rx_rate','rx_tag','bridge_seen')],
     ['聚合或超长 / 标记失败',fields('large','tag_failed')],
     ['策略 / TCP 老化秒数 / UDP 老化秒数',fields('profile','tcp_age','udp_age')],
     ['UDP 延长观察 / 疑似回包间断',fields('udp_grace','udp_gaps')],
     ['TCP 重试 / 重新绑定 / 重试后转软件',fields('tcp_retry','tcp_rebound','retry_sw')],
     ['外接网卡标记 / 绑定 / 入队',fields('ext_tagged','ext_bound','ext_queued')],
     ['UDP 绑定 / 入队',fields('udp_bound','udp_queued')],
     ['原生 IPv6 绑定 / 入队',fields('v6_bound','v6_queued')],
     ['非 443 TCP 绑定 / 入队',fields('non443_bound','non443_queued')],
     ['等待超时 / 取消 / 表项失效 / 活跃时回退',fields('wait_timeout','wait_cancel','bound_lost','established_return')],
     ['上行观察包 / 大流量优先转软件次数',fields('up_seen','up_sw')],
     ['TCP 检查次数 / 未找到连接 / 连接不符',fields('tcp_checks','ct_lookup','ct_tuple')],
     ['尝试建表 / 驱动拒绝 / 表项状态变化',fields('attempted','bind_reject','state_miss')],
     ['网桥达标 / 符合条件 / 地址未确认',fields('rate_hits','eligible','peer_fail')]);
    if(b.lab===37 && (b.edma_drops || b.tail_queued))rows.push(
     ['最近一次尾包或丢包',b.last_late?'延迟包入队':'拒收'],
     ['硬件表项 / 连接状态 / TCP 标志',(['无效','未绑定','已绑定','FIN'][b.last_foe]||'未知')+' / '+(b.last_tcp===255?'未知':label(b.last_tcp))+' / '+(b.last_tcp===255?'未知':label(b.last_flags))],
     ['原因码 / 来源端口 / 包长',fields('last_crsn','last_sp','last_len')],
     ['队列 / 描述符 / 表项编号',fields('last_ring','last_idx','last_key')]);
    if(b.lab===37)rows.push(['UDP 拒收 · 零校验和 / 长度异常',fields('udp_zero_reject','udp_length_reject')],
     ['TCP 关闭后丢弃 / 跟踪释放后丢弃',fields('tcp_closed_drop','tcp_drain_drop')],
     ['收尾控制包 / 未同步 / 超时 / 超额',fields('tail_control','tail_unsynced','tail_expired','tail_limit')],
     ['发送异常 / 进入冷却次数',fields('tx_pressure','recoveries_started')],
     ['首次拒收原因',reason(b.first_code)],['首次路径 / 包长 / 表项 / 剩余额度',fields('first_path','first_len','first_key','first_remaining')],
     ['最近拒收原因',reason(b.drop_code)],['最近路径 / 包长 / 表项 / 剩余额度',fields('drop_path','drop_len','drop_key','drop_remaining')]);
    if(b.lab===37)rows.unshift(['允许新增绑定',b.binding_enabled&&!b.paused?'是':'否'],['等待建表 / 回退软件 / 冲突',fields('sw_wait','sw_return','sw_conflict')]);
    if(b.lab>=6)rows.push(['SSR0 PIT 写 / 读',fields('ssr0_wr','ssr0_rd')],['SSR1 写 / 读',fields('ssr1_wr','ssr1_rd')],['BAT 写 / 读',fields('bat_wr','bat_rd')]);
    body.replaceChildren(...rows.map(a=>line(...a)));
    recent.replaceChildren(...records.slice(-6).reverse().map(r=>line(r.at.slice(11,19)+' UTC',r.gap?'管理连接中断':'MED +'+label(r.med_delta)+'  ·  RX '+label(r.rx_delta)+' B')));
   }catch(e){prev=null;quiet=0;remember({at:new Date().toISOString(),gap:true});title.textContent='未取到数据，等待重连';hint.textContent='下方保留上次成功读数。可先导出已有记录。';}
  }
  poll.add(tick,5);
  return q.page('PPE 诊断',[
   q.panel('采样状态',[title,hint,link,q.note('此页只采样，不改变加速设置。保留最近 360 次记录，离开前可导出。')],save),
   q.panel('实时计数',[body]),
   q.panel('最近采样',[recent,q.note('每 5 秒采样一次。入队不等于客户端收包成功，测试文件请同时核对哈希。')])
  ]);
 }
});
