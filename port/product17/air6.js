'use strict';
'require view';
'require rpc';
'require poll';
const calls=['radio','power','traffic'].map(method=>rpc.declare({object:'q10',method,expect:{}}));
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){
  const frame=E('iframe',{title:'Air6 · Q10',style:'display:block;width:100%;border:0;height:800px;border-radius:12px'});
  const links=['bands','apn','sms','dial','at'].map(k=>L.url('admin/services/q10-'+k));
  links.push(L.url('admin/system/q10-power'),L.url('admin/status/q10'));
  let busy=false;
  function report(){
   if(!frame.isConnected){poll.remove(report);return}
   if(busy)return;
   busy=true;
   return Promise.all(calls.map(f=>L.resolveDefault(f(),{}))).then(([r,p,t])=>{
    const radio={};
    for(const k of ['operator','technology','rsrp','rsrq','sinr','primary','carriers','neighbors','sampled_at'])radio[k]=r[k];
    frame.contentWindow.postMessage({type:'q10-data',radio,p,t,links},location.origin);
   }).finally(()=>busy=false)
  }
  function resize(e){
   if(!frame.isConnected){window.removeEventListener('message',resize);return}
   if(e.origin===location.origin&&e.source===frame.contentWindow&&e.data?.type==='q10-height')
     frame.style.height=Math.min(4600,Math.max(440,Number(e.data.h)||800))+'px';
  }
  window.addEventListener('message',resize);
  frame.onload=()=>{poll.add(report,4);report()};
  frame.src=L.resource('air6/index.html')+(matchMedia('(prefers-color-scheme: dark)').matches?'#dark':'');
  return frame;
 }
});
