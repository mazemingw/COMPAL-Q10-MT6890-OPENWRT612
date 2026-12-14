# Q10 RADIO1：PCIe0 / NXP 首轮硬件验证

实机更新：2026-12-12，RADIO1 成功启动；PCIe0 Gen1 x1 link up，双功能 1b4b:2b43/2b44 已枚举。助手通过 USB SSH 加载 mlan/moal，两个功能均 WLAN FW active，注册 mwiphy0/1 和 mlan0/uap0/mmlan0/muap0。没有刷写或重启设备。

本次 RAM 会话又补充了 iw、hostapd 和上游签名 regulatory.db/p7s。APK 包本身未签名，通过镜像已有公钥验证 packages.adb，再由 apk fetch 校验索引中的包完整性；只提取已验证包，不运行安装脚本、不关闭内核 regdb 验签。CN 已生效，两个 WPA2/CCMP 测试 AP 已启动：Q10-Test-2G / channel 6 / 192.168.78.1，Q10-Test-5G / channel 149 / 192.168.79.1，均 20 MHz；用户已看到两个 SSID，手机认证、DHCP 和网页访问待确认。密钥只记于本地会话证据，不写入新固件。

这部分是当前 RAM 的临时运行状态，原签名镜像没有被重新打包；重启后这些补充和热点配置消失。netifd 尚不接受未经 wireless driver 注册的 NXP 原生接口，首次静态接口方案返回 NO_DEVICE 后已清除；当前用手动 IP、按设备匹配的防火墙区及 dnsmasq 管理 DHCP。dnsmasq 的 jail 不映射任意 /tmp include，已改为其现有映射的 /etc/dnsmasq.conf，服务重启后确认 USB/2G/5G 三个地址池均运行。没有改变 USB 地址或转发配置。

已知问题：vendor PHY power_on/init 顺序告警、频道区域表命令 0x200046 返回 FW_CMDRESP status 3、11ac/11ax 启动能力提示仍需核实；不据双频广播认定高速模式和长期稳定性已验证。原 rootfs 的 apk world 仍含旧 kernel/kmod 约束，完整 Q10 包管理集成尚未完成，本次没有通过 apk add 改动包数据库。实机证据在 evidence/openwrt-radio1/first-boot/。

5G 离线进展：已验证备份 SHA 和 UBI EC/VID/两份 volume table CRC；protect 中确认为 protect1、protect2、nvcfg 三卷，nvdata 中为 nvdata 一卷，无重复 LEB。映射记录见 evidence/wifi-modem-plan/ubi-volume-inventory.json，未在设备挂载或改写这些分区。

以下为原打包阶段记录。

2026-12-12。网口按用户要求跳过。当前设备仍运行已验证的 USB1，本轮助手没有刷写、重启、变更设备配置或加载新硬件驱动。

本版为 OpenWrt 25.12.6 RAM 系统、Linux 6.12.118-q10-openwrt-radio1。保留 USB RNDIS 管理，增加手动 PCIe0 / NXP 9098 驱动。真实 PCIe 枚举、固件初始化、Wi-Fi 扫描及 AP 尚未实测，5G 未启用。

## 文件和刷写范围

- Download XML：`C:\q10-openwrt-radio1-20261212\flash-diagnostic-boot-a.xml`
- 镜像：同目录 `boot-q10-openwrt-radio1-signed.img`，完整 32 MiB。
- SHA256：`445e8faec87738f2876ddb2ac2ac414662bf81c97eb7fb1be0007077030fd56d`
- 用户使用 SP Flash Tool，Download Only，仅 boot_a。先点击 Download 等待，再触发下载端口。原电池接牢，USB 数据线及 Preloader/DA 端口归 Windows，TTL 921600 / 8N1 / 无流控。
- boot_b、rootfs、misc、NVRAM、校准区不在写入配置中。NAND 驱动仍永久只读、手动加载。

## 首次启动：逐条执行

1. `uname -r` 应显示 `6.12.118-q10-openwrt-radio1`。
2. 执行 `passwd`，按提示输入两遍本次密码。密码仍只存在 RAM。
3. `q10-usb-up`，恢复电脑访问 `http://192.168.77.1/` 和 SSH。
4. `q10-wifi-probe`，只加载 PCIe PHY / host，列出 PCI vendor/device。
5. `dmesg | tail -n 120`，保存完整 TTL。

