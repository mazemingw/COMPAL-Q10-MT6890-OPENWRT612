'use strict';
'require view';
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){
  const changes=[
   ['网络','USB、Wi-Fi 和 LAN 使用同一网桥，默认地址 192.168.77.1。右上角显示蜂窝上下行实时速率。'],
   ['蜂窝网络','主载波频率保留两位小数，驻网频段、CA 和 PCI 在小区控制页显示。'],
   ['短信','分组多选删除，支持转为短信草稿、附带来源、邮件转发和浏览器系统分享。'],
   ['通话','修正浏览器语音上行增益方向，调整采样与播放缓冲，加入双频回铃音和短忙音。'],
   ['电源','RT9467 检测专用充电端口，满足条件时尝试 9 V，实际输入以电池页面 VBUS 读数为准。'],
   ['组件','内置 Mihomo v1.19.35。终端使用与管理页面相同的协议，麦克风需要受信任的 HTTPS。'],
   ['升级','P16 使用新内核。旧版升级请使用配套 boot 和 rootfs，LuCI 上传仅适用于同内核签名镜像。']
  ];
  return E('div',{},[E('h2',{},['关于']),E('div',{class:'cbi-section',style:'padding:20px;line-height:1.7;overflow-wrap:anywhere'},[
   E('h3',{},['COMPAL CAT Q10 · P16']),E('p',{},['OpenWrt · Linux 6.12.118-q10-openwrt-nvmex-P16']),
   E('p',{},['作者　酷安@NVMEX夜莺']),E('p',{},['网站　',E('a',{href:'https://nvmex.xn',target:'_blank',rel:'noopener noreferrer'},['nvmex.xn'])]),
   E('h3',{style:'margin-top:22px'},['本版更新']),
   ...changes.map(([k,v])=>E('div',{style:'padding:12px 0;border-top:1px solid #8883'},[E('strong',{},[k]),E('div',{},[v])]))
  ])]);
 }
});
