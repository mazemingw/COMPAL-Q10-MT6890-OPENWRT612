'use strict';
'require view';
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){
  const changes=[
   ['USB 网卡','主机模式增加 11 项驱动，含 RTL8150、LAN78xx、SR9700、SR9800、SMSC75xx / 95xx、AQC111 等。外接网卡接入 LAN。'],
   ['充电','普通充电隐藏区间。优化墙充插入时的数据线检测，显示 USB 输入、实际电池功率和限流状态。'],
   ['基带','在 Q10 基带状态页按需只读比对 A/B 固件参考片段。'],
   ['升级','本版更新了内核。P18 及更早版本需使用配套 boot 和 rootfs；已重排设备保留 boot_b。']
  ];
  return E('div',{},[E('h2',{},['关于']),E('div',{class:'cbi-section',style:'padding:20px;line-height:1.7;overflow-wrap:anywhere'},[
   E('h3',{},['COMPAL CAT Q10 · P19']),E('p',{},['OpenWrt · Linux 6.12.118-q10-openwrt-nvmex-P19']),
   E('p',{},['作者　酷安@NVMEX夜莺']),E('p',{},['网站　',E('a',{href:'https://nvmex.xn',target:'_blank',rel:'noopener noreferrer'},['nvmex.xn'])]),
   ...changes.map(([k,v])=>E('div',{style:'padding:12px 0;border-top:1px solid #8883'},[E('strong',{},[k]),E('div',{},[v])]))
  ])]);
 }
});
