const assert=require('node:assert/strict'),fs=require('node:fs');
const code=fs.readFileSync(__dirname+'/flow.js','utf8');
const data={def:{flow_offloading:'1',flow_offloading_hw:'0'}};
const uci={load:()=>Promise.resolve(),sections:()=>[{'.name':'def'}],get:(c,id,k)=>k?data[id]?.[k]:data[id],
 add:(c,t,id)=>{assert.equal(t,'q10_ppe');assert(!data[id]);data[id]={};return id},
 set:(c,id,k,v)=>{assert.equal(c,'firewall');data[id][k]=v}};
const options=[],opt={value:v=>options.push(v)};
class Map {section(){return {option:()=>opt}} async render(){return E('form')}}
const E=(tag,attr={},list=[])=>({tag,attr,list,appendChild(x){list.push(x)},get textContent(){return [].concat(list).map(x=>x.textContent||x).join(' ')},set textContent(s){list.splice(0,list.length,s)}});
let tick,reply={mode:'active',lab:43,ppe_ip_bytes:1572864,active:1,binding_enabled:1,paused:0,bind_transitions:145};
const view=new Function('view','fs','poll','form','uci','E','L',code)({extend:x=>x},{exec:async path=>{assert.equal(path,'/usr/libexec/q10-flow');return {code:0,stdout:JSON.stringify(reply)}}},{add:f=>tick=f},{Map},uci,E,{url:x=>x});
(async()=>{
 await view.load();const page=await view.render();
 assert.equal(opt.cfgvalue('def'),'sw');assert.deepEqual(options,['off','sw','ppe']);
 assert.match(page.textContent,/PPE 已启用/);assert.match(page.textContent,/1\.50/);
 opt.write('def','ppe');assert.equal(opt.cfgvalue('def'),'ppe');
 assert.equal(data.q10ppe.enabled,'1');assert.equal(data.def.flow_offloading_hw,'0');
 assert.equal(data.def.flow_offloading,'1');
 assert.throws(()=>opt.write('def','hw'));
 data.q10ppe={enabled:'1'};data.def.flow_offloading_hw='1';
 for(const val of ['off','sw']){
  opt.write('def',val);assert.equal(opt.cfgvalue('def'),val);
  assert.equal(data.q10ppe.enabled,'0');assert.equal(data.def.flow_offloading_hw,'0');
 }
 reply={active:1,flags:0,mode:'disabled'};await tick();assert.match(page.textContent,/软件流量卸载可用/);
 reply.flags=1;await tick();assert.match(page.textContent,/原生硬件卸载/);
 reply.active=0;await tick();assert.match(page.textContent,/流量卸载已关闭/);
 console.log('Lab43 PPE/software/off and fallback display OK');
})().catch(e=>{console.error(e);process.exitCode=1})
