# CAT Q10 · USB 3.0 RNDIS 修复记录

2026-12-15 · MT6890 · OpenWrt 6.12.118-q10-openwrt-product2 · PRODUCT8 OTG 内核 / PRODUCT10 根镜像

## 结论

本机在 USB 3 设备模式下需要让 MTU3 控制器看到有效 VBUS。原厂出货版在拉起 SuperSpeed 之前设置 U3D_MISC_CTRL 的 VBUS_FRC_EN 和 VBUS_ON，6.12 通用路径在初始化时清除这两位，拉起时只写 USB3_EN。此次只补上这一步，沿用原来的 PHY、线、端口、RNDIS 配置及 Windows 驱动，即成功枚举。此改动控制 MAC 内部的 VBUS 有效信号，不向 USB 口输出电压。尚未确定硬件原生 VBUS 检测为什么没有生效。

## 如何定位

1. op-gaibanbao/rootfs_mod_0_3-op-gai 只含根文件系统。与 BM1R1A.GLO_023.040 原厂根分别解包后，两版 /etc/restart_usb.sh 一致，休眠 2 秒后绑定 UDC。usb.init 的主要差异是 ADB 和 ACM 组合的启用条件，未见脚本做高速链路校准。
2. 从原版 boot-verified.img 解出的 4.19.205 Image 与历史 boot_a、boot_b 回读 Image 字节一致。SHA-256 为 9c2ced8d849a8799c6839d08dc13952874b7e788e737f79b6cff4c68cf4d10b7。对照寄存器记录，旧版已配置时 MISC_CTRL=0x80405103，DEVICE_CONF 低三位为 4。
3. 原厂解压后 Image 的文件偏移 0x763a54–0x763aa4 显示，mtu3_dev_on_off 先读改写 MAC+0xc84，OR 3，随后在 MAC+0x141c 置 USB3_EN。关闭时从 0x763b38 起清除对应位。本机 plat_type=1，不走 FPGA 延时分支。通用 FG360 SDK 的 mtu3_ss_func_set 未包含这对写操作。DT 中带前导 # 的 #mediatek,force-vbus 与驱动查询的属性名也不同。只比 SDK 或设备树会漏掉出货版改动。
4. 原 6.12 的 mtu3_core.c 在初始化时清掉 MISC_CTRL 位 0 和 1。故障时 USB3_CONFIG=1 已置位，反复观测 LTSSM 为 0x1，设备未枚举。15 秒后脚本才以 q10_usb2=1 重载，导致事后只能看到 high-speed。只有 max_speed 或 pullup D+ 不能证明已协商。
5. 修复见 mtu3-q10-ss-vbus.patch。仅匹配 Q10 设备树，在 extcon 确认 USB=1 且 USB-HOST=0 时，先置位再开启 SuperSpeed，关闭时清位。保留 USB2 兜底。没有改变外部供电、PHY 模块、APN、IMS 或 NAND 布局。

## 实机证据和范围

- 同一次 6.12 运行中，旧模块处于 configured / high-speed。新模块读到 MISC_CTRL 从 0x80000000 变为 0x80000003，绑定后约 1 秒达到 configured / super-speed，LTSSM 从 0x8 到 0xd。Windows 根集线器端口 19，设备 1d6b:0104，V2 flags=3，当前 SuperSpeed 标志为 1。见 vbus-success.log、host19.txt。
- 通过 192.168.77.1 对本地 LuCI 静态资源做 96 次 HTTP 读取，共 48,994,752 字节，文件 SHA-256 与设备一致，usb0 发送错误为 0。短测约 446 Mbit/s，未测极限吞吐或蜂窝网速。
- 已备份原模块及清单到 /etc/q10/backup-mtu3-20261215/，再原位替换 /lib/q10/mtu3.ko、更新 SHA256SUMS。当前 25 项校验通过。备份仅在当前根文件系统上，刷 rootfs_a 将覆盖它。
- PRODUCT10 采用本次实测的 6a9398c1 开头的 TPHY 和 c19aa22c 开头的 MTU3。不要混用 PRODUCT9 的 full USB2 试验版。启动顺序为 SGM7220 方向检测后启动 USB。无数据线启动若触发 15 秒超时，本次启动将保持 USB2。
- 当前仅验证有线连接下热加载成功。未重启，未将打包镜像刷回。下次接好 USB3 线启动后，执行 cat /sys/class/udc/*/state /sys/class/udc/*/current_speed 和 dmesg | grep Q10-SS 检查。USB2 回退参数在 /sys/module/mtu3/parameters/q10_usb2。
