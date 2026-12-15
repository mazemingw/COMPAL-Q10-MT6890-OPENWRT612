'use strict';
'require baseclass';
'require rpc';
var query=rpc.declare({object:'q10',method:'ports',expect:{}});
return baseclass.extend({
 title:_('Port status'),
 load:function(){return L.resolveDefault(query(),{});},
 render:function(r){
  var rows=[];
  function row(name,value){rows.push(E('tr',{class:'tr'},[
   E('td',{class:'td left',style:'width:34%'},[name]),E('td',{class:'td left',style:'white-space:normal;overflow-wrap:anywhere'},[value])
  ]));}
  var rate={'super-speed-plus':'USB 3.x · SuperSpeed+','super-speed':'USB 3 · 5 Gbps','high-speed':'USB 2 · 480 Mbps','full-speed':'12 Mbps'};
  var mode=(r.mode||'').toUpperCase();
  if(mode==='HOST')row('USB-C','主机模式 · 外接网卡');
  else if(!mode||mode==='OFFLINE')row('USB-C','暂未就绪');
  else row('USB-C · '+mode,(r.state==='configured'?'已连接':'未配置')+' · '+(rate[r.usb_speed]||'等待协商'));
  if(r.saved && r.saved!==r.mode)row('下次启动',r.saved.toUpperCase());
  (r.ports||[]).forEach(function(p){
   row(p.name+' · '+p.driver,(p.link==='1'?'已连接'+(+p.speed>0?' · '+p.speed+' Mbps':''):'网线未连接')+(+p.bus>0?' · USB '+p.bus+' Mbps':''));
  });
  if(mode==='HOST'&&!(r.ports||[]).length)row('有线 LAN','尚未检测到 USB 网卡');
  if(r.sw!=null)row('已卸载连接','软件 '+r.sw+' · 硬件 '+r.hw);
  return E('table',{class:'table'},rows);
 }
});
