'use strict';
'require view';
'require rpc';
'require poll';
'require q10layout as q';
var removeSim=rpc.declare({object:'q10',method:'sms_delete',params:['proofs']});
var records=rpc.declare({object:'q10',method:'records',params:['kind','op','id']});
var inbox=rpc.declare({object:'q10',method:'sms_inbox',expect:{}});
var send=rpc.declare({object:'q10',method:'sms_send',params:['number','text'],expect:{}});
return view.extend({
 handleSaveApply:null,handleSave:null,handleReset:null,
 load:function(){return inbox();},
 render:function(data){
  var number=E('input',{type:'tel',placeholder:'+861xxxxxxxxxx',autocomplete:'off'});
  var text=E('textarea',{rows:4,maxlength:70,placeholder:'输入短信内容，支持中文'});
  var count=q.note('0 / 70'),state=q.note(),info=q.note(),box=E('div'),archive=E('div'),sent=E('div'),busy=false,reading=false;
  function updateCount(){count.textContent=text.value.length+' / 70';}
  text.addEventListener('input',updateCount);
  function forward(m,mode){
   const body=m.text||'',summary=(m.number||'未知号码')+' '+(m.time||'')+'\\n'+body;
   if(mode==='email'){location.href='mailto:?subject='+encodeURIComponent('转发短信')+'&body='+encodeURIComponent(summary);return;}
   if(mode==='share')return navigator.share({text:summary}).catch(e=>{if(e.name!=='AbortError')info.textContent='分享失败';});
   if(text.value&&!confirm('替换当前短信草稿？'))return;
   text.value=mode==='source'?summary:body;
   number.value='';updateCount();number.focus();
   number.scrollIntoView({behavior:'smooth',block:'center'});
   state.textContent=text.value.length>70?'超过单条限制，请编辑至 70 字以内再发送。':'已填入草稿，请核对内容并输入收件号码。';
  }
  function messages(node,items,kind){
   var list=E('div',{class:'q-rows'}),choices=[];
   const all=E('input',{type:'checkbox','aria-label':'全选本组短信'});
   const del=q.btn('删除所选',async function(){
    const chosen=choices.filter(c=>c.box.checked);
    if(!chosen.length||busy||reading)return;
    const sim=kind==='sim';
    if(!confirm('确认删除 '+chosen.length+' 条'+(sim?' SIM 原件及其分段？本机归档保留。':'本机记录？SIM 原件保留。')))return;
    busy=true;button.disabled=reload.disabled=del.disabled=all.disabled=true;
    choices.forEach(c=>c.box.disabled=true);
    let total=0,why='';
    try{
     for(const item of chosen){
      const m=item.m;
      const result=await (sim?removeSim(JSON.stringify(m.proofs)):records(kind,'delete',m.id));
      if(!result.ok)throw Error(result.error||'删除未确认');
      item.row.remove();total++;
     }
    }catch(e){why='，已停止 · '+String(e);}
    finally{
     busy=false;button.disabled=reload.disabled=all.disabled=false;
     choices=choices.filter(c=>c.row.isConnected);
     choices.forEach(c=>c.box.disabled=false);recount();
     try{await refresh();}finally{info.textContent='已删除 '+total+' / '+chosen.length+' 条'+why;}
    }
   });
   function recount(){
    const n=choices.filter(c=>c.box.checked).length;
    all.checked=n>0&&n===choices.length;all.indeterminate=n>0&&n<choices.length;
    del.disabled=!n;del.textContent=n?'删除所选（'+n+'）':'删除所选';
   }
   all.onchange=()=>{choices.forEach(c=>c.box.checked=all.checked);recount();};
   (items||[]).forEach(m=>{
    const selectable=kind==='sim'?!!(m.proofs&&m.proofs.length):!!m.id;
    const box=E('input',{type:'checkbox','aria-label':'选择此条短信'});box.disabled=!selectable;box.onchange=recount;
    const modes=[['sms','转为短信'],['source','附发件信息'],['email','转发到邮箱']];
    if(navigator.share)modes.push(['share','系统分享']);
    const pick=E('select',{'aria-label':'转发方式',style:'max-width:11em;width:auto'},modes.map(v=>E('option',{value:v[0]},[v[1]])));
    const row=E('div',{class:'q-msg'},[
     E('div',{},[E('label',{style:'display:flex;gap:8px;align-items:center'},[box,E('strong',{},[m.number||'未知号码'])]),E('time',{},[m.time||''])]),
     E('div',{},[E('div',{class:'q-body'},[m.text||'']),E('div',{style:'margin-top:10px;display:flex;gap:10px;align-items:center;flex-wrap:wrap'},[pick,q.btn('转发',()=>forward(m,pick.value))])])
    ]);
    if(selectable)choices.push({box,m,row});list.appendChild(row);
   });
   recount();
   if(!list.childElementCount)node.replaceChildren(q.empty('暂无短信'));
   else node.replaceChildren(q.tools([E('label',{style:'display:flex;gap:8px;align-items:center'},[all,'全选']),del]),list);
  }
  function update(d){
   if(d.error){info.textContent=d.error;return;}
   window.dispatchEvent(new Event('q10-inbox-read'));
   messages(box,d.messages,'sim');messages(sent,d.sent,'sent');messages(archive,d.archive,'received');info.textContent=d.note||'';
  }
  function refresh(){
   if(busy||reading)return Promise.resolve();
   reading=true;reload.disabled=true;
   return inbox().then(update).catch(function(e){info.textContent=String(e);})
    .finally(function(){reading=false;reload.disabled=false;});
  }
  var reload=q.btn('刷新',refresh);
  var button=q.btn('发送短信',function(){
   if(busy)return;
   var recipient=number.value.trim();
   if(/^1[3-9]\d{9}$/.test(recipient))recipient='+86'+recipient;
   if(!/^\+[1-9]\d{3,14}$/.test(recipient)){state.textContent='号码需要以 +国家码开头';number.focus();return;}
   if(!text.value||text.value.length>70||/[\uD800-\uDFFF]/.test(text.value)){state.textContent='请输入 1 至 70 个字符，暂不支持表情符号';text.focus();return;}
   busy=true;button.disabled=text.disabled=number.disabled=true;state.textContent='正在发送，请勿重复操作…';
   return send(recipient,text.value).then(function(r){
    if(r.error)throw new Error(r.error);
    text.value='';updateCount();state.textContent=(r.message||'已提交')+(r.reference!=null?'（编号 '+r.reference+'）':'');
    return inbox().then(update).catch(function(){info.textContent='记录更新失败，请刷新收件箱';});
   }).catch(function(e){state.textContent=String(e);}).finally(function(){busy=false;button.disabled=text.disabled=number.disabled=false;});
  },true);
  state.setAttribute('role','status');
  update(data||{});poll.add(function(){if(![box,archive,sent].some(x=>x.querySelector('input:checked,select:focus')))return refresh();},15);
  return q.page('短信收发',[
   q.panel('发送短信',[
    E('div',{class:'q-fields'},[E('label',{},[E('span',{},'接收号码'),number]),E('label',{},[E('span',{},'短信内容'),text])]),
    E('div',{class:'q-head'},[count,button]),state
   ],q.note('使用本机 SIM 卡，按运营商套餐计费')),
   q.panel('SIM 收件箱',[info,box],reload),
   q.panel('本机收件记录',[archive],q.note('打开收件箱后自动归档完整短信，显示最近 100 条')),
   q.panel('本机发送记录',[sent],q.note('最近 100 条'))
  ]);
 }
});
