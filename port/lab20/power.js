'use strict';
'require view';
'require rpc';
'require poll';
'require q10layout as q';
const tryBoard=rpc.declare({object:'q10',method:'board_trial',expect:{}});
const get=rpc.declare({object:'q10',method:'power_config',expect:{}});
const read=rpc.declare({object:'q10',method:'power',expect:{}});
const save=rpc.declare({object:'q10',method:'power_set',params:['mode','low','high'],expect:{}});
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 load(){return get()},
 render(c){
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
 async function sample(){
  try{
   const r=await read();
   const x=[];
   const add=(label,value)=>x.push(E('div',{class:'q-data'},[E('div',{},label),E('div',{class:'q-body'},value)]));
   const unit=(n,div,suffix,dec=2)=>Number.isFinite(n)?(n/div).toFixed(dec)+' '+suffix:'—';
   const volts=v=>unit(v,1e6,'V'),temp=(v,d=1)=>unit(v,d,'℃',1);
   const ext=r.vbus_uv>0, ok=!r.adc_error;
   const input=ok&&ext?r.vbus_uv*r.ibus_ua:NaN;
   const ia=Number.isFinite(r.gauge_ua)?r.gauge_ua:ext&&ok?r.ibat_ua:NaN;
   const ib=r.vbat_uv*ia,board=(ext?input:0)-ib;
   if(r.available){
    const st=!ext?'电池供电':r.verifying?'暂停充电 · 复测电压':r.bypass?'外部直供 · 暂停充电':r.status===4?'已充满':r.fastcharging?'9 V 快充':r.charging?'正在充电':'外部供电';
    add('供电状态',st);
    add('电池电量 / 电压',(r.percent_estimated?'约 ':'')+r.percent+'% · '+volts(r.vbat_uv));
    if(r.rest_uv>0)add('暂停充电复测',unit(r.rest_uv,1e6,'V',3));
    if(r.batadc_raw>0)add('MT6330 BATADC',unit(r.batadc_raw*5.4,32768,'V',3)+'（供电轨参考）');
    add('USB 输入',ext?volts(r.vbus_uv)+' · '+unit(ok?r.ibus_ua:NaN,1e6,'A')+' · '+unit(input,1e12,'W'):'未接入');
    add('电池侧',Number.isFinite(ia)?(ia<0?'放电 ':ia>0?'充电 ':'')+unit(Math.abs(ia),1e6,'A')+' · '+unit(Math.abs(ib),1e12,'W'):'电流未测得');
    add('板端耗电（估算）',board>0?unit(board,1e12,'W')+(ext?'（含转换损耗）':''):'—');
    add('电池温度 / RT9467 结温',temp(r.temperature_c)+' / '+temp(r.charger_junction_decic,10));
   }else add('电池','暂未取得有效电池电压');
   if(r.charge_trace)add('协商日志',r.charge_trace);
   if(r.board_mode===1)add('单板输入',volts(r.vbus_uv)+' · '+unit(input,1e12,'W'));
   add('快充状态',r.fastcharge_note||'等待检测');
   if(ext){
    add('端口检测',r.ref_active?'专用充电口（DCP）':(['未识别','检测中','SDP','非标准 SDP','专用充电口（DCP）','CDP'][r.source_type]||'未报告'));
    if(r.input_limited&&!r.bypass)add('输入状态','输入电流受限');
    if(r.iin_sel!=null)add('输入限流',(['3.25 A 档','端口检测','IAICR','取最低值'][r.iin_sel]||'未知')+' · ILIM '+(r.ilim_en?'开':'关')+' · 电感过流'+(r.ocp_high?'高档':'常规档'));
    if(r.te_en!=null)add('充电终止',(r.te_en?'开启':'关闭')+' · 快充计时档 '+[4,6,8,10,12,14,16,20][r.wt_fc]+' h');
    if(r.sys_uv||r.mivr_active)add('供电告警',r.sys_uv?'系统电压偏低':'输入电压受限');
    if(r.ref_active&&r.ref_te===0)add('电池检测','电池侧电流过低，无法确认是否装有电池');
   }
   add('充电策略',r.policy_direct?'优先直供':r.policy_low_uv?'区间充电':'普通充电');
   live.replaceChildren(E('div',{class:'q-rows'},x));
  }catch(e){live.textContent='电源数据读取失败'}
 }
 poll.add(sample,6);sample();
 const submit=q.btn('保存并应用',async()=>{
  const normal=mode.value==='normal',a=normal?c.low||50:Number(low.value),b=normal?c.high||80:Number(high.value);
  if(!normal&&(!Number.isInteger(a)||!Number.isInteger(b)||a<20||b>100||b-a<10)){state.textContent='请输入 20–100 的整数，上下限至少相差 10。';return}
  submit.disabled=mode.disabled=true;
  try{const v=await save(mode.value,a,b);if(v.error||v.mode!==mode.value)throw Error(v.error||'未能确认设置');
   c=v;low.value=c.low;high.value=c.high;state.textContent='已应用'+mode.selectedOptions[0].textContent+'。';await sample()
  }catch(e){state.textContent=e.message}finally{submit.disabled=mode.disabled=false}
 },true);
 const result=q.note();
 const bare=q.btn('单板尝试 9 V',async()=>{
  if(!window.confirm('仅限已经拆除电池、直接连接兼容墙充的单板。供电中断可能重启。确认电池已拆除并进行本次测试？'))return;
  bare.disabled=true;
  try{const x=await tryBoard();result.textContent=x.ok?'已提交一次测试，请查看实时供电和协商日志。':'当前状态不允许单板测试。';}catch(e){result.textContent='提交失败。'}finally{bare.disabled=false;}
 });
 return q.page('供电管理',[q.panel('实时供电',[live]),q.panel('充电模式',[row('模式',mode),range,note,q.tools([submit]),state]),q.panel('无电池单板测试',[q.note('仅限无电池单板、普通充电模式和独立墙充。请勿带电拆装电池。'),q.tools([bare]),result])]);
 }
});
