 // Hold the upgrade screen until a definite preflight error or reconnection.
 function upgradeScreen(){
  const title=E('h3',{id:'q18-title'},'正在预检');
  const body=E('p',{role:'status','aria-live':'polite'},'正在核对签名、分区和可用内存…');
  const elapsed=E('div',{style:'font-size:13px;opacity:.78;font-variant-numeric:tabular-nums'});
  const warn=E('p',{style:'line-height:1.6;font-weight:600;margin:16px 0 0'},'请保持供电，不要重启、断电或重复提交。');
  const dismiss=E('button',{type:'button',class:'btn cbi-button',style:'display:none;margin:18px auto 0'},'返回检查');
  const spinner=E('div',{class:'q18-spin','aria-hidden':'true'});
  const modal=E('dialog',{id:'q18-update','aria-labelledby':'q18-title','aria-modal':'true'},[
   E('style',{},'@keyframes q18turn{to{transform:rotate(1turn)}}#q18-update{position:fixed;inset:0;box-sizing:border-box;width:min(394px,92vw);height:max-content;max-height:94vh;overflow:auto;background:#fff;color:#19314b;border:0;border-radius:20px;text-align:center;margin:auto;padding:28px 22px;box-shadow:0 18px 74px #051e4044;z-index:2147483646}#q18-update::backdrop{background:rgba(5,17,30,.66)}#q18-update h3{margin:14px auto 10px;padding:0;color:inherit;font-size:21px;background:none}#q18-update p{line-height:1.65;white-space:normal;overflow-wrap:anywhere;color:inherit}#q18-update .q18-spin{margin:0 auto;width:42px;height:42px;border:4px solid #448aff30;border-top-color:#448aff;border-radius:50%;animation:q18turn .85s linear infinite}@media(prefers-reduced-motion:reduce){#q18-update .q18-spin{animation:none}}@media(prefers-color-scheme:dark){#q18-update{background:#172335;color:#ebf3ff}}'),
   spinner,title,body,elapsed,warn,dismiss]);
  modal.addEventListener('cancel',e=>e.preventDefault());
  document.body.appendChild(modal);
  if(typeof modal.showModal==='function')modal.showModal();else modal.setAttribute('open','');
  const start=Date.now();let timer,watch,stopped=false;
  function updateClock(){
   const seconds=Math.floor((Date.now()-start)/1000);
   elapsed.textContent='已等待 '+Math.floor(seconds/60)+' 分 '+seconds%60+' 秒';
   if(seconds>240&&!stopped)warn.textContent='若仍未重连，请检查 Wi-Fi 或 USB 网络，并从当前管理地址核对版本。请勿断电。';
  }
  updateClock();timer=setInterval(updateClock,1000);
  function step(h,p){title.textContent=h;body.textContent=p;status.textContent=h+' · '+p}
  function fail(msg){
   stopped=true;clearInterval(timer);clearTimeout(watch);
   spinner.style.display='none';step('升级未启动',msg);
   warn.textContent='请检查镜像和系统日志后再试。';
   dismiss.style.display='block';dismiss.onclick=()=>{modal.remove();lock(false);};dismiss.focus();
  }
  function watchDevice(confirmed){
   if(confirmed)step('正在刷写固件','已提交 '+ver+'。写入和重启期间管理连接会暂时断开。');
   else step('等待设备响应','请求结果尚未确认，正在检查设备状态。请勿重复提交。');
   let missed=0;
   async function probe(){
    if(stopped)return;
    try{
     const state=await Promise.race([call('phase'),new Promise((_,reject)=>setTimeout(()=>reject(Error('timeout')),4500))]);
     if(state==='FAILED'){fail('系统未能启动写入，请查看系统日志。');return}
     if(state==='BUSY'||state==='WRITING'){
      missed=0;step('正在刷写固件','已提交 '+ver+'。写入和重启期间管理连接会暂时断开。');
     }else if(state==='IDLE'&&!confirmed){step('请核对升级状态','未收到刷写确认。请保留供电，在新标签页检查版本和日志。');}
    }catch(e){missed++}
    if(missed>=2){
     step('等待设备重新连接','管理连接暂时中断。恢复后请在「系统 → 关于」确认版本为 '+ver+'。');
     ui.awaitReconnect(location.hostname,'192.168.77.1');return;
    }
    watch=setTimeout(probe,2000);
   }
   watch=setTimeout(probe,1800);
  }
  return {fail,watchDevice};
 }
 apply.onclick=async()=>{
  if(apply.disabled||!digest||!confirm('写入 '+ver+' 并重启？'+(keep.checked?'保留网络及系统配置。':'清除现有配置。')+'请保持供电，写入期间无法取消。'))return;
  lock(true);
  const screen=upgradeScreen();
  try{
   const result=await call('apply',keep.checked?'keep':'clean',digest);
   screen.watchDevice(result.trim()==='QUEUED');
  }catch(e){
   if(e.preflight)screen.fail(e.message);
   else screen.watchDevice(false);
  }
 };
