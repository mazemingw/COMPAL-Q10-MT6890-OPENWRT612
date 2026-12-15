'use strict';
'require baseclass';
'require rpc';
var callRadio=rpc.declare({object:'q10',method:'radio',expect:{}});
function metric(v,u,a){return typeof v==='number'?(a?'≈ ':'')+v.toFixed(2).replace(/\.?0+$/,'')+' '+u:'未报告';}
function bar(v,min,max,good,okay,unit,approx){
 var valid=typeof v==='number',percent=valid?Math.max(0,Math.min(100,(v-min)*100/(max-min))):0;
 var color=!valid?'#777':v>=good?'#42b983':v>=okay?'#e6a23c':'#e35d6a';
 return E('div',{style:'display:flex;gap:12px;align-items:center;max-width:620px'},[
  E('div',{'role':'progressbar','aria-label':metric(v,unit,approx),'aria-valuemin':min,'aria-valuemax':max,'aria-valuenow':valid?v:min,style:'flex:1;min-width:24px;height:10px;background:rgba(128,128,128,.25);border-radius:5px;overflow:hidden'},[
   E('div',{style:'width:'+percent.toFixed(1)+'%;height:100%;background:'+color})]),
  E('span',{style:'min-width:85px;text-align:right;font-variant-numeric:tabular-nums'},metric(v,unit,approx))]);
}
return baseclass.extend({
 title:'蜂窝网络',load:function(){return L.resolveDefault(callRadio(),{});},
 render:function(r){
  var fields=[['运营商',r.operator||'等待注册'],['网络类型',r.technology||'未就绪'],['频段（PCI）',r.band_pci||'未报告'],['主载波频率',metric(r.frequency_mhz,'MHz')],
   ['RSSI',bar(r.rssi,-113,-51,-65,-85,'dBm',r.rssi_approx)],['RSRP',bar(r.rsrp,-140,-44,-85,-105,'dBm')],
   ['RSRQ',bar(r.rsrq,-30,0,-10,-16,'dB')],['SINR',bar(r.sinr,-23,40,20,0,'dB',r.sinr_approx)]];
  var q=r.qos||{};
  var qci=r.qci||(q.kind==='QCI'&&q.class),five=r.fiveqi||(q.kind==='5QI'&&q.class);
  fields.push(['QCI / 5QI',[qci?'QCI '+qci:'',five?'5QI '+five:''].filter(Boolean).join(' · ')||'未报告']);
  fields.push(['AMBR',q.ambr_dl_mbps!=null||q.ambr_ul_mbps!=null?'↓ '+(q.ambr_dl_mbps??'—')+' / ↑ '+(q.ambr_ul_mbps??'—')+' Mbps':'未报告']);
  var table=E('table',{'class':'table'});fields.forEach(function(f){table.appendChild(E('tr',{'class':'tr'},[E('td',{'class':'td left','width':'33%'},f[0]),E('td',{'class':'td left'},f[1])]));});
  return table;
 }
});
