'use strict';
'require view';
'require fs';
'require ui';
return view.extend({
 render(){
 const host=location.hostname;
 const bar=E('div',{style:'display:flex;flex-wrap:wrap;align-items:center;gap:12px;margin:1em 0'});
 const screen=E('div'),state=E('p',{},['终端默认关闭。每次开启最长 15 分钟，限一个连接。']);
 const page=E('div',{},[E('h2',{},['命令行终端']),E('div',{class:'cbi-section'},[state,bar,screen])]);
 if(!/^\d+\.\d+\.\d+\.\d+$/.test(host)){
 state.textContent='请使用 USB 或无线局域网的 IPv4 管理地址登录后台后开启终端。';return page;
 }
 const plain=location.protocol==='http:';
 const url=location.protocol+'//'+host+':7681/';
 const warning='HTTP 终端会明文传输口令与命令，请仅在可信的 USB 或局域网连接中使用。';
 if(plain)state.textContent=warning+' 终端默认关闭，最长 15 分钟。';
 const start=E('button',{class:'btn cbi-button cbi-button-action',type:'button'},['开启终端']);
 const stop=E('button',{class:'btn cbi-button cbi-button-neutral',type:'button'},['关闭终端']);
 const link=E('a',{href:url,target:'_blank',rel:'noopener noreferrer'},['在新窗口打开']);
 bar.append(start,stop,link);
 link.onclick=()=>screen.replaceChildren();
 if(plain)bar.append(E('a',{href:'https://'+host+location.pathname},['使用 HTTPS']));
 async function action(open){
 start.disabled=stop.disabled=true;
 try{
 const run=(args)=>fs.exec('/etc/init.d/q10-terminal',args);
 screen.replaceChildren();
 await run(['stop']);
 await new Promise(ok=>setTimeout(ok,800));
 if(!open){state.textContent='已请求关闭终端。';return}
 state.textContent='正在启动本地 '+(plain?'HTTP':'HTTPS')+' 终端…';
 const r=await run(['start',host,plain?'http':'https']);
 if(r.code)throw new Error(r.stderr||'启动失败，请检查本机管理地址和服务日志');
 await new Promise(ok=>setTimeout(ok,1500));
 const s=await run(['running']);
 if(s.code)throw new Error('终端未能运行，请检查系统日志。仅支持 usb0 或 br-lan 本机地址。');
 state.textContent=plain?warning+' 使用系统账号登录，同时只允许一个连接。':'请使用系统账号登录。若浏览器拦截证书，请在新窗口核对设备证书。离开本页后服务会保留至超时，可手动关闭。';
 screen.append(E('iframe',{src:url,title:'Q10 终端',style:'width:100%;height:62vh;min-height:320px;border:0;border-radius:8px'}));
 }catch(e){state.textContent=e.message}finally{start.disabled=stop.disabled=false}
 }
 start.onclick=()=>action(true);stop.onclick=()=>action(false);return page;
 },handleSave:null,handleSaveApply:null,handleReset:null
});
