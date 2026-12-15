'use strict';
'require view';
'require rpc';
'require poll';
'require q10layout as q';
var saveUSB=rpc.declare({object:'q10',method:'usb_mode',params:['mode']});
var getStatus=rpc.declare({object:'q10',method:'status',expect:{}});
var redial=rpc.declare({object:'q10',method:'redial',expect:{}});
var sendAT=rpc.declare({object:'q10',method:'at',params:['command'],expect:{}});
return view.extend({
 handleSaveApply:null,handleSave:null,handleReset:null,
 load:function(){return getStatus();},
 render:function(data){
  var rows={},feedback=q.note(),output=E('div',{class:'q-output',role:'status'});
  function group(list){
   return E('div',{class:'q-rows'},list.map(function(p){
    rows[p[0]]=E('div',{class:'q-body'});
    return E('div',{class:'q-data'},[E('div',{},[p[1]]),rows[p[0]]]);
   }));
  }
  function update(s){
   Object.keys(rows).forEach(function(k){rows[k].textContent=s[k]==null||s[k]===''?'等待基带就绪':String(s[k]);});
   ['usb','lan','cellular','cellular6'].forEach(function(k){
    var n=(s.interfaces||{})[k];
    if(typeof n==='string')try{n=JSON.parse(n);}catch(e){n=null;}
    if(!n){rows[k].textContent='未报告';return;}
    var addr=(n['ipv4-address']||[]).concat(n['ipv6-address']||[]).map(function(a){return a.address+'/'+a.mask;});
    rows[k].textContent=[n.up?'已连接':'未连接',n.l3_device||n.device||''].join('  ')+(addr.length?'\n'+addr.join('\n'):'');
   });
  }
  function refresh(){return getStatus().then(update).catch(function(){feedback.textContent='状态更新失败，请稍后重试。';});}
  var call=q.btn('重新拨号',function(){
   call.disabled=true;feedback.textContent='正在请求重新拨号…';
   return redial().then(function(r){feedback.textContent=r.error||r.message||'已请求蜂窝重新拨号';return refresh();})
    .catch(function(e){feedback.textContent=String(e);}).finally(function(){call.disabled=false;});
  },true);
  var input=E('input',{type:'text',value:'AT+CSQ',maxlength:256,'aria-label':'快速 AT 命令',autocomplete:'off'});
  var run=q.btn('执行',function(){
   if(!input.value.trim()){input.focus();return;}
   run.disabled=true;output.textContent='正在执行…';
   return sendAT(input.value.trim()).then(function(r){output.textContent=r.response||r.error||JSON.stringify(r);})
    .catch(function(e){output.textContent=String(e);}).finally(function(){run.disabled=false;});
  },true);
  var notice=q.note(),pick=E('select',{'aria-label':'USB 模式'},[
   ['rndis','RNDIS · Windows'],['ecm','CDC-ECM'],['ncm','CDC-NCM'],['host','主机 · USB 网卡接 LAN']
  ].map(function(p){return E('option',{value:p[0]},[p[1]]);}));
  pick.value=data.usb_mode||'rndis';
  var save=q.btn('保存模式',function(){
   var target=pick.value;save.disabled=true;pick.disabled=true;
   return saveUSB(target).then(function(r){notice.textContent=r.error||(r.ok?'已保存，重启后生效。':'保存失败');})
    .catch(function(e){notice.textContent=String(e);}).finally(function(){save.disabled=false;pick.disabled=false;});
  },true);
  var root=q.page('Q10 基带状态',[
   q.panel('蜂窝网络',[group([['model','设备'],['state','服务状态'],['modem','基带状态'],['sim','SIM'],['registration','网络注册'],['operator','运营商'],['signal','CSQ 信号'],['extended_signal','CESQ 信号'],['timezone','系统时间']])],q.btn('刷新',refresh)),
   q.panel('网络接口',[group([['usb','USB 管理'],['lan','无线局域网'],['cellular','蜂窝 IPv4'],['cellular6','蜂窝 IPv6']]),
    q.tools([call,E('a',{class:'q-action',href:L.url('admin','services','q10-apn')},['APN 设置'])]),feedback]),
   data.usb_mode?q.panel('USB-C 工作模式',[E('div',{class:'q-formline'},[pick,save]),
    q.note('重启后切换。主机模式将停用 USB 管理，请先连接 Wi-Fi。外接网卡作为 LAN 使用，建议使用独立供电的 OTG 扩展坞。'),notice]):E('span',{hidden:true}),
   q.panel('快速 AT 命令',[E('div',{class:'q-formline'},[input,run]),output],E('a',{class:'q-action',href:L.url('admin','services','q10-at')},['AT 工具']))
  ]);
  update(data);poll.add(refresh,30);return root;
 }
});
