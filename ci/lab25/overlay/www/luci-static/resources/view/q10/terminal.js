'use strict';
'require view';
'require rpc';

const callOpen=rpc.declare({object:'q10term',method:'open',params:['rows','cols'],reject:true,nobatch:true});
const callIO=rpc.declare({object:'q10term',method:'io',params:['rows','cols','handle','input'],reject:true,nobatch:true});
const callClose=rpc.declare({object:'q10term',method:'close',params:['handle'],reject:true,nobatch:true});

function assets() {
 const dir=L.resource('q10-term')+'/';
 const load=(name,css)=>new Promise((ok,fail)=>{
  const node=css?E('link',{rel:'stylesheet',href:dir+name}):E('script',{src:dir+name});
  node.onload=ok;
  node.onerror=()=>{node.remove();fail(new Error('终端组件加载失败，请强制刷新页面。'));};
  document.head.appendChild(node);
 });
 return Promise.all([load('xterm.css',true),load('xterm.js'),load('addon-fit.js')]);
}
return view.extend({
 render(){
  const button=(title,fn,primary)=>{
   const b=E('button',{type:'button',class:'btn cbi-button cbi-button-'+(primary?'action':'neutral')},[title]);
   b.onclick=fn;return b;
  };
  const row='display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:12px 0';
  const status=E('span',{role:'status',id:'q10-term-status'},['使用当前 LuCI 管理员权限，单次最长 15 分钟。']);
  const screen=E('div',{id:'q10-console',style:'display:none;min-width:0;box-sizing:border-box;background:#10151d;border-radius:8px;padding:10px;height:clamp(250px,60vh,960px);overflow:hidden'});
  const keys=E('div',{style:row+';display:none'});
  const start=button('开启终端',open,true),stop=button('关闭终端',()=>finish('终端已关闭。'));
  stop.disabled=true;
  const panel=E('div',{class:'cbi-section',style:'padding:16px;min-width:0;max-width:100%;box-sizing:border-box'},[
   E('div',{style:row},[start,stop,status]),screen,keys]);
  if(location.protocol==='http:')panel.prepend(E('div',{style:'line-height:1.7'},['HTTP 会明文传输命令和输出，请仅在可信网络使用。 ',
   E('a',{href:'https://'+location.hostname+location.pathname},['切换到 HTTPS'])]));
  const page=E('div',{},[E('h2',{},['命令行终端']),panel]);
  let current=null,loaded;
  const hex=Array.from({length:256},(_,i)=>i.toString(16).padStart(2,'0'));
  async function rpc(op,s,input=''){
   const rows=String(s.term.rows),cols=String(s.term.cols);
   const r=await (op==='open'?callOpen(rows,cols):op==='close'?callClose(s.id):callIO(rows,cols,s.id,input));
   if(!r||r.error||(op==='open'&&!r.id)||(op==='io'&&r.end==null))throw new Error(r?.error===3?'同时最多开启两个终端，请关闭其他窗口或等待 45 秒。':
    '终端启动或连接失败，请检查 LuCI 管理员权限及终端组件。');
   return r;
  }
  function finish(message,remote=true){
   const s=current;current=null;
   if(s){
    clearTimeout(s.timer);s.obs?.disconnect();
    if(remote && s.id)rpc('close',s).catch(()=>{});
    s.term?.dispose();s.queue='';
   }
   screen.replaceChildren();screen.style.display=keys.style.display='none';
   start.disabled=false;stop.disabled=true;status.textContent=message;
  }
  function schedule(s,delay){
   if(current!==s||!s.id||s.busy)return;
   clearTimeout(s.timer);s.timer=setTimeout(()=>pump(s),delay);
  }
  function input(data){
   const s=current;if(!s?.id)return;
   if(s.queue.length+data.length*2>131072){status.textContent='粘贴过长，请分段输入。';return;}
   for(const b of new TextEncoder().encode(data))s.queue+=hex[b];
   schedule(s,0);
  }
  async function pump(s){
   if(current!==s||s.busy)return;
   s.busy=true;
   try{
    const r=await rpc('io',s,s.queue.slice(0,2048));
    if(current!==s)return;
    if(r.end){finish('终端已退出或已超时。',false);return;}
    s.queue=s.queue.slice(2*r.accepted);
    if(r.out){
     const data=new Uint8Array(r.out.length/2);
     for(let i=0;i<data.length;i++)data[i]=parseInt(r.out.slice(i*2,i*2+2),16);
     s.term.write(data);
    }
    s.idle=(r.out||s.queue)?0:Math.min(5,s.idle+1);
    s.busy=false;schedule(s,s.queue||r.out.length>=8192?0:[35,70,140,250,400,600][s.idle]);
   }catch(e){if(current===s)finish('连接中断，请确认 LuCI 仍处于登录状态后重新开启。');}
  }
  async function open(){
   if(current)return;
   const s=current={queue:'',idle:0};
   start.disabled=true;status.textContent='正在连接…';
   try{
    if(!loaded)loaded=assets().catch(e=>{loaded=null;throw e;});
    await loaded;
    if(current!==s)return;
    screen.style.display='block';
    const t=s.term=new window.Terminal({cursorBlink:true,scrollback:2000,fontSize:matchMedia('(max-width:600px)').matches?12:14,
      fontFamily:'Consolas, "Liberation Mono", monospace',theme:{background:'#10151d',foreground:'#e2e8f0',cursor:'#67e8cb'}});
    const fit=new window.FitAddon.FitAddon();t.loadAddon(fit);t.open(screen);fit.fit();
    const r=await rpc('open',s);s.id=r.id;
    if(current!==s){rpc('close',s).catch(()=>{});return;}
    t.onData(input);
    s.obs=new ResizeObserver(()=>{if(current===s){fit.fit();schedule(s,0);}});s.obs.observe(screen);
    status.textContent='已连接 · LuCI 管理员 · 最长 15 分钟';
    stop.disabled=false;keys.style.display='flex';t.focus();schedule(s,0);
   }catch(e){if(current===s)finish(e.message||'终端未能启动。');}
  }
  for(const [name,data] of [['Ctrl+C','\x03'],['Tab','\t'],['Esc','\x1b'],['↑','\x1b[A'],['↓','\x1b[B'],['←','\x1b[D'],['→','\x1b[C'],['清屏','\x0c']])
   keys.append(button(name,()=>{input(data);current?.term.focus();}));
  window.addEventListener('pagehide',()=>finish('终端已关闭。'));
  return page;
 },handleSave:null,handleSaveApply:null,handleReset:null
});
