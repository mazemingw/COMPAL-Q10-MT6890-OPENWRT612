'use strict';
'require view';
'require rpc';
'require ui';
'require form';

var status=rpc.declare({object:'q10',method:'imei_status',expect:{}});
var write=rpc.declare({object:'q10',method:'imei_write',params:['imei'],expect:{}});
var apply=rpc.declare({object:'q10',method:'imei_apply',expect:{}});
var rollback=rpc.declare({object:'q10',method:'imei_rollback',expect:{}});

function notify(msg){ ui.addNotification(null, E('p', {}, msg)); }

function stateText(s){
  if(s==='patched') return '已解锁（可写 IMEI）';
  if(s==='original') return '未解锁（原厂状态）';
  if(s==='partial') return '仅一个槽已打补丁（需对另一槽打补丁）';
  return '状态异常，请勿操作';
}

function slotText(s){
  if(s==='patched') return '已打补丁';
  if(s==='original') return '原厂';
  return '异常';
}

return view.extend({
  load:function(){ return status(); },
  render:function(st){
    var imei=E('input',{'type':'text','maxlength':15,'class':'cbi-input-text','placeholder':'15 位数字 IMEI','style':'font-family:monospace'});
    var box=E('textarea',{'readonly':'readonly','rows':13,'style':'width:100%;font-family:monospace;white-space:pre-wrap'});

    var refresh=function(){ return status().then(function(s){
      box.value='当前 IMEI : '+s.imei+'\n'+
        'md1img_a 补丁字节 0x15efac : '+s.off15efac+'　0x1603bc : '+s.off1603bc+'\n'+
        'md1img_a 块5 md5 : '+s.block5_md5+'　'+slotText(s.state_a)+'\n'+
        'md1img_b 补丁字节 0x15efac : '+s.b_off15efac+'　0x1603bc : '+s.b_off1603bc+'\n'+
        'md1img_b 块5 md5 : '+s.b_block5_md5+'　'+slotText(s.state_b)+'\n'+
        '状态 : '+stateText(s.state)+'\n'+
        'md1img 写闸 : '+(s.mtd_writable?'已放行（可在线打补丁）':'未放行（需 SP Flash Tool 或内核扩展）');
    }, function(e){ box.value=String(e); }); };

    var doWrite=function(){
      var v=imei.value.trim();
      if(!/^[0-9]{15}$/.test(v)){ notify('请输入 15 位数字 IMEI'); return; }
      return write(v).then(function(r){
        box.value=(r.error||('code='+r.code+'\n'+r.response));
        if(/OK/.test(r.response||'')) notify('写入成功');
      }, function(e){ box.value=String(e); });
    };

    var run=function(fn,label){ return function(){
      if(!window.confirm('确认执行「'+label+'」？此操作会修改 modem 固件。')) return;
      box.value='执行中…';
      return fn().then(function(r){ box.value=(r.error||r.note||'完成'); refresh(); },
        function(e){ box.value=String(e); });
    }; };

    return E('div',{},[
      E('h2',{},'IMEI / 工厂调试'),
      E('p',{'class':'description'},'读取当前 IMEI 与 modem 写权限补丁状态。写 IMEI 需 modem 已解锁。「打补丁」同时处理 md1img_a 与 md1img_b 第 5 块的两个字节，重启后生效；不影响签名与启动。'),
      E('div',{},[
        E('label',{'class':'control-label'},'写入 IMEI '),
        imei,' ',
        E('button',{'class':'btn cbi-button-action','click':doWrite},'写 IMEI')
      ]),
      E('p',{},[
        E('button',{'class':'btn cbi-button-apply','click':run(apply,'打补丁')},'打补丁（解锁写权限）'),' ',
        E('button',{'class':'btn cbi-button-reset','click':run(rollback,'回滚')},'回滚'),' ',
        E('button',{'class':'btn','click':refresh},'刷新状态')
      ]),
      E('div',{},box)
    ]);
  },handleSaveApply:null,handleSave:null,handleReset:null
});
