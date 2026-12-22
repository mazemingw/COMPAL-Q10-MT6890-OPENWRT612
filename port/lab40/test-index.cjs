const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const src=fs.readFileSync(path.join(__dirname,'../../out/lab40/index.js'),'utf8');
const tick=()=>new Promise(done=>setImmediate(done));
function E(tag,attrs={},children=[]){
 return {tag,attrs,style:{},children:[].concat(children),
  appendChild(el){this.children.push(el)},setAttribute(k,v){this.attrs[k]=v},
  set textContent(t){this.children=[t]},get textContent(){return this.children.map(c=>c.textContent??c).join(' ')}};
}
let update,finishNet,finishPort,net=0,oneshot=0;
const delayedNetwork=new Promise(done=>{finishNet=done});
const delayedPort=new Promise(done=>{finishPort=done});
const plugins={},calls={},hidden=new Set(['20_memory']);
const names=['10_system','16_q10_battery','20_memory','29_ports','30_network','60_wifi','70_ddns'];
for(const name of names){
 calls[name]=0;
 plugins[name]={title:name,load(){
  const n=++calls[name];
  if(name==='29_ports'&&n===1)return delayedPort;
  if(name==='70_ddns'&&n===1)throw Error('offline');
  return Promise.resolve(name+'-'+n);
 },render:data=>E('p',{},data)};
}
plugins['10_system'].oneshot=()=>oneshot++;
const mock={
 E,_:s=>s,view:{extend:o=>o},poll:{add:fn=>{update=fn}},
 document:{hidden:false,querySelector:()=>null},
 localStorage:{getItem:k=>hidden.has(k)?'hide':null,setItem:k=>hidden.add(k),removeItem:k=>hidden.delete(k)},
 dom:{content:(el,c)=>el.children=[c]},network:{flushCache:()=>{net++;return delayedNetwork}},
 fs:{list:async()=>names.map(name=>({name:name+'.js',type:'file'})).reverse()},
 L:{resource:s=>s,resolveDefault:p=>p,require:async s=>plugins[s.split('.').pop()]}
};
(async()=>{
 const view=new Function(...Object.keys(mock),src)(...Object.values(mock));
 const root=view.render(await view.load());
 const section=n=>root.children[names.indexOf(n)];
 const toggle=n=>section(n).children[0].children[0].children.at(-1).attrs.click();
 await tick();
 assert.match(root.textContent,/10_system-1.*16_q10_battery-1/);
 assert.equal(calls['60_wifi'],0);assert.equal(calls['20_memory'],0);
 assert.equal(net,1);assert.equal(calls['29_ports'],1);
 update();await tick();
 assert.equal(net,1);assert.equal(calls['29_ports'],1);
 assert.match(root.textContent,/10_system-2.*70_ddns-2/);
 assert.equal(oneshot,1);
 toggle('20_memory');toggle('29_ports');
 finishPort('late');finishNet();await tick();
 assert.ok(!hidden.has('20_memory')&&hidden.has('29_ports'));
 assert.match(root.textContent,/20_memory-1.*30_network-1.*60_wifi-1/);
 assert.doesNotMatch(root.textContent,/late/);
 toggle('29_ports');await tick();
 assert.match(root.textContent,/29_ports-2/);
 mock.document.hidden=true;update();await tick();
 assert.equal(calls['10_system'],2);
 console.log('PASS independent cards, hung network and ports, single flight, retry, visibility and oneshot');
})().catch(e=>{console.error(e);process.exitCode=1});
