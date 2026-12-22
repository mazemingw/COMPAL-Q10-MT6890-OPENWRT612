'use strict';
'require view';
'require rpc';
'require q10layout as q';

const declare=(method,params=[])=>rpc.declare({object:'q10',method,params,expect:{},nobatch:true});
const page=declare('sms_page',['before']),sync=declare('sms_sync');
const mutate=declare('records',['kind','op','id']),send=declare('sms_send',['number','text']);
function phone(n) {
 const compact=String(n||'').replace(/[ ()-]/g,'');
 return /^(?:\+?86)?1[3-9]\d{9}$/.test(compact)?'+86'+compact.slice(-11):compact;
}
function label(tag,cls,value){
 const el=E(tag,{class:cls}); el.textContent=value||'';return el;
}
function threads(rows){
 const map=new Map();
 for(const m of rows){
  if(m.removed)continue;
  const key=phone(m.number);
  if(!map.has(key))map.set(key,[]);
  map.get(key).push(m);
 }
 for(const list of map.values())list.sort((a,b)=>String(a.time).localeCompare(String(b.time))||a.id-b.id);
 return [...map].sort((a,b)=>String(b[1].at(-1).time).localeCompare(String(a[1].at(-1).time))||b[1].at(-1).id-a[1].at(-1).id);
}
const css=`
.q12.sms37{max-width:800px;gap:12px}
.sms37 .sms-list{display:grid}
.sms37 .sms-thread{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:5px 12px;width:100%;text-align:left;line-height:1.5;cursor:pointer;padding:15px 3px;border:none;background:none;color:inherit;border-bottom:1px solid var(--q-line)}
.sms37 .sms-thread:hover{background:var(--q-fill)}
.sms37 .sms-preview{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;opacity:.78}
.sms37 time,.sms37 .sms-small{font-size:12px;opacity:.76}
.sms37 .sms-chat{max-height:54vh;min-height:140px;overflow-y:auto;padding:8px 4px}
.sms37 .sms-line{margin:0 0 15px;display:flex;align-items:flex-start;flex-direction:column;gap:4px}
.sms37 .sms-line.out{align-items:flex-end}
.sms37 .sms-bubble{white-space:pre-wrap;max-width:88%;border-radius:14px 14px 14px 3px;padding:11px 15px;background:var(--q-fill);border:1px solid var(--q-line);word-break:break-word}
.sms37 .out .sms-bubble{border-radius:14px 14px 3px 14px;background:#1658aa;color:white}
.sms37 .sms-link{border:0;background:transparent;color:inherit;cursor:pointer;text-decoration:underline;font-size:13px;padding:6px}
.sms37 textarea{min-height:78px}
.sms37 .sms-divider{margin:0 6px}
`;
return view.extend({
 handleSaveApply:null,handleSave:null,handleReset:null,
 render(){
  const main=E('div'),note=q.note('正在读取本机短信…'),status=q.note();
  const root=q.page('短信',[E('style',{},css),note,status,main]);root.classList.add('sms37');
  let rows=[],before=0,more=false,waiting=false,writing=false,loading=false,search='',mode='list',current='',target='';
  const drafts=new Map();
  const action=(text,fn)=>E('button',{type:'button',class:'sms-link',click:fn},text);
  function navigate(where,key=''){
   if(waiting)return;
   if(where==='list' && mode!=='list' && history.state?.sms37){ history.back();return; }
   if(mode==='list' && where!=='list')history.pushState({sms37:true},'',location.pathname+location.search+'#sms');
   mode=where;current=key;status.textContent='';draw();
  }
  window.addEventListener('popstate',()=>{
   if(!root.isConnected)return;
   mode='list';current='';draw();
  });
  function paint(){
   const list=E('div',{class:'sms-list'});
   for(const [key,items] of threads(rows)){
    if(search && !items.some(m=>(m.number+' '+m.text).toLowerCase().includes(search.toLowerCase())))continue;
    const last=items.at(-1);
    const btn=E('button',{type:'button',class:'sms-thread',click:()=>navigate('thread',key)},[
     label('strong','',key||'未知号码'),label('time','',(last.time||'').slice(0,16)),
     label('span','sms-preview',(last.kind==='sent'?'我：':'')+last.text),label('span','sms-small',items.length+' 条')]);
    list.appendChild(btn);
   }
   if(!list.childElementCount)list.appendChild(q.empty(search?'未找到匹配的会话':'暂无会话'));
   return list;
  }
  async function read(append=false){
   if(loading)return;
   loading=true;
   try {
    let cursor=append?before:0, all=append?rows.slice():[], left=append?8:Math.max(8,Math.ceil(rows.length/32));
    do {
     const res=await page(cursor);
     if(!Array.isArray(res.items))throw Error(res.error||'无法读取本机历史记录');
     all.push(...res.items);
     more=res.items.length===32;
     if(!more)break;
     cursor=res.items.at(-1).id;
    } while(--left>0);
    rows=all;before=cursor;
   } finally {loading=false;}
  }
  async function loadOlder(){
   try{await read(true);draw();}catch(e){status.textContent=String(e);}
  }
  async function refresh(){
   if(writing||waiting||loading)return;
   writing=true;
   let count=0;
   try{
    note.textContent='正在转存 SIM 短信。仅在本地保存并核对成功后清理原件。';
    let result;
    for(let i=0;i<12;i++){
     result=await sync();count+=result.done||0;
     if(!result.ok||!result.more||!result.done)break;
    }
    note.textContent=result.error||(!result.ok?'SIM 暂不可用或无同步权限，仍可查看本机记录。':
     '已转存并清理 '+count+' 条'+(result.held?'，保留 '+result.held+' 条待核实短信':'')+(result.more?'，可再次同步':'')+'。');
    if(result.ok)window.dispatchEvent(new Event('q10-inbox-read'));
   }catch(e){note.textContent='SIM 同步未确认，请稍后重试。本机记录仍可查看。';}
   try{await read();draw();}catch(e){status.textContent=String(e);}
   finally{writing=false;}
  }
  async function change(m,op){
   if(waiting||writing||loading){status.textContent='请等同步完成后再操作';return;}
   if(op==='purge'&&!window.confirm('永久删除这条本机短信？删除后无法恢复。'))return;
   waiting=true;
   try{
    const r=await mutate(m.kind,op,m.id);
    if(!r.ok)throw Error(r.error||'记录未更新');
    if(op==='purge')rows=rows.filter(x=>x.id!==m.id);
    else m.removed=op==='delete'?1:0;
    status.textContent=op==='delete'?'已移至最近删除':op==='restore'?'已恢复到原会话':'已永久删除';
    draw();
   }catch(e){status.textContent=String(e);}finally{waiting=false;}
  }
  function line(m,trash){
   const meta=E('div',{},[label('time','',(trash?m.number+' · ':'')+(m.kind==='sent'?'已发送':'收到')+' · '+m.time)]);
   if(trash)meta.append(action('恢复',()=>change(m,'restore')),action('永久删除',()=>change(m,'purge')));
   else meta.appendChild(action('删除',()=>change(m,'delete')));
   return E('div',{class:'sms-line'+(m.kind==='sent'?' out':'')},[label('div','sms-bubble',m.text),meta]);
  }
  function composer(){
   const key=current,number=E('input',{type:'tel',placeholder:'手机号或国际号码','aria-label':'收件人'});
   number.value=key||target;number.addEventListener('input',()=>target=number.value);
   const body=E('textarea',{rows:2,maxlength:70,placeholder:key?'回复短信':'输入短信内容','aria-label':'短信内容'});
   const counter=q.note();
   body.value=drafts.get(key)||'';
   function update(){counter.textContent=body.value.length+' / 70';drafts.set(key,body.value);}
   body.addEventListener('input',update);update();
   const button=q.btn(key?'发送回复':'发送短信',async()=>{
    if(waiting||writing||loading){status.textContent='请等待当前操作完成';return;}
    const dest=phone(key||number.value);
    if(!/^(?:\+[1-9]\d{3,14}|\d{3,9})$/.test(dest)){status.textContent='请输入手机号、国际号码或 3 至 9 位服务号码。';return;}
    if(/^\d{3,9}$/.test(dest)&&!window.confirm('确认向服务号码 '+dest+' 发送短信？可能产生费用。'))return;
    if(!body.value.trim()||body.value.length>70||/[\uD800-\uDFFF]/.test(body.value)){status.textContent='请输入 1 至 70 个字符，暂不支持表情符号。';return;}
    waiting=body.disabled=number.disabled=button.disabled=true;
    status.textContent='正在发送，请勿重复提交…';
    try{
     const r=await send(dest,body.value);
     if(!r.ok)throw Error(r.error||'未确认发送结果');
     drafts.delete(key);body.value='';target='';
     status.textContent=r.message||'已提交至模组';
     if(mode!=='list'){mode='thread';current=dest;}
     await read();draw();
    }catch(e){status.textContent=String(e)+'，请先核实结果再重发。';}
    finally{waiting=body.disabled=number.disabled=button.disabled=false;}
   },true);
   return E('div',{class:'q-fields'},[...(key?[]:[number]),body,E('div',{class:'q-head'},[counter,q.tools([button])])]);
  }
  function draw(){
   const back=q.btn('返回会话',()=>navigate('list'));
   const older=more?[q.tools([q.btn('加载更早的短信',loadOlder)])]:[];
   if(mode==='list'){
    const input=E('input',{type:'search',placeholder:'搜索已加载的号码或短信','aria-label':'搜索会话'});
    input.value=search;
    const list=E('div',{},[paint()]);
    input.addEventListener('input',()=>{search=input.value.trim();list.replaceChildren(paint());});
    main.replaceChildren(q.panel('会话',[q.tools([q.btn('新短信',()=>navigate('new'),true),q.btn('同步 SIM',refresh),q.btn('最近删除',()=>navigate('trash'))]),
     q.note('打开本页自动转存并清理 SIM 收件箱。最近删除仅可恢复本机短信。'),input,list,...older]));
   }else if(mode==='trash'){
    const deleted=rows.filter(m=>m.removed);
    main.replaceChildren(q.panel('最近删除',[deleted.length?E('div',{},deleted.map(m=>line(m,true))):q.empty('没有可恢复的短信'),...older],back));
   }else if(mode==='new')main.replaceChildren(q.panel('新短信',[composer()],back));
   else{
    const messages=new Map(threads(rows)).get(current)||[];
    const chat=E('div',{class:'sms-chat'},messages.length?messages.map(m=>line(m,false)):[q.empty('暂无消息')]);
    main.replaceChildren(q.panel(label('span','',current||'未知号码'),[...older,chat,composer()],back));
    if(!more||!loading)chat.scrollTop=chat.scrollHeight;
   }
  }
  draw();
  read().then(()=>{draw();return refresh();}).catch(e=>{note.textContent='本机记录读取失败，未自动清理 SIM。';status.textContent=String(e);});
  return root;
 }
});
