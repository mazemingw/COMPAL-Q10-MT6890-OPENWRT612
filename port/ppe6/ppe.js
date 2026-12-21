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
function classify(b,quiet){
 if(!b.ppe)return '未检测到 PPE 接口，仅记录蜂窝与 USB。';
 if(b.errno || b.med_rejected || b.nonhost || b.bid_mismatch || b.edma_drops)return '存在错误或累计丢弃，请导出记录对照。';
 if(b.up===0)return '蜂窝接口未连接，请检查数据呼叫结果。';
 if(b.stage<2)return '正在等待 MED 就绪。';
 if(quiet>=20)return '连续 '+Math.round(quiet)+' 秒有上行、未见蜂窝下行和 MED 增量。请核对下载是否仍在进行。';
 if(b.binding_enabled)return b.paused?'已暂停新增绑定，已有流可能仍在。':'已启用实验绑定，请结合实际下载和回包计数判断。';
 return '普通转发 · 硬件绑定关闭';
}
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){
  let records=[],prev=null,quiet=0;
  const title=E('strong',{},['读取中…']), hint=q.note('每 5 秒采样一次'), body=E('div'), recent=E('div',{style:'overflow-x:auto'});
  const save=q.btn('导出记录',()=>{
   const url=URL.createObjectURL(new Blob([JSON.stringify({format:'q10-ppe-6',samples:records},null,1)],{type:'application/json'}));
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
    remember(Object.assign({at:new Date().toISOString(),med_delta:med,rx_delta:rx,tx_delta:tx},b));prev=b;
    hint.textContent='开机 '+Math.floor(b.t)+' 秒 · 已记录 '+records.length+' 次 · 最近 '+new Date().toLocaleTimeString();
    const rows=[
     ['蜂窝接口',label(b.dev)+' · '+(b.up===1?'已连接':b.up===0?'未连接':'未知')],
     ['基带状态 / 最近拨号结果',fields('md','result')],
     ['无线制式 / SINR / 缓存秒数',rat+' / '+label(b.sinr)+' dB / '+label(b.radio_age)],
     ['下行 / 上行  Mbps',speed(rx)+' / '+speed(tx)],
     ['USB 发送错误 / 丢弃',fields('usb_tx_errors','usb_tx_dropped')]];
    if(b.ppe) rows.push(
     ['阶段 / 错误码 / 双表',fields('stage','errno','tables')],
     ['MED 累计 / 本次增量',fields('med_consumed')+' / '+label(med)],
     ['拒绝 / 非 HOST / BID 错配',fields('med_rejected','nonhost','bid_mismatch')],
     ['MDMA 提交 / 完成 · FDMA 完成',fields('mdma_ctx','mdma_done')+' · '+fields('fdma_done')],
     ['HOST 写 / 读 · PIT NAT 写 / 读',fields('wr','rd')+' · '+fields('pit_wr','pit_rd')],
     ['绑定 / EDMA 接收 / USB 入队 / 丢弃',fields('bind_transitions','edma_rx','usb_queued','edma_drops')]);
    if(b.lab===6)rows.push(['SSR0 PIT 写 / 读',fields('ssr0_wr','ssr0_rd')],['SSR1 写 / 读',fields('ssr1_wr','ssr1_rd')],['BAT 写 / 读',fields('bat_wr','bat_rd')]);
    body.replaceChildren(...rows.map(a=>line(...a)));
    recent.replaceChildren(...records.slice(-6).reverse().map(r=>line(r.at.slice(11,19)+' UTC',r.gap?'管理连接中断':'MED +'+label(r.med_delta)+'  ·  RX '+label(r.rx_delta)+' B')));
   }catch(e){prev=null;quiet=0;remember({at:new Date().toISOString(),gap:true});title.textContent='未取到数据，等待重连';hint.textContent='下方保留上次成功读数。可先导出已有记录。';}
  }
  poll.add(tick,5);
  return q.page('PPE 诊断',[q.panel('采样状态',[title,hint,q.note('请保持此页在前台，另行持续下载至少 5 分钟。最多保留 360 次采样，离开前请导出。此页不会开启绑定或重拨。')],save),q.panel('实时计数',[body]),q.panel('最近采样',[recent,q.note('横线表示暂无读数。空闲时计数不增长属正常现象。仅 Lab6 内核提供 SSR 和 BAT 快照。')])]);
 }
});
