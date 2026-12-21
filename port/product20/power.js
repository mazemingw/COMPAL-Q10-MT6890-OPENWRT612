'use strict';
'require view';
'require rpc';
'require poll';
'require q10layout as q';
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
   if(!r.available){live.textContent='暂未取得充电芯片数据';return}
   const st=!r.vbus_uv?'电池供电':r.verifying?'暂停充电 · 复测电压':r.bypass?'策略暂停充电':r.status===4?'已充满':r.charging?'正在充电':'外部供电 · 暂未充电';
   const watts=(v,i)=>r.adc_error||!Number.isFinite(i)?'待采样':(v*i/1e12).toFixed(2)+' W';
   const a=[st+'　'+r.percent+'%'];
   if(r.vbus_uv){
    a.push('USB 输入　'+(r.vbus_uv/1e6).toFixed(2)+' V · '+watts(r.vbus_uv,r.ibus_ua));
    a.push('电池侧　'+watts(r.vbat_uv,r.ibat_ua));
    if(r.source_type===3)a.push('未识别为专用充电口，请检查线材并重新插入。');
    else if(r.source_type===4)a.push('已识别专用充电口（DCP）');
    if(r.input_limited&&!r.bypass)a.push('芯片正在限制输入电流，部分功率用于设备运行。');
   }
   live.textContent=a.join('\n');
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
 return q.page('供电管理',[q.panel('实时供电',[live]),q.panel('充电模式',[row('模式',mode),range,note,q.tools([submit]),state])]);
 }
});
