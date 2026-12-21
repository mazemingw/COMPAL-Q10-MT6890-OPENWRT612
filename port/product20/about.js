'use strict';
'require view';
'require q10layout as q';
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){return q.page('关于',[
  q.panel('COMPAL CAT Q10 · P20',[E('div',{},'OpenWrt · Linux 6.12.118-q10-openwrt-nvmex-P20'),E('div',{},['酷安@NVMEX夜莺　',E('a',{href:'https://nvmex.xn',target:'_blank',rel:'noopener noreferrer'},'nvmex.xn')])]),
  q.panel('本版更新',[E('div',{},'IMEI / 工厂调试适配小屏幕，修正号码末尾混入 AT 结束标记的问题。'),E('div',{},'本机 SQLite 首次记录、双读核验和刷新后导出 TXT。仅提供读取和比对功能。'),E('div',{},'保留 P19 充电管理、USB 网卡支持和 44 分区布局。内核与模块版本同步至 P20。')])
 ])}
});
