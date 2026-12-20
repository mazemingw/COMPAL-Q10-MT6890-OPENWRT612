'use strict';
'require view';
'require fs';
'require rpc';
'require request';
'require ui';

const base='/tmp/q10-transfer/';
async function run(...args) {
 const r=await fs.exec('/usr/libexec/q10-transfer',args);
 if(r.code!==0)throw new Error([r.stderr,r.stdout].filter(Boolean).join('\n')||'操作失败');
 return (r.stdout||'').trim();
}
function btn(label,fn,accent) {
 const b=E('button',{type:'button',class:'btn cbi-button '+(accent?'cbi-button-action':'cbi-button-neutral'),style:'min-height:40px;margin:0'});
 b.textContent=label;
 b.onclick=async()=>{b.disabled=true;try{await fn()}catch(e){ui.addNotification(null,E('p',{},[e.message]))}finally{b.disabled=false}};
 return b;
}
function size(n){return n<1024?n+' B':(n<1048576?(n/1024).toFixed(1)+' KiB':(n/1048576).toFixed(1)+' MiB')}
return view.extend({
 render(){
 const row='display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin:12px 0';
 const list=E('div'),status=E('p'),free=E('strong'),input=E('input',{type:'file',style:'max-width:100%;min-width:0;flex:1 1 230px'});
 const report=E('pre',{style:'white-space:pre-wrap;overflow-wrap:anywhere;max-height:20em;overflow:auto;display:none'});
 let state;
 async function install(n){
 const sum=await run('digest',n),ipk=/\.ipk$/i.test(n);
 const trust=E('input',{type:'checkbox'});
 const ok=btn('确认安装',async()=>{
 if(ipk&&!trust.checked)throw new Error('请确认 IPK 来源，或取消安装');
 ui.hideModal();report.style.display='block';report.textContent='正在安装 '+n+' …';
 try{report.textContent=(await run(trust.checked?'local':'install',n,sum))+'\n安装成功。若新增了菜单，请重新登录。'}
 catch(e){report.textContent='安装未完成，请检查输出及已安装列表。\n'+e.message}
 await refresh();
 },true);
 ui.showModal('安装本地软件包',[
 E('p',{style:'overflow-wrap:anywhere'},[n]),E('p',{style:'overflow-wrap:anywhere'},['SHA-256  '+sum]),
 E('p',{},['安装脚本将以管理员权限运行。请先核对发布者提供的校验值。依赖需提前安装。']),
 E('label',{style:row},[trust,ipk?'我信任此 IPK，同意转换为本地未签名 APK':'我已核验来源，允许本次安装未签名的 OpenWrt APK']),
 E('div',{style:row},[btn('取消',()=>ui.hideModal()),ok])]);
 }
 async function refresh(){
 state=JSON.parse(await run('list'));free.textContent='临时空间可用 '+size(state.free);
 list.replaceChildren();
 if(!state.items.length)list.append(E('p',{},['尚未上传文件']));
 for(const it of state.items){
 const n=it.name;
 const buttons=E('div',{style:row});
 if(/\.(apk|ipk)$/i.test(n))buttons.append(btn('安装',()=>install(n),true));
 buttons.append(btn('删除',async()=>{if(window.confirm('删除 '+n+'？')){await run('remove',n);await refresh()}}));
 list.append(E('div',{style:row+';justify-content:space-between;border-top:1px solid #8884'},[
 E('div',{style:'flex:1 1 200px;min-width:0;overflow-wrap:anywhere'},[E('strong',{},[n]),E('br'),size(it.size)+'  ·  '+new Date(it.mtime*1000).toLocaleString()]),buttons]));
 }}
 async function upload(){
 const f=input.files[0];if(!f)throw new Error('请选择本地文件');
 await refresh();
 if(f.size>Math.min(64*1048576,state.free-16*1048576))throw new Error('超过 64 MiB 或临时空间不足，请先清理文件');
 let n=f.name.replace(/[^a-zA-Z0-9_.+\u4e00-\u9fa5-]/g,'_').replace(/^[.+-]/,'_');
 if(n.length>110||new Blob([n]).size>230)throw new Error('文件名过长，请先重命名');
 if(state.items.some(x=>x.name===n))throw new Error('存在同名文件，请重命名或先删除旧文件');
 const data=new FormData();data.append('sessionid',rpc.getSessionID());data.append('filename',base+n);data.append('filedata',f);
 status.textContent='正在上传…';
 try{
 const r=await request.post(L.env.cgi_base+'/cgi-upload',data,{timeout:0,progress:x=>{if(x.total)status.textContent='已上传 '+Math.round(x.loaded/x.total*100)+'%'}});
 const reply=r.json();if(!r.ok||reply.failure||Number(reply.size)!==f.size)throw new Error(reply.message||'文件大小校验失败');
 status.textContent='已保存到 '+base+n;input.value='';
 }catch(e){status.textContent='上传失败，请删除残留的不完整文件。';throw e}finally{await refresh()}
 }
 return refresh().then(()=>E('div',{},[E('h2',{},['文件传输']),E('div',{class:'cbi-section'},[
 free,E('p',{},['目录 '+base+' · 重启后清空 · 单文件上限 64 MiB']),
 E('div',{style:row},[input,btn('上传',upload,true),btn('刷新',refresh)]),status,
 E('p',{},['仅安装 OpenWrt APK 或兼容的 IPK。Android APK、旧内核模块及需特殊安装逻辑的 IPK 不支持。']),report,list])]));
 },handleSave:null,handleSaveApply:null,handleReset:null
});
