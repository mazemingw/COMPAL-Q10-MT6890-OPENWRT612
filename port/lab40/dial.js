'use strict';
'require view';
'require rpc';
'require poll';
var records=rpc.declare({object:'q10',method:'records',params:['kind','op','id']});
var dtmf=rpc.declare({object:"q10",method:"dtmf",params:["key"],nobatch:true});
var dial=rpc.declare({object:'q10',method:'dial',params:['number']});
function cmd(method){return rpc.declare({object:'q10',method:method});}
var hang=cmd('hangup'),answer=cmd('answer'),statusCall=rpc.declare({object:'q10',method:'call_status',params:['mode'],nobatch:true});
var media=rpc.declare({object:'q10',method:'voice',params:['op','token','pcm'],nobatch:true});
/* Mono 16 kHz PCM. Preserve interpolation phase between render quanta.
 * Both the worklet and the compatibility callback use this same framer. */
function makeFramer(rate,emit){
 let phase=0,prev=0,frame=new Int16Array(320),used=0;
 return function(samples){
  for(let i=0;i<samples.length;i++){
   const v=samples[i];
   phase+=16000;
   while(phase>=rate){
    phase-=rate;
    const y=v+(prev-v)*phase/16000;
    frame[used++]=Math.round(30000*Math.tanh(y*.92));
    if(used===320){emit(frame);frame=new Int16Array(320);used=0;}
   }
   prev=v;
  }
 };
}
function registerCapture(){
 class Capture extends AudioWorkletProcessor {
  constructor(){
   super();this.generation=0;this.reset();
   this.port.onmessage=e=>{this.generation=e.data;this.reset();};
  }
  reset(){
   this.feed=makeFramer(sampleRate,frame=>{
    this.port.postMessage({frame,generation:this.generation,at:currentTime},[frame.buffer]);
   });
  }
  process(inputs,outputs){
   if(outputs[0]&&outputs[0][0])outputs[0][0].fill(0);
   if(inputs[0]&&inputs[0][0])this.feed(inputs[0][0]);
   return true;
  }
 }
 registerProcessor('q10-mic-39',Capture);
}
return view.extend({
 handleSaveApply:null,handleSave:null,handleReset:null,
 render:function(){
  var input=E('input',{type:'tel',inputmode:'tel',autocomplete:'off',maxlength:'22',placeholder:'输入电话号码','aria-label':'电话号码'});
  var state=E('strong',{},'正在查询'),note=E('div',{role:'status'}),info=E('div',{},'语音未开启'),ims=E('span',{},'IMS —');
  var busy=false,connected=false,bridge=null,refreshing=false,localCall=false,disposed=false,optOut=false,ringing=false,folded=false,seq=0,radioBusy=false,nextRadio=0;
  function btn(text,cls,fn){var b=E('button',{type:'button',class:cls},text);b.addEventListener('click',fn);return b;}
  var tone=null,hadCall=false,outgoing=0,ending=false;
  function silence(){if(tone){tone.close().catch(function(){});tone=null;}}
  function playTone(ring){
   silence();
   try{
    const c=tone=new (window.AudioContext||window.webkitAudioContext)();
    const g=c.createGain();g.gain.value=0;g.connect(c.destination);
    const start=c.currentTime+.02,period=ring?6:.5,duration=ring?2:.25,count=ring?20:3;
    for(let i=0;i<count;i++){
     let t=start+i*period;
     g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.105,t+.012);
     g.gain.setValueAtTime(.105,t+duration-.012);g.gain.linearRampToValueAtTime(0,t+duration);
    }
    const pair=ring?[440,480]:[480,620];
    pair.forEach((hz,i)=>{
     const osc=c.createOscillator();osc.frequency.value=hz;osc.connect(g);
     if(!i)osc.onended=()=>{if(c===tone)silence();};
     osc.start(start);osc.stop(start+(count-1)*period+duration+.02);
    });
    c.resume().catch(()=>{if(c===tone)silence();});
   }catch(e){silence();}
  }
  function busyTone(){if(!connected)playTone(false);}
  function finished(){
   localCall=false;showIncoming({});outgoing=0;hadCall=false;ending=false;connected=false;cancelKeys();
   stop('通话结束');busyTone();
  }
  var metrics=E('small',{style:'display:block;line-height:1.7;overflow-wrap:anywhere'},'等待语音接通');
  const diagnostics=E('details',{},[E('summary',{},'上行音频诊断'),metrics]);
  function stop(msg){
   if(!outgoing)silence();
   var a=bridge;bridge=null;
   if(a){
    clearTimeout(a.timer);clearTimeout(a.expire);
    if(a.stream)a.stream.getTracks().forEach(function(t){t.stop();});
    if(a.proc){
     if(a.proc.port){a.proc.port.onmessage=null;a.proc.port.close();}
     else a.proc.onaudioprocess=null;
     a.proc.disconnect();
    }
    a.queue.length=0;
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
   for(var j=0;j<pcm.length;j++)ch[j]=pcm[j]/40960;
   var src=a.ctx.createBufferSource();src.buffer=buf;src.connect(a.ctx.destination);
   if(a.next<a.ctx.currentTime)a.next=a.ctx.currentTime+0.105;
   if(a.next>a.ctx.currentTime+0.45)return;
   src.start(a.next);a.next+=buf.duration;
  }
  function enqueue(a,frame,generation,at){
   if(a!==bridge||a.muted||generation!==a.generation)return;
   if(a.ctx.currentTime-at>.32){a.skipped++;return;}
   if(a.queue.length>=16){a.queue.shift();a.skipped++;}
   a.queue.push({frame,at});
  }
  async function capture(a){
   const ctx=a.ctx;
   if(ctx.audioWorklet && window.AudioWorkletNode){
    let url;
    try{
     url=URL.createObjectURL(new Blob([makeFramer.toString(),'\n(',registerCapture.toString(),')();'],{type:'text/javascript'}));
     await ctx.audioWorklet.addModule(url);
     if(a!==bridge)return;
     a.proc=new AudioWorkletNode(ctx,'q10-mic-39',{numberOfInputs:1,numberOfOutputs:1,outputChannelCount:[1],channelCount:1,channelCountMode:'explicit'});
     a.proc.port.onmessage=({data})=>enqueue(a,data.frame,data.generation,data.at);
     a.proc.onprocessorerror=()=>{if(a===bridge)stop('采集线程异常，请重新开启语音');};
     a.kind='AudioWorklet';
    }catch(e){if(a!==bridge)return;}
    finally{if(url)URL.revokeObjectURL(url);}
   }
   if(!a.proc){
    a.kind='兼容采集';
    a.proc=ctx.createScriptProcessor(1024,1,1);
    a.restart=()=>{const gen=a.generation;
     a.feed=makeFramer(ctx.sampleRate,frame=>enqueue(a,frame,gen,ctx.currentTime));};
    a.restart();
    a.proc.onaudioprocess=e=>{
     e.outputBuffer.getChannelData(0).fill(0);
     if(!a.muted)a.feed(e.inputBuffer.getChannelData(0));
    };
   }
  }
  async function pump(a){
   if(bridge!==a||a.sending)return;
   a.sending=true;
   try{
    const start=performance.now(),flush=a.flush||a.muted;
    a.flush=false;
    if(a.sentAt!=null)a.highGap=Math.max(a.highGap,Math.round(start-a.sentAt));
    a.sentAt=start;
    while(a.queue.length && a.ctx.currentTime-a.queue[0].at>.32){a.queue.shift();a.skipped++;}
    const batch=flush?[]:a.queue.splice(0,10);
    const data=new Int16Array(batch.length*320);
    batch.forEach((item,i)=>data.set(item.frame,i*320));
    const r=await media(flush?'mute':'frame',a.token,btoa(String.fromCharCode.apply(null,new Uint8Array(data.buffer))));
    if(a!==bridge)return;
    if(r.error)throw Error(r.error);
    if(r.reason)throw Error(['','基带写入失败','上行帧格式不匹配','基带要求共享内存模式','下行帧格式不匹配','等待双向音频超时'][r.reason]+' · 阶段 '+r.stage+' · ↑ '+r.ul+' ↓ '+r.dl);
    play(a,r.pcm);
    const now=performance.now(),rtt=Math.round(now-start);
    a.maxRtt=Math.max(a.maxRtt,rtt);
    if(a.statsAt==null||now-a.statsAt>=500){
     a.statsAt=now;
     info.textContent=(r.ul&&r.dl?'双向帧传输':'等待基带音频')+' · ↑ '+r.ul+' ↓ '+r.dl;
     metrics.textContent=a.kind+' · '+a.ctx.sampleRate+' Hz → 16 kHz · 20 ms / 帧'+
      ' ｜ 往返 '+rtt+' ms，峰值 '+a.maxRtt+' ms ｜ 最长发送间隔 '+a.highGap+' ms'+
      ' ｜ 上行缓存 '+r.queued_ms+' ms，起播目标 '+r.target_ms+' ms ｜ 欠载 '+r.underruns+' 次，缺音 '+r.gap_ms+' ms'+
      ' ｜ 丢弃 '+(a.skipped*20+(r.dropped_ms||0))+' ms ｜ 大帧请求 '+r.large_requests+' 次，最长请求间隔 '+r.max_request_ms+' ms';
    }
    a.timer=setTimeout(()=>pump(a),a.flush?0:Math.max(0,40-(performance.now()-start)));
   }catch(e){if(a===bridge)stop(e.message||String(e));}
   finally{a.sending=false;}
  }
  function prepare(){
   if(disposed||optOut)return;
   if(!bridge)startMedia();
   if(bridge&&bridge.ctx)bridge.ctx.resume().catch(function(){});
  }
  async function startMedia(){
   if(disposed||bridge)return;
   if(!window.isSecureContext||!navigator.mediaDevices){info.textContent='请通过受信任的 HTTPS 打开此页面';return;}
   voice.textContent='取消准备';
   var a=bridge={queue:[],next:0,generation:0,skipped:0,maxRtt:0,highGap:0,muted:false};
   try{
    a.ctx=new (window.AudioContext||window.webkitAudioContext)();
    if(a!==bridge)return;
    info.textContent='请允许此网站使用麦克风';
    var stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true,autoGainControl:false}});
    if(a!==bridge){stream.getTracks().forEach(function(t){t.stop();});return;}
    stream.getAudioTracks().forEach(function(t){t.enabled=false;});
    a.stream=stream;
    voice.textContent='取消准备';info.textContent='语音已准备，麦克风静音。接通后自动开启，90 秒后释放，拨打或接听时重新准备。';
    a.expire=setTimeout(function(){if(bridge===a&&!a.token)stop('准备超时，麦克风已释放');},90000);
    await tick();
    if(connected&&localCall&&a===bridge)await connect(a);
   }catch(e){if(a===bridge)stop(e.name==='NotAllowedError'?'请在网站权限及系统隐私设置允许麦克风':e.message||String(e));}
  }
  async function connect(a){
   if(!a||a!==bridge||!a.stream||a.token||!connected||!localCall||disposed||ending)return;
   if(a.ctx.state!=='running'){
    info.textContent='请点启用声音，允许浏览器播放通话语音';
    voice.textContent='启用声音';return;
   }
   silence();clearTimeout(a.expire);
   var stream=a.stream;
   try{
    a.token=Array.from(crypto.getRandomValues(new Uint8Array(16)),function(b){return b.toString(16).padStart(2,'0');}).join('');
    info.textContent='正在连接基带音频…';
    await capture(a);
    if(a!==bridge)return;
    if(!connected||!localCall||disposed||ending){stop('通话已结束');return;}
    var r=await media('open',a.token,'');
    if(a!==bridge){media('close',a.token,'').catch(function(){});return;}
    if(r.error)throw Error(r.error);
    stream.getAudioTracks().forEach(function(t){t.enabled=true;});
    var src=a.ctx.createMediaStreamSource(stream);
    const low=a.ctx.createBiquadFilter();low.type='lowpass';low.frequency.value=6900;low.Q.value=.707;
    const silent=a.ctx.createGain();silent.gain.value=0;
    src.connect(low);
    low.connect(a.proc);a.proc.connect(silent);silent.connect(a.ctx.destination);
    voice.textContent='关闭浏览器语音';mute.hidden=false;mute.textContent='静音';pump(a);
   }catch(e){if(a===bridge)stop(e.name==="NotAllowedError"?"麦克风权限被拒绝，请检查浏览器站点权限和系统隐私设置":e.message||String(e));}
  }
  var voice=btn('准备语音','talk',function(){
   if(bridge&&voice.textContent!=='启用声音'&&voice.textContent!=='接入当前通话'){
    optOut=true;stop('已关闭浏览器语音');return;
   }
   localCall=connected||localCall;optOut=false;prepare();
   if(bridge)bridge.ctx.resume().then(function(){connect(bridge);}).catch(function(){});
  }),mute=btn('静音','',function(){
   if(!bridge||!bridge.stream)return;
   const a=bridge,t=a.stream.getAudioTracks()[0];
   a.muted=!a.muted;t.enabled=!a.muted;a.generation++;a.queue.length=0;
   if(a.proc.port)a.proc.port.postMessage(a.generation);else a.restart();
   if(a.muted)a.flush=true;
   mute.textContent=a.muted?'取消静音':'静音';
   clearTimeout(a.timer);pump(a);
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
   if(busy||disposed)return;busy=true;seq++;note.textContent=label;
   ringNote.textContent=label;accept.disabled=decline.disabled=true;
   Promise.resolve().then(fn).then(function(r){
    if(r.busy||(outgoing&&!r.ok)){finished();}
    else if(fn!==hang)localCall=!!r.ok;
    if(fn===answer&&r.ok)hideIncoming();
    if(fn===hang){if(r.ok)finished();else ending=false;}
    if(r.saved===false){note.textContent='拨号已请求，但未能保存历史记录';return;}
    note.textContent=r.error||(!r.ok?(r.output||'请求失败'):'请求已提交');
   }).catch(function(e){if(outgoing)finished();ending=false;note.textContent=String(e);}).finally(function(){busy=false;seq++;accept.disabled=decline.disabled=false;
    ringNote.textContent=note.textContent;tick();recent();});
  }
  var call=btn('拨打','go',function(){if(busy||connected)return;if(!input.value.trim()){input.focus();return;}var number=input.value.trim();prepare();outgoing=Date.now();playTone(true);action(function(){return dial(number);},'正在拨号…');});
  var take=btn('接听','go',function(){if(!busy&&ringing){prepare();action(answer,'正在接听…');}});take.hidden=true;
  var end=btn('挂断','end',function(){if(busy)return;cancelKeys();ending=true;silence();stop('正在挂断…');action(hang,'正在挂断…');});
  var who=E('strong',{}),ringNote=E('div',{role:'status'}),kind=E('span',{}),
      accept=btn('接听','go',function(){take.click();}),
      decline=btn('拒接','end',function(){if(ringing)end.click();}),
      fold=btn('收起','',function(){folded=true;hideIncoming();});
  var incoming=E('dialog',{id:'q10-incoming','aria-label':'来电'},[
   E('div',{class:'screen'},[kind,who,ringNote,E('div',{class:'choices'},[decline,accept]),fold])]);
  function hideIncoming(){
   if(incoming.open&&incoming.close)incoming.close();
   else incoming.removeAttribute('open');
  }
  incoming.addEventListener('cancel',function(){folded=true;});
  function showIncoming(r){
   ringing=!!r.ringing;
   if(!ringing){folded=false;ringNote.textContent='';hideIncoming();return;}
   if(folded||disposed)return;
   who.textContent=r.incoming_number||(!r.active&&r.number)||'未知号码';
   kind.textContent=r.active?'呼叫等待 · 挂断将结束所有通话':'来电';
   decline.textContent=r.active?'全部挂断':'拒接';
   if(!incoming.open&&incoming.isConnected){
    if(incoming.showModal)incoming.showModal();else incoming.setAttribute('open','');
    fold.focus();
   }
  }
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
  const bearer=E('div',{style:'border-top:1px solid #8794a533;padding-top:12px;display:grid;gap:7px'});
  const now=E('strong',{},'正在读取驻网制式…'),hint=E('small',{}),trace=E('small',{style:'font-variant-numeric:tabular-nums;white-space:pre-line;line-height:1.65'});
  bearer.append(now,hint,trace);
  const tech={7:'LTE',10:'LTE',11:'NR SA',12:'NR',13:'NR NSA'};
  const registered=n=>n===1||n===5;
  let prior=null,lastEvent='',onAir=false,startedSA=false,seenLTE=false,endedAt=0,points=[];
  function updateBearer(r){
   const x=r.bearer||{},t=Date.now(),phase=r.state==null?'待机':r.active?'通话中':r.ringing?'来电':'呼叫中';
   const rat=tech[x.act]||'未报告';
   const sa=x.act===11&&registered(x.nr),lte=x.act===7&&registered(x.eps);
   const ims=registered(x.ims)||/^Registered/i.test(r.ims||'');
   now.textContent='语音网络 · '+rat+'　'+(ims?'IMS 已注册':'IMS 未确认');
   if(r.state!=null&&!onAir){
    onAir=true;startedSA=sa||!!(prior&&prior.sa&&t-prior.t<15000);seenLTE=false;endedAt=0;
    points=prior&&t-prior.t<15000?[prior.text]:[];lastEvent='';
   }
   if(r.state==null&&onAir){onAir=false;endedAt=t}
   const label=(endedAt&&t-endedAt<30000?'挂断后':phase)+' · '+rat;
   const text=new Date(t).toTimeString().slice(0,8)+'  '+label+'  5GS '+(x.nr??'—')+' / EPS '+(x.eps??'—');
   if((onAir||(endedAt&&t-endedAt<30000))&&lastEvent!==label){
    points.push(text);points=points.slice(-6);lastEvent=label;
   }
   if(r.active&&lte&&ims)seenLTE=true;
   if(!onAir)prior={sa,t,text};
   trace.textContent=points.join('\n');
   hint.textContent=startedSA&&seenLTE?'已观察到从 5G SA 回落到 LTE 通话'+(!onAir&&sa?'，现已回到 5G SA。':'。'):
    r.active&&sa&&ims?'通话时仍驻留 5G SA，符合 VoNR 特征。':
    r.active&&lte&&ims?'通话时使用 LTE，符合 VoLTE 特征。':'拨号时将显示驻网变化。5GS / EPS 的 1 或 5 表示已注册。';
  }

  var panel=E('section',{id:'q10-dialer'},[
   E('div',{class:'line'},[state,ims]),
   E('div',{class:'number'},[input,btn('⌫','',function(){input.value=input.value.slice(0,-1);})]),pad,
   E('div',{class:'actions'},[call,take,end,btn('清空','',function(){input.value='';})]),note,
   E('div',{class:'actions'},[voice,mute]),info,diagnostics,
   E('small',{},'进入页面自动准备语音。仅在本页拨打或接听并接通后自动开启麦克风。离开页面会释放麦克风，不会挂断电话。'),
   bearer,E('strong',{},'最近拨号'),history]);
  recent();
  if(!window.isSecureContext){
   var url=new URL(location.href);url.protocol='https:';url.port='';
   panel.appendChild(E('a',{href:url.href},'切换至 HTTPS 使用麦克风'));
  }
  function radio(r){
   if(r.ringing||radioBusy||busy||Date.now()<nextRadio)return;
   radioBusy=true;nextRadio=Date.now()+(r.state==null?6000:3000);
   var id=seq;
   statusCall('radio').then(function(x){
    if(disposed||id!==seq||x.error)return;
    updateBearer(Object.assign({},r,x));
    ims.textContent=/^Registered/i.test(x.ims||'')?'IMS 已注册':'IMS 未确认';
   }).catch(function(){ims.textContent='IMS —';}).finally(function(){radioBusy=false;});
  }
  function tick(){
   if(refreshing||disposed||busy)return;
   var id=seq;
   refreshing=true;
   return statusCall('quick').then(function(r){
    if(id!==seq||disposed)return;
    if(r.error)throw Error(r.error);
    if(ending)return;
    showIncoming(r);radio(r);
    if(r.state!=null)hadCall=true;
    if(r.active||r.ringing||r.state===1){outgoing=0;silence();}
    if(r.state==null&&(hadCall||(outgoing&&!busy&&Date.now()-outgoing>6500)))finished();
    if(connected&&!r.active){cancelKeys();note.textContent='';}
    if(!connected&&r.active)note.textContent='已接通 · 按数字、* 或 # 操作语音菜单';
    connected=!!r.active;input.readOnly=connected;
    if(!bridge)voice.textContent=connected?'开启浏览器语音':'准备语音';
    if(bridge&&r.state!=null)bridge.sawCall=true;
    if(connected){
     silence();
     if(bridge&&localCall)connect(bridge);
     else if(bridge){voice.textContent='接入当前通话';info.textContent='麦克风已静音，点接入当前通话后开启语音';}
    }
    else if(bridge&&(bridge.token||(bridge.sawCall&&r.state==null)))stop('通话已结束或暂停');
    take.hidden=!r.ringing;call.hidden=!!r.ringing;call.disabled=r.state!=null;
    state.textContent=(['通话中','保持中','正在拨号','等待接听','来电','呼叫等待'][r.state]||'待机')+(r.number?' · '+r.number:'');

   }).catch(function(){if(disposed||id!==seq)return;showIncoming({});localCall=false;if(bridge)stop('状态查询失败');connected=false;cancelKeys();input.readOnly=false;state.textContent='通话状态不可用';}).finally(function(){refreshing=false;});
  }
  panel.addEventListener('keydown',function(e){
   if(connected&&!e.repeat&&!e.altKey&&!e.ctrlKey&&!e.metaKey&&/^[0-9*#]$/.test(e.key)){e.preventDefault();keys(e.key);}
  });
  window.addEventListener('pagehide',function(){disposed=true;seq++;outgoing=0;localCall=false;showIncoming({});cancelKeys();stop();});
  window.addEventListener('pageshow',function(e){if(e.persisted){disposed=false;startMedia();tick();}});
  poll.add(tick,1);tick();startMedia();
  var css='#q10-dialer{box-sizing:border-box;max-width:410px;width:100%;margin:16px auto;padding:20px;display:grid;gap:14px;border:1px solid #8885;border-radius:20px;background:#8881;font-size:14px}#q10-dialer .line,#q10-dialer .number,#q10-dialer .actions{display:flex;gap:8px;align-items:center;justify-content:space-between}#q10-dialer .keys{display:grid;gap:9px;grid-template-columns:repeat(3,minmax(0,1fr))}#q10-dialer button{display:flex;align-items:center;justify-content:center;height:44px!important;line-height:1!important;min-width:0;width:auto;padding:0 14px!important;border:none;box-shadow:none;border-radius:14px;background:#8883;color:inherit;cursor:pointer;font-size:15px;margin:0}#q10-dialer .key{height:55px!important;font-size:23px}#q10-dialer .actions button{flex:1}#q10-dialer button[hidden]{display:none!important}#q10-dialer button:disabled{opacity:.45;cursor:default}#q10-dialer button:hover:not(:disabled){filter:brightness(1.2);outline:1px solid #8888}#q10-dialer .go{background:#128467;color:white}#q10-dialer .end{background:#be3a49;color:white}#q10-dialer .talk{background:#24659d;color:white}#q10-dialer input{flex:1;min-width:0;width:100%;height:48px;text-align:center;font-size:21px;letter-spacing:1px}#q10-dialer small{opacity:.8;line-height:1.6}#q10-dialer [role=status]:empty{display:none}';
  css+='#q10-incoming{box-sizing:border-box;position:fixed;inset:0;margin:0;padding:0;width:100vw;max-width:none;height:100vh;height:100dvh;max-height:none;border:0;background:linear-gradient(160deg,#133e46,#0a1420 72%);color:white;z-index:2147483647;overflow:auto}#q10-incoming:not([open]){display:none}#q10-incoming .screen{box-sizing:border-box;min-height:100%;display:flex;flex-direction:column;align-items:center;justify-content:space-evenly;text-align:center;padding:24px 12px;gap:18px;font-size:18px}#q10-incoming strong{font-size:clamp(24px,6vw,52px);overflow-wrap:anywhere;line-height:1.25;max-width:100%;color:white}#q10-incoming .choices{display:flex;gap:16px;width:min(96%,380px)}#q10-incoming button{padding:14px 10px;line-height:1.4;height:auto;flex:1;max-height:60px;min-width:88px;border:0;border-radius:32px;font-size:18px;color:white;background:#324457;cursor:pointer}#q10-incoming .go{background:#08785b}#q10-incoming .end{background:#bc3046}#q10-incoming button:disabled{opacity:.5}';
  return E('div',{},[E('style',{},css),E('h2',{},'拨号盘'),panel,incoming]);
 }
});
