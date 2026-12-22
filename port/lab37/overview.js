'use strict';
'require view';
'require rpc';
'require poll';
'require ui';
'require q10layout as q';
var reboot=rpc.declare({object:'system',method:'reboot',expect:{result:0},nobatch:true});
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
  var enabled=false,busy=false;
  var dataOn=rpc.declare({object:'q10',method:'data_on',expect:{}});
  var dataOff=rpc.declare({object:'q10',method:'data_off',expect:{}});
  function setEnabled(value){
   enabled=!!value;
   mobile.textContent=enabled?'关闭移动数据':'开启移动数据';
   mobile.disabled=busy||value==null;
   call.disabled=busy||!enabled;
  }
  var mobile=q.btn('移动数据',async function(){
   if(busy)return;
   if(enabled&&!window.confirm('关闭后蜂窝 IPv4 和 IPv6 将断开，重启后仍保持关闭。通过蜂窝网络远程管理的连接也会断开。继续吗？'))return;
   var target=!enabled;
   busy=true;setEnabled(enabled);feedback.textContent='正在切换…';
   try{
    var result=await (target?dataOn():dataOff());
    if(result.ok)enabled=target;
    feedback.textContent=result.error||(result.ok?(target?'已请求连接，请稍后刷新接口状态。':'已请求断开，Wi-Fi 和有线局域网仍可管理。'):'未收到确认，请刷新。');
    await refresh();
   }catch(e){feedback.textContent='请求失败，请刷新核对状态。';}
   finally{busy=false;setEnabled(enabled);}
  },true);
  var getUSB=rpc.declare({object:'q10',method:'usb_status',expect:{},nobatch:true});
  var getPorts=rpc.declare({object:'q10',method:'ports',expect:{},nobatch:true});
  var usbInfo=E('div',{style:'white-space:pre-line;overflow-wrap:anywhere',role:'status'});
  async function scanUSB(){
   scan.disabled=true;
   try{
    var r=await getUSB(),lines=[];
    if(r.busy){usbInfo.textContent='USB 状态读取中，请稍后刷新';return r;}
    const field=k=>((r.controller||'').split('\n').find(l=>l.startsWith(k+'='))||'').split('=')[1];
    if(r.controller)lines.push('MTU3 '+(field('role')||'—')+' · ID '+field('iddig')+' · '+(field('phase')||'—')+' · BC1.2 '+field('raw'));
    const phase=field('phase'),role=field('role'),legacy=field('profile')==='p16';
    const protocol=['rndis','ncm','ecm'].includes(r.mode)?r.mode.toUpperCase():'USB';
    let state='等待连接';
    if(legacy)state='P16 直供电版仅支持从机';
    else if(r.otg_state==='host-failed')state='主机切换失败，请拔下网卡';
    else if(role==='host')state=(r.ports||[]).some(p=>p.bridge==='br-lan')?'外接网卡已加入 LAN':'主机模式，等待网卡接入 LAN';
    else if(role==='device'&&phase==='data')state=protocol+(r.state==='configured'?' 已连接':' 等待对端识别');
    else if(phase==='track'&&field('verified')==='1')state='快充已验证';
    else if(phase==='verify')state='正在验证快充电压';
    else if(phase==='charger')state='已识别充电器，等待快充条件';
    else if(phase==='recover')state='快充保护，正在重新检测';
    else if(phase==='wait')state='等待连接条件，未确认快充';
    else if(r.attached==='2'||phase==='prepare'||phase==='bc12')state='正在识别数据口或充电器';
    lines.push((r.role_mode==='auto'&&!legacy?'自动识别':'当前状态')+' · '+state);
    if(r.saved&&r.role_mode&&r.saved!==r.role_mode&&!legacy)lines.push('新模式将在重启后生效');
    if(!r.host_boot){
     if(+r.vbus>0)lines.push('USB 输入 '+(+r.vbus/1e6).toFixed(2)+' V');
    }
    else {
     lines.push(r.mode==='host'?'USB 主机总线就绪':'USB 主机总线未就绪');
     lines.push('Type-C 状态 '+(r.attached||'—')+' · CC '+(r.cc||'—')+(+r.vbus>0?' · 输入 '+(+r.vbus/1e6).toFixed(2)+' V':''));
     var otgNames={'host-failed':'USB 主机切换失败','waiting':'等待网卡','disabled':'未启用','sink':'已接电源，禁止输出','cc-error':'Type-C 检测异常','accessory':'附件模式','input-or-busy':'外部供电或充电协商中','shutdown-error':'关闭异常，请立即拔线','config-error':'配置失败','enable-error':'升压失败','i2c-error':'通信异常','role-changed':'接口状态改变','on':'升压已启用','boost-off':'升压已关闭，请拔下网卡检查'};
     lines.push('OTG 反向供电 · '+(otgNames[r.otg_state]||r.otg_state||'等待驱动'));
     (r.devices||[]).forEach(function(d){lines.push('USB '+d.id+' · '+d.speed+' Mbps · '+((d.drivers||[]).join(', ')||'无接口驱动'));});
     if(!(r.devices||[]).length)lines.push('未识别到 USB 设备');
     else if(!(r.ports||[]).length)lines.push('已识别 USB 设备，未发现网卡接口');
     (r.ports||[]).forEach(function(p){lines.push(p.name+' · '+p.driver+' · '+(p.bridge==='br-lan'?'已加入 LAN':p.bridge||'未桥接')+' · '+(p.link==='1'?'网线已连接'+(+p.speed>0?' '+p.speed+' Mbps':''):'网线无链路'));});
    }
    usbInfo.textContent=lines.join('\n');
    return r;
   }catch(e){usbInfo.textContent='读取失败，请稍后重试。';}
   finally{scan.disabled=false;}
  }
  var scan=q.btn('刷新网卡状态',scanUSB);
  var saveReport=q.btn('导出 USB 诊断',async function(){
   let r;
   try { r=await getPorts(); }catch(e){notice.textContent='诊断读取失败，请稍后重试。';return;}
   if(!r||r.busy){notice.textContent='诊断读取中，请稍后重试。';return;}
   var url=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}));
   var a=E('a',{href:url,download:'Q10-USB-Lab37-'+Date.now()+'.json'});
   document.body.appendChild(a);a.click();a.remove();setTimeout(function(){URL.revokeObjectURL(url);},2000);
  });
  function update(s){
   if(/^md1:5(?:\D|$)/.test(s.modem||'')){
    s.modem+=' · 基带异常'+(s.md_nr_assert?' · 日志出现 NR SLM 8013':'')+(s.md_ccci_assert?' · 日志出现 CCCI 2031':'')+'。请在重启前导出内核和系统日志。';
   }
   setEnabled(s.data_enabled);s.mobile=enabled?'已开启':'已关闭';
   if(/STATE_(OFF)?EMPTY|NOT_INSERTED/.test(s.sim||'')){
    s.registration=s.registration||'未检测到 SIM，暂无法注册';
    s.state='未检测到 SIM · 请断电检查卡槽与卡片，识别后自动重拨';
   }else if(s.state==='sim_locked')s.state='SIM 已锁定，请检查 PIN / PUK 或卡片限制';
   Object.keys(rows).forEach(function(k){rows[k].textContent=s[k]==null||s[k]===''?'等待基带就绪':String(s[k]);});
   ['lan','cellular','cellular6'].forEach(function(k){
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
    .catch(function(e){feedback.textContent=String(e);}).finally(function(){call.disabled=!enabled;});
  },true);
  var input=E('input',{type:'text',value:'AT+CSQ',maxlength:256,'aria-label':'快速 AT 命令',autocomplete:'off'});
  var run=q.btn('执行',function(){
   if(!input.value.trim()){input.focus();return;}
   run.disabled=true;output.textContent='正在执行…';
   return sendAT(input.value.trim()).then(function(r){output.textContent=r.response||r.error||JSON.stringify(r);})
    .catch(function(e){output.textContent=String(e);}).finally(function(){run.disabled=false;});
  },true);
  var notice=q.note(),pick=E('select',{'aria-label':'USB 模式'},[
   ['auto','自动 · 电脑 RNDIS / 外接网卡 LAN / 充电器快充'],['rndis','固定 RNDIS · Windows'],['ecm','CDC-ECM · 手机以太网'],['ncm','CDC-NCM · 手机以太网'],['host','主机 · USB 网卡接 LAN']
  ].map(function(p){return E('option',{value:p[0]},[p[1]]);}));
  pick.value=data.usb_mode||'rndis';
  let saved=pick.value, saving=false, restarting=false;
  function promptRestart(mode){
   const later=q.btn('稍后重启',()=>ui.hideModal());
   const now=q.btn('立即重启',async()=>{
    if(restarting)return;
    restarting=true;later.disabled=now.disabled=true;
    try{
     const rc=await reboot();
     if(rc!==0)throw Error('重启请求未成功');
     ui.showModal('正在重启',[E('p',{class:'spinning'},'等待设备重新连接…')]);
     ui.awaitReconnect();
    }catch(e){
     restarting=false;later.disabled=now.disabled=false;
     ui.hideModal();notice.textContent='模式已保存，重启请求失败，请手动重启。';
    }
   },true);
   ui.showModal('立即重启 Q10？',[
    E('p',{},mode==='host'?'重启后将启用 USB 主机模式，USB 管理会断开，请通过 Wi-Fi 重新连接。':'重启后 USB 模式生效，网络将短暂断开。'),
    q.tools([later,now])]);
  }
  var save=q.btn('保存模式',async function(){
   if(saving||restarting)return;
   const target=pick.value;
   if(target===saved){notice.textContent='模式未改变';return;}
   saving=true;save.disabled=pick.disabled=true;
   try{
    const r=await saveUSB(target);
    if(!r||!r.ok||r.error){notice.textContent=r&&r.error||'保存失败';return;}
    saved=target;notice.textContent='已保存，重启后生效。';promptRestart(target);
   }catch(e){notice.textContent='保存失败，请刷新后重试。';}
   finally{saving=false;save.disabled=pick.disabled=false;}
  },true);
  const mdCall=rpc.declare({object:'q10',method:'md_check',expect:{}});
  const info=q.note('只读对比 A/B 基带镜像的两个原始参考片段。不读取设备号码，不写入。');
  const check=q.btn('检查基带固件',async()=>{
   check.disabled=true;info.textContent='正在核对…';
   const names={match:'参考片段一致',different:'参考片段不同，可能为其他版本',geometry:'分区规格不匹配',unknown:'无法读取'};
   try{const x=await mdCall();info.textContent=['a','b'].map(k=>'md1img_'+k+' · '+(names[x[k]]||names.unknown)).join('　/　')}
   catch(e){info.textContent='读取失败'}finally{check.disabled=false}
  });
  var root=q.page('基带与USB',[
   q.panel('蜂窝网络',[group([['model','设备'],['state','服务状态'],['modem','基带状态'],['sim','SIM'],['registration','网络注册'],['operator','运营商'],['signal','CSQ 信号'],['extended_signal','CESQ 信号'],['timezone','系统时间']])],q.btn('刷新',refresh)),
   q.panel('网络接口',[group([['mobile','移动数据'],['usb_peer','USB 对端'],['lan','LAN · USB 与无线'],['cellular','蜂窝 IPv4'],['cellular6','蜂窝 IPv6']]),
    q.tools([mobile,call,E('a',{class:'q-action',href:L.url('admin','services','q10-apn')},['APN 设置'])]),feedback]),
   data.usb_mode?q.panel('USB-C 工作模式',[E('div',{class:'q-formline'},[pick,save]),
    q.note('普通版自动模式下可直接换线，无需重启。接电脑使用 RNDIS，接外置网卡加入 LAN，接兼容充电器且条件满足时尝试快充。更改模式需重启一次。'),
    q.note('手机使用 Q10 网络时，请让手机充当 USB 主机，按手机驱动选择 ECM 或 NCM。P16 直供电版不支持外接网卡。'),
    q.note('支持 RTL8150/8152/8153/8156、ASIX、LAN78xx、SMSC、SR9700/9800、AQC111'),notice,usbInfo,q.tools([scan,saveReport])]):E('span',{hidden:true}),
   q.panel('基带固件检查',[info,q.tools([check])]),
   q.panel('快速 AT 命令',[E('div',{class:'q-formline'},[input,run]),output],E('a',{class:'q-action',href:L.url('admin','services','q10-at')},['AT 工具']))
  ]);
  update(data);scanUSB();poll.add(refresh,30);poll.add(scanUSB,5);return root;
 }
});
