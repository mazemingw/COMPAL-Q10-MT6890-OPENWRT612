const assert=require('node:assert/strict'),fs=require('node:fs');
const code=fs.readFileSync(__dirname+'/flow.js','utf8');
const data={def:{flow_offloading:'1',flow_offloading_hw:'0'}};
const uci={load:()=>Promise.resolve(),sections:()=>[{'.name':'def'}],get:(c,id,k)=>k?data[id]?.[k]:data[id],
 add:(c,t,id)=>{assert.equal(t,'q10_ppe');assert(!data[id]);data[id]={};return id},
 set:(c,id,k,v)=>{assert.equal(c,'firewall');data[id][k]=v}};
const options=[],opt={value:v=>options.push(v)};
class Map {section(){return {option:()=>opt}} async render(){return E('form')}}
const E=(tag,attr={},list=[])=>({tag,attr,list,appendChild(x){list.push(x)},get textContent(){return [].concat(list).map(x=>x.textContent||x).join(' ')},set textContent(s){list.splice(0,list.length,s)}});
let tick,reply={mode:'active',lab:37,active:1,binding_enabled:1,paused:0,bind_transitions:145};
const view=new Function('view','fs','poll','form','uci','E','L',code)({extend:x=>x},{exec:async path=>{assert.equal(path,'/usr/libexec/q10-flow');return {code:0,stdout:JSON.stringify(reply)}}},{add:f=>tick=f},{Map},uci,E,{url:x=>x});
(async()=>{
 await view.load();const page=await view.render();
 assert.equal(opt.cfgvalue('def'),'sw');assert.deepEqual(options,['off','sw']);
 assert.throws(()=>opt.write('def','ppe'));assert.throws(()=>opt.write('def','hw'));
 data.q10ppe={enabled:'1'};data.def.flow_offloading_hw='1';
 for(const val of ['off','sw']){
  opt.write('def',val);assert.equal(opt.cfgvalue('def'),val);
  assert.equal(data.q10ppe.enabled,'0');assert.equal(data.def.flow_offloading_hw,'0');
 }
 reply={active:1,flags:0};await tick();assert.match(page.textContent,/软件流表已建立/);
 reply.flags=1;await tick();assert.match(page.textContent,/外部硬件/);
 reply.active=0;await tick();assert.match(page.textContent,/未检测到/);
 console.log('Lab38 software/off and fallback display OK');
})().catch(e=>{console.error(e);process.exitCode=1})
