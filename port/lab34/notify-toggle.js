  const alertSwitch=E('input',{type:'checkbox',id:'q10-ring-opt'});
  try{alertSwitch.checked=localStorage.getItem('q10-incoming-alert')==='1'}catch(e){alertSwitch.disabled=true}
  alertSwitch.addEventListener('change',function(){
   try{
    localStorage.setItem('q10-incoming-alert',alertSwitch.checked?'1':'0');
    window.dispatchEvent(new Event('q10-ring-change'));
   }catch(e){alertSwitch.checked=false;alertSwitch.disabled=true}
  });
  const ringOpt=E('label',{style:'display:flex;align-items:center;gap:.6em;flex-wrap:wrap;margin:0 0 1rem'},
   [alertSwitch,E('span',{},['其他页面弹出来电提醒']),E('small',{},['仅此浏览器，开启后每 3 秒查询一次，页面隐藏时暂停。'])]);
