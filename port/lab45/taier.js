'use strict';
'require view';
'require rpc';
'require poll';
const run=rpc.declare({object:'q10',method:'taier_start',params:['city','isp','mode','family'],expect:{},nobatch:true});
const read=rpc.declare({object:'q10',method:'taier_status',expect:{},nobatch:true});
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){
  const css=`
  .ts33{max-width:1120px;margin:10px auto 26px;--sea:#51e5cd;--up:#ad9dff;--muted:#a2b2c5;font-variant-numeric:tabular-nums}
  .ts33 *{box-sizing:border-box}
  .ts33 .ts-panel{color:#f2f7ff;background:radial-gradient(ellipse at top,#153337 0%,transparent 54%),#101822;border:1px solid #293945;border-radius:22px;overflow:hidden;padding:24px 30px}
  .ts33 .ts-bar,.ts33 .ts-net{display:flex;align-items:center;justify-content:space-between;gap:12px}
  .ts33 .ts-title{font-size:20px;letter-spacing:.04em;font-weight:650}
  .ts33 button{cursor:pointer;font:inherit;border:0;box-shadow:none;margin:0;line-height:1.3;height:auto;text-transform:none}
  .ts33 button.ts-settings{background:none;color:#c3d4e3;padding:7px 10px;border-radius:10px;border:1px solid #425362;font-size:13px}
  .ts33 button.ts-settings:hover{border-color:var(--sea);color:var(--sea)}
  .ts33 .ts-center{text-align:center;position:relative;width:100%;max-width:370px;margin:0 auto}
  .ts33 canvas{width:100%;height:auto;display:block}
  .ts33 .ts-current{position:absolute;top:33%;left:0;right:0;display:flex;align-items:center;flex-direction:column;gap:6px;line-height:1.05}
  .ts33 .ts-state{color:#cbdae6;font-size:14px;line-height:1.3}
  .ts33 .ts-big{font-size:clamp(38px,8vw,56px);letter-spacing:-.04em;font-weight:600}
  .ts33 .ts-unit,.ts33 .ts-caption{font-size:13px;color:var(--muted);font-weight:400}
  .ts33 button.ts-go{display:block;margin:-22px auto 22px;position:relative;font-weight:700;font-size:16px;min-width:160px;border-radius:40px;background:var(--sea);color:#082e2b;padding:13px 22px}
  .ts33 button.ts-go:enabled:hover{background:#87f3e1}
  .ts33 button:disabled{opacity:.6;cursor:default}
  .ts33 .ts-metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;text-align:center;margin-bottom:22px}
  .ts33 .ts-metrics>div+div{border-left:1px solid #34414e}
  .ts33 .ts-amount{font-size:clamp(19px,4vw,27px);line-height:1.35;font-weight:600;display:block;margin-top:4px}
  .ts33 .ts-net{border-top:1px solid #34414e;padding-top:18px}
  .ts33 .ts-net>div:last-child{text-align:right}
  .ts33 .ts-name{font-size:15px;line-height:1.6;margin-top:3px}
  .ts33 .ts-options{display:grid;grid-template-columns:repeat(auto-fit,minmax(138px,1fr));gap:12px;margin:18px 0}
  .ts33 .ts-options label{display:grid;gap:6px;font-size:13px;color:var(--muted)}
  .ts33 .ts-options select{width:100%;min-width:0;background:#192832;color:white;border:1px solid #405261;padding:7px;border-radius:7px;height:auto}
  .ts33 [hidden]{display:none!important}
  .ts33 .ts-note{color:#ffd597;text-align:center;margin:12px 0;font-size:13px}
  .ts33 .ts-extra{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin:12px auto}
  .ts33 .ts-extra button{color:#d9e5f0;border-radius:20px;background:#263441;padding:6px 14px;font-size:13px}
  .ts33 .ts-extra [aria-pressed=true]{background:#21504f;color:var(--sea)}
  .ts33 .ts-split{display:grid;grid-template-columns:minmax(280px,4fr) minmax(0,6fr);align-items:center;gap:24px;margin:16px 0}
  .ts33 .ts-trend{min-width:0;border:1px solid #30434e;border-radius:16px;background:#0d1721b8;padding:14px}
  .ts33 .ts-legend{display:flex;align-items:center;gap:12px;font-size:13px;flex-wrap:wrap}
  .ts33 .ts-legend strong{margin-right:auto;font-size:15px}
  .ts33 .ts-legend span:first-of-type{color:var(--sea)}
  .ts33 .ts-legend span:last-of-type{color:var(--up)}
  .ts33 .ts-ip{overflow-wrap:anywhere;margin-top:5px;color:#c5d7e6;font-size:13px;user-select:text}
  .ts33 .ts-net>div{min-width:0}
  @media(max-width:920px){.ts33 .ts-split{grid-template-columns:100%;gap:8px}.ts33 .ts-trend{padding:11px}}
  @media(max-width:520px){.ts33 .ts-panel{padding:16px 12px}.ts33 .ts-name{font-size:13px}.ts33 .ts-caption{font-size:11px}.ts33 button.ts-go{min-width:132px;font-size:15px;padding:11px 17px;margin-top:-13px}.ts33 .ts-current{gap:4px}}
  `;
  const div=(cls,...kids)=>E('div',{class:'ts-'+cls},kids);
  const btn=(cls,title)=>E('button',{type:'button',class:'ts-'+cls},[title]);
  const cfg=btn('settings','设置'),start=btn('go','开始测速');
  const settings=div('options');settings.hidden=true;
  cfg.setAttribute('aria-expanded','false');
  cfg.addEventListener('click',()=>{settings.hidden=!settings.hidden;cfg.setAttribute('aria-expanded',String(!settings.hidden))});
  function select(title,items){
   const field=E('select',{},items.map(x=>E('option',{value:x[0]},[x[1]])));
   settings.appendChild(E('label',{},[title,field]));return field;
  }
  const cities='北京 上海 广州 武汉 成都 杭州 重庆 南京 西安 天津 石家庄 太原 呼和浩特 沈阳 长春 哈尔滨 合肥 福州 南昌 济南 郑州 长沙 南宁 海口 贵阳 昆明 拉萨 兰州 西宁 银川 乌鲁木齐'.split(' ');
  const city=select('测速节点',[['auto','自动选点'],...cities.map(x=>[x,x])]);
  const isp=select('节点运营商',[['auto','同网优先'],...['移动','电信','联通','广电'].map(x=>[x,x])]);
  isp.options[0].disabled=false;
  isp.disabled=true;
  isp.disabled=true;
  city.addEventListener('change',()=>{
   isp.disabled=city.value==='auto';isp.options[0].disabled=!isp.disabled;
   isp.value=isp.disabled?'auto':'移动';
  });
  const mode=select('测试方式',[['multi','多线程'],['single','单线程'],['both','单线程与多线程']]);
  const family=select('网络协议',[['v4','IPv4'],['v6','IPv6'],['both','双栈']]);
  city.addEventListener('change',()=>{isp.options[0].disabled=city.value!=='auto';if(isp.value==='auto'&&city.value!=='auto')isp.value='移动';else if(city.value==='auto')isp.value='auto'});
  const canvas=E('canvas',{width:740,height:500,'aria-hidden':'true'});
  const big=div('big','—'),state=div('state','准备就绪'),down=div('amount','—'),up=div('amount','—'),lat=div('amount','—');
  const network=div('name','等待识别'),node=div('name','自动选点'),note=div('note'),extra=div('extra');
  const metric=(k,v,c)=>{v.style.color=c;return E('div',{},[div('caption',k),v])};
  const sea='#51e5cd',purple='#ad9dff';
  const ip=div('ip','用户 IP · 等待识别');
  const plot=E('canvas',{width:960,height:460,role:'img','aria-label':'下载与上传速度折线图'});
  function trend(dl,ul){
   const c=plot.getContext('2d');if(!c)return;
   const lines=[dl,ul].map(a=>Array.isArray(a)?a:[]);
   const peak=Math.max(0,...lines.flat().filter(Number.isFinite));
   const unit=Math.pow(10,Math.floor(Math.log10(peak||1)));
   const top=Math.ceil(peak/unit*2)*unit/2||1;
   const x=i=>56+410*i/Math.max(14,...lines.map(a=>a.length));
   const y=v=>196-160*v/top;
   c.setTransform(2,0,0,2,0,0);c.clearRect(0,0,480,230);
   c.font='13px sans-serif';c.textAlign='right';c.fillStyle='#a2b2c5';
   c.fillText('Mbps',48,17);
   for(let j=0;j<=4;j++){
    const v=top*j/4;
    c.fillText(String(+v.toFixed(2)),48,y(v)+4);
    c.strokeStyle='#30434e';c.lineWidth=1;c.beginPath();c.moveTo(56,y(v));c.lineTo(466,y(v));c.stroke();
   }
   c.textAlign='center';
   for(let j=0;j<=7;j++)c.fillText(j+'s',x(j*2),219);
   if(!lines.some(a=>a.length))c.fillText('等待测速数据',260,106);
   lines.forEach((a,k)=>{
    const color=k?purple:sea;
    c.strokeStyle=color;c.fillStyle=color;c.lineWidth=2.5;c.lineJoin='round';c.beginPath();
    let active=false;
    a.forEach((v,i)=>{
     if(!Number.isFinite(v)){active=false;return}
     if(active)c.lineTo(x(i+1),y(v));else c.moveTo(x(i+1),y(v));
     active=true;
    });
    c.stroke();
    a.forEach((v,i)=>{if(Number.isFinite(v)){c.beginPath();c.arc(x(i+1),y(v),i===a.length-1?4:2.5,0,Math.PI*2);c.fill()}});
   });
  }
  let current=0,frame;
  function paint(value,color){
   if(frame)cancelAnimationFrame(frame);
   if(!value||window.matchMedia('(prefers-reduced-motion: reduce)').matches){
    current=value;return gauge(value,color);
   }
   const t=performance.now(),from=current;
   function animate(now){
    const p=Math.max(0,Math.min(1,(now-t)/420));
    current=from+(value-from)*(1-Math.pow(1-p,3));
    gauge(current,color);
    if(p<1)frame=requestAnimationFrame(animate);
   }
   frame=requestAnimationFrame(animate);
  }
  function gauge(value,color){
   const c=canvas.getContext('2d');if(!c)return;
   c.setTransform(2,0,0,2,0,0);c.clearRect(0,0,370,250);
   const a=0.82*Math.PI,sweep=1.36*Math.PI;
   const marks=[0,10,25,50,100,250,500,1000];
   if(value>1000)marks.push(2000,5000);
   const count=marks.length-1;
   let frac=0;
   for(let j=0;j<count;j++)frac+=Math.max(0,Math.min(1,(value-marks[j])/(marks[j+1]-marks[j])))/count;
   function arc(f,col){
    if(!f)return;
    c.beginPath();c.arc(185,162,128,a,a+sweep*f);c.strokeStyle=col;c.lineWidth=11;c.lineCap='round';c.stroke();
   }
   arc(1,'#30444e');
   const grad=c.createLinearGradient(50,0,320,0);grad.addColorStop(0,color===sea?'#238c99':'#7660db');grad.addColorStop(1,color);
   arc(frac,grad);
   c.textAlign='center';c.textBaseline='middle';c.font='12px sans-serif';
   for(let i=0;i<=count*5;i++){
    const angle=a+sweep*i/(count*5),x=Math.cos(angle),y=Math.sin(angle);
    c.strokeStyle=i/count/5<=frac?color:'#698092';c.lineWidth=1.5;
    c.beginPath();c.moveTo(185+117*x,162+117*y);c.lineTo(185+(i%5?114:109)*x,162+(i%5?114:109)*y);c.stroke();
    if(i%5===0){c.fillStyle='#b0c3cf';c.fillText(String(marks[i/5]),185+151*x,162+151*y)}
   }
   const end=a+sweep*frac;c.beginPath();c.arc(185+128*Math.cos(end),162+128*Math.sin(end),6,0,Math.PI*2);c.fillStyle=color;c.fill();c.lineWidth=2;c.strokeStyle='#f1ffff';c.stroke();
  }
  const num=s=>{const n=parseFloat(s);return Number.isFinite(n)?n.toFixed(2):'—'};
  let pending=false,watch=false,snapshot=null;
  const reason={node:'没有可用节点，请尝试其他城市或网络协议。',queue:'节点繁忙，请稍后再试。',locate:'未能识别网络，请检查网络连接。',partial:'部分方向未测出结果。',timeout:'测速超时，请稍后再试。'};
  function draw(v,choice){
   snapshot=v;watch=v.state==='running';start.disabled=watch;
   start.textContent=watch?'测速中…':v.state==='idle'?'开始测速':'重新测速';
   [city,isp,mode,family,cfg].forEach(e=>e.disabled=watch);
   isp.disabled=watch||city.value==='auto';
   const rows=Array.isArray(v.rows)?v.rows:[];
   const items=[];
   rows.forEach(r=>{
    for(const m of ['single','multi'])if([r[m+'_down'],r[m+'_up']].some(x=>x&&x!=='-'&&x!=='—'))items.push({r,m});
    if(!items.some(x=>x.r===r))items.push({r,m:'multi'});
   });
   const item=items[choice||0]||{},r=watch?rows[rows.length-1]||{}:item.r||{};
   const m=watch?v.mode:item.m;
   const reading=watch&&['down','up'].includes(v.phase);
   const samples=v.samples||[],val=reading?samples[samples.length-1]:r[m+'_down'];
   const now=reading?num(val):num(r[m+'_down']);
   down.textContent=reading&&v.phase==='down'?now:num(r[m+'_down']);
   up.textContent=reading&&v.phase==='up'?now:num(r[m+'_up']);
   lat.textContent=Number.isFinite(parseFloat(r.rtt))?String(parseFloat(r.rtt)):'—';
   ip.textContent='用户 IP · '+(v.user_ip||(watch||v.state==='idle'?'等待识别':'未返回'));
   const series=dir=>reading&&v.phase===dir?samples:r[m+'_'+dir+'_samples'];
   trend(series('down'),series('up'));
   big.textContent=now;
   paint(parseFloat(now)||0,reading&&v.phase==='up'?purple:sea);
   state.textContent=watch?({locate:'识别网络',select:'选择节点',queue:'连接节点',down:'正在下载',up:'正在上传'}[v.phase]||'准备中'):v.state==='done'?'下载速度':v.state==='idle'?'准备就绪':'测速未完成';
   network.textContent=[r.registered||r.exit||v.registered,r.family].filter(Boolean).join(' · ')||'等待识别';
   node.textContent=r.region?(r.region+(r.network==='cross'?' · 跨网':'')):(watch?'选择中…':r.reason?'不可用':'自动选点');
   note.textContent=reason[r.reason||v.reason]||(v.state==='failed'?'测速未完成，请重试。':'');note.hidden=!note.textContent;
   extra.replaceChildren();extra.hidden=watch||items.length<2;
   if(!extra.hidden)items.forEach((x,i)=>{
    const b=btn('option',x.r.family+' · '+(x.r.reason==='node'?'无节点':x.m==='multi'?'多线程':'单线程'));
    b.setAttribute('aria-pressed',String(i===(choice||0)));b.addEventListener('click',()=>draw(snapshot,i));extra.appendChild(b);
   });
  }
  async function request(starting){
   if(pending)return;pending=true;
   try{draw(await (starting?run(city.value,isp.value,mode.value,family.value):read()))}
   catch(e){note.hidden=false;note.textContent='读取状态失败，正在重试';watch=true;start.disabled=true}
   finally{pending=false}
  }
  start.addEventListener('click',()=>{
   if(pending||watch)return;
   settings.hidden=true;cfg.setAttribute('aria-expanded','false');draw({state:'running',phase:'locate'});return request(true);
  });
  start.disabled=true;extra.hidden=note.hidden=true;
  paint(0,sea);request(false);
  poll.add(()=>watch&&!document.hidden?request(false):undefined,1);
  return E('div',{class:'ts33'},[E('style',{},[css]),div('panel',
   div('bar',div('title','泰尔测速'),cfg),settings,
   div('split',div('dial',div('center',canvas,div('current',state,big,div('unit','Mbps'))),start),
    div('trend',div('legend',E('strong',{},['速率波动']),E('span',{},['↓ 下载']),E('span',{},['↑ 上传'])),plot,
     div('caption','每 0.5 秒采样 · 上下行分别计时，含前 2 秒预热'))),extra,
   div('metrics',metric('延迟  ms',lat,'#fafcff'),metric('↓ 下载  Mbps',down,sea),metric('↑ 上传  Mbps',up,purple)),
   div('net',div('left',div('caption','当前网络'),network,ip),div('right',div('caption','测速节点'),node)),note)]);
 }
});
