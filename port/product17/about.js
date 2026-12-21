'use strict';
'require view';
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){
  const changes=[
   ['供电','新增直供和充电区间，合并双温度，估算板端耗电，选配 BQ27426 电量计读取。'],
   ['蜂窝网络','新增制式锁定、基带设置回读及恢复原自动模式。开机空卡交叉检查，延迟确认并在识卡后重拨。'],
   ['通话','提高回铃音和忙音音量。'],
   ['服务','新增 Air6 控制台，使用 Q10 的实时数据，保留原有概览。'],
   ['升级','本地签名升级已并入备份与更新。沿用 P16 内核，P16 可直接升级。']
  ];
  return E('div',{},[E('h2',{},['关于']),E('div',{class:'cbi-section',style:'padding:20px;line-height:1.7;overflow-wrap:anywhere'},[
   E('h3',{},['COMPAL CAT Q10 · P17']),E('p',{},['OpenWrt · Linux 6.12.118-q10-openwrt-nvmex-P16']),
   E('p',{},['作者　酷安@NVMEX夜莺']),E('p',{},['网站　',E('a',{href:'https://nvmex.xn',target:'_blank',rel:'noopener noreferrer'},['nvmex.xn'])]),
   E('h3',{style:'margin-top:22px'},['本版更新']),
   ...changes.map(([k,v])=>E('div',{style:'padding:12px 0;border-top:1px solid #8883'},[E('strong',{},[k]),E('div',{},[v])]))
  ])]);
 }
});
