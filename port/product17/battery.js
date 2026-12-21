'use strict';
'require baseclass';
'require rpc';
var power=rpc.declare({object:'q10',method:'power',expect:{}});
return baseclass.extend({title:'电池',load:()=>L.resolveDefault(power(),{}),render(r){
 const t=E('table',{class:'table'});
 function row(k,v){t.appendChild(E('tr',{class:'tr'},[E('td',{class:'td left',width:'33%'},k),E('td',{class:'td left'},v)]))}
 if(!r.available){row('状态','等待电源数据');return t}
 const temp=n=>Number.isFinite(n)&&n>=-40?n.toFixed(1)+' ℃':'—';
 const ext=r.vbus_uv>0,V=r.voltage_v,U=r.vbus_uv/1e6,I=r.ibus_ua/1e6;
 const gauge=Number.isFinite(r.gauge_ua);
 const A=gauge?r.gauge_ua/1e6:ext&&r.ibat_ua>=0?r.ibat_ua/1e6:null;
 const board=A==null||r.adc_error===1?null:(ext?U*I:0)-V*A;
 row('电池电压 / 估算电量',V.toFixed(2)+' V · '+r.percent+'%');
 row('供电状态',ext&&r.bypass===1?'外部直供 · 暂停充电':r.charging?'充电中':r.status===4?'已充满':ext?'外部供电':'电池供电');
 row('电池侧',A==null||r.adc_error===1?'未检测到有效电流':(A<0?'放电 ':A>0?'充电 ':'')+Math.abs(A).toFixed(2)+' A · '+Math.abs(V*A).toFixed(2)+' W');
 if(ext)row('USB 输入',U.toFixed(2)+' V · '+(r.adc_error===1?'电流未测得':I.toFixed(2)+' A · '+(U*I).toFixed(2)+' W'));
 row('板端耗电（估算）',board!=null&&board>0?'约 '+board.toFixed(2)+' W'+(ext?'（含转换损耗）':''):'—');
 row('电池温度 / RT9467 结温',temp(r.temperature_c)+' / '+temp(r.charger_junction_decic/10));
 row('充电策略',E('a',{href:L.url('admin/system/q10-power')},r.policy_low_uv?'区间控制 · 调整':'正常充电 · 调整'));
 return t;
}});
