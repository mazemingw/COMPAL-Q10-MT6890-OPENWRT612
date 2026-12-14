# Q10 OpenWrt RAM1 首次启动

下一阶段（2026-12-12）：USB1 手动 USB2/RNDIS 试验包已签名，虚拟枚举与管理服务检查通过；Q10 MTU3/PHY 和引导器供电状态尚待实测。见 [USB1 操作说明](OPENWRT-USB1.md)。不会自动启用 USB，需先在串口 passwd，再 q10-usb-up。以下为历史记录。

实机结果（2026-12-12）：Q10 已进入 OpenWrt 25.12.6 命令行，运行 6.12.118-q10-openwrt-ram1，Q10_OPENWRT_SELFTEST_PASS 通过。日志归档 evidence/openwrt-ram1/first-boot/。根文件系统为 RAM/initramfs；Q10 USB/网口/Wi-Fi/5G 尚未接入。下文“尚未上板”为此前准备阶段记录。

2026-12-12。基于已在 Q10 验证的 Linux 6.12.118、V7 NAND 严格只读驱动、已启动成功的 LK 兼容 DTB，集成 OpenWrt 25.12.6 用户空间。官方源：https://downloads.openwrt.org/releases/25.12.6/targets/armsr/armv8/ 。用户空间归档 SHA256 8fcb00eb886d9add37e111a4ec43d47d57aa74742281c6a8f348a7a7ec37edb7，与官网发布值匹配；未验证 detached signature。源码归档保留在 downloads，修改与构建脚本位于 scripts/prepare_openwrt_ramfs.py、build_openwrt_ram1.sh。

这是一份 OpenWrt RAM bring-up 镜像，尚非完整 OpenWrt Q10 target。使用官方 armsr/armv8 的 aarch64_generic 用户空间；移除不匹配的 6.12.112 内核模块与相应 APK 内核/kmod 记录，没有伪造已安装内核包。内核包管理集成、正式 target/profile 和可持久化升级仍待完成。版本标识保留官方用户空间来源，etc/q10-build.json 记录 Q10 试验范围。

当前实现：OpenWrt 原生 /init 在 RAM tmpfs 中启动 /sbin/init/procd，ubus、UCI、netifd 回环网络及 uhttpd 服务可运行。ttyS0 用于 Q10，ttyAMA0 供 QEMU。只读 NAND 模块 ABI 与新内核一致，放在 /lib/q10，启动不自动加载。内核不提供 BLOCK、UBI、MMC、PCI；本轮不使用闪存 rootfs。

USB/RNDIS、Q10 实体网口、Wi-Fi、5G 驱动与校准尚未接入本镜像。HTTP 在 QEMU 回环地址测试通过，不代表电脑现在能访问 Q10 LuCI。首轮仍通过 TTL 验证。

## 验证

两次 QEMU virt 启动通过：常规加载及 0x40080000 地址探测。均验证 OpenWrt boot-ready、交互 shell、procd、ubus/system board、UCI、netifd loopback up、本机 HTTP 和两个匹配 NAND 模块加载、正常关机。QEMU 不具备 Q10 NAND/USB/Wi-Fi/5G 硬件。

2073 项产物检查（含 cpio 结构/唯一性、ARM64 文件、模块 ABI、官方用户空间 digest、网络/存储配置、Image 加载窗口、只读源码 hash），23 项签名包核对及 OpenSSL 验签/篡改拒绝测试通过。NAND 的全部生成源码 SHA256 与 V7 相同，仍有 18 项永久写入封锁。

## 刷机文件

Download-XML：C:\q10-openwrt-ram1-20261212\flash-diagnostic-boot-a.xml
镜像：boot-q10-openwrt25.12.6-ram1-signed.img
32 MiB SHA256：915985f47d4f8e335422629fa0a876eb690b693f6be0a09967a0768a8eeb4ea6

使用 Download Only，仅 boot_a。保留原电池连接，TTL 921600 8N1 无流控记录完整日志，USB 端口归 Windows。由用户先点击 Download 进入等待，再触发 Preloader 端口。rootfs_a/rootfs_b、boot_b、misc 及校准分区不在写入配置内。助手未操作刷机界面或设备。

## 上板后收集

出现 Q10_OPENWRT_BOOT_READY 后如提示按 Enter，按一次回车进入 OpenWrt shell。逐行执行：

```sh
uname -r
cat /etc/openwrt_release
q10-openwrt-selftest
```

预期内核 6.12.118-q10-openwrt-ram1，用户空间 OpenWrt 25.12.6，最后出现 Q10_OPENWRT_SELFTEST_PASS。首轮暂不手动加载 NAND，先核对 OpenWrt 服务和 watchdog 是否稳定。所有配置均位于 RAM，重启不保留。

## 退回

已验证诊断系统 V7：C:\q10-trial-v7-20261212\flash-diagnostic-boot-a.xml。
原系统 boot：同目录 flash-restore-boot-a.xml。
均 Download Only、仅 boot_a；不依赖未经验证的自动槽位回退。

## 复核命令

```powershell
python q10-kernel612/scripts/verify_partition_trial.py --kernel-dir q10-kernel612/out/openwrt-ram1 --dtb q10-kernel612/out/nand-ramdiag-v5/mt6890-q10-nand-probe-v5.dtb --nfi-status okay --output-dir q10-kernel612/out/openwrt-ram1-trial --stage-dir C:/q10-openwrt-ram1-20261212
```

Ubuntu 执行 scripts/verify_openwrt_ram1.py 复核完整产物。勿为复核重新签名，RSA-PSS 随机 salt 会改变文件哈希。
