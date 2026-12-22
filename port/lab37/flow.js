'use strict';
'require view';
'require fs';
'require poll';
'require form';
'require uci';

function describe(v){
 if (!v.active) return '当前未检测到软件流表';
 return v.flags ? '检测到外部硬件卸载配置，请切回软件卸载' : 'fw4 软件流表已建立';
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
  o.description='Lab37 使用基带直连收包，未编入 Q10 PPE。默认使用 fw4 软件卸载。可关闭卸载以排查延迟或使用 SQM。';
  o.cfgvalue=id=>uci.get('firewall',id,'flow_offloading')==='1'?'sw':'off';
  o.write=(id,val)=>{
   if(!['off','sw'].includes(val))throw new Error('此版本仅支持软件转发');
   if(uci.get('firewall','q10ppe'))uci.set('firewall','q10ppe','enabled','0');
   uci.set('firewall',id,'flow_offloading',val==='sw'?'1':'0');
   uci.set('firewall',id,'flow_offloading_hw','0');
  };
  const summary=E('p'),detail=E('p');
  const stats=E('div',{style:'display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px;margin:16px 0'});
  const counters=[
   ['跟踪连接','all'],['软件卸载连接','soft'],['fw4 硬件连接','hard'],
  ].map(([label,key])=>{
   const num=E('strong',{style:'display:block;font-size:1.55em;line-height:1.6'},['—']);
   stats.appendChild(E('div',{style:'border:1px solid #8885;border-radius:10px;padding:14px'},[label,num]));
   return [key,num];
  });
  const format=n=>Number.isFinite(n)&&n>=0?n.toLocaleString():'—';
  const update=async()=>{
   try{
    const res=await fs.exec('/usr/libexec/q10-flow',[]);
    if(res.code)throw Error(res.stderr);
    const v=JSON.parse(res.stdout);
    summary.textContent=describe(v);
    detail.textContent='流表接口　'+(v.devs||'—');
    counters.forEach(([key,num])=>{num.textContent=format(v[key])});
   }catch(e){summary.textContent='无法读取运行状态';detail.textContent='';counters.forEach(([,num])=>{num.textContent='—'})}
  };
  await update();poll.add(update,5);
  return E('div',{},[await m.render(),E('div',{class:'cbi-section'},[
   E('h3',{},['运行状态']),summary,stats,detail,
   E('p',{},'每 5 秒更新一次。流表已建立时，实际卸载连接数仍取决于流量和防火墙规则。')
  ])]);
 }
});