期望识别 `1b4b:2b43`、`1b4b:2b44` 并出现 `Q10_PCIE_NXP9098_READY`。若未出现，先保存日志，不反复加载/卸载。完整 PCIe 枚举日志确认后，再由 SSH 执行下一阶段的 `q10-wifi-driver-up`；该脚本加载 mlan/moal 和 Q10 自己的固件，不自动建立 AP。尚未集成完整 LuCI 无线配置、hostapd 或持久化配置。

## 驱动变更和验证

PCIe host/PHY 来自固定提交的 Telstra MT6890 backport，资源取自 Q10 原 DT：PCIe0 0x11280000、PHY 0x11e40000/0x11e50000、Gen1、原厂时钟和唤醒 GPIO。只添加 MAC/PHY 电源域 1/17；模块手动加载时才请求供电，不移植其他 PCIe 端口、网口或基带电源域。保留当前 SoC 电压，删除 vendor PCIe 调压 SMC helpers。修复 vendor 时钟指针数组分配不足及失败清理，移除不完整 port 副本的回环接口；校准、供电失败停止 probe。

LK `atag,devinfo` 当前为 200 字，与之前同设备 stock 记录逐字节一致。新 NVMEM provider 校验计数与长度，只读有界副本，拒绝截断/越界，不直接读 OTP MMIO。USB intr 和 PCIe 阻抗校准都使用同设备 LK 副本。内容不写入镜像、不在日志打印。USB1 的 eFuse compatible 是有意替换，其余 USB1 DT 属性及预留内存保持原值。

NXP mlan/moal 固定提交 84ca65c9ff935d7f2999af100a82531c22c65234，适配实际 cfg80211 callback 并导出 PCI ID 表；与新内核同一 ABI。固件为原 Q10 `pcieuart9098_combo_v1.bin`，865088 字节，未复制其他设备的校准或 MAC。

- 2395 项产物、DT、模块 ABI 和源码检查通过。
- 两次 QEMU（普通及 0x40080000 地址）通过 RAM OpenWrt、HTTP、USB RNDIS 虚拟枚举、管理服务、只读 NAND 和新增四个无线相关模块加载。
- 实际 LK reader 的 ASan/UBSan 边界测试、实际 PCIe clock 函数的分配/get/enable 故障注入及引用平衡测试通过。USB 1024 状态供电门禁回归通过。
- 23 项签名/打包检查通过，独立 OpenSSL 验签，篡改 header/kernel/signature 均被拒绝。

QEMU 不能验证 Q10 物理 PCIe 链路、校准效果、射频固件或真实 USB PHY。PCIe 电源域实际控制也是本轮新增、待上板确认。Linux Image SHA256 为 `a4033d1a36610b34298acebd4ef99c8c7d9f90674f468ffce9cbfa97678c41fc`。详细证据见 `evidence/openwrt-radio1/` 及 `out/openwrt-radio1/`。

## 5G 已完成的准备

确认 Q10 是片内 eCCCI/CCMNI/DPMAIF；原厂 5 个程序和库共 8 个 ELF 已审计。已从固定原厂 squashfs 解析递归依赖并归档 20 个文件，全部 DT_NEEDED 都找到原厂对应库；未执行程序，也未证明运行时符号/IPC ABI 兼容。库和别名元数据位于 `reference/q10-modem-userspace/manifest.json`，不会直接覆盖 OpenWrt 库。

离线分区头确认 protect / nvdata 是 UBI，nvram / mcf1_a / mcf2_a 为非 UBI 数据。参考项目基于 eMMC/ext4，不能直接复用其挂载和块设备路径。后续需从已校验的备份离线提取 Q10 的 UBI volume，校验身份/校准文件，再给原厂程序提供隔离的 RAM 工作副本；之后才启用基带驱动、审查电源/DVFS/温控并尝试启动。基带固件不能整体塞进 LK 约 30 MiB 的内核加载窗口。

## 退回

已验证的 USB1：`C:\q10-openwrt-usb1-20261212\flash-diagnostic-boot-a.xml`。原系统 boot：RADIO1 同目录 `flash-restore-boot-a.xml`。均由用户 Download Only，仅 boot_a；未验证 A/B 自动回退。
