'use strict';
'require view';
'require rpc';
'require poll';
var records=rpc.declare({object:'q10',method:'records',params:['kind','op','id']});
var dtmf=rpc.declare({object:"q10",method:"dtmf",params:["key"],nobatch:true});
var dial=rpc.declare({object:'q10',method:'dial',params:['number']});
function cmd(method){return rpc.declare({object:'q10',method:method});}
var hang=cmd('hangup'),answer=cmd('answer'),statusCall=cmd('call_status');
var media=rpc.declare({object:'q10',method:'voice',params:['op','token','pcm'],nobatch:true});
return view.extend({
 handleSaveApply:null,handleSave:null,handleReset:null,
 render:function(){
  var input=E('input',{type:'tel',inputmode:'tel',autocomplete:'off',maxlength:'22',placeholder:'输入电话号码','aria-label':'电话号码'});
  var state=E('strong',{},'正在查询'),note=E('div',{role:'status'}),info=E('div',{},'语音未开启'),ims=E('span',{},'IMS —');
  var busy=false,connected=false,bridge=null,refreshing=false,opening=false;
  function btn(text,cls,fn){var b=E('button',{type:'button',class:cls},text);b.addEventListener('click',fn);return b;}
  var tone=null;
  function silence(){if(tone){tone.close().catch(function(){});tone=null;}}
  async function busyTone(){
   if(connected||bridge&&bridge.token)return;
   silence();
   try{
    var c=tone=new (window.AudioContext||window.webkitAudioContext)();
    await c.resume();
    if(c!==tone)return;
    var wave=c.createOscillator(),gain=c.createGain(),t=c.currentTime+.03;
    wave.frequency.value=425;gain.gain.value=0;wave.connect(gain);gain.connect(c.destination);
    for(var i=0;i<3;i++,t+=.70){
     gain.gain.setValueAtTime(0,t);gain.gain.linearRampToValueAtTime(.04,t+.01);
     gain.gain.setValueAtTime(.04,t+.34);gain.gain.linearRampToValueAtTime(0,t+.35);
    }
    wave.onended=function(){if(c===tone)silence();};wave.start();wave.stop(t);
   }catch(e){silence();info.textContent='浏览器无法播放提示音';}
  }
  function stop(msg){
   silence();
   var a=bridge;bridge=null;
   if(a){
    clearTimeout(a.timer);clearTimeout(a.expire);
    if(a.stream)a.stream.getTracks().forEach(function(t){t.stop();});
    if(a.proc){a.proc.onaudioprocess=null;a.proc.disconnect();}
    if(a.ctx)a.ctx.close().catch(function(){});
    if(a.token)media('close',a.token,'').catch(function(){});
   }
   mute.hidden=true;voice.textContent=connected?'开启浏览器语音':'准备语音';info.textContent=msg||'语音未开启';
  }
  function play(a,str){
   if(!str)return;
   var raw=atob(str),ar=new Uint8Array(raw.length);
   for(var i=0;i<ar.length;i++)ar[i]=raw.charCodeAt(i);
   var pcm=new Int16Array(ar.buffer),buf=a.ctx.createBuffer(1,pcm.length,16000),ch=buf.getChannelData(0);
   for(var j=0;j<pcm.length;j++)ch[j]=pcm[j]/32768;
   var src=a.ctx.createBufferSource();src.buffer=buf;src.connect(a.ctx.destination);
   if(a.next<a.ctx.currentTime)a.next=a.ctx.currentTime+0.08;
   if(a.next>a.ctx.currentTime+0.45)return;
   src.start(a.next);a.next+=buf.duration;
  }
  async function pump(a){
   if(bridge!==a)return;
   try{
    var start=performance.now(),data=new Int16Array(a.queue.splice(0,3200));
    var r=await media('frame',a.token,btoa(String.fromCharCode.apply(null,new Uint8Array(data.buffer))));
    if(a!==bridge)return;
    if(r.error)throw Error(r.error);
    if(r.reason)throw Error(['','基带写入失败','上行帧格式不匹配','基带要求共享内存模式','下行帧格式不匹配','等待双向音频超时'][r.reason]+' · 阶段 '+r.stage+' · ↑ '+r.ul+' ↓ '+r.dl);
    play(a,r.pcm);
    info.textContent=(r.ul&&r.dl?'双向帧传输':'等待基带音频')+' · ↑ '+r.ul+' ↓ '+r.dl;
    a.timer=setTimeout(function(){pump(a);},Math.max(0,80-(performance.now()-start)));
   }catch(e){if(a===bridge)stop(e.message||String(e));}
  }
  async function startMedia(){
   if(bridge){stop();return;}
   if(opening)return;
   if(!window.isSecureContext||!navigator.mediaDevices){info.textContent='请通过受信任的 HTTPS 打开此页面';return;}
   opening=true;
   var a=bridge={queue:[],next:0};
   try{
    a.ctx=new (window.AudioContext||window.webkitAudioContext)();await a.ctx.resume();
    if(a!==bridge)return;
    info.textContent='请允许此网站使用麦克风';
    var stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true}});
    if(a!==bridge){stream.getTracks().forEach(function(t){t.stop();});return;}
    stream.getAudioTracks().forEach(function(t){t.enabled=false;});
    a.stream=stream;
    voice.textContent='取消准备';info.textContent='语音已准备，麦克风静音。接通后自动开启，90 秒未接通将退出。';
    a.expire=setTimeout(function(){if(bridge===a&&!a.token)stop('准备超时，麦克风已释放');},90000);
    await tick();
    if(connected&&a===bridge)await connect(a);
   }catch(e){if(a===bridge)stop(e.name==='NotAllowedError'?'请在网站权限及系统隐私设置允许麦克风':e.message||String(e));}finally{opening=false;}
  }
  async function connect(a){
   if(!a||a!==bridge||!a.stream||a.token||!connected)return;
   silence();clearTimeout(a.expire);
   var stream=a.stream;
   try{
    a.token=Array.from(crypto.getRandomValues(new Uint8Array(16)),function(b){return b.toString(16).padStart(2,'0');}).join('');
    info.textContent='正在连接基带音频…';
    var r=await media('open',a.token,'');
    if(a!==bridge){media('close',a.token,'').catch(function(){});return;}
    if(r.error)throw Error(r.error);
    stream.getAudioTracks().forEach(function(t){t.enabled=true;});
    var src=a.ctx.createMediaStreamSource(stream),fraction=0;
    a.proc=a.ctx.createScriptProcessor(1024,1,1);
    a.proc.onaudioprocess=function(e){
     var x=e.inputBuffer.getChannelData(0),step=a.ctx.sampleRate/16000;
     for(;fraction<x.length;fraction+=step)a.queue.push(Math.round(Math.max(-1,Math.min(1,x[Math.floor(fraction)]))*32767));
     fraction-=x.length;
     if(a.queue.length>3200)a.queue.splice(0,a.queue.length-3200);
    };
    src.connect(a.proc);a.proc.connect(a.ctx.destination);
    voice.textContent='关闭浏览器语音';mute.hidden=false;mute.textContent='静音';pump(a);
   }catch(e){if(a===bridge)stop(e.name==="NotAllowedError"?"麦克风权限被拒绝，请检查浏览器站点权限和系统隐私设置":e.message||String(e));}finally{opening=false;}
  }
  var voice=btn('准备语音','talk',startMedia),mute=btn('静音','',function(){
   if(!bridge||!bridge.stream)return;
   var t=bridge.stream.getAudioTracks()[0];t.enabled=!t.enabled;mute.textContent=t.enabled?'静音':'取消静音';bridge.queue=[];
  });mute.hidden=true;
  var history=E('div',{style:'display:grid;gap:10px'});
  async function recent(){
   try{
    var r=await records('call','list',0);
    if(r.error)throw Error(r.error);
    history.replaceChildren();
    if(!Array.isArray(r.items)||!r.items.length){history.textContent='暂无拨号记录';return;}
    r.items.forEach(function(i){
     var row=E('div',{style:'display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;align-items:center;border-top:1px solid #8884;padding-top:10px'},[
      E('div',{},[btn(i.number,'',function(){input.value=i.number;input.focus();}),E('small',{style:'display:block'},[i.time+' · '+i.text])]),
      btn('删除','',async function(){
       if(!window.confirm('删除这条本机拨号记录？'))return;
       try{var result=await records('call','delete',i.id);if(!result.ok)throw Error(result.error);await recent();}
       catch(e){note.textContent=String(e);}
      })
     ]);history.appendChild(row);
    });
   }catch(e){history.textContent='读取失败，请刷新后重试';}
  }
  function action(fn,label){
   if(busy)return;busy=true;note.textContent=label;
   Promise.resolve().then(fn).then(function(r){
    if(r.busy){stop('对方忙线');busyTone();}
    if(r.saved===false){note.textContent='拨号已请求，但未能保存历史记录';return;}
    note.textContent=r.error||(!r.ok?(r.output||'请求失败'):'请求已提交');
   }).catch(function(e){note.textContent=String(e);}).finally(function(){busy=false;tick();recent();});
  }
  var call=btn('拨打','go',function(){silence();if(!input.value.trim()){input.focus();return;}action(function(){return dial(input.value.trim());},'正在拨号…');});
  var take=btn('接听','go',function(){action(answer,'正在接听…');});take.hidden=true;
  var end=btn('挂断','end',function(){cancelKeys();connected=false;stop();action(hang,'正在挂断…');});
  var pending=[],sending=false,epoch=0;
  function cancelKeys(){pending=[];epoch++;}
  async function keys(k){
   if(!connected){if(input.value.length<22)input.value+=k;return;}
   if(pending.length>=16){note.textContent='请等待前面的按键发送完成';return;}
   pending.push(k);
   if(sending)return;
   sending=true;
   var session=epoch;
   try{
    while(connected&&pending.length&&session===epoch){
     note.textContent='正在发送菜单按键…';
     var result=await dtmf(pending.shift());
     if(session!==epoch)return;
     if(!result.ok)throw Error(result.error||'基带未确认');
     note.textContent='菜单按键已发送';
     await new Promise(function(resolve){setTimeout(resolve,110);});
    }
   }catch(e){if(session===epoch){cancelKeys();note.textContent=String(e);}}
   finally{sending=false;}
  }
  var pad=E('div',{class:'keys'},Array.from('123456789*0#',function(k){
   var b=btn(k,'key',function(){keys(k);});
   if(k==='0')b.title='国际号码可在输入框输入 +';return b;
  }));
  var panel=E('section',{id:'q10-dialer'},[
   E('div',{class:'line'},[state,ims]),
   E('div',{class:'number'},[input,btn('⌫','',function(){input.value=input.value.slice(0,-1);})]),pad,
   E('div',{class:'actions'},[call,take,end,btn('清空','',function(){input.value='';})]),note,
   E('div',{class:'actions'},[voice,mute]),info,
   E('small',{},'可在拨号前准备语音，接通后自动解除静音。离开页面会释放麦克风，不会挂断电话。'),
   btn('试听忙音 · 425 Hz','',busyTone),E('strong',{},'最近拨号'),history]);
  recent();
  if(!window.isSecureContext){
   var url=new URL(location.href);url.protocol='https:';url.port='';
   panel.appendChild(E('a',{href:url.href},'切换至 HTTPS 使用麦克风'));
  }
  function tick(){
   if(refreshing)return;
   refreshing=true;
   return statusCall().then(function(r){
    if(r.error)throw Error(r.error);
    if(connected&&!r.active){cancelKeys();note.textContent='';}
    if(!connected&&r.active)note.textContent='已接通 · 按数字、* 或 # 操作语音菜单';
    connected=!!r.active;input.readOnly=connected;
    if(!bridge)voice.textContent=connected?'开启浏览器语音':'准备语音';
    if(bridge&&r.state!=null)bridge.sawCall=true;
    if(connected){silence();if(bridge)connect(bridge);}
    else if(bridge&&(bridge.token||(bridge.sawCall&&r.state==null)))stop('通话已结束或暂停');
    take.hidden=!r.ringing;call.hidden=!!r.ringing;call.disabled=r.state!=null;
    state.textContent=(['通话中','保持中','正在拨号','等待接听','来电','呼叫等待'][r.state]||'待机')+(r.number?' · '+r.number:'');
    ims.textContent=/^Registered/i.test(r.ims)?'IMS 已注册':'IMS 未注册';
   }).catch(function(){if(bridge)stop('状态查询失败');connected=false;cancelKeys();input.readOnly=false;state.textContent='通话状态不可用';}).finally(function(){refreshing=false;});
  }
  panel.addEventListener('keydown',function(e){
   if(connected&&!e.repeat&&!e.altKey&&!e.ctrlKey&&!e.metaKey&&/^[0-9*#]$/.test(e.key)){e.preventDefault();keys(e.key);}
  });
  window.addEventListener('pagehide',function(){cancelKeys();stop();},{once:true});
  poll.add(tick,3);tick();
  var css='#q10-dialer{box-sizing:border-box;max-width:410px;width:100%;margin:16px auto;padding:20px;display:grid;gap:14px;border:1px solid #8885;border-radius:20px;background:#8881;font-size:14px}#q10-dialer .line,#q10-dialer .number,#q10-dialer .actions{display:flex;gap:8px;align-items:center;justify-content:space-between}#q10-dialer .keys{display:grid;gap:9px;grid-template-columns:repeat(3,minmax(0,1fr))}#q10-dialer button{display:flex;align-items:center;justify-content:center;height:44px!important;line-height:1!important;min-width:0;width:auto;padding:0 14px!important;border:none;box-shadow:none;border-radius:14px;background:#8883;color:inherit;cursor:pointer;font-size:15px;margin:0}#q10-dialer .key{height:55px!important;font-size:23px}#q10-dialer .actions button{flex:1}#q10-dialer button[hidden]{display:none!important}#q10-dialer button:disabled{opacity:.45;cursor:default}#q10-dialer button:hover:not(:disabled){filter:brightness(1.2);outline:1px solid #8888}#q10-dialer .go{background:#128467;color:white}#q10-dialer .end{background:#be3a49;color:white}#q10-dialer .talk{background:#24659d;color:white}#q10-dialer input{flex:1;min-width:0;width:100%;height:48px;text-align:center;font-size:21px;letter-spacing:1px}#q10-dialer small{opacity:.8;line-height:1.6}#q10-dialer [role=status]:empty{display:none}';
  return E('div',{},[E('style',{},css),E('h2',{},'拨号盘'),panel]);
 }
});
