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
