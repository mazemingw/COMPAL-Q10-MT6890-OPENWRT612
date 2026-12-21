const assert=require('node:assert/strict'),fs=require('node:fs');
const text=fs.readFileSync(__dirname+'/29_ports.js','utf8');
let queue=[],calls=0;
const v=new Function('rpc','baseclass','E','_',text)({declare:()=>async()=>{calls++;return queue.shift()}},{extend:x=>x},(tag,a,c)=>Array.isArray(c)?c.join(' '):c,x=>x);
const valid={mode:'rndis',state:'configured',sw:4,hw:0,ppe_bound:'42',ppe_queued:'982',ppe_mode:'active',ppe_binding_enabled:'1',ppe_paused:'0',ppe_hard_drop:'0'};
(async()=>{
 queue=[{busy:true},valid];
 const t=v.render(await v.load());assert.equal(calls,2);
 for(const s of ['已连接','软件卸载 4','原生硬件卸载 0','累计绑定 42','已启用','累计入队 982'])assert.ok(t.includes(s));
 queue=[{busy:true},{busy:true},{busy:true}];
 assert.match(v.render(await v.load()),/暂显上次结果/);
 const time=Date.now;Date.now=()=>time()+15000;
 assert.match(v.render(await v.load()),/状态暂不可用/);
 Date.now=time;
 queue=[{...valid,ppe_hard_drop:'1',ppe_mode:'driver'}];
 assert.match(v.render(await v.load()),/驱动保护/);
 console.log('PASS: busy retry, bounded stale display, fw4/PPE split, driver lock');
})().catch(e=>{console.error(e);process.exitCode=1});
