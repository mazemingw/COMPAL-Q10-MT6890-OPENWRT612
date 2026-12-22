const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../../out/lab44');
function E(tag,attrs={},kids=[]){
 const children=[].concat(kids);
 return {tag,attrs,children,events:{},value:'',isConnected:true,classList:{add(){}},
 append(...a){children.push(...a)},appendChild(el){children.push(el)},replaceChildren(...a){children.splice(0,children.length,...a)},
 get childElementCount(){return children.length},get textContent(){return children.map(x=>x?.textContent??x).join(' ')},
 set textContent(t){children.splice(0,children.length,t)},addEventListener(k,fn){this.events[k]=fn},
 all(){return [this,...children.flatMap(x=>x?.all?.()||[])]}};
}
const events={},sends=[],calls=[];
const rows=[{kind:'received',id:44,number:'13800000000',time:'2026-12-20 10:21:00',text:'<b>原文</b>',removed:0},
 {kind:'sent',id:45,number:'+8613800000000',time:'2026-12-20 10:22:00',text:'你好',removed:0},
 {kind:'received',id:46,number:'10086',time:'2026-12-20 10:23:00',text:'服务通知',removed:0}];
const api={E,view:{extend:x=>x},baseclass:{extend:x=>x},location:{pathname:'/sms',search:''},
 document:{getElementById:()=>null,head:E('head')},history:{state:null,pushState(v){this.state=v},back(){this.state=null;events.popstate()}},
 window:{confirm:()=>true,addEventListener:(k,fn)=>events[k]=fn,dispatchEvent(){}},
 rpc:{declare:({method})=>async(...args)=>{
 calls.push(method);
 if(method==='sms_page')return {items:structuredClone(rows)};
 if(method==='sms_sync')return {ok:true,done:1};
 if(method==='sms_send'){sends.push(args);return {ok:true,message:'已提交'};}
 assert.equal(method,'records');
 const [kind,op,id]=args,m=rows.find(x=>x.id===id&&x.kind===kind);
 if(op==='purge')rows.splice(rows.indexOf(m),1);else m.removed=op==='delete'?1:0;
 return {ok:true};
 }}};
const load=n=>new Function(...Object.keys(api),fs.readFileSync(path.join(root,n+'.js'),'utf8'))(...Object.values(api));
const tick=()=>new Promise(done=>setImmediate(done));
(async()=>{
 api.q=load('q10layout');
 const page=load('sms').render();
 const all=()=>page.all(),btn=t=>all().find(x=>x.tag==='button'&&x.textContent===t),click=async t=>{assert(btn(t),t);await btn(t).attrs.click();await tick()};
 const threads=()=>all().filter(x=>x.attrs.class==='sms-thread');
 await tick();assert.deepEqual(calls,['sms_page','sms_sync','sms_page']);
 assert.equal(threads().length,2);assert.match(threads()[0].textContent,/10086/);
 threads()[1].attrs.click();assert.match(page.textContent,/<b>原文<\/b>.*你好/);
 const body=all().find(x=>x.tag==='textarea');body.value='测试';body.events.input();
 await click('发送回复');assert.deepEqual(sends,[['+8613800000000','测试']]);
 await click('删除');await click('返回会话');await click('最近删除');assert.match(page.textContent,/原文/);
 await click('恢复');assert.equal(rows[0].removed,0);
 await click('返回会话');threads()[0].attrs.click();await click('删除');await click('返回会话');await click('最近删除');
 await click('永久删除');assert.equal(rows.length,2);
 await click('返回会话');await click('新短信');
 assert(all().find(x=>x.attrs['aria-label']==='收件人'));
 console.log('PASS SMS threads, merge +86, safe text, reply, back, trash, restore and purge');
})().catch(e=>{console.error(e);process.exitCode=1});
