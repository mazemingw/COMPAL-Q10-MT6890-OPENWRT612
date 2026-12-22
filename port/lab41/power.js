'use strict';
'require view';
'require rpc';
'require poll';
'require q10layout as q';
const request9=rpc.declare({object:'q10',method:'retry9',expect:{}});
const trial=rpc.declare({object:'q10',method:'charge_trial',params:['input','battery'],expect:{}});
const tryBoard=rpc.declare({object:'q10',method:'board_trial',expect:{}});
const get=rpc.declare({object:'q10',method:'power_config',expect:{}});
const getHistory=rpc.declare({object:'q10',method:'power_history',expect:{}});
const read=rpc.declare({object:'q10',method:'power',expect:{}});
const save=rpc.declare({object:'q10',method:'power_set',params:['mode','low','high'],expect:{}});
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 load(){return get()},
 render(c){
 if(c.profile==='p16'){
  const text=q.note('正在读取供电数据');
  const refresh=()=>read().then(x=>{const b=x.battery||x;text.textContent=typeof b.voltage_v==='number'?'电池端 '+b.voltage_v.toFixed(2)+' V':'供电遥测见概览，未确认的读数不显示';}).catch(()=>{text.textContent='暂时无法读取';});
  refresh();poll.add(refresh,10);
  return q.page('供电管理',[q.panel('P16 兼容模式',[q.note('沿用 P16 的充电检测与协商，USB 仅支持从机。无电池时不主动请求 9 V。如需自动主从切换或手动调流，请刷入 Lab41 默认版。'),text])]);
 }
 const mode=E('select',{style:'width:100%;min-width:0','aria-label':'供电模式'},[['normal','普通充电'],['window','区间充电'],['direct','优先直供']].map(([v,t])=>E('option',{value:v},t)));
 mode.value=c.mode||'normal';
 const field=(v,label)=>E('input',{type:'number',min:20,max:100,value:v,'aria-label':label,style:'box-sizing:border-box;width:100%;min-width:0'});
 const low=field(c.low||50,'恢复充电'),high=field(c.high||80,'暂停充电');
 const state=q.note(c.error||''),note=q.note(),live=q.note('读取中…');
 live.style.whiteSpace='pre-line';
 const row=(k,v)=>E('label',{style:'display:grid;gap:8px;min-width:0'},[E('strong',{},k),v]);
 const range=E('div',{style:'display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:14px;margin:14px 0'},[
   row('恢复充电 (%)',low),row('暂停充电 (%)',high)]);
 function update(){
  const normal=mode.value==='normal';
  range.style.setProperty('display',normal?'none':'grid','important');
  low.disabled=high.disabled=normal;
  note.textContent=normal?'由充电芯片管理充电。保存后解除当前策略暂停，充电速度取决于电源、温度和电池状态。':
   (mode.value==='direct'?'接入外部电源后，电量高于下限且有足够电压余量就暂停充电。':'达到上限后暂停充电。')+'降至下限后恢复，充到上限再暂停。按电压估算，达到上限后暂停约 18 秒复测，电压回落时继续补电。';
 }
 mode.onchange=update;update();
 const result=q.note(),line=q.note('正在读取供电状态…'),progress=q.note();
 const amps=n=>(n/1000).toFixed(2)+' A';
 const retry=q.btn('重新协商 9 V',async()=>{
  retry.disabled=true;
  try{
   const x=await request9();
   result.textContent=x.ok?'已提交一次请求。若输入已是 9 V，将重新核验。':'未提交。请检查电池充电状态和 USB 连接，协商中或已确认时无需重复操作。';
   await sample();
  }catch(e){result.textContent='提交失败，请检查连接。'}finally{retry.disabled=false;}
 },true);
 const bare=q.btn('单板重新检测',async()=>{
  if(!window.confirm('仅限已拆除电池的单板。请确认使用独立墙充且已断电拆除电池。供电中断可能重启，继续吗？'))return;
  bare.disabled=true;
  try{const x=await tryBoard();result.textContent=x.ok?'已提交单板检测，请查看实时供电。':'未提交。检测到电池充电、协商忙或供电条件不满足。';}
  catch(e){result.textContent='提交失败，请检查连接。'}finally{bare.disabled=false;}
 });
 const choose=(v,min,max,step,label)=>{
  const box=E('input',{type:'number',inputmode:'decimal',min,max,step,'aria-label':label,style:'box-sizing:border-box;width:100%;min-width:0'});
  box.value=v;return box;
 };
 const inputLimit=choose('1.50',0.5,3,0.05,'USB 输入上限 (A)');
 const batteryLimit=choose('2.0',1,5,0.1,'电池充电上限 (A)');
 const limits=E('div',{style:'display:grid;grid-template-columns:repeat(auto-fit,minmax(164px,1fr));gap:14px'},[
   row('USB 输入上限 (A)',inputLimit),row('电池充电上限 (A)',batteryLimit)]);
 const feedback=q.note();
 let last={},busy=false;
 function reason(r){
  if(r.trial_s>0)return '实验进行中。修改参数前请先停止。';
  if(r.board_mode===1)return '单板模式不调节电池充电电流。';
  if(!r.available||r.adc_error!==0)return '等待电池和温度采样。';
  if(r.policy_low_uv||r.bypass||r.verifying)return '请先选择普通充电模式。';
  if(r.limits_active!==1||r.fast_verified!==1||!r.fastcharging)return '请接入墙充，等待 9 V 快充核验通过。';
  if(!(r.vbus_uv>=8500000&&r.vbus_uv<=9500000))return '输入电压须在 8.50–9.50 V。';
  if(!(r.vbat_uv>=3500000&&r.vbat_uv<4150000))return '实验要求 3.50 V ≤ 电池端电压 < 4.15 V。';
  if(!(r.ntc_mc>=15000&&r.ntc_mc<38000&&r.charger_junction_decic>=0&&r.charger_junction_decic<650))return '实验要求电池温度 15 至 38 ℃、结温 0 至 65 ℃，均不含上限。';
  return '';
 }
 async function send(stop){
  if(busy)return;
  let a=0,b=0;
  if(!stop){
   const error=reason(last);if(error){feedback.textContent=error;return;}
   const ma=box=>/^\d+(\.\d{1,2})?$/.test(String(box.value).trim())?Math.round(Number(box.value)*1000):0;
   a=ma(inputLimit);b=ma(batteryLimit);
   if(a<500||a>3000||a%50||b<1000||b>5000||b%100){feedback.textContent='请按标注范围和步长输入电流。';return;}
   if(!window.confirm('本次 USB 上限 '+amps(a)+'，电池上限 '+amps(b)+'，最长 120 秒。请确认墙充、线缆、电池、保护板和主板可承受所选电流，并留在设备旁观察。异常发热请立即断开墙充。继续吗？'))return;
  }
  busy=true;start.disabled=true;
  try{
   const x=await trial(a,b);
   feedback.textContent=x.ok?(stop?'已停止实验，恢复自动限流。':'已受理，请查看倒计时和实时电流。'):'未执行，请查看充电条件和当前状态。';
   await sample();
  }catch(e){feedback.textContent='未收到执行结果，请核对实时状态。';}
  finally{busy=false;start.disabled=false;}
 }
 const start=q.btn('开始 120 秒实验',()=>send(false),true),stop=q.btn('停止并恢复默认',()=>send(true));
 const colors=['#8795a6','#407ace','#05966a','#b37014','#05966a'];
 const states=['未充电','放电','充电','直供','已充满'];
 const chart=E('canvas',{'aria-label':'电量百分比随时间变化',role:'img',style:'width:100%;height:186px;display:block;touch-action:pan-y'});
 const detail=q.note('正在读取电池历史…'),summary=q.note(''),span=E('select',{'aria-label':'查看时长'},[1,3,6].map(h=>E('option',{value:h},'最近 '+h+' 小时')));
 span.value='6';
 const legend=E('div',{style:'display:flex;gap:14px;flex-wrap:wrap;font-size:13px'},[1,2,3,0].map(i=>E('span',{},[E('b',{style:'color:'+colors[i]},'● '),i===2?'充电 / 充满':states[i]])));
 const bar=E('div',{style:'display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap'},[summary,span]);
 let history=[],plotAt=0,histBusy=false,selection=null;
 function draw(){
  if(!chart.getContext||!chart.clientWidth)return;
  const g=chart.getContext('2d'),w=chart.clientWidth,h=186,d=Math.min(3,window.devicePixelRatio||1);
  chart.width=Math.round(d*w);chart.height=Math.round(d*h);g.scale(d,d);
  const left=42,right=w-14,top=14,bottom=h-30,range=Number(span.value)*60;
  const x=a=>right-a/range*(right-left),y=p=>bottom-p*(bottom-top)/100;
  const rows=history.filter(r=>r.age<=range);
  const ink=window.getComputedStyle(chart).color;
  g.font='12px sans-serif';g.textBaseline='middle';g.fillStyle=g.strokeStyle=ink;
  for(const pct of [0,25,50,75,100]){
   g.globalAlpha=.7;g.textAlign='right';g.fillText(pct+'%',left-7,y(pct));
   g.globalAlpha=.12;g.beginPath();g.moveTo(left,y(pct));g.lineTo(right,y(pct));g.stroke();
  }
  g.globalAlpha=.75;
  const steps=w<400?2:4;
  for(let i=0;i<=steps;i++){
   const age=range*(1-i/steps);
   g.textAlign=i===0?'left':i===steps?'right':'center';
   g.fillText(!age?'现在':age%60?age+' 分前':age/60+' 小时前',x(age),h-11);
  }
  g.globalAlpha=1;g.lineCap='round';
  let prev=null;
  for(const r of rows){
   g.strokeStyle=g.fillStyle=colors[r.mode];g.lineWidth=2.6;
   if(prev&&prev.age-r.age<=2){
    g.beginPath();g.moveTo(x(prev.age),y(prev.p));g.lineTo(x(r.age),y(r.p));g.stroke();
   }
   g.beginPath();g.arc(x(r.age),y(r.p),1.55,0,Math.PI*2);g.fill();prev=r;
  }
  if(!prev){detail.textContent='暂无记录，电池在位后按分钟采样';return;}
  const mark=selection==null?prev:rows.reduce((a,b)=>Math.abs(b.age-selection)<Math.abs(a.age-selection)?b:a);
  g.strokeStyle=colors[mark.mode];g.lineWidth=1;g.setLineDash([3,4]);g.beginPath();g.moveTo(x(mark.age),top);g.lineTo(x(mark.age),bottom);g.stroke();g.setLineDash([]);
  g.beginPath();g.arc(x(mark.age),y(mark.p),4.5,0,Math.PI*2);g.fillStyle=colors[mark.mode];g.fill();
  detail.textContent=(mark.age?mark.age+' 分钟前':'最近采样')+' · '+mark.p+'% · '+states[mark.mode]+(rows.length<2?' · 正在积累曲线':'');
 }
 span.onchange=()=>{selection=null;draw();};
 chart.onpointerdown=chart.onpointermove=e=>{
  if(e.type==='pointermove'&&!e.buttons&&e.pointerType!=='mouse')return;
  const rect=chart.getBoundingClientRect();
  selection=Math.max(0,Math.min(1,(rect.right-14-e.clientX)/(rect.width-56)))*Number(span.value)*60;draw();
 };
 chart.onpointerleave=()=>{selection=null;draw();};
 async function trend(){
  if(histBusy||Date.now()-plotAt<30000)return;
  histBusy=true;
  try{
   const r=await getHistory();
   if(!r.samples){if(!history.length)detail.textContent='等待电池历史采样';return;}
   history=r.samples.trim().split('\n').filter(l=>/^\d{1,3},\d{1,3},[0-4]$/.test(l)).map(l=>{
    const [age,p,mode]=l.split(',').map(Number);return {age,p,mode};
   }).filter(r=>r.p<=100 && r.age<360);
   plotAt=Date.now();selection=null;draw();
  }catch(e){detail.textContent='历史暂不可用，稍后自动重试';}
  finally{histBusy=false;}
 }
 async function sample(){
  try{
   const r=await read();
   if(r.available){
    summary.textContent=r.time_text?r.time_label+' · '+r.time_text:'等待电池采样';
    trend();
    if(chart.clientWidth && chart._width!==chart.clientWidth){chart._width=chart.clientWidth;draw();}
   }else if(r.board_mode===1){summary.textContent='单板供电';history=[];draw();}
   const x=[];
   const add=(label,value)=>x.push(E('div',{class:'q-data'},[E('div',{},label),E('div',{class:'q-body'},value)]));
   const unit=(n,div,suffix,dec=2)=>Number.isFinite(n)?(n/div).toFixed(dec)+' '+suffix:'—';
   const volts=v=>unit(v,1e6,'V'),temp=(v,d=1)=>unit(v,d,'℃',1);
   const ext=r.vbus_uv>0, ok=!r.adc_error;
   const input=ok&&ext?r.vbus_uv*r.ibus_ua:NaN;
   const ia=Number.isFinite(r.gauge_ua)?r.gauge_ua:ext&&ok?r.ibat_ua:NaN;
   const ib=r.vbat_uv*ia,board=(ext?input:0)-ib;
   last=r;
   line.textContent=(ext&&!r.adc_error?'USB '+volts(r.vbus_uv)+' · '+unit(r.ibus_ua,1e6,'A')+' · '+unit(input,1e12,'W'):'USB 未接入或采样无效')+'  |  '+(r.fastcharge_note||'等待检测');
   const active=r.trial_s>0;
   const sensed=r.battery_charging_confirmed===1&&!r.adc_error?'电池实测 '+unit(r.ibat_ua,1e6,'A')+' · '+temp(r.temperature_c)+' · 结温 '+temp(r.charger_junction_decic,10):'等待有效充电电流';
   progress.textContent=(active?'实验剩余约 '+r.trial_s+' 秒':reason(r)||'已就绪')+'  |  '+sensed;
   if(r.limits_active===1&&r.iin_sel===2)progress.textContent+='  |  当前上限 USB '+amps(r.iaicr_ma)+' / 电池 '+amps(r.ichg_ma)+'  |  目标 '+amps(r.target_in_ma)+' / '+amps(r.target_bat_ma);
   if(r.cell_50e===1 && r.board_mode!==1){
    add('21700/50E · 5000 mAh',r.cv_fault===1?'恒压校验失败，请断开外部电源':('恒压设定 '+unit(r.cv_mv,1000,'V')+' · 电芯上限 4.20 V'));
    if(r.available&&r.estimated_uv>0)add('滤波电压',unit(r.estimated_uv,1e6,'V',3)+' · 仅用于电量估算');
   }
   if(r.ichg_ma!=null)add('充电电流设置',amps(r.ichg_ma));
   if(r.iaicr_ma!=null)add('IAICR 寄存器',amps(r.iaicr_ma)+(r.iin_sel===2&&r.aicr_en?' · 已选用':' · 未选用'));
   if(r.available&&r.board_mode!==1){
    const st=!ext?'电池供电':r.verifying?'暂停充电 · 复测电压':r.bypass?'外部直供 · 暂停充电':r.status===4?'已充满':r.fastcharging?'9 V 快充':r.charging?'正在充电':'外部供电';
    add('供电状态',st);
    add('电池电量 / 电压',(r.percent_estimated?'约 ':'')+r.percent+'% · '+volts(r.vbat_uv));
    if(r.rest_uv>0)add('暂停充电复测',unit(r.rest_uv,1e6,'V',3));
    if(r.batadc_raw>0)add('MT6330 BATADC',unit(r.batadc_raw*5.4,32768,'V',3)+'（供电轨参考）');
    add('USB 输入',ext?volts(r.vbus_uv)+' · '+unit(ok?r.ibus_ua:NaN,1e6,'A')+' · '+unit(input,1e12,'W'):'未接入');
    add('电池侧',Number.isFinite(ia)?(ia<0?'放电 ':ia>0?'充电 ':'')+unit(Math.abs(ia),1e6,'A')+' · '+unit(Math.abs(ib),1e12,'W'):'电流未测得');
    add('板端耗电（估算）',board>0?unit(board,1e12,'W')+(ext?'（含转换损耗）':''):'—');
    add('电池温度 / RT9467 结温',temp(r.temperature_c)+' / '+temp(r.charger_junction_decic,10));
   }else if(r.board_mode===1)add('RT9467 结温',temp(r.charger_junction_decic,10));else add('电池','暂未取得有效电池电压');
   if(r.charge_trace){
    const get=k=>((r.charge_trace.split('\n').find(l=>l.startsWith(k+'='))||'').split('=')[1]||'—');
    const states={idle:'待机',prepare:'等待控制器释放',bc12:'识别充电口',charger:'供电检测',verify:'核验电压',track:'电压已核验',recover:'退档复核',data:'USB 数据',host:'USB 主机',wait:'等待重新识别'};
    add('USB 角色 / 协商',get('role')+' · '+(states[get('phase')]||get('phase'))+' · 复检 '+get('rechecks')+' 次');
    add('电池检测',get('presence')==='0'?(get('bare_power')==='1'?'无电池 · 单板供电':'无电池'):(get('presence')==='1'?'已安装':'待确认'));
    if(get('builtin')==='1'){
     const stamp=k=>Number(get(k))>0?(Number(get(k))/1000).toFixed(2)+' s':'—';
     add('内核接管 / 充电口识别',stamp('probe_ms')+' / '+stamp('bc12_ms'));
     if(get('probe_done_ms')!=='—'){
      add('电池检测完成 / USB 控制器就绪',stamp('probe_done_ms')+' / '+stamp('controller_ms'));
      if(get('presence')==='0')add('单板供电初始化',stamp('bare_ms')+(get('probe_presence')==='0'&&get('probe_rc')==='0'?'（内核探测阶段）':''));
     }
     add('首次快充请求 / 9 V 核验',stamp('request_ms')+' / '+stamp('verified_ms')+'（自开机起）');
    }
    const reasons={'input-state':'输入状态变化','adc-error':'ADC 采样失败','bc12-read':'充电类型读取失败','bc12-changed':'充电类型变化','battery-presence':'电池在位异常','charge-policy':'充电策略限制','not-charging':'未充电','low-ibat':'电池电流偏低','battery-voltage':'电池电压超限','battery-temp':'电池温度超限','junction-temp':'充电芯片结温超限','vbus-low':'输入电压偏低','vbus-high':'输入电压偏高','board-state':'板级状态变化'};
    add('ADC 重试 / 退档',get('adc_retries')+' 次 / '+get('drops')+' 次'+(get('last_drop')==='none'?'':' · '+(reasons[get('last_drop')]||get('last_drop'))+' ('+get('last_errno')+')'));
   }
   if(r.board_mode===1&&ext)add('单板输入',volts(r.vbus_uv)+' · '+unit(input,1e12,'W'));
   add('快充状态',r.fastcharge_note||'等待检测');
   if(ext){
    add('端口检测',r.ref_active?'专用充电口（DCP）':(['未识别','检测中','SDP','非标准 SDP','专用充电口（DCP）','CDP'][r.source_type]||'未报告'));
    if(r.input_limited&&!r.bypass)add('输入状态','输入电流受限');
    if(r.iin_sel!=null)add('输入限流',(['3.25 A 档','端口检测','IAICR','取最低值'][r.iin_sel]||'未知')+' · ILIM '+(r.ilim_en?'开':'关')+' · 电感过流'+(r.ocp_high?'高档':'常规档'));
    if(r.te_en!=null)add('充电终止',(r.te_en?'开启':'关闭')+' · 快充计时档 '+[4,6,8,10,12,14,16,20][r.wt_fc]+' h');
    if(r.sys_uv||r.mivr_active)add('供电告警',r.sys_uv?'系统电压偏低':'输入电压受限');
    if(!r.charge_trace&&r.board_mode!==1&&r.ref_active&&r.ref_te===0)add('电池检测','电池侧电流过低，无法确认是否装有电池');
   }
   add('充电策略',r.policy_direct?'优先直供':r.policy_low_uv?'区间充电':'普通充电');
   live.replaceChildren(E('div',{class:'q-rows'},x));
  }catch(e){last={};line.textContent=progress.textContent=live.textContent='电源数据读取失败，请检查连接。'}
 }
 poll.add(sample,3);sample();
 const submit=q.btn('保存并应用',async()=>{
  const normal=mode.value==='normal',a=normal?c.low||50:Number(low.value),b=normal?c.high||80:Number(high.value);
  if(!normal&&(!Number.isInteger(a)||!Number.isInteger(b)||a<20||b>100||b-a<10)){state.textContent='请输入 20–100 的整数，上下限至少相差 10。';return}
  submit.disabled=mode.disabled=true;
  try{const v=await save(mode.value,a,b);if(v.error||v.mode!==mode.value)throw Error(v.error||'未能确认设置');
   c=v;low.value=c.low;high.value=c.high;state.textContent='已应用'+mode.selectedOptions[0].textContent+'。';await sample()
  }catch(e){state.textContent=e.message}finally{submit.disabled=mode.disabled=false}
 },true);
 return q.page('供电管理',[
  q.panel('9 V 协商',[line,q.tools([retry,bare]),result,q.note('装有电池请用「重新协商 9 V」。识别为专用充电口后自动协商。单板按钮用于重新检测，按实测电压确认结果。')]),
  q.panel('充电电流实验',[progress,limits,q.note('USB 0.50–3.00 A，步长 0.05 A。电池 1.0–5.0 A，步长 0.1 A。逐级调整上限，实际电流受供电和硬件保护限制。仅本次生效。'),q.tools([start,stop]),feedback]),
  q.panel('电池曲线',[bar,chart,legend,detail,q.note('点按曲线查看电量。按近期负载和充电电流估算时间，重启后重新积累记录。')]),
  q.panel('实时供电',[live]),
  q.panel('充电模式',[q.note('按电芯端电压切换，平滑后的百分比可能稍有滞后。100% 对应本机的充满状态，恒压目标最高为 4.15 V。'),row('模式',mode),range,note,q.tools([submit]),state])]);
 }
});
