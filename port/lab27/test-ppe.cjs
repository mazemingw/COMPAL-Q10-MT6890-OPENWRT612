const fs = require('fs'), assert = require('node:assert/strict');
const root = require('path').resolve(__dirname, '../../out/lab27');
const code = fs.readFileSync(root + '/ppe.js','utf8');
assert.equal(code, fs.readFileSync(__dirname+'/ppe.js','utf8'));
const E = (tag,attr={},list=[]) => ({tag,list,replaceChildren(...items){this.list=items}});
const q={page:(_,xs)=>xs,panel:(_,xs,save)=>({xs,save}),note:textContent=>({textContent}),btn:label=>({label}),tools:xs=>xs};
let tick, reply={t:1,lab:27,stage:2,up:1,ppe:true,med_ready:1,med_consumed:1000,ct_synced:0};
const view = new Function('view','rpc','poll','q','E',code)({extend:x=>x},{declare:x=>async()=>{assert.equal(x.method,'ppe_sample');return reply}},{add:f=>tick=f},q,E);
const page=view.render(), [start,stop]=page[1].xs[0];
const fields=()=>Object.fromEntries(page[2].xs[0].list.map(row=>row.list.map(x=>x.list[0])));
(async()=>{
 await tick();assert.equal(start.disabled,false);assert.equal(stop.disabled,true);
 const label='已调整 TCP 窗口检查的连接数';
 assert.equal(fields()[label],'0');
 reply={...reply,t:6,stage:4,ct_synced:1,edma_rx:26,bind_transitions:1,lan_queued:26,binding_enabled:1,paused:0};
 await tick();assert.equal(fields()[label],'1');assert.equal(stop.disabled,false);
 assert.equal(page[0].save.disabled,false);
 reply={...reply,t:11,lab:26,stage:2,ct_synced:undefined};
 await tick();assert.equal(fields()[label],'—');assert.equal(start.disabled,true);
 console.log('PPE Lab27 LuCI counter and version checks OK')
})().catch(e=>{console.error(e);process.exitCode=1});
