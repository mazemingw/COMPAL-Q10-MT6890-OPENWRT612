'use strict';
'require view';
'require rpc';
'require poll';
'require form';
'require uci';

const messages={
 modem:'检测到基带异常，已暂停 PPE，请用 FW4 复测',
 proxy:'OpenClash 已开启，暂停新增 PPE 绑定，已有连接需等关闭或老化',
 flow_stall:'已有连接持续重复确认，暂停新绑定约 30 秒后重试',
 wait_stall:'多条连接等待超时且未见硬件回包，约 30 秒后重试',
 warmup:'等待基带流量就绪',link:'等待蜂窝网络和局域网就绪',starting:'正在启动 PPE',
 driver:'驱动异常，已停止新增硬件绑定',no_rx:'绑定后未见硬件回包，30 至 60 秒后自动重试',stalled:'多次未见硬件回包，已回退软件，约 120 秒后自动重试',
 crash:'检测到上次内核异常，本次启动暂停 PPE',missing:'未检测到 Lab44 驱动',
 retry:'驱动暂未就绪，正在重试',firewall:'软件流表未就绪，PPE 已暂停',
 stopped:'PPE 管理服务已停止',cooldown:'暂用软件卸载，冷却后自动检查并恢复'
};
function describe(v){
 const sw=!v.active?'软件流表未建立':v.flags?'fw4 已请求原生硬件卸载':'软件流量卸载可用';
 if(v.lab===44 && v.binding_enabled && !v.paused && !v.hard_drop && v.mode==='active')
  return 'PPE 已启用 · 其他连接可用软件卸载';
 if(v.mode==='disabled')return v.active?sw:'流量卸载已关闭';
 if(v.hard_drop)return '驱动异常，已停止新增硬件绑定 · '+sw;
 return (messages[v.mode]||'等待 PPE 状态更新')+' · '+sw;
}
return view.extend({
 load(){return uci.load('firewall')},
 async render(){
  const d=uci.sections('firewall','defaults')[0];
  if(!d)throw new Error('找不到防火墙默认设置');
  const m=new form.Map('firewall','流量加速','选择模式后保存并应用。卸载可能影响代理、限速和流量统计。');
  const s=m.section(form.NamedSection,d['.name'],'defaults','转发模式');
  const o=s.option(form.ListValue,'q10mode','流量卸载');
  o.value('off','关闭');
  o.value('sw','软件流量卸载');
  o.value('ppe','Q10 PPE 硬件加速（自动回退软件）');
  o.description='Lab44 测试 Wi-Fi、USB 数据线和 RTL8156 的 TCP / UDP 下行，支持 IPv4 源地址转换和原生 IPv6。上行仍由系统转发。启用 OpenClash 时暂停新绑定，旧连接需关闭或等候老化。';
  o.cfgvalue=id=>uci.get('firewall',id,'flow_offloading')!=='1'?'off':
    uci.get('firewall','q10ppe','enabled')==='1'?'ppe':'sw';
  o.write=(id,val)=>{
   if(!['off','sw','ppe'].includes(val))throw new Error('未知的加速模式');
   const sid=uci.get('firewall','q10ppe')?'q10ppe':uci.add('firewall','q10_ppe','q10ppe');
   uci.set('firewall',sid,'enabled',val==='ppe'?'1':'0');
   uci.set('firewall',id,'flow_offloading',val==='off'?'0':'1');
   uci.set('firewall',id,'flow_offloading_hw','0');
  };
  const summary=E('p'),detail=E('p');
  const stats=E('div',{style:'display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px;margin:16px 0'});
  const counters=[
   ['跟踪连接','all'],['软件卸载连接','soft'],['fw4 硬件连接','hard'],
   ['PPE 累计绑定','bind_transitions'],['USB 累计绑定','usb_bound'],['Wi-Fi 累计绑定','wifi_bound'],
   ['外接网卡绑定','ext_bound'],['UDP 绑定','udp_bound'],['IPv6 绑定','v6_bound'],
   ['外接网卡入队','ext_queued'],['UDP 入队','udp_queued'],['IPv6 入队','v6_queued'],
   ['UDP 延长观察','udp_grace'],['UDP 回包间断','udp_gaps'],['TCP 重试次数','tcp_retry'],['TCP 重新绑定','tcp_rebound'],['重试后转软件','retry_sw'],
   ['上行优先转软件','up_sw'],['EDMA 收包','edma_rx'],['尾包入队','tail_queued'],['EDMA 丢弃','edma_drops'],
   ['PPE 下行 MiB','ppe_ip_bytes'],['尾包 ACK 入队','tail_ack_ok'],['超出旧窗口入队','tail_extended'],
   ['连接停滞事件','flow_stalls'],['临时拒收','soft_drop'],['进入冷却次数','recoveries_started'],['锁定错误','hard_drop']
  ].map(([label,key])=>{
   const num=E('strong',{style:'display:block;font-size:1.55em;line-height:1.6'},['—']);
   stats.appendChild(E('div',{style:'border:1px solid #8885;border-radius:10px;padding:14px'},[label,num]));
   return [key,num];
  });
  const format=n=>Number.isFinite(n)&&n>=0?n.toLocaleString():'—';
  const read=rpc.declare({object:'q10',method:'flow_summary',expect:{}});
  let busy=false;
  const update=async()=>{
   if(busy || (typeof document!=='undefined' && document.hidden))return;
   busy=true;
   try{
    const v=await read();
    if(!Number.isFinite(v.active))throw Error('状态暂不可用');
    summary.textContent=describe(v);
    detail.textContent='策略 '+format(v.profile)+'　·　TCP / UDP 老化 '+format(v.tcp_age)+' / '+format(v.udp_age)+' 秒　·　流表接口　'+(v.devs||'—')+'　·　建表等待超时 '+format(v.wait_timeout)+'　·　冲突转软件 '+format(v.sw_conflict);
    counters.forEach(([key,num])=>{num.textContent=key==='ppe_ip_bytes'&&Number.isFinite(v[key])?(v[key]/1048576).toFixed(2):format(v[key])});
   }catch(e){summary.textContent='暂无法读取，保留上次数据'}finally{busy=false}
  };
  await update();poll.add(update,5);
  return E('div',{},[await m.render(),E('div',{class:'cbi-section'},[
   E('h3',{},['运行状态']),summary,stats,detail,
   E('p',{},['每 5 秒更新。PPE 计数从开机起累计，fw4 计数显示当前连接。协议和接口统计可重叠。蜂窝流量已包含 PPE 下行。暂停新增绑定后，旧连接仍可能走硬件。']),
   E('a',{href:L.url('admin/system/q10-ppe')},['查看 PPE 诊断与导出记录 →'])
  ])]);
 }
});
