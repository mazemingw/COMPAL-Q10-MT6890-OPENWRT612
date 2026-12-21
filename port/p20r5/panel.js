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
  var getPorts=rpc.declare({object:'q10',method:'ports',expect:{}});
  var usbInfo=E('div',{style:'white-space:pre-line;overflow-wrap:anywhere',role:'status'});
  async function scanUSB(){
   scan.disabled=true;
   try{
    var r=await getPorts(),lines=[];
    if(!r.host_boot)lines.push('当前 '+(r.mode||'offline').toUpperCase()+' · 需保存主机模式并重启后才能使用网卡。');
    else {
     lines.push(r.mode==='host'?'USB 主机总线就绪':'主机总线未就绪，请导出诊断和内核日志。');
     lines.push('Type-C 状态 '+(r.attached||'—')+' · CC '+(r.cc||'—')+(r.vbus?' · VBUS '+(+r.vbus/1e6).toFixed(2)+' V':''));
     (r.devices||[]).forEach(function(d){lines.push('USB '+d.id+' · '+d.speed+' Mbps · '+((d.drivers||[]).join(', ')||'无接口驱动'));});
     if(!(r.devices||[]).length)lines.push('未枚举到 USB 设备。请检查独立供电和 OTG 转接，再尝试翻转插头。');
     else if(!(r.ports||[]).length)lines.push('已识别 USB 设备，未出现网卡接口。请核对设备 ID 和驱动。');
     (r.ports||[]).forEach(function(p){lines.push(p.name+' · '+p.driver+' · '+(p.bridge==='br-lan'?'已加入 LAN':p.bridge||'未桥接')+' · '+(p.link==='1'?'网线已连接'+(+p.speed>0?' '+p.speed+' Mbps':''):'网线无链路'));});
    }
    usbInfo.textContent=lines.join('\n');
    return r;
   }catch(e){usbInfo.textContent='读取失败，请稍后重试。';}
   finally{scan.disabled=false;}
  }
  var scan=q.btn('刷新网卡状态',scanUSB);
  var saveReport=q.btn('导出 USB 诊断',async function(){
   var r=await scanUSB();if(!r)return;
   var url=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}));
   var a=E('a',{href:url,download:'Q10-USB-R5-'+Date.now()+'.json'});
   document.body.appendChild(a);a.click();a.remove();setTimeout(function(){URL.revokeObjectURL(url);},2000);
  });
