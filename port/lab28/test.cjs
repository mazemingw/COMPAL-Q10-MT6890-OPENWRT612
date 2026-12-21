const assert=require('node:assert/strict'),fs=require('node:fs');
const source=fs.readFileSync(__dirname+'/ppe.js','utf8');
let tick, data,panels=[],btn;
function E(tag,attrs,children){return {tag,children,replaceChildren(...kids){this.children=kids}}}
const buttons={};const q={tools:x=>x,btn:(name,click)=>buttons[name]=btn={click},note:t=>({textContent:t}),page:()=>panels,panel:(title,c)=>panels.push(c)};
const view=new Function('view','rpc','poll','q10layout','E',source.replace("'require q10layout as q';","const q=q10layout;"))({extend:x=>x},{declare:()=>async()=>data},{add:cb=>tick=cb},q,E);
view.render();
(async()=>{
 const title=()=>panels[0][0].textContent;
 data={t:1,ppe:0};await tick();assert.match(title(),/未检测/);
 for(let i=0;i<5;i++){
  data={t:10+i*5,up:1,ppe:1,stage:2,lab:6,dev:'ccmni2',med_consumed:5747,cell_rx_bytes:200,cell_tx_bytes:100+i};
  await tick();
 }
 assert.match(title(),/20 秒/);assert(!btn.disabled);
 data.t=41;data={...data,t:46,cell_tx_bytes:113,cell_rx_bytes:250,med_consumed:5750};await tick();assert.match(title(),/普通转发/);
 data=null;await tick();assert.match(title(),/未取到/);
 data={t:99,lab:5,ppe:1,up:0,stage:2};await tick();assert.match(title(),/未连接/);
data={t:1,lab:28,stage:2,ppe:1,med_ready:1,up:1,med_consumed:1500};await tick();assert(!buttons['开始 90 秒测试'].disabled);
data={...data,t:6,stage:4,binding_enabled:1,paused:0,remaining:88};await tick();assert(!buttons['暂停新增绑定'].disabled);assert(buttons['开始 90 秒测试'].disabled);
data={...data,t:9,edma_rx:100,bind_transitions:1,lan_queued:99};await tick();assert.match(title(),/硬件回包/);
data={...data,t:11,edma_drops:1,paused:1};await tick();assert(buttons['开始 90 秒测试'].disabled);
data={...data,t:12,hard_drop:0,soft_drop:1,cooldown:4};await tick();assert(buttons['开始 90 秒测试'].disabled);assert.match(title(),/暂停新增/);
data={...data,t:18,cooldown:0};await tick();assert(!buttons['开始 90 秒测试'].disabled);
data={...data,t:20,hard_drop:1};await tick();assert(buttons['开始 90 秒测试'].disabled);
console.log('Lab28 controls OK');
 console.log('view: stock, possible stall, recovery, gap, cellular down OK')
})().catch(e=>{console.error(e);process.exitCode=1});
