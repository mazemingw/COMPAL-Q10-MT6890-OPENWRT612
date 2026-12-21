'use strict';
'require baseclass';
'require rpc';
var query=rpc.declare({object:'q10',method:'ports',expect:{},nobatch:true});
let lastPort=null,lastAt=0;
async function snapshot(){
 const deadline=Date.now()+2450;
 for(let retry=0; retry<3 && Date.now()<deadline;retry++){
  let timer, result;
  try {
   result=await Promise.race([
    query(),new Promise(resolve=>{timer=setTimeout(()=>resolve(null),Math.max(1,deadline-Date.now()));})
   ]);
  } catch(e){ result=null; } finally { clearTimeout(timer); }
  if(result&&!result.busy && result.mode){
   lastPort=result; lastAt=Date.now(); return result;
  }
  if(!result||retry===2||Date.now()+300>=deadline)break;
  await new Promise(done=>setTimeout(done,280));
 }
 if(lastPort && Date.now()-lastAt<=12000)
  return Object.assign({},lastPort,{stale:true});
 return {busy:true};
}
function count(n){
 return n!=null && Number.isFinite(+n) ? Number(n).toLocaleString() : '—';
}
function status(r){
 if(+r.ppe_hard_drop>0 || r.ppe_mode==='driver')return '驱动保护 · 停止新增绑定';
 if(r.ppe_mode==='active' && +r.ppe_binding_enabled===1 && +r.ppe_paused===0)return '已启用';
 return ({disabled:'未启用',warmup:'等待基带流量',link:'等待网络就绪',proxy:'代理模式 · 已暂停',starting:'正在启动',firewall:'等待软件流表',cooldown:'冷却中',crash:'上次启动异常'})[r.ppe_mode] || '暂停新增绑定';
}
return baseclass.extend({
 title:_('Port status'),
 load:function(){return snapshot();},
 render:function(r){
 if(!r||r.busy===true)return E('div',{},'USB状态暂不可用，稍后自动刷新');
  var rows=[];
  function row(name,value){rows.push(E('tr',{class:'tr'},[
   E('td',{class:'td left',style:'width:34%'},[name]),E('td',{class:'td left',style:'white-space:normal;overflow-wrap:anywhere'},[value])
  ]));}
  var rate={'super-speed-plus':'USB 3.x · SuperSpeed+','super-speed':'USB 3 · 5 Gbps','high-speed':'USB 2 · 480 Mbps','full-speed':'12 Mbps'};
  var mode=(r.mode||'').toUpperCase();
  if(mode==='HOST')row('USB-C','主机模式 · USB 总线就绪');
  else if(!mode||mode==='OFFLINE')row('USB-C','暂未就绪');
  else row('USB-C · '+mode,(r.state==='configured'?'已连接':'未配置')+' · '+(rate[r.usb_speed]||'等待协商'));
  if(r.saved && r.saved!==r.mode)row('下次启动',r.saved.toUpperCase());
  if(r.host_boot){
   row('Type-C','CC '+(r.cc||'—')+' · 状态 '+(r.attached||'—')+(+r.vbus>0?' · 输入 '+(+r.vbus/1e6).toFixed(2)+' V':''));
   var otgNames={'host-failed':'USB 主机切换失败','waiting':'等待网卡','disabled':'未启用','sink':'已接电源，禁止输出','cc-error':'Type-C 检测异常','accessory':'附件模式','input-or-busy':'外部供电或充电协商中','shutdown-error':'关闭异常，请立即拔线','config-error':'配置失败','enable-error':'升压失败','i2c-error':'通信异常','role-changed':'接口状态改变','on':'升压已启用','boost-off':'升压已关闭，请拔下网卡检查'};
   row('OTG 反向供电',otgNames[r.otg_state]||r.otg_state||'等待驱动');
   (r.devices||[]).forEach(function(d){row('USB '+d.id,(d.drivers||[]).join(' / ')||'尚未绑定接口驱动');});
  }
  (r.ports||[]).forEach(function(p){
   row(p.name+' · '+p.driver,(p.bridge==='br-lan'?'已加入 LAN':p.bridge||'未桥接')+' · '+(p.link==='1'?'已连接'+(+p.speed>0?' · '+p.speed+' Mbps':''):'网线未连接')+(+p.bus>0?' · USB '+p.bus+' Mbps':''));
  });
  if(mode==='HOST'&&!(r.ports||[]).length)row('有线 LAN','尚未检测到 USB 网卡');
  if(r.wifi5)row('5 GHz 发射功率',r.wifi5);
  if(r.wifi2)row('2.4 GHz 发射功率',r.wifi2);
  if(r.sw!=null)row('fw4 当前连接','软件卸载 '+count(r.sw)+' · 原生硬件卸载 '+count(r.hw));
  if(r.ppe_mode){
   row('Q10 PPE',status(r)+' · 累计绑定 '+count(r.ppe_bound));
   row('PPE 硬件回包','累计入队 '+count(r.ppe_queued)+' · 丢弃 '+count(r.ppe_edma_drops));
   row('PPE 分接口入队','USB '+count(r.ppe_usb_queued)+' · Wi-Fi '+count(r.ppe_wifi_queued)+' · 外接网卡 '+count(r.ppe_ext_queued));
  }
  if(r.stale)row('状态更新','读取中，暂显上次结果');
  return E('table',{class:'table'},rows);
 }
});
