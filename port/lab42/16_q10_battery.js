'use strict';
'require baseclass';
'require q10summary as summary';
const snapshot=summary.reader('battery_summary');
return baseclass.extend({title:'电池',load:()=>snapshot(),render:function(r){
 if(!r||r.busy===true)return E('div',{},'供电状态暂不可用，稍后自动刷新');
 const t=E('table',{class:'table'});
 function row(k,v){t.appendChild(E('tr',{class:'tr'},[E('td',{class:'td left',width:'42%'},k),E('td',{class:'td left'},v)]));}
 const u=(v,d,n,s)=>Number.isFinite(v)?(v/d).toFixed(n)+' '+s:'—';
 const has=Number.isFinite(r.vbus_uv)&&r.vbus_uv>0;
 const pct=r.available&&Number.isFinite(r.percent)?(r.percent_estimated?'约 ':'')+r.percent+'%':'—';
 if(r.cv_fault===1)row('充电告警','恒压校验失败，请断开外部电源');
 row('电池电量 / 电压',r.board_mode===1?'无电池 · 单板供电':pct+' · '+u(r.voltage_v,1,2,'V'));
 row('充电电压 / 功率',has?u(r.vbus_uv,1e6,2,'V')+' · '+u(r.adc_error?NaN:r.vbus_uv*r.ibus_ua,1e12,2,'W'):(r.vbus_uv===0?'未接入':'—'));
 row('电池温度 / RT9467 结温',u(r.temperature_c,1,1,'℃')+' / '+u(r.charger_junction_decic,10,1,'℃'));
 if(r.available&&r.time_label&&r.time_text)row(r.time_label,r.time_text);
 if(r.stale)row('状态更新','上次采样于 '+r.age+' 秒前');
 return t;
}});
