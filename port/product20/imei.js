'use strict';
'require view';
'require rpc';
'require q10layout as q';
const status=rpc.declare({object:'q10',method:'imei_status',nobatch:true});
const verify=rpc.declare({object:'q10',method:'imei_verify',nobatch:true});
const save=rpc.declare({object:'q10',method:'imei_capture',params:['expected'],nobatch:true});
const md=rpc.declare({object:'q10',method:'md_check',nobatch:true});
const css='.q20id{display:grid;gap:20px;max-width:1040px;margin:0 auto;width:100%;min-width:0}.q20id .q-panel{padding:clamp(16px,3vw,26px);gap:18px}.q20id .q-tools{gap:12px;justify-content:flex-start}.q20id .q-tools button{margin:0!important;min-height:42px;white-space:normal}.q20cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}.q20field{min-width:0;display:grid;gap:9px;padding:18px;background:#8080800d;border:1px solid #80808030;border-radius:12px}.q20field small{opacity:.8;font-size:13px;line-height:1.6;overflow-wrap:anywhere}.q20num{font-family:ui-monospace,Consolas,monospace;letter-spacing:.045em;font-size:clamp(17px,2vw,23px);line-height:1.35;overflow-wrap:anywhere}.q20msg{display:flex;gap:10px;align-items:center;line-height:1.6;font-size:15px}.q20msg:before{content:"";display:block;flex:none;width:9px;height:9px;border-radius:50%;background:#8997aa}.q20msg[data-state=match]:before{background:#26b282}.q20msg[data-state=different]:before,.q20msg[data-state=db_error]:before,.q20msg[data-state=unavailable]:before{background:#e79531}.q20slot{display:grid;grid-template-columns:100px minmax(0,1fr);gap:12px;align-items:center;line-height:1.55}.q20slot strong{font-family:monospace}.q20id .q-note{overflow-wrap:anywhere;line-height:1.65}@media(max-width:720px){.q20cols{grid-template-columns:minmax(0,1fr);gap:12px}.q20id{gap:14px}.q20id .q-tools{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(136px,100%),1fr));gap:12px}.q20slot{grid-template-columns:82px minmax(0,1fr)}}';
const results={match:'当前 IMEI 与原值一致',different:'当前 IMEI 与原值不同',empty:'尚未记录原始 IMEI',unavailable:'未取得有效 IMEI，请等待基带就绪后重试',db_error:'原值数据库读取失败，请检查存储和文件权限'};
const slots={match:'两个参考片段均一致',different:'与参考片段不同，可能为其他版本',geometry:'分区规格不同',unknown:'未读取到数据'};
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){
  let data=null,busy=false,reveal=false;
  const current=E('strong',{class:'q20num'}),original=E('strong',{class:'q20num'});
  const stamp=E('small'),savedAt=E('small'),a=E('span'),b=E('span');
  const msg=E('div',{class:'q20msg',role:'status','aria-live':'polite'}),notice=q.note();
  const field=(label,num,when)=>E('div',{class:'q20field'},[E('span',{},label),num,when]);
  const slot=(n,v)=>E('div',{class:'q20slot'},[E('strong',{},n),v]);
  const show=q.btn('显示号码',()=>{reveal=!reveal;paint()});
  const refresh=q.btn('刷新状态',()=>run('refresh'),true);
  const download=q.btn('刷新并下载 TXT',()=>run('export'));
  const capture=q.btn('记录原始 IMEI',()=>run('capture'),true);
  const check=q.btn('核验回滚结果',()=>run('verify'));
  const fmt=v=>v?(reveal?v:'•••••••••••'+v.slice(-4)):'—';
  const date=t=>t?new Date(t*1000).toLocaleString('zh-CN',{hour12:false}):'—';
  function paint(){
   const d=data||{};
   current.textContent=fmt(d.current);original.textContent=fmt(d.original);
   stamp.textContent='刷新时间　'+(d.when||'—');savedAt.textContent='记录时间　'+date(d.saved);
   a.textContent=slots[d.a]||slots.unknown;b.textContent=slots[d.b]||slots.unknown;
   show.textContent=reveal?'隐藏号码':'显示号码';
   msg.dataset.state=d.result||'';
   msg.textContent=busy?'正在刷新状态…':results[d.result]||'等待刷新';
   show.disabled=busy||!(d.original||d.current);
   refresh.disabled=download.disabled=busy;
   capture.disabled=busy||d.result!=='empty'||!d.current;
   check.disabled=busy||!d.original;
  }
  function report(){
   const lines=['COMPAL CAT Q10 · IMEI / 工厂调试','刷新时间　'+data.when,'当前 IMEI　'+current.textContent,'原始 IMEI　'+original.textContent,savedAt.textContent,'核对结果　'+msg.textContent,'md1img_a　'+a.textContent,'md1img_b　'+b.textContent];
   const url=URL.createObjectURL(new Blob(['\ufeff'+lines.join('\r\n')+'\r\n'],{type:'text/plain;charset=utf-8'}));
   const link=E('a',{href:url,download:'Q10-status-'+new Date().toISOString().replace(/[:.]/g,'-')+'.txt'});
   document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  async function run(op){
   if(busy)return;
   const full=op==='export'&&reveal;
   if(full&&!confirm('TXT 将包含完整 IMEI，请仅保存在可信设备上。继续下载？'))return;
   if(op==='capture'&&(!data||data.original||!data.current||!confirm('请核对机身标签。确认 '+data.current+' 是本机原始 IMEI？保存后无法从此页面覆盖。')))return;
   busy=true;paint();notice.textContent='';
   try{
    const next=await (op==='capture'?save(data.current):op==='verify'?verify():status());
    if(!next||next.error||!results[next.result])throw Error(next&&next.error==='changed'?'号码发生变化，未保存。请重新核对。':'读取失败，请重新刷新。');
    const m=await md().catch(()=>({}));
    data=Object.assign({},next,{a:m.a,b:m.b,when:new Date().toLocaleString('zh-CN',{hour12:false})});
    if(op==='capture'&&next.result==='match')notice.textContent='原值已保存在本机 SQLite 数据库。';
    if(op==='verify')notice.textContent=next.result==='match'?'连续两次读取与原值一致。此结果仅核对号码。':'未能确认恢复，请检查上方状态。';
   }catch(e){data=null;notice.textContent=e.message||'读取失败'}
   finally{busy=false;paint()}
   if(op==='export'&&data)report();
  }
  const body=E('div',{class:'q20id'},[E('style',{},css),
   q.panel('号码与记录',[msg,E('div',{class:'q20cols'},[field('当前 IMEI',current,stamp),field('原始 IMEI',original,savedAt)]),
    q.tools([refresh,show,download]),q.note('TXT 使用刷新后的页面数据。默认隐藏号码，选择“显示号码”后可导出完整值。')]),
   q.panel('原值核验',[q.note('请先与机身标签核对。仅首次记录时写入本机数据库，核验时重新读取两次。此页不会改写号码或基带固件。'),q.tools([capture,check]),notice]),
   q.panel('基带固件检查',[slot('md1img_a',a),slot('md1img_b',b),q.note('每个分区只比对两个参考片段，结果不代表整份固件的完整性。')])]);
  run('refresh');
  return q.page('IMEI / 工厂调试',[body]);
 }
});
