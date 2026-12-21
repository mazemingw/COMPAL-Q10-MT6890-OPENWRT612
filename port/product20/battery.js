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
 row('电池端电压 / 电量',V.toFixed(2)+' V · '+(r.percent_estimated?'约 ':'')+r.percent+'%');
 if(r.rest_uv>0)row('最近一次暂停充电复测',(r.rest_uv/1e6).toFixed(3)+' V');
 if(r.batadc_raw>0)row('MT6330 BATADC',(r.batadc_raw*5.4/32768).toFixed(3)+' V（供电轨参考）');
 row('供电状态',r.verifying?'暂停充电 · 复测电压':ext&&r.bypass===1?'外部直供 · 暂停充电':r.charging?'充电中':r.status===4?'已充满':ext?'外部供电':'电池供电');
 row('电池侧',A==null||r.adc_error===1?'未检测到有效电流':(A<0?'放电 ':A>0?'充电 ':'')+Math.abs(A).toFixed(2)+' A · '+Math.abs(V*A).toFixed(2)+' W');
 if(ext)row('USB 输入',U.toFixed(2)+' V · '+(r.adc_error===1?'电流未测得':I.toFixed(2)+' A · '+(U*I).toFixed(2)+' W'));
 if(ext&&r.source_type===3)row('端口检测','非标准 SDP · 未确认专用充电口');
 if(ext&&r.input_limited&&!r.bypass)row('输入状态','输入电流受限');
 row('板端耗电（估算）',board!=null&&board>0?'约 '+board.toFixed(2)+' W'+(ext?'（含转换损耗）':''):'—');
 row('电池温度 / RT9467 结温',temp(r.temperature_c)+' / '+temp(r.charger_junction_decic/10));
 row('充电策略',E('a',{href:L.url('admin/system/q10-power')},r.policy_direct?'优先直供 · 调整':r.policy_low_uv?'区间充电 · 调整':'普通充电 · 调整'));
 return t;
}});
