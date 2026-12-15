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
  function messages(node,items,kind){
   var list=E('div',{class:'q-rows'});
   if(!Array.isArray(items)||!items.length)list.appendChild(q.empty('暂无短信'));
   else items.forEach(function(m){
    var canDelete=kind==='sim'?!!(m.proofs&&m.proofs.length):!!m.id;
    var del=q.btn(kind==='sim'?'删除 SIM 原件':'删除本机记录',async function(){
     if(busy||reading||!canDelete)return;
     if(!window.confirm(kind==='sim'?'确认永久删除 SIM 上这条短信的全部已列分段？本机已归档的副本会保留。':'只删除这条本机记录，SIM 卡内容不受影响。'))return;
     busy=true;del.disabled=true;button.disabled=true;
     try{
      var result=await (kind==='sim'?removeSim(JSON.stringify(m.proofs)):records(kind,'delete',m.id));
      if(!result.ok)throw Error(result.error||'删除未确认');
      row.remove();info.textContent=kind==='sim'?'已从 SIM 删除':'已移除本机记录';
      if(!list.childElementCount)list.appendChild(q.empty('暂无短信'));
     }catch(e){window.alert(String(e));}finally{busy=false;del.disabled=false;button.disabled=false;}
    });
    var row=E('div',{class:'q-msg'},[
     E('div',{},[E('strong',{},[m.number||'未知号码']),E('time',{},[m.time||'']),canDelete?E('div',{style:'margin-top:8px'},[del]):E('span')]),
     E('div',{class:'q-body'},[m.text||''])
    ]);list.appendChild(row);
   });
   node.replaceChildren(list);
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
  update(data||{});poll.add(refresh,15);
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
