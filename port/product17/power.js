'use strict';
'require view';
'require rpc';
'require q10layout as q';
const get=rpc.declare({object:'q10',method:'power_config',expect:{}});
const save=rpc.declare({object:'q10',method:'power_set',params:['mode','low','high'],expect:{}});
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 load(){return get()},
 render(c){
 const mode=E('select',{style:'width:100%;min-width:0','aria-label':'供电模式'},[['normal','正常充电'],['window','区间充电'],['direct','优先直供']].map(([v,t])=>E('option',{value:v},t)));
 mode.value=c.mode;
 const field=(v,label)=>E('input',{type:'number',min:20,max:100,value:v,'aria-label':label,style:'width:100%;min-width:0'});
 const low=field(c.low,'恢复充电'),high=field(c.high,'暂停充电');
 const state=q.note(c.error||'');
 const note=q.note();
 function update(){
  low.disabled=high.disabled=mode.value==='normal';
  note.textContent=mode.value==='normal'?'由充电芯片管理充电。':(mode.value==='direct'?'电量高于下限且有足够电压余量时，先暂停充电。':'达到上限时暂停充电。')+'降至下限后充至上限，再恢复直供。约 12–18 秒确认，负载过大时电池可能补电。';
 }
 mode.onchange=update;update();
 const submit=q.btn('保存并应用',async()=>{
  const a=Number(low.value),b=Number(high.value);
  if(!Number.isInteger(a)||!Number.isInteger(b)||a<20||b>100||b-a<10){state.textContent='请填写 20–100 的整数，上下限至少相差 10。';return}
  submit.disabled=true;
  try{const v=await save(mode.value,a,b);state.textContent=v.error||(v.mode===mode.value?'策略已保存，可在概览查看实际供电状态。':'未能确认设置');}
  catch(e){state.textContent=e.message}finally{submit.disabled=false}
 },true);
 const row=(k,v)=>E('label',{style:'display:grid;gap:8px;min-width:0'},[E('strong',{},k),v]);
 return q.page('供电管理',[q.panel('电池充电区间',[
  E('div',{style:'display:grid;grid-template-columns:repeat(auto-fit,minmax(148px,1fr));gap:16px;margin-bottom:16px'},[
   row('模式',mode),row('恢复充电 (%)',low),row('暂停充电 (%)',high)]),note,
  q.note('按电池电压估算，负载和充电压降会影响电量。仅在有效外部供电和适温条件下切换。'),
  q.tools([submit]),state])]);
 }
});
