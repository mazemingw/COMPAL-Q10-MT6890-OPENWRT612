'use strict';
'require view';
'require rpc';
'require ui';
'require poll';
var inbox=rpc.declare({object:'q10',method:'sms_inbox',expect:{}});
var send=rpc.declare({object:'q10',method:'sms_send',params:['number','text'],expect:{}});
return view.extend({
 load:function(){return inbox();},
 render:function(data){
  var number=E('input',{class:'cbi-input-text',type:'tel',placeholder:'+861xxxxxxxxxx',autocomplete:'off'});
  var text=E('textarea',{class:'cbi-input-textarea',rows:4,maxlength:70,placeholder:'最多 70 个字符，支持中文'});
  var state=E('p',{},''),box=E('div'),sent=E('div'),busy=false;
  function table(items){items=Array.isArray(items)?items:[];return E('table',{class:'table'},[
   E('tr',{class:'tr table-titles'},[E('th',{class:'th'},'号码'),E('th',{class:'th'},'时间'),E('th',{class:'th'},'内容')])
  ].concat((items||[]).map(function(m){return E('tr',{class:'tr'},[E('td',{class:'td'},m.number||'未知'),E('td',{class:'td'},m.time||''),E('td',{class:'td'},E('pre',{style:'white-space:pre-wrap;word-break:break-word'},m.text||''))]);})));}
  function update(d){if(d.error){state.textContent=d.error;return;}domContent(box,table(d.messages));domContent(sent,table(d.sent));state.textContent=d.note||'';}
  function domContent(node,child){while(node.firstChild)node.removeChild(node.firstChild);node.appendChild(child);}
  function refresh(){if(busy)return Promise.resolve();return inbox().then(update).catch(function(e){state.textContent=String(e);});}
  var button=E('button',{class:'cbi-button cbi-button-action',click:ui.createHandlerFn(this,function(){
   if(!/^\+[1-9]\d{3,14}$/.test(number.value)){ui.addNotification(null,E('p',{},'号码需要以 +国家码开头'));return;}
   if(!text.value||text.value.length>70||/[\uD800-\uDFFF]/.test(text.value)){ui.addNotification(null,E('p',{},'请输入 1–70 个字符，暂不支持表情符号'));return;}
   busy=true;button.disabled=true;state.textContent='正在发送，请勿重复操作…';
   return send(number.value,text.value).then(function(r){if(r.error)throw new Error(r.error);text.value='';state.textContent=r.message+'（编号 '+r.reference+'）';return inbox().then(function(d){domContent(sent,table(d.sent));});}).catch(function(e){state.textContent=String(e);}).finally(function(){busy=false;button.disabled=false;});
  })},'发送短信');
  update(data||{});poll.add(refresh,15);
  return E('div',{},[E('h2',{},'短信收发'),E('p',{},'使用设备内 SIM 卡。单条最多 70 个字符，支持中文；发送可能按运营商套餐计费。'),E('h3',{},'发送短信'),E('div',{class:'cbi-value'},[E('label',{class:'cbi-value-title'},'接收号码'),E('div',{class:'cbi-value-field'},number)]),E('div',{class:'cbi-value'},[E('label',{class:'cbi-value-title'},'短信内容'),E('div',{class:'cbi-value-field'},text)]),button,state,E('h3',{},'SIM 收件箱'),E('button',{class:'cbi-button',click:refresh},'刷新'),box,E('h3',{},'本机发送记录（最近 50 条）'),sent]);
 },handleSaveApply:null,handleSave:null,handleReset:null
});
