'use strict';
'require view';
'require fs';
'require poll';
'require form';
'require uci';
return view.extend({
 load(){return uci.load('firewall')},
 async render(){
 const shortcut=E('a',{href:L.url('admin/system/q10-ppe')},['打开 PPE 诊断与限时测试 →']);
 const summary=E('p'),devs=E('p'),ppe=E('p');
 const stats=E('div',{style:'display:grid;grid-template-columns:repeat(auto-fit,minmax(132px,1fr));gap:12px;margin:16px 0'});
 const numbers=['跟踪连接','软件卸载','硬件卸载'].map(label=>{
 const n=E('strong',{style:'display:block;font-size:1.65em;line-height:1.6'},['—']);
 stats.append(E('div',{style:'border:1px solid #8885;border-radius:10px;padding:14px'},[label,n]));return n;
 });
 const d=uci.sections('firewall','defaults')[0];
 if(!d)throw new Error('找不到防火墙默认设置');
 const m=new form.Map('firewall','流量加速','修改后保存并应用。硬件模式会由防火墙检查支持情况，代理、限速和流量统计可能受卸载影响。');
 const s=m.section(form.NamedSection,d['.name'],'defaults','转发模式');
 const o=s.option(form.ListValue,'q10mode','流量卸载');
 o.value('off','关闭');o.value('sw','软件流量卸载');o.value('hw','尝试硬件卸载，无法启用时回退软件');
 o.cfgvalue=id=>uci.get('firewall',id,'flow_offloading')!='1'?'off':uci.get('firewall',id,'flow_offloading_hw')=='1'?'hw':'sw';
 o.write=(id,val)=>{uci.set('firewall',id,'flow_offloading',val=='off'?'0':'1');uci.set('firewall',id,'flow_offloading_hw',val=='hw'?'1':'0')};
 const update=async()=>{
 try{
 const res=await fs.exec('/usr/libexec/q10-flow',[]);if(res.code)throw new Error(res.stderr);
 const v=JSON.parse(res.stdout);
 [v.all,v.soft,v.hard].forEach((x,i)=>numbers[i].textContent=x<0?'—':x.toLocaleString());
 summary.textContent=!v.active?'未检测到 fw4 流表':v.flags?'流表已请求硬件卸载':'软件流表已建立';
 devs.textContent='流表接口　'+(v.devs||'—');
 ppe.textContent='这里统计 fw4 流量卸载。Lab25 的基带 PPE 绑定与硬件回包请查看「PPE 诊断」。';
 }catch(e){summary.textContent='无法读取运行状态';devs.textContent=ppe.textContent='';numbers.forEach(n=>n.textContent='—')}
 };
 await update();poll.add(update,5);
 return E('div',{},[shortcut,await m.render(),E('div',{class:'cbi-section'},[E('h3',{},['运行状态']),summary,stats,devs,ppe,
 E('p',{},['每 5 秒更新。数字来自连接跟踪表，表示当前连接数。测试时请在接入设备上持续下载，访问后台不会产生转发流量。'])])]);
 }
});
