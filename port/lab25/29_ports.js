'use strict';
'require baseclass';
'require rpc';
var query=rpc.declare({object:'q10',method:'ports',expect:{},nobatch:true});
function snapshot(){
 return new Promise(resolve=>{
  const timer=setTimeout(()=>resolve({busy:true}),2500);
  L.resolveDefault(query(),{busy:true}).then(r=>{clearTimeout(timer);resolve(r);});
 });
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
  if(r.sw!=null)row('已卸载连接','软件 '+r.sw+' · 硬件 '+r.hw);
  return E('table',{class:'table'},rows);
 }
});
