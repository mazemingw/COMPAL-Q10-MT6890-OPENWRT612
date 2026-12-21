'use strict';
'require view';
'require rpc';
'require poll';
'require q10layout as q';
const start=rpc.declare({object:'q10',method:'ppe_start',expect:{}});
const pause=rpc.declare({object:'q10',method:'ppe_pause',expect:{}});
const get=rpc.declare({object:'q10',method:'ppe_sample',expect:{}});
function delta(a,b,k){
 return a && b.t>a.t && b.t-a.t<16 && a.dev===b.dev &&
 Number.isFinite(a[k]) && b[k]>=a[k] ? b[k]-a[k] : null;
}
function label(x){return x==null?'—':String(x);}
function locked(b) {
 return b.errno || b.med_rejected || b.nonhost || b.bid_mismatch || b.hard_drop ||
  (b.edma_drops || 0) > (b.soft_drop || 0);
}
function classify(b,quiet){
 if(!b.ppe)return '未检测到 PPE 接口，仅记录接口流量。';
 if(locked(b))return '新增绑定已锁定，请先导出诊断记录。';
 if(b.cooldown>0)return '尾包拒收，暂停新增绑定约 '+b.cooldown+' 秒。';
 if(b.soft_drop>0)return '已拒收 '+b.soft_drop+' 个收尾包，请核对客户端文件。';
 if(b.up===0)return '蜂窝接口未连接，请检查数据呼叫结果。';
 if(b.stage<2)return '正在等待 MED 就绪。';
 if(quiet>=20)return '连续 '+Math.round(quiet)+' 秒有上行、未见蜂窝下行和 MED 增量。请核对下载是否仍在进行。';
 if(b.edma_rx>0 && b.bind_transitions>0 && b.lan_queued>0)return '已观察到硬件回包和网桥入队，请核对客户端收包。';
 if(b.binding_enabled)return b.paused?'已暂停新增绑定，已有流可能仍在。':'已启用实验绑定，请结合实际下载和回包计数判断。';
 return '普通转发 · 硬件绑定关闭';
}
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){
  let records=[],prev=null,quiet=0,busy=false;
  const message=q.note('等待内核状态…');
  const arm=q.btn('开始 90 秒测试',()=>command(true),true),stop=q.btn('暂停新增绑定',()=>command(false));
  arm.disabled=stop.disabled=true;
  async function command(on){
   if(busy)return;
   if(on && !window.confirm('仅限测试设备。可能发生断网或重启。本次允许局域网内最多 4 条 IPv4 HTTPS 下行连接建立实验绑定。90 秒后停止新增绑定，已有流可能继续。继续吗？'))return;
   busy=true;arm.disabled=stop.disabled=true;
   try{
    const result=await (on?start():pause());
    message.textContent=result.ok?(on?'已提交，请等待阶段 4 和倒计时。':'已请求暂停，已有连接可能持续至老化。'):
     ({software:'请先在网络 → 流量加速关闭流量卸载并保存应用。',kernel:'需要 Lab28 内核。',state:'请先让设备联网，检查 MED 状态。',driver:'驱动未就绪或已有异常，请先导出记录。'})[result.reason]||'操作未生效，请查看计数。';
   }catch(e){message.textContent='请求未确认，请核对权限和实际状态。';}
   finally{busy=false;}
  }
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
    arm.disabled=busy||b.lab!==28||b.up!==1||b.med_ready!==1||b.med_consumed<1000||!!locked(b)||b.cooldown>0||!(b.stage===2||b.stage===4&&b.paused===1&&b.binding_enabled===1);
    stop.disabled=busy||b.lab!==28||!b.binding_enabled||!!b.paused;
    if(!busy && message.textContent==='等待内核状态…')message.textContent=b.lab===28?'先正常下载，MED 达到 1000 后可以测试。':'内核不匹配，请用 Lab28 双槽生成器升级。';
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
     ['临时拒收 / 锁定错误 / 等待秒数',fields('soft_drop','hard_drop','cooldown')],
     ['USB 标记 / 绑定 / 入队',fields('usb_tagged','usb_bound','usb_queued')],
     ['Wi-Fi 标记 / 绑定 / 入队',fields('wifi_tagged','wifi_bound','wifi_queued')],
     ['基带达标 / 已标记 / 网桥见到标记',fields('rx_rate','rx_tag','bridge_seen')],
     ['聚合或超长 / 标记失败',fields('large','tag_failed')],
     ['HTTPS 检查次数 / 未找到连接 / 连接不符',fields('tls_checks','ct_lookup','ct_tuple')],
     ['尝试建表 / 驱动拒绝 / 表项状态变化',fields('attempted','bind_reject','state_miss')],
     ['网桥达标 / 符合条件 / 地址未确认',fields('rate_hits','eligible','peer_fail')]);
    if(b.lab===28 && (b.edma_drops || b.tail_queued))rows.push(
     ['最近一次尾包或丢包',b.last_late?'延迟包入队':'拒收'],
     ['硬件表项 / 连接状态 / TCP 标志',(['无效','未绑定','已绑定','FIN'][b.last_foe]||'未知')+' / '+(b.last_tcp===255?'未知':label(b.last_tcp))+' / '+(b.last_tcp===255?'未知':label(b.last_flags))],
     ['原因码 / 来源端口 / 包长',fields('last_crsn','last_sp','last_len')],
     ['队列 / 描述符 / 表项编号',fields('last_ring','last_idx','last_key')]);
    if(b.lab===28)rows.unshift(['本轮已绑定',label(b.window)+' / 4'],['允许新增绑定',b.binding_enabled&&!b.paused?label(b.remaining)+' 秒':'关闭']);
    if(b.lab>=6)rows.push(['SSR0 PIT 写 / 读',fields('ssr0_wr','ssr0_rd')],['SSR1 写 / 读',fields('ssr1_wr','ssr1_rd')],['BAT 写 / 读',fields('bat_wr','bat_rd')]);
    body.replaceChildren(...rows.map(a=>line(...a)));
    recent.replaceChildren(...records.slice(-6).reverse().map(r=>line(r.at.slice(11,19)+' UTC',r.gap?'管理连接中断':'MED +'+label(r.med_delta)+'  ·  RX '+label(r.rx_delta)+' B')));
   }catch(e){prev=null;quiet=0;remember({at:new Date().toISOString(),gap:true});title.textContent='未取到数据，等待重连';hint.textContent='下方保留上次成功读数。可先导出已有记录。';}
  }
  poll.add(tick,5);
  return q.page('PPE 诊断',[q.panel('采样状态',[title,hint,q.note('请保持此页在前台。USB 和 Wi-Fi 分开测试。最多保留 360 次采样，离开前请导出。采样不会自动开启绑定。')],save),q.panel('USB 与 Wi-Fi · 下行实验',[q.tools([arm,stop]),message,q.note('先到「网络 → 流量加速」关闭流量卸载。点击开始后，在连接 Q10 的电脑上用 IPv4 HTTPS 持续下载。每轮最多新增 4 条，90 秒后暂停新增绑定。已有流可持续到老化，重启可清除。结束后恢复原设置。'),q.note('入队按网桥查询的目的接口统计，不代表客户端已收到。请同时核对测试文件。')]),q.panel('实时计数',[body]),q.panel('最近采样',[recent,q.note('横线表示暂无读数。空闲时计数不增长属正常现象。Lab6 及以上内核提供 SSR 和 BAT 快照。')])]);
 }
});
