  var info=E('div',{style:'display:grid;grid-template-columns:repeat(auto-fit,minmax(128px,1fr));gap:16px;padding:10px 0;font-variant-numeric:tabular-nums'});
  var when=q.note();
  function show(x){
   var a=Array.isArray(x.carriers)&&x.carriers.length?x.carriers:(x.primary?[x.primary]:[]);
   var b=a.map(c=>(c.rat==='NR'?'n':'B')+(c.band||'?'));
   var rows=[['网络',x.technology||'未注册'],['主频段',b[0]||'—'],['CA 组合',b.length>1?b.join(' + '):(x.ca_details_available&&b.length?'单载波':'未报告')],
    ['PCI',a.map(c=>c.pci==null?'—':c.pci).join(' + ')||'—'],['主载波',x.frequency_mhz!=null?x.frequency_mhz+' MHz':'—'],['RSRP',x.rsrp!=null?x.rsrp+' dBm':'—']];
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
