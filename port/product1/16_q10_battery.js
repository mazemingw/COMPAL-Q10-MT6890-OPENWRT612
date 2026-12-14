'use strict';
'require baseclass';
'require rpc';
var power=rpc.declare({object:'q10',method:'power',expect:{}});
return baseclass.extend({title:'电池',load:function(){return L.resolveDefault(power(),{});},render:function(r){
 var t=E('table',{'class':'table'});function row(k,v){t.appendChild(E('tr',{'class':'tr'},[E('td',{'class':'td left','width':'33%'},k),E('td',{'class':'td left'},v)]));}
 if(!r.available){row('状态','等待充电 IC 数据（需要包含传感器驱动的内核）');return t;}
 row('电池电压 / 估算电量',r.voltage_v.toFixed(2)+' V · '+r.percent+'%（电压估算）');
 row('状态',r.charging?'充电中':r.status===4?'已充满':r.status===2?'电池供电':'未充电');
 row('电池侧功率',r.charging?r.voltage_v.toFixed(2)+' V · '+r.battery_current_a.toFixed(2)+' A · '+r.battery_power_w.toFixed(2)+' W':'放电电流未采样');
 if(r.charging)row('PMIC 充电输入',r.input_voltage_v.toFixed(2)+' V · '+r.input_current_a.toFixed(2)+' A · '+r.input_power_w.toFixed(2)+' W');
 row('电池温度',typeof r.temperature_c==='number'?r.temperature_c.toFixed(1)+' ℃':r.temperature_note||'未报告');
 return E('div',{},[t,E('p',{'class':'description'},'电压估算电量会受负载压降和充电状态影响；充电芯片结温不作为电池温度。')]);
}});
