/* The dial view owns voice and the full-screen controls. Other pages only
 * ask for call state when explicitly enabled in this browser. */
(function(){
 const key='q10-incoming-alert', dial=L.url('admin/services/q10-dial');
 const query=rpc.declare({object:'q10',method:'call_status',params:['mode'],nobatch:true,expect:{}});
 let dialog,number,last='',muted='',inFlight=false,installed=false,epoch=0;
 function enabled(){try{return localStorage.getItem(key)==='1'}catch(e){return false}}
 function hide(){if(dialog){if(dialog.open&&dialog.close)dialog.close();dialog.remove();dialog=null}}
 function close(){muted=last;hide()}
 function show(n){
  if(!dialog){
   number=E('strong',{style:'font-size:1.5em;overflow-wrap:anywhere'});
   const jump=E('a',{'class':'btn cbi-button cbi-button-apply',href:dial},['打开拨号盘接听']);
   const dismiss=E('button',{type:'button','class':'btn cbi-button'},['收起']);
   dismiss.addEventListener('click',close);
   dialog=E('dialog',{id:'q10-global-ring','aria-label':'来电','aria-live':'assertive',
    style:'position:fixed;inset:0;margin:auto;width:min(88vw,26rem);padding:1.6rem;border:1px solid #568f85;border-radius:1rem;background:#172321;color:#fff;text-align:center;z-index:2147483646;box-shadow:0 15px 65px #0006'},
    [E('p',{style:'color:#88e2c5'},['来电']),number,E('div',{style:'display:flex;gap:12px;justify-content:center;margin-top:24px;flex-wrap:wrap'},[jump,dismiss])]);
   dialog.addEventListener('cancel',close);
   document.body.appendChild(dialog);
   if(dialog.showModal)dialog.showModal();else dialog.setAttribute('open','');
  }
  number.textContent=n;
 }
 async function tick(){
  if(inFlight||!enabled()||document.hidden||document.getElementById('q10-incoming')||location.pathname.replace(/\/$/,'')===dial)return;
  const id=epoch;
  inFlight=true;
  try{
   const r=await query('quick');
   if(id!==epoch||!enabled()||document.hidden)return;
   if(!r.ringing){last=muted='';hide();return}
   last=r.incoming_number||(!r.active&&r.number)||'未知号码';
   if(last!==muted)show(last);
  }catch(e){hide()}finally{inFlight=false}
 }
 function sync(){
  epoch++;
  const on=enabled()&&location.pathname.replace(/\/$/,'')!==dial;
  if(on&&!installed){poll.add(tick,3);installed=true;tick()}
  if(!on){if(installed)poll.remove(tick);installed=false;last=muted='';hide()}
 }
 window.addEventListener('storage',sync);
 window.addEventListener('q10-ring-change',sync);
 document.addEventListener('visibilitychange',()=>{if(document.hidden){epoch++;hide()}else if(installed)tick()});
 sync();
})();
