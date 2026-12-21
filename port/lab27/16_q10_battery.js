'use strict';
'require baseclass';
'require rpc';
var power=rpc.declare({object:'q10',method:'power',expect:{},nobatch:true});
function snapshot(){
 return new Promise(resolve=>{
  const timer=setTimeout(()=>resolve({busy:true}),2500);
  L.resolveDefault(power(),{busy:true}).then(r=>{clearTimeout(timer);resolve(r);});
 });
}
return baseclass.extend({title:'电池',load:()=>snapshot(),render:function(r){
 if(!r||r.busy===true)return E('div',{},'供电状态暂不可用，稍后自动刷新');
 const t=E('table',{class:'table'});
 function row(k,v){t.appendChild(E('tr',{class:'tr'},[E('td',{class:'td left',width:'42%'},k),E('td',{class:'td left'},v)]));}
 const u=(v,d,n,s)=>Number.isFinite(v)?(v/d).toFixed(n)+' '+s:'—';
 const has=Number.isFinite(r.vbus_uv)&&r.vbus_uv>0;
 const pct=r.available&&Number.isFinite(r.percent)?(r.percent_estimated?'约 ':'')+r.percent+'%':'—';
 row('电池电量 / 电压',pct+' · '+u(r.voltage_v,1,2,'V'));
 row('充电电压 / 功率',has?u(r.vbus_uv,1e6,2,'V')+' · '+u(r.adc_error?NaN:r.vbus_uv*r.ibus_ua,1e12,2,'W'):(r.vbus_uv===0?'未接入':'—'));
 row('电池温度 / RT9467 结温',u(r.temperature_c,1,1,'℃')+' / '+u(r.charger_junction_decic,10,1,'℃'));
 return t;
}});
