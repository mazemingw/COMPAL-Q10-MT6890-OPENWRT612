'use strict';
'require view';
'require rpc';
'require ui';
'require poll';
'require q10layout as q';
var status=rpc.declare({object:'q10',method:'control_status',expect:{}});
var radio=rpc.declare({object:'q10',method:'radio',expect:{}});
var setRat=rpc.declare({object:'q10',method:'rat_set',params:['mode'],expect:{}});
var bands=rpc.declare({object:'q10',method:'set_bands',params:['lte','nr'],expect:{}});
var cell=rpc.declare({object:'q10',method:'lock_cell',params:['rat','arfcn','pci'],expect:{}});
var resetBands=rpc.declare({object:'q10',method:'reset_bands',expect:{}});
var resetCell=rpc.declare({object:'q10',method:'reset_cell',expect:{}});
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 load:function(){return Promise.all([L.resolveDefault(status(),{}),L.resolveDefault(radio(),{})]);},
 render:function(data){
  var s=data[0],r=data[1],boxes={lte:[],nr:[]},output=q.note(),self=this;
  var root=q.page('频段与小区控制',[q.note('更改频段或锁定小区可能导致网络重新注册。更改制式后，若无法驻网，请在局域网内恢复自动。')]);
  var info=E('div',{style:'display:grid;grid-template-columns:repeat(auto-fit,minmax(128px,1fr));gap:16px;padding:10px 0;font-variant-numeric:tabular-nums'});
  var when=q.note();
  function show(x){
   var a=Array.isArray(x.carriers)&&x.carriers.length?x.carriers:(x.primary?[x.primary]:[]);
   var b=a.map(c=>(c.rat==='NR'?'n':'B')+(c.band||'?'));
   var rows=[['网络',x.technology||'未注册'],['主频段',b[0]||'—'],['CA 组合',b.length>1?b.join(' + '):(x.ca_details_available&&b.length?'单载波':'未报告')],
    ['PCI',a.map(c=>c.pci==null?'—':c.pci).join(' + ')||'—'],['主载波',typeof x.frequency_mhz==='number'?x.frequency_mhz.toFixed(2)+' MHz':'—'],['RSRP',x.rsrp!=null?x.rsrp+' dBm':'—']];
   info.replaceChildren(...rows.map(k=>E('div',{style:'min-width:0;overflow-wrap:anywhere'},[q.note(k[0]),E('strong',{},[k[1]])])));
   when.textContent=x.sampled_at?'采样于 '+new Date(x.sampled_at*1000).toLocaleTimeString():'等待新的基带数据';
  }
  show(r);
  root.appendChild(q.panel('当前驻网',[info],when));
  function refreshLive(){
   if(!root.isConnected){poll.remove(refreshLive);return;}
   return radio().then(show).catch(()=>{when.textContent='暂未更新，以下为上次采样';});
  }
  poll.add(refreshLive,5);

  const modes={auto:'自动 · 3/4/5G',mixed:'4/5G',lte:'仅 LTE',sa:'NR SA',nsa:'NR NSA',wcdma:'WCDMA',gsm:'GSM'};
  const selector=E('select',{'aria-label':'网络制式',style:'min-width:136px'},Object.keys(modes).map(k=>E('option',{value:k},modes[k])));
  const current=q.note();
  function drawMode(x){
   current.textContent='基带设置  '+(modes[x.mode]||x.raw||'未报告')+' · 实际驻网见上方';
   selector.value=x.mode||'auto';
  }
  drawMode(s.rat||{});
  const applyRat=q.btn('应用制式',function(){
   const k=selector.value;
   if(!modes[k]||!confirm('切换到 '+modes[k]+' 会短暂断网。当地不支持该制式时，请通过局域网恢复自动。'))return;
   return act(()=>setRat(k).then(x=>{if(x.rat)drawMode(x.rat);return x;}));
  },true);
  applyRat.disabled=!s.rat||!s.rat.mode||s.rat.locked;
  root.appendChild(q.panel('制式锁定',[current,q.tools([selector,applyRat]),q.note('仅限运营商和模组支持的制式。制式与锁频、锁小区同时生效。NSA 需要 LTE 锚点。'),output]));
  output.setAttribute('role','status');
  function act(fn){
   var buttons=Array.from(root.querySelectorAll('button:not(:disabled)'));
   buttons.forEach(function(b){b.disabled=true;});output.textContent='正在执行…';
   return Promise.resolve().then(fn).then(function(v){
    output.textContent=v.error||v.message||'操作完成';
    if(!v.error){when.textContent='等待基带重新注册…';setTimeout(refreshLive,2000);}
    if(v.error)ui.addNotification(null,E('p',{},[v.error]),'error');
   }).catch(function(e){output.textContent=e.message;}).finally(function(){buttons.forEach(function(b){b.disabled=false;});});
  }
  function selected(key){return boxes[key].filter(function(b){return b.checked;}).map(function(b){return b.value;}).join(',');}
  if(s.error)root.appendChild(q.note(s.error));
  var fields=[];
  ['lte','nr'].forEach(function(k){
   var current=((s.current||{})[k]||[]).map(String),list=E('div',{class:'q-grid'});
   var count=q.note();
   function recount(){count.textContent='已选 '+boxes[k].filter(function(b){return b.checked;}).length+' / '+boxes[k].length;}
   ((s.supported||{})[k]||[]).forEach(function(b){
    var input=E('input',{type:'checkbox',value:String(b),change:recount});input.checked=current.includes(String(b));boxes[k].push(input);
    list.appendChild(E('label',{},[input,E('span',{},[(k==='lte'?'B':'n')+b])]));
   });
   recount();fields.push(E('div',{class:'q-head'},[E('strong',{},[k==='lte'?'LTE 频段':'NR 频段']),count]),boxes[k].length?list:q.empty('未读取到支持的频段'));
  });
  var apply=q.btn('应用频段',function(){return act(function(){return bands(selected('lte'),selected('nr'));});},true);
  apply.disabled=!boxes.lte.length||!boxes.nr.length;
  fields.push(q.tools([apply,q.btn('恢复原频段',function(){return act(resetBands);}),
   q.btn('解除小区锁定',function(){return act(resetCell);}),
   q.btn('刷新小区与设置',function(){return self.load().then(function(d){root.replaceWith(self.render(d));});})]));
  root.appendChild(E('div',{class:'q-panel'},fields));
  var headers=['类型','频段','PCI','ARFCN','频率 MHz','RSRP dBm','操作'];
  var table=E('div',{class:'q-rows'},E('div',{class:'q-cell q-titles'},headers.map(function(v){return E('strong',{},[v]);})));
  var cells=[];if(r.primary)cells.push(Object.assign({},r.primary,{serving:true}));
  (r.neighbors||[]).forEach(function(c){cells.push(c);});
  cells.forEach(function(c){
   var lock=q.btn('锁定此小区',function(){return act(function(){return cell(c.rat==='NR'?11:7,c.arfcn,c.pci);});},true);
   lock.classList.add('q-lock');lock.disabled=c.arfcn==null||c.pci==null;
   var values=[c.serving?'服务小区':'邻区',(c.rat==='NR'?'n':'B')+(c.band||'?'),String(c.pci==null?'—':c.pci),String(c.arfcn==null?'—':c.arfcn),
    typeof c.frequency_mhz==='number'?c.frequency_mhz.toFixed(2):'—',typeof c.rsrp==='number'?c.rsrp.toFixed(1):'—'];
   table.appendChild(E('div',{class:'q-cell'},values.map(function(v,i){return E('div',{},[E('small',{},[headers[i]]),v]);}).concat([lock])));
  });
  root.appendChild(q.panel('服务小区与邻居小区',[cells.length?table:q.empty(r.error||'暂无小区信息')],q.note('锁定状态  '+(s.cell==null?'未报告':s.cell))));
  return root;
 }
});
