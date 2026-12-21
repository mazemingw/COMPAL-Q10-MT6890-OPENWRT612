'use strict';
'require view';
'require fs';
'require request';
'require rpc';
'require ui';
async function call(...a){
 const r=await fs.exec('/usr/libexec/q10-update',a);
 if(r.code!==0)throw new Error(r.stderr||r.stdout||'操作未完成，请检查存储空间和镜像');
 return (r.stdout||'').trim()
}
return view.extend({
 render(){
 const input=E('input',{type:'file',accept:'.ubi',style:'max-width:100%'}),keep=E('input',{type:'checkbox',checked:'checked'});
 const bar=E('progress',{max:100,value:0,style:'display:block;width:100%;height:14px;margin:16px 0'});
 const status=E('p',{style:'overflow-wrap:anywhere;white-space:pre-wrap'},['请选择名称以 LuCI.ubi 结尾的完整签名镜像。']);
 const btn=E('button',{type:'button',class:'btn cbi-button cbi-button-action'},['上传并校验']);
 const apply=E('button',{type:'button',class:'btn cbi-button cbi-button-negative'},['升级并重启']);
 const clear=E('button',{type:'button',class:'btn cbi-button cbi-button-neutral'},['清除上传']);
 let digest='',ver='';
 function lock(v){input.disabled=btn.disabled=clear.disabled=keep.disabled=v;apply.disabled=v||!digest}
 function reset(){digest='';apply.disabled=true;bar.value=0}
 reset();input.onchange=reset;
 clear.onclick=async()=>{try{await call('ready');input.value='';reset();status.textContent='已清除'}catch(e){status.textContent=e.message}};
 btn.onclick=async()=>{
 reset();lock(true);
 try{
 const f=input.files[0];
 if(!f||f.size%262144!==72||f.size>190*1048576+72)throw new Error('请选择 Q10 专用 LuCI 签名镜像，不能使用 SP Flash Tool 裸镜像。');
 const free=Number(await call('ready'))*1024;
 if(!free||free<f.size+32*1048576)throw new Error('临时空间不足，请清理 /tmp 后重试。');
 for(let pos=0;pos<f.size;pos+=8388608){
 const end=Math.min(f.size,pos+8388608),fd=new FormData();
 fd.append('sessionid',rpc.getSessionID());fd.append('filename','/tmp/q10-update/part');fd.append('filedata',f.slice(pos,end),'part');
 status.textContent='上传中… '+Math.floor(100*pos/f.size)+'%';
 const r=await request.post(L.env.cgi_base+'/cgi-upload',fd,{timeout:0});
 const j=r.json();if(!r.ok||j.failure||Number(j.size)!==end-pos)throw new Error('上传中断，请重新上传');
 await call('append',String(pos));bar.value=Math.round(100*end/f.size)
 }
 status.textContent='正在核对签名、版本和分区…';
 const info=await call('verify');
 if(!/^P\d+ [0-9a-f]{64}$/.test(info))throw new Error('校验输出异常');
 [ver,digest]=info.split(' ');
 status.textContent='校验通过 · '+ver+' · COMPAL CAT Q10 v1\nSHA-256（UBI） '+digest
 }catch(e){status.textContent=e.message}finally{lock(false)}
 };
 apply.onclick=async()=>{
 if(!digest||!confirm('写入 '+ver+' 并重启？'+(keep.checked?'保留网络及系统配置。':'清除现有配置。')+'请保持供电，写入期间无法取消。'))return;
 lock(true);status.textContent='正在预检，请保持供电…';
 try{
 const result=await call('apply',keep.checked?'keep':'clean',digest);
 if(!result.includes('QUEUED'))throw new Error('未收到确认，请核对日志');
 status.textContent='升级任务已提交。请保持供电，设备重启后重新登录核对版本。';
 setTimeout(()=>ui.awaitReconnect(location.hostname,'192.168.77.1','192.168.78.1','192.168.79.1'),35000)
 }catch(e){status.textContent=e.message+'。若连接已断开，请先确认设备状态，切勿断电。';lock(false)}
 };
 return E('div',{},[E('h2',{},['Q10 本地升级']),E('div',{class:'cbi-section'},[
 E('h3',{},['COMPAL CAT Q10 · 44 分区']),E('p',{},['仅更新 rootfs_a，不更新内核。单根分区没有自动回滚，断电可能需要通过 SP Flash Tool 恢复。请先导出备份。']),
 input,bar,status,E('label',{style:'display:flex;gap:8px;align-items:center;margin:18px 0'},[keep,'保留 UCI 配置、登录密码、SSH 密钥、HTTPS 证书及计划任务']),
 E('p',{},['另装的软件、短信、通话记录和流量历史不会保留。']),E('div',{style:'display:flex;flex-wrap:wrap;gap:12px'},[btn,clear,apply])])])
 },handleSave:null,handleSaveApply:null,handleReset:null
});
