'use strict';
'require view';
'require rpc';
'require ui';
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
  var s=data[0],r=data[1],boxes={lte:[],nr:[]},output=E('p',{'class':'description'}),self=this;
  function act(p){output.textContent='正在执行…';return p.then(function(v){output.textContent=v.error||v.message||'操作完成';if(v.error)ui.addNotification(null,E('p',{},v.error),'error');}).catch(function(e){output.textContent=e.message;});}
  var root=E('div',{},[E('h2',{},'频段与小区控制'),E('p',{'class':'description'},'使用本机原生 EPBSEH / EMMCHLCK 指令。频段和小区控制可能触发重新注册；设置会在基带下次启动时恢复。')]);
  if(s.error)root.appendChild(E('p',{'class':'alert-message warning'},s.error));
  ['lte','nr'].forEach(function(k){
   root.appendChild(E('h3',{},k==='lte'?'LTE 频段':'NR 频段'));
   var current=((s.current||{})[k]||[]),list=E('div',{style:'display:flex;gap:14px;flex-wrap:wrap;margin-bottom:16px'});
   (((s.supported||{})[k])||[]).forEach(function(b){
    var input=E('input',{'type':'checkbox','value':String(b)});input.checked=current.indexOf(b)>=0;boxes[k].push(input);
    list.appendChild(E('label',{style:'display:inline-flex;gap:5px;align-items:center'},[input,(k==='lte'?'B':'n')+b]));
   });root.appendChild(list);
  });
  root.appendChild(E('div',{'class':'cbi-page-actions'},[
   E('button',{'class':'cbi-button cbi-button-apply','click':function(){var l=boxes.lte.filter(function(b){return b.checked;}).map(function(b){return b.value;}).join(','),n=boxes.nr.filter(function(b){return b.checked;}).map(function(b){return b.value;}).join(',');return act(bands(l,n));}},'应用频段'),
   ' ',E('button',{'class':'cbi-button','click':function(){return act(resetBands());}},'恢复原频段'),
   ' ',E('button',{'class':'cbi-button','click':function(){return act(resetCell());}},'解除小区锁定'),
   ' ',E('button',{'class':'cbi-button','click':function(){return self.load().then(function(d){var node=self.render(d);root.replaceWith(node);});}},'刷新小区与设置')]));
  root.appendChild(output);root.appendChild(E('p',{},'基带锁定状态：'+(s.cell||'未报告')));
  root.appendChild(E('h3',{},'服务小区与邻居小区'));
  var table=E('table',{'class':'table'},[E('tr',{'class':'tr table-titles'},['类型','频段','PCI','ARFCN','频率 MHz','RSRP dBm','操作'].map(function(v){return E('th',{'class':'th'},v);} ))]);
  var cells=[];if(r.primary)cells.push(Object.assign({serving:true},r.primary));(r.neighbors||[]).forEach(function(c){cells.push(c);});
  cells.forEach(function(c){
   var lock=E('button',{'class':'cbi-button cbi-button-action','click':function(){return act(cell(c.rat==='NR'?11:7,c.arfcn,c.pci));}},'锁定此小区');lock.disabled=c.arfcn==null||c.pci==null;
   var values=[c.serving?'服务小区':'邻区',(c.rat==='NR'?'n':'B')+(c.band||'?'),String(c.pci==null?'?':c.pci),String(c.arfcn==null?'?':c.arfcn),typeof c.frequency_mhz==='number'?c.frequency_mhz.toFixed(2):'—',typeof c.rsrp==='number'?c.rsrp.toFixed(1):'—',lock];
   table.appendChild(E('tr',{'class':'tr'},values.map(function(v){return E('td',{'class':'td'},v);} )));
  });root.appendChild(table);return root;
 }
});
