'use strict';
'require view';
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){
  const changes=[
   ['升级','升级确认后显示预检、刷写和重连提示，显示等待时间。'],
   ['拨号盘','显示语音通话期间的驻网制式和 5G、LTE 注册变化，方便定位 5G 回落。'],
   ['兼容性','保留 boot_b 和 44 分区布局，沿用 P16 内核。']
  ];
  return E('div',{},[E('h2',{},['关于']),E('div',{class:'cbi-section',style:'padding:20px;line-height:1.7;overflow-wrap:anywhere'},[
   E('h3',{},['COMPAL CAT Q10 · P18']),E('p',{},['OpenWrt · Linux 6.12.118-q10-openwrt-nvmex-P16']),
   E('p',{},['作者　酷安@NVMEX夜莺']),E('p',{},['网站　',E('a',{href:'https://nvmex.xn',target:'_blank',rel:'noopener noreferrer'},['nvmex.xn'])]),
   E('h3',{style:'margin-top:22px'},['本版更新']),
   ...changes.map(([k,v])=>E('div',{style:'padding:12px 0;border-top:1px solid #8883'},[E('strong',{},[k]),E('div',{},[v])]))
  ])]);
 }
});
