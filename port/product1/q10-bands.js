'use strict';
'require view';
'require rpc';
'require ui';
'require q10layout as q';
var status=rpc.declare({object:'q10',method:'control_status',expect:{}});
var radio=rpc.declare({object:'q10',method:'radio',expect:{}});
var bands=rpc.declare({object:'q10',method:'set_bands',params:['lte','nr'],expect:{}});
var cell=rpc.declare({object:'q10',method:'lock_cell',params:['rat','arfcn','pci'],expect:{}});
var resetBands=rpc.declare({object:'q10',method:'reset_bands',expect:{}});
var resetCell=rpc.declare({object:'q10',method:'reset_cell',expect:{}});
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 load:function(){return Promise.all([L.resolveDefault(status(),{}),L.resolveDefault(radio(),{})]);},
 render:function(data){
  var s=data[0],r=data[1],boxes={lte:[],nr:[]},output=q.note(),self=this;
  var root=q.page('频段与小区控制',[q.note('更改频段或锁定小区可能导致网络重新注册。基带重启后会恢复原设置。')]);
  output.setAttribute('role','status');
  function act(fn){
   var buttons=Array.from(root.querySelectorAll('button:not(:disabled)'));
   buttons.forEach(function(b){b.disabled=true;});output.textContent='正在执行…';
   return Promise.resolve().then(fn).then(function(v){
    output.textContent=v.error||v.message||'操作完成';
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
   q.btn('刷新小区与设置',function(){return self.load().then(function(d){root.replaceWith(self.render(d));});})]),output);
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
