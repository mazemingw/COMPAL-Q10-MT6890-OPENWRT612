'use strict';
'require view';
'require q10layout as q';
return view.extend({
 handleSave:null,handleSaveApply:null,handleReset:null,
 render(){return q.page('关于',[
  q.panel('COMPAL CAT Q10 · P20-Lab25',[E('div',{},'OpenWrt · P20 内核系列 · 实际运行版本请查看系统概览'),E('div',{},['酷安@NVMEX夜莺　',E('a',{href:'https://nvmex.xn',target:'_blank',rel:'noopener noreferrer'},'nvmex.xn')])]),
  q.panel('本版更新',[E('div',{},'内核自动切换 USB 主从，支持无电池供电识别和快充复核。CoreMark 仅在刷入后空闲时运行一次。新增系统 → PPE 诊断，可分开验证 USB 和 Wi-Fi 的 IPv4 下行回包。实验绑定默认关闭。四核自动调频，支持 500–2000 MHz 共 16 档。概览显示实测频率、当前调频范围和四线程跑分。电池充电条件满足时自动尝试 9 V，实测快充后电池图标变紫。供电详情移至系统 → 供电管理。基带与USB 支持保存模式后立即重启。OTG 改由 Type-C 角色控制，移除额外的采样停供和 GPIO41 控制。')]),
  q.panel('Lab11 更新',[E('div',{},'主机模式支持 RT9467 反向供电试验，端口状态显示输出电压与保护状态。系统内置 lsusb。')]),
  q.panel('Lab10 更新',[E('div',{},'开机后自动进行四线程 CoreMark 测试，分数在处理器型号后显示。LuCI 按固件版本和资源内容更新缓存。')]),
  q.panel('Lab9 更新',[E('div',{},'确认拔线和外部供电消失后，清理 USB 网卡残留连接。重新接入充电器后复检充电口。电池和充电策略页显示快充状态及等待原因。')]),
  q.panel('Lab8 更新',[E('div',{},'USB-C 有线 LAN 增加独立主机模式、网卡热插拔重试和设备识别。'),E('div',{},'基带状态新增移动数据开关，系统概览新增 CoreMark 单线程实测。无线设置支持发射功率请求，端口状态显示驱动回读和当前信道上限。')]),
  q.panel('R4 更新',[E('div',{},'充电端口最多复检三次，等待电池条件满足后再计次。连续确认专用充电口后尝试 9 V，并核验实际输入电压。修复命令行终端重复重连，HTTP 和 HTTPS 共用 LuCI 管理员登录。IMEI / 工厂调试适配小屏幕，修正号码末尾混入 AT 结束标记的问题。'),E('div',{},'本机 SQLite 首次记录、双读核验和刷新后导出 TXT。仅提供读取和比对功能。'),E('div',{},'保留 P19 充电管理、USB 网卡支持和 44 分区布局。内核与模块版本同步至 P20。')])
 ])}
});
