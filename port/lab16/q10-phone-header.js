'use strict';
'require baseclass';
'require rpc';
'require poll';
var phone=rpc.declare({object:'q10',method:'phone',expect:{}});
function svg(paths){var root=document.createElementNS('http://www.w3.org/2000/svg','svg');root.setAttribute('viewBox','0 0 24 24');root.setAttribute('width','19');root.setAttribute('height','19');root.setAttribute('fill','none');root.setAttribute('stroke','currentColor');root.setAttribute('stroke-width','1.7');root.setAttribute('aria-hidden','true');paths.forEach(function(p){var node=document.createElementNS(root.namespaceURI,p[0]);Object.keys(p[1]).forEach(function(k){node.setAttribute(k,p[1][k]);});root.appendChild(node);});return root;}
function start(){
 var target=document.getElementById('indicators');if(!target||document.getElementById('q10-phone-header'))return;
 var style=E('style',{},'#q10-phone-header{display:inline-flex;align-items:center;gap:6px;margin-right:9px;white-space:nowrap}#q10-phone-header a{display:inline-flex;align-items:center;gap:6px;padding:4px 8px;border:1px solid currentColor;border-radius:7px;color:inherit;font-size:12px;line-height:20px;text-decoration:none;background:transparent;font-variant-numeric:tabular-nums}#q10-phone-header a:hover{background:rgba(128,128,128,.15)}#q10-phone-header .q10-bars{height:14px;display:inline-flex;align-items:flex-end;gap:2px}#q10-phone-header .q10-bars i{display:block;width:3px;border-radius:1px;background:currentColor}#q10-phone-header .q10-dot{width:6px;height:6px;border-radius:50%;background:#999}@media(max-width:750px){#q10-phone-header{gap:3px;margin-right:4px}#q10-phone-header a{padding:3px 5px;gap:3px}#q10-phone-header .q10-rsrp{display:none}}');document.head.appendChild(style);
 var rat=E('span',{},'—'),signal=E('span',{class:'q10-rsrp'},'—'),bars=E('span',{class:'q10-bars'},[4,7,10,14].map(function(h){return E('i',{style:'height:'+h+'px;opacity:.2'});}));
 var dot=E('i',{class:'q10-dot'}),imsText=E('span',{},'IMS —');
 var batteryFill=['rect',{x:4,y:8,width:0,height:8,rx:1,fill:'currentColor',stroke:'none'}];
 var battery=svg([['rect',{x:2,y:6,width:18,height:12,rx:2}],['path',{d:'M22 10v4'}],batteryFill]),percent=E('span',{},'—%');
 var radioLink=E('a',{href:L.url('admin/status/q10'),title:'蜂窝网络状态'},[rat,bars,signal]);
 var imsLink=E('a',{href:L.url('admin/status/q10'),title:'IMS 注册状态'},[dot,imsText]);
 var batteryLink=E('a',{href:L.url('admin/system/q10-power'),title:'电池电量（根据电压估算）'},[battery,percent]);
 var root=E('div',{id:'q10-phone-header','aria-label':'设备状态'},[radioLink,imsLink,E('a',{href:L.url('admin/services/q10-sms'),title:'短信收发'},[svg([['rect',{x:2,y:4,width:20,height:16,rx:2}],['path',{d:'m3 6 9 7 9-7'}]]),E('span',{},'短信')]),batteryLink]);
 var sms=root.children[2],badge=E('span',{'class':'q10-unread','aria-live':'polite'});
 sms.appendChild(badge);sms.style.position='relative';
 imsLink.href=L.url('admin/services/q10-dial');imsLink.title='打开拨号盘';
 var design=target.parentNode.matches('header > .fill > .container');
 if(design){
  root.classList.add('q10-design');
  var align=function(){root.style.right=(parseFloat(getComputedStyle(target).right)||0)+target.getBoundingClientRect().width+8+'px';};
  if(window.ResizeObserver)new ResizeObserver(align).observe(target);
  window.addEventListener('resize',align);align();
 }
 style.textContent+='#q10-phone-header.q10-design{position:absolute;top:50%;transform:translateY(-50%);margin:0;z-index:1}#q10-phone-header .q10-unread{position:absolute;right:-6px;top:-8px;border-radius:12px;background:#df324d;color:white;min-width:17px;text-align:center;padding:0 4px;line-height:17px;font-size:11px;box-sizing:border-box;font-weight:700}#q10-phone-header .q10-unread:empty{display:none}@media(max-width:820px){#q10-phone-header .q10-rsrp,#q10-phone-header a:nth-child(3)>span:first-of-type{display:none}#q10-phone-header.q10-design~.brand,header>.fill>.container:has(.q10-design)>.brand{display:none!important}}@media(max-width:520px){#q10-phone-header a:nth-child(2) span,#q10-phone-header .q10-bars{display:none}#q10-phone-header a:nth-child(2):after{content:"IMS"}#q10-phone-header a{font-size:11px;padding:3px}}';
 const readTraffic=rpc.declare({object:'q10',method:'traffic',expect:{}});
 const rx=E('span',{},'↓ —'),tx=E('span',{},'↑ —');
 const speed=E('a',{class:'q10-speed',title:'蜂窝网络实时流量 · 下载 / 上传',href:L.url('admin/services/nlbw')},[rx,tx]);
 root.appendChild(speed);
 style.textContent+='#q10-phone-header a.q10-speed{display:grid;grid-template-columns:1fr;gap:0;line-height:12px;font-size:11px;padding:2px 6px;min-width:6.4em;text-align:right}#q10-phone-header .q10-speed span{display:block}@media(max-width:560px){#q10-phone-header a.q10-speed{font-size:10px;min-width:5.4em;padding:2px 3px}#q10-phone-header a:nth-child(4)>svg{display:none}}@media(max-width:390px){#q10-phone-header a:nth-child(2):after{display:none}#q10-phone-header a:nth-child(2){border:0}}';
 let prev=null;
 function unit(v){
  const u=['B/s','KB/s','MB/s','GB/s'];let i=0;
  while(v>=1000&&i<3){v/=1000;i++;}
  return v.toFixed(i&&v<100?1:0)+u[i];
 }
 function traffic(){
  return readTraffic().then(s=>{
   const dt=prev?s.t-prev.t:0;
   const ok=s.dev&&prev&&s.dev===prev.dev&&dt>0&&dt<15&&s.rx>=prev.rx&&s.tx>=prev.tx;
   rx.textContent='↓ '+(ok?unit((s.rx-prev.rx)/dt):'—');
   tx.textContent='↑ '+(ok?unit((s.tx-prev.tx)/dt):'—');
   prev=s;
  }).catch(()=>{prev=null;rx.textContent='↓ —';tx.textContent='↑ —';});
 }
 target.parentNode.insertBefore(root,target);
 traffic();poll.add(traffic,2);
 function unread(n){badge.textContent=n>0?(n>99?'99+':String(n)):'';sms.title=n==null?'短信收发':('未读短信 '+n+' 条');}
 window.addEventListener('q10-inbox-read',function(){unread(0);});
 function update(s){
  var b=s.ready&&s.battery||{},fast=b.available&&b.fastcharging===true&&b.charging;
  battery.style.setProperty('color',fast?'#a855f7':'inherit','important');
  if(!s.ready){percent.textContent='—%';battery.lastChild.setAttribute('width',0);batteryLink.title='等待电池读数';return;}unread(s.unread);var level=typeof s.rsrp==='number'?Math.max(0,Math.min(4,Math.ceil((s.rsrp+125)/10))):0;rat.textContent=s.technology||'—';signal.textContent=typeof s.rsrp==='number'?s.rsrp.toFixed(1)+' dBm':'—';Array.from(bars.children).forEach(function(b,i){b.style.opacity=i<level?'1':'.2';});
  var ims=s.ims||{};dot.style.background=ims.registered?'#42b983':'#e6a23c';imsText.textContent=ims.registered?(ims.voice?'IMS 语音':'IMS 短信'):'IMS 未注册';
  percent.textContent=b.available?((b.charging?'⚡ ':'')+b.percent+'%'):'—%';battery.lastChild.setAttribute('width',b.available?Math.max(0,Math.min(14,b.percent*14/100)):0);batteryLink.title=b.available?((fast?'9 V 快充 · ':'')+b.voltage_v.toFixed(3)+' V'+(b.estimated?' · 电量为估算值':'')+' · 供电管理'):'等待电池读数';
 }
 poll.add(function(){return phone().then(update).catch(function(){update({});root.title='状态读取暂不可用';});},10);phone().then(update).catch(function(){});
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);else start();
return baseclass.extend({});
