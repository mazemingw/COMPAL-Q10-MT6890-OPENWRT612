# Q10 OpenWrt USB1 首次硬件测试

SSH 实测（2026-12-12）：助手已通过 192.168.77.1 以 root 登录，读取内核/ubus/usb0/服务及挂载状态。usb0 为 UP、LOWER_UP，192.168.77.1/24，ubus up=true；根为 tmpfs，运行约 5 分钟。未改变设备配置，凭据未保存到文件；SSH 主机密钥及结果在 evidence/openwrt-usb1/ssh-verification/。

实机结果（2026-12-12）：供电状态检查通过（SSUSB/PHY=0x0d），MTU3 0x1005 探测成功，RNDIS gadget 绑定并拉起 D+。用户已从电脑看到 Q10-USB1 LuCI 状态页并提供截图。USB 管理网络与 HTTP 页面访问已确认，SSH 登录和 DHCP 租约尚未单独记录。证据在 evidence/openwrt-usb1/first-boot/。以下“待实测”为准备阶段历史记录。

2026-12-12。基于已启动的 OpenWrt RAM1、Linux 6.12.118 和 V7 只读 NAND 源码。NAND 生成源码的全部 SHA256 与 V7 相同。本版增加 USB2 设备模式、主线 MTU3 模块、TPHY v2、eFuse intr 读取、ConfigFS RNDIS、管理网段和手动启动脚本。当前仍为 RAM 系统，重启后密码和配置不保留。

## 源码依据与硬件范围

控制器原厂 DT 地址 mac=0x11201000/0x2e00、ippc=0x11203e00/0x100，SPI IRQ 0x60；时钟 infracfg_ao 132、73。TPHY v2 USB2 寄存器 0x11e30000/0x700，26 MHz ref；eye-vrt/term 保留原厂值 5。USB intr 校准来自 efuse 0x11ec0000+0x98 的低五位，字段含义与 vendor phy_efuse_settings 对照。

仅 USB2 high-speed、peripheral；没有启用 xHCI/OTG 主机和 USB3 PHY。MTU3 放在 /lib/q10，启动不自动加载。USB PMIC/电源域驱动尚未移植，本版依赖引导器已开启的供电状态；缺省 vusb33 软件 regulator 会依赖主线 dummy regulator，不能据此认定真实 3.3 V 电源已由内核管理。

q10_usb_guard.ko 先只读 SPM 0x10006000 的 SSUSB 控制 0x340、PHY 控制 0x31c、状态 0x16c/0x170，记录日志；仅当两域的 ON、ON_2ND、RST_B 置位、ISO/CLK_DIS 清除时允许继续。它不执行寄存器写入，也不尝试开启电源域；此门禁是保守的前置状态检查，不代替实际 PHY/电压验证。若状态不满足，q10-usb-up 会停止并保留 OpenWrt 串口。

相关 vendor C/header 仅从此前完整缓存的公开 FG360 SDK 连续前缀提取，见 reference/fg360-sdk-usb/source.json；全 SDK archive 未下载完，未宣称厂商签名验证。此处未运行 vendor 工具或脚本。

## 软件与测试范围

- ConfigFS RNDIS，Windows OS descriptors，Linux 开发用 VID/PID 1d6b:0104；无硬件身份复制。
- usb0 MAC 02:68:90:10:00:01，host MAC 02:68:90:10:00:02，均为本地管理的试验地址。
- OpenWrt usb 接口 192.168.77.1/24，DHCP .100-.149；不向电脑提供默认路由或 DNS。usb_mgmt 区域允许本机管理访问，转发为 REJECT。
- 先由用户执行 passwd 设置本次 RAM 会话密码，再手动绑定 UDC；未设置或锁定 root 密码时停止。镜像没有预置测试密码；QEMU 运行时使用独立临时 fixture，未写回镜像。
- 供电门禁实际 C 函数的 1024 种低五位组合、错误机型和 ioremap 失败场景经 ASan/UBSan 测试通过。
- 两次 QEMU（普通及 0x40080000 地址）通过 OpenWrt、UCI/ubus、HTTP、NAND 模块 ABI、虚拟 USB dummy_hcd RNDIS 枚举、密码前置检查、usb 接口上线及 DHCP/SSH/HTTP 服务进程检查。
- 2105 项产物/DT/ABI/源文件检查及 23 项签名校验通过。

QEMU 使用 Linux 虚拟主机端，不能证明 Windows 驱动、真实 MTU3/TPHY、PC DHCP 或实际 SSH 登录已成功。真实硬件与 USB 供电状态待本轮 TTL 确认。dummy_hcd 仅用于 QEMU 测试，不在 Q10 上加载。

## 文件

Download-XML：C:\q10-openwrt-usb1-20261212\flash-diagnostic-boot-a.xml
镜像：boot-q10-openwrt-usb1-signed.img
32 MiB SHA256：af5d9cfcdfed6b137e17e428190b8abb053e52a5c9d953fca8741cd0a643a38e
内核：6.12.118-q10-openwrt-usb1

Download Only，仅 boot_a。原电池接牢、USB 数据线接 Windows，VMware 所有 Preloader/DA/新 USB 端口归 Windows；TTL 921600 8N1 无流控，保存上电与命令的完整日志。由用户先点击 Download 等待，再触发 Preloader。助手未操作刷机界面、设备或电脑网络设置。

## 串口执行

```sh
uname -r
passwd
q10-usb-up
dmesg | tail -n 100
```

uname 应以 -q10-openwrt-usb1 结尾，再继续。passwd 根据提示输入两遍密码，不显示输入字符，且仅本次 RAM 会话有效。q10-usb-up 的供电门禁失败或无 UDC 时，保存日志先不重复加载/卸载。

若出现 Q10_USB_GADGET_BOUND 且 Windows 实际完成 RNDIS 枚举与 DHCP，访问 http://192.168.77.1/ ，SSH 为 root@192.168.77.1，密码是刚才自行设置的值。若未连通，先发送完整 TTL，不预先修改 Windows 驱动或网络设置。

## 退回

已通过的 OpenWrt RAM1：C:\q10-openwrt-ram1-20261212\flash-diagnostic-boot-a.xml。
原系统 boot：本目录 flash-restore-boot-a.xml。
均 Download Only、仅 boot_a。boot_b、misc、rootfs 与校准分区不在写入配置内。
