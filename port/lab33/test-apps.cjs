const fs=require('fs'), assert=require('node:assert/strict'), path=require('path');
const read=n=>fs.readFileSync(path.join(__dirname,'../../out/lab33',n),'utf8');
const step=()=>new Promise(r=>setImmediate(r));
function E(tag,attrs={},children=[]){
 const a={tag,...attrs,children,addEventListener(k,f){this[k]=f},showModal(){this.open=true},close(){this.open=false},remove(){this.removed=true},appendChild(c){this.children.push(c)},replaceChildren(){this.children=[]}};
 if(tag==='select')a.value=children[0].value;
 return a;
}
(async()=>{
 let cb,alert,requests=0,response={},enabled='0',submit=0,confirm=false,record={state:'idle'};
 const win=E('window',{confirm:()=>confirm}),doc=E('document',{getElementById:()=>null,body:{appendChild(c){alert=c}}}),loc={pathname:'/admin/status'};
 const poll={add(f,t){assert.equal(t,3);cb=f},remove(f){assert.equal(cb,f);cb=null}};
 const rpc={declare:({method})=>async(...args)=>{
  if(method==='call_status'){requests++; assert.deepEqual(args,['quick']);return response}
  if(method==='taier_start'){submit++;assert.deepEqual(args,['北京','电信','single','v4']);return {state:'running'}}
  assert.equal(method,'taier_status');return record;
 }};
 const header=read('q10-phone-header.js'),src=fs.readFileSync(path.join(__dirname,'incoming.js'),'utf8').trim();
 assert(header.includes(src));assert(read('dial.js').includes('q10-incoming-alert'));
 new Function('rpc','poll','L','localStorage','document','location','window','E',src)(rpc,poll,{url:x=>'/'+x},{getItem:()=>enabled},doc,loc,win,E);
 assert(!cb);assert.equal(requests,0);
 enabled='1';response={ringing:true,incoming_number:'<TEST>'};win.storage();await step();
 assert(alert.open);assert.equal(alert.children[1].textContent,'<TEST>');
 alert.children[2].children[1].click();assert(alert.removed);await cb();assert(alert.removed);
 response={ringing:false};await cb();response={ringing:true};await cb();assert(alert.open);
 doc.hidden=true;doc.visibilitychange();const before=requests;await cb();assert.equal(requests,before);assert(alert.removed);
 doc.hidden=false;doc.visibilitychange();enabled='0';win.storage();await step();assert(!cb);assert(alert.removed);
 loc.pathname='/admin/services/q10-dial';enabled='1';win.storage();assert(!cb);
 const page=new Function('view','rpc','poll','window','E',read('taier.js'))({extend:x=>x},rpc,poll,win,E);
 const ui=page.render().children[1].children;await step();await ui[2].click();assert.equal(submit,0);
 confirm=true;await ui[2].click();await ui[2].click();assert.equal(submit,1);assert(ui[2].disabled);
 record={state:'done',rows:[{region:'北京电信',single_down:'61 Mbps'}]};await cb();assert(!ui[2].disabled);
 assert.equal(ui[4].children[0].children[1].children[3].children[0],'61 Mbps');
 console.log('PASS incoming opt-in, dismiss, hidden, disabled, dial suppression, speed consent, lock and result');
})().catch(e=>{console.error(e);process.exitCode=1});
