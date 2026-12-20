'use strict';
'require view';
'require rpc';
'require ui';
var presets=rpc.declare({object:'q10',method:'presets',expect:{commands:[]}});
var send=rpc.declare({object:'q10',method:'at',params:['command'],expect:{}});
return view.extend({
 load:function() { return presets(); },
 render:function(items) {
  var input=E('input',{'type':'text','value':'AT','maxlength':256,'class':'cbi-input-text','style':'width:100%;font-family:monospace'});
  var output=E('textarea',{'readonly':'readonly','rows':18,'style':'width:100%;font-family:monospace;white-space:pre-wrap'});
  var note=E('p',{'class':'description'},'选择预置命令后点击执行，也可以输入自定义 AT 命令。');
  var select=E('select',{'class':'cbi-input-select','style':'max-width:100%'});
  select.appendChild(E('option',{'value':''},'选择预置命令…'));
  var groups={};items.forEach(function(p,i) {
   if(!groups[p.group]) {groups[p.group]=E('optgroup',{'label':p.group});select.appendChild(groups[p.group]);}
   groups[p.group].appendChild(E('option',{'value':String(i)},p.label+' — '+p.command));
  });
  select.addEventListener('change',function() {var p=items[Number(select.value)];if(select.value!==''&&p) {input.value=p.command;note.textContent=p.note||('参考：FG360 手册第 '+p.page+' 页');}});
  var run=E('button',{'class':'btn cbi-button-action'},'执行');
  run.addEventListener('click',function() {
   var command=input.value.trim();if(!/^AT/i.test(command)) {ui.addNotification(null,E('p',{},'请输入 AT 命令'));return;}
   run.disabled=true;output.value+='\n> '+command+'\n';
   return send(command).then(function(r) {output.value+=(r.response||r.error||'无返回')+'\n';},function(e) {output.value+=String(e)+'\n';}).finally(function() {run.disabled=false;output.scrollTop=output.scrollHeight;});
  });
  return E('div',{},[E('h2',{},'AT 工具'),E('p',{},'预置 FG360 查询命令及本机 MediaTek 兼容命令。不同固件支持范围不同，不支持的命令会原样返回错误。'),
   select,note,input,E('p',{},[run,' ',E('button',{'class':'btn','click':function() {output.value='';}},'清空输出')]),output]);
 },handleSaveApply:null,handleSave:null,handleReset:null
});
