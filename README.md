# USB 3.0 修复（重点）

Q10 在 USB 3 设备模式下需要让 MTU3 控制器看到有效 VBUS：原厂出货版在拉起 SuperSpeed 之前设置 `U3D_MISC_CTRL` 的 `VBUS_FRC_EN | VBUS_ON`，而 6.12 通用路径会先清掉这两位。修复只补上这一步——在 extcon 确认 USB=1 且 USB-HOST=0 时先置位、再开启 SuperSpeed，关闭时清位，其余沿用原 PHY/线/端口/RNDIS 配置。

- 补丁：`port/sdk3/mtu3-q10-ss-vbus.patch`
- 完整定位过程与实机证据：[USB3-ROOT-CAUSE.md](USB3-ROOT-CAUSE.md)
- 该改动已并入 `ci/linux.patch` 的 `drivers/usb/mtu3/*`，重新编译即生效。实机实测热加载后约 1 秒 `configured / super-speed`，Windows 端口 19、RNDIS 77.1 通过。

# 从源码编译

仓库自带自包含移植补丁（`ci/linux.patch`）、内核配置（`ci/config`）与 NAND 驱动源码（`ci/nandx/`）。

## 方式一：GitHub Actions（推荐）

在 Actions 页选择 **build-kernel** → **Run workflow**。工作流拉取 Linux 6.12.118（固定 SHA-256 校验）、应用 `ci/linux.patch`，交叉编译 `Image` + 全部 `mt6890-q10*.dtb` + 内核内模块，产物作为 artifact 下载；推送 `v*` 标签时自动发布 Release。

## 方式二：本地（Ubuntu 24.04）

```sh
sudo apt-get install -y gcc-aarch64-linux-gnu flex bison bc libssl-dev libelf-dev rsync device-tree-compiler
curl -fL -o linux.tar.xz https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.12.118.tar.xz
echo '08308460320e852ac0745b2be3c7ae1cd81bdad713506ed7d817ba1ec9e1a5a5  linux.tar.xz' | sha256sum -c -
tar -xJf linux.tar.xz && cd linux-6.12.118
git apply ../ci/linux.patch
cp ../ci/config .config
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
make -j"$(nproc)" ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- Image dtbs modules
```

> 说明：`Image`、DTB 与内核内模块由补丁自包含，可公开编译；NXP mwifiex、NAND 及 `port/` 下各独立内核模块、OpenWrt 根镜像与签名打包仍依赖上游/私有源，未纳入本 CI。`evidence/`、`rootfs/`、厂商固件和任何设备身份/校准数据一律不入库（见 `.gitignore`）。

---

## 2026-12-13 PRODUCT1 FIX2

最新包 C:/q10-openwrt-product1-fix2-20261213。启用 BRIDGE_VLAN_FILTERING，修正 netifd 建桥 EOPNOTSUPP 导致的 WPA 握手失败；停止等待使用目标 BusyBox 支持的整数 sleep。QEMU 已实际创建带 netifd 所需属性的桥并检查 UP。当前设备临时采用独立双接口，用户确认两热点均能连接并上网；新包仍为正式单桥配置，首次上板手机认证待验证。更新选 boot_a、boot_b、rootfs_a，布局 v1 不变。

## 2026-12-13 PRODUCT1 FIX1

最新包 C:/q10-openwrt-product1-fix1-20261213。修正 PRODUCT1 的模块目录遗漏、签名监管数据库混配、原生信道重载；移除 ASU 在线升级检查。当前设备已通过在线修复及实际重启验证，USB、双频、蜂窝 IPv4/IPv6 自动恢复。WireGuard/TUN 与信道切换通过。新签名 boot 首次刷入尚待验证。原 PRODUCT1 包由 FIX1 替代；固定 v1 布局不变。

## 2026-12-13 PRODUCT1 功能包

完整包 C:/q10-openwrt-product1-20261213，首次上板待验证。当前重排布局更新入口 flash-update.xml，Download Only，仅 boot_a、boot_b、rootfs_a；不再修改布局。完整恢复入口 flash-full.xml。包内含本机私有数据。

本轮集成中文/时区/型号、Design/Argon、原生双频无线及蜂窝接口、APN/AT/重拨/状态页、CPU PLL 来源、Passwall/Xray、OpenClash/Mihomo、WireGuard、EasyTier、frpc/frps。各服务核心程序已做 ARM64 运行检查，代理和组网默认关闭。实机旧内核上已验证广电公网 IPv6；本次新内核、原生 WiFi/蜂窝启动和 LAN IPv6 需要刷机验证。详见新包 manifest.json 与刷机说明。

最新开发基线（2026-12-13）：REPART3 已由用户确认启动，USB SSH 确认 UBIFS rw、44 分区注册，A/B boot 与签名镜像哈希一致。闪存布局固定为 `compal-cat-q10-nand-v1`，见 [布局定义](layouts/compal-cat-q10-nand-v1.json) 和 [后续开发清单](DEVELOPMENT-BACKLOG.md)。完整底包 `C:/q10-openwrt-base1-20261213`；后续开发不再改分区地址、大小或索引。5GHz AP 等功能仍待修复，下文较早状态为历史记录。

# CAT Q10：Linux 6.12 移植工作区

当前实机成果（2026-12-12）：Linux 6.12.118 MODEM3 已完成中国广电 46015 / cbnet 的 5G NR 数据连接；DNS、HTTP、后续 20/20 ping 通过。用户关闭手机移动数据后确认双频 Wi-Fi 均可上网，5 GHz 为 80 MHz。136 个受保护 RAM 校准/身份文件哈希不变。当前仍是 RAM 原型；自动启动、持久化 rootfs/overlay、完整 OpenWrt target/package 和长期性能/稳定性仍待集成。详见 [MODEM3 成功记录](evidence/openwrt-modem3/SUCCESSFUL-RUNTIME.md)。以下为历史阶段记录。

最新进展（2026-12-12）：MODEM2 已实机达到基带 Ready 并识别 SIM；射频开启后在 SERDES 驱动断言。只读 PMIC 快照确认 3030 芯片的 8 处 LP 字段缺失。MODEM3 已补齐手动 PMIC 支持、修复异常转储访问并完成签名验证，等待实机测试。中国广电 46015，APN cbnet。详见 [MODEM3 记录](OPENWRT-MODEM3.md)。以下为历史阶段记录。

当前进展（2026-12-12）：USB 网络与 LuCI、双频 Wi-Fi 已实机验证；5 GHz 为 80 MHz，2.4 GHz 因共存扫描回落到 20 MHz。MODEM1 完成 CCCI/CCMNI 注册，但基带首次握手超时；只读寄存器证据定位到 MD1 双状态 ACK 判断不适用。MODEM2 已修正、签名并完成离线验证，用户正在刷写 boot_a。下一步通过 USB SSH 验证基带 Ready、SIM 和蜂窝数据链路。详见 [MODEM2 记录](OPENWRT-MODEM2.md)。其余以下为历史阶段记录。

下一阶段（2026-12-12）：USB1 手动 USB2/RNDIS 试验包已签名，虚拟枚举与管理服务检查通过；Q10 MTU3/PHY 和引导器供电状态尚待实测。见 [USB1 操作说明](OPENWRT-USB1.md)。不会自动启用 USB，需先在串口 passwd，再 q10-usb-up。以下为历史记录。

实机结果（2026-12-12）：Q10 已进入 OpenWrt 25.12.6 命令行，运行 6.12.118-q10-openwrt-ram1，Q10_OPENWRT_SELFTEST_PASS 通过。日志归档 evidence/openwrt-ram1/first-boot/。根文件系统为 RAM/initramfs；Q10 USB/网口/Wi-Fi/5G 尚未接入。下文“尚未上板”为此前准备阶段记录。

最新阶段（2026-12-12）：第一版 OpenWrt 25.12.6 RAM 用户空间已与 Linux 6.12.118 集成，QEMU 常规/加载地址测试及签名包核对通过。尚未上板；首轮仍通过 TTL，Q10 USB/网口/Wi-Fi/5G 未接入本镜像。见 [OpenWrt RAM1 说明](OPENWRT-RAM1.md)。以下为历史记录。

最新实机结果（2026-12-12）：V7 启动、NAND 几何/BBT/46 分区注册通过；完整读取 128 MiB rootfs_b 哈希匹配原始备份，ECC corrected/failed 均为读取前 0/0、读取后 0/0，观测到硬件空白页归一化日志。本轮只读基线验证通过，尚未验证实机错误注入、写入或 UBI 集成。证据为 evidence/partition-trial/v7-probe/。以下为历史记录。

最新状态（2026-12-12）：V6 的 boot_b/rootfs_b 哈希均匹配原始备份，但 ECC 计数异常。V7 修正 ECC 统计及硬件空白页状态归一化，保留真实错误传播和全部只读屏障，已签名校验，待实机复测。见 [V7 说明](NAND-PROBE-V7.md)。以下为历史记录。

最新状态（2026-12-12）：V5 已读出 NAND ID，因未填充的 info.ids 被几何门禁拒绝。V6 修正 ID 传递并增加参数日志，保留所有只读保护；已签名校验，待上板。见 [V6 说明](NAND-PROBE-V6.md)。以下记录为历史状态。

最新状态（2026-12-12）：V4 已在 Q10 启动至诊断 shell、自检通过，两个模块在 NFI 禁用时加载成功；NAND 尚未实机 probe。V5 手动只读探测包已签名校验，见 [V5 操作说明](NAND-PROBE-V5.md)。以下早期状态为历史记录。

更新至 2026-12-12：V2 已实际刷入，但仍停在原厂 LK 设备树回调，未启动 Linux。V3 补回原厂 DRAMC、EMI 所需节点及引用，内核 Image 不变，NFI 仍 disabled；23 项镜像检查通过。原版 LK 离线探测中 8 个回调完整返回，其余 6 个因平台状态未初始化而未完成，两种 DT 的结果一致；不代表完整 LK 或实机启动已验证。当前试启动目录为 `C:\q10-trial-v3-20261212`。详见 [试启动与恢复清单](PARTITION-TRIAL.md)。下文 V1/V2 等状态为历史记录。

记录日期：2026-12-11（北京时间）。目标是在 Q10 上运行使用 Linux 6.12 的 OpenWrt。当前已完成固件解包、原厂/实机设备树核对、Q10 基础目标编译，以及 **内存诊断系统在 QEMU 中的启动验证**。尚未完成整机移植、OpenWrt 镜像构建或 Q10 上的 6.12 启动验证。

首次 V1 试刷已执行：DA 签名校验通过，但 LK 因最小 DTB 缺少 `mediatek,medmcu` 节点而在 `medmcu.c:48` 断言。已用原厂 LK 的相同函数离线复现，panic caller 与串口寄存器转储一致。修正版 V2 只补回原厂 MEDMCU 节点，内核 Image 与其余节点不变；同函数对 V2 的解析结果与原厂一致，23 项镜像/配置核对通过，尚未上板。当前试启动目录为 `C:\q10-trial-v2-20261211`，详见 [试启动与恢复清单](PARTITION-TRIAL.md)。下方早期阶段记录以本段的最新状态为准。

最新状态：[单 boot 分区试启动清单](PARTITION-TRIAL.md) 已准备。46 个注册分区备份完成，用户经 SP Flash Tool 读回的 misc、boot_a、boot_b 与 SSH 备份逐字节一致。签名诊断 boot 候选和本机原厂 boot 恢复文件已生成，25 项核对通过；尚未写入新内核，原厂 DA 写回恢复、新镜像接受及实机启动仍待验证。下文较早阶段的“未生成 boot”等状态保留为当时记录，以本段和试启动清单为准。

最新进度见 [内存诊断环境与启动链核查](RAMDIAG.md)：89 项产物检查通过，QEMU 常规启动和 `0x40080000` 加载地址探测均通过。原厂 3 份 boot、LK 的 3 个签名组通过离线内部一致性校验。用户已找到 TTL，CH340 切换到 3V3 后可收日志，但文本仍有损坏；电压未实测、物理焊盘未归档。现已通过 SSH 取得干净的完整 dmesg、分区表及运行中 DTB，保存于 `evidence/ssh-followup/20261211-203044/`：46 个注册分区与原记录完全一致，675 节点的设备树仅 LK 启动耗时变化，NAND ID/ECC/BBT 基线已确认。尚未进行 6.12 上板试验。

[NAND 源码与 NXP 9098 编译进展](NAND-AND-WIFI.md)：NANDX 严格只读 API 模块完成 87 项产物核对和 32 项主机异常测试；BBT 自动创建/修复、program/erase/markbad 均被封锁，PMT 保留尾项单独处理。新的 `out/nand-ramdiag/` 已集成匹配的模块与 RAM 根文件系统，192 项检查及两次 QEMU 启动/模块加载通过，初次 DTB 保持 NFI disabled。原厂 LK 两槽命令表没有 fastboot download/boot，原系统也未启用 kexec；DA 入口仍待离线核查，目前尚无已验证的实机 RAM 启动方法。设备保持原系统，未重启、切模式或刷写。NXP 模块 API 目标的 16 项检查亦已通过，尚未上板。当前没有可刷写的 6.12 固件包。

## 本轮完成的工作

- 三份 UBI ROOTFS 重建为 SquashFS；逐个检查 EC/VID 头部 CRC、rootfs 卷 LEB 顺序及 SquashFS 大小。保存完整文件清单、哈希，并提取每套 210 个与驱动、固件、基带和启动相关的文件。
- 从官方 `boot-verified.img` 重新解析 Android v2 头部和 Android dt_table，提取唯一 DTB；也读取了实机 `boot_a`、`boot_b`、`/sys/firmware/fdt`、sysfs 设备树和内核配置。
- 原厂、A 槽、B 槽 DTB 属性完全一致，均为 656 个节点。运行中 DTB 为 675 个节点；boot 到运行中有 90 项属性差异。
- 对 sysfs 比较时，单独验证并剔除 Linux 自动生成的 675 个 `name` 属性，其余属性与运行中 FDT 完全一致。
- 四份 DTB 都经 `dtc` 反编译、回编译，节点属性和 FDT reservation map 一致。原厂树的厂商绑定警告保留在各自 `.dtc.log`，这项检查不等于现代 binding/schema 检查通过。
- 为 Q10 生成独立 `port/mt6890-q10.dts`，引入 Telstra 工程的 MT6890 时钟与 MT6880 引脚控制代码，在 Ubuntu 上交叉编译 `Image` 和 Q10 DTB。编译日志未发现 `warning:` 或 `error:`；生成的 Q10 DTB 经 Windows DTC 1.8.1 解码也无警告。
- `scripts/verify_stage1.py` 完成 121 项数据与产物检查，包括 CPU/GIC/timer/UART/pinctrl/NAND 资源、解析后的时钟引用、最终内核配置以及传输哈希。

本轮对 CPE 只执行读取：没有安装软件、写入文件、修改配置、切换槽位、重启或刷机。CPE 可断开；继续本轮离线工作只需 Ubuntu 服务器。

## 主要文件

| 路径 | 内容 |
| --- | --- |
| `device-tree/q10-stock.dts`、`.dtb` | 官方 boot 提取的完整原始设备树 |
| `device-tree/q10-running.dts`、`.dtb` | 运行中、含引导器动态修改的设备树 |
| `device-tree/q10-boot-a.*`、`q10-boot-b.*` | 两槽提取结果、boot 头部、元数据、反编译日志 |
| `device-tree/boot-a-to-running.diff.json` | 90 项运行时差异，包含新增属性 |
| `device-tree/running-to-sysfs.diff.json` | 已剔除并独立核实合成 `name` 后的比较，结果为空 |
| `port/mt6890-q10.dts` | 本轮编译通过的最小 Q10 DTS，尚未验证可启动 |
| `port/q10-compile.config` | 本轮实际采用、逐项核对的配置片段 |
| `out/Image`、`out/mt6890-q10.dtb` | 交叉编译产物，不能直接刷入 |
| `out/config`、`out/SHA256SUMS`、`out/verification.json` | 最终配置、哈希、检查结果及未上板标记 |
| `out/nand-ramdiag/` | 新的只读 NAND 诊断 Image、DTB、内置模块、192 项核对和 QEMU 日志 |
| `evidence/ramboot/` | 实机 LK 读回、命令表反汇编、原内核配置、USB/ADB 与 DA 候选入口核查 |
| `build-stage1.log` | Ubuntu 的完整首轮编译日志 |
| `rootfs/*.squashfs`、`*.manifest.json`、`sources.json` | 三套 ROOTFS、完整文件索引与来源/UBI 几何信息 |
| `rootfs/<版本>/` | 已提取的模块、NXP 固件、基带程序和有关脚本 |
| `evidence/live/` | 实机只读采集的原始证据及完整两槽 boot |
| `evidence/partition-comparison.json` | 46 个实机 MTD 与 scatter 名称、大小比较；地址一栏来自 scatter |
| `reference.json` | 参考源码提交、内核版本及源码压缩包 SHA-256 |
| `reference/telstra-5g-modem-2/` | 固定版本参考工程 |
| `reference/nxp-mwifiex/` | 固定版本原始 NXP 源码；单独 API 编译与补丁结果见 `out/wifi-api/` |

`evidence/`、`rootfs/`、原始设备树和二进制输出已列入 `.gitignore`。它们含厂商二进制或设备特征，不属于需要公开提交的适配源码。

## 设备树与启动镜像基线

官方 boot 是 Android v2：page size 2048，gzip kernel 大小 8,410,616 B，kernel load address `0x40080000`，DTB load address `0x41f00000`。

Android dt_table 在文件偏移 `0x806000`，只有一个表项；FDT 在 `0x806040`，长 119,705 B，SHA-256：

```text
e6637db1deef644df74b9ba042696adac4b039328ea6cee2587d2967204a0af6
```

实机 `boot_a`、`boot_b` 均为 32 MiB，SHA-256 相同：

```text
612a2a7b0a68ec87967eb2778ba04476eb3e8646751f87cce9843e59cf385440
```

原始树根 compatible 为 `mediatek,evb6890v1_64_cpe_nand`、`mediatek,mt6890`。实际内核为 `4.19.205`；用户所称的 OpenWrt 4.19 包是 OpenWrt 19.07 用户态搭配这个内核。

运行中引导器修改包含 `/memory`、`/reserved-memory/mblock-*`、`/chosen`、DRAM 参数、基带信息等。原始 bootargs 的 `ubi.mtd=28` 在运行中变为 `ubi.mtd=27`；当前实际使用槽 A。后续不可直接复制原始 bootargs，也不可套用 Telstra 的 eMMC 根分区参数。

原始 DTS 同时含 `/memory` 和 `/memory@40000000` 两个重叠的内存描述。最小候选树只保留一个合法命名的 `memory@40000000`，默认范围取原始 `/memory`，并保留原始静态/动态 reservation 描述；**Q10 LK 是否正确修补这个候选树仍需离线分析或受控上板验证**。候选树没有预先固化本次 live 的 19 个 mblock，以免与引导器再次插入重复。

## 已确认的 Q10 差异

| 部件 | 本次 Q10 证据 | 对移植的影响 |
| --- | --- | --- |
| CPU | 4× Cortex-A55；DT reg 为 `0, 0x100, 0x200, 0x300`；DT clock-frequency 为 1,701,000,000 Hz | 候选取 Q10 参数；DT 频率不是本次测量的实际频率 |
| UART0 | `0x11002000`，SPI 109；当前控制台 921600 | 可复用 MT6577 UART 路径，保留 Q10 中断与时钟 |
| NAND | `mediatek,mt6880-nfc`；NFI `0x11005000`、ECC `0x11006000`；SPI 196/197 | 当前驱动是 `CONFIG_MTD_NANDX_V2=y`；6.12 的 `mtk_nand.c` 没有此 compatible |
| NAND 几何 | MTD 上报写页 4096、OOB 64、擦除块 262144；UBI VID 4096、data 8192、LEB 253952 | 仍需确定原始物理 OOB/ECC/坏块布局，不能只依据这些用户态数值重建 NAND 驱动 |
| 分区 | 46 个 MTD；boot A/B 各 32 MiB，rootfs A/B 各 128 MiB | 厂商 PMT 解析也需移植或设计经验证的替代方案，不能只建一个 rootfs 分区 |
| 无线 | PCIe `1b4b:2b43`、`1b4b:2b44`，绑定 `wlan_pcie`，`moal`/`mlan` | 88W9098 双 PCI function；Telstra 的 MT7915/mt76 方案不适用 |
| 无线源码候选 | NXP 官方 `mwifiex` 的 `moal_pcie.h` 明确列出两个 PCI ID | 可作为 6.12 无线适配起点；驱动/原厂固件/校准/AP 接口配合尚未实测 |
| 基带 | eCCCI/CCMNI + `ccci_fsd`、`ccci_mdinit`、MIPC 用户态 | 参考工程的同 SoC 栈有价值，仍需核对 Q10 的 LK tags、共享内存、IOCTL 与用户态 ABI |
| 电源、屏幕、温控等 | 原始树含大量厂商模板及平台节点 | compatible/status 不足以证明器件存在；需要逐项核对绑定与硬件，不能复制 Telstra 板级参数 |

46 个分区中，除 `user_data` 外，实机与 scatter 的同名分区大小一致；`user_data` 在 scatter 为 `NEEDRESIZE`，实机为 `0x0de00000`。本轮未读取 PMT 原始记录来独立证明每个实机分区的物理起点。

三套 ROOTFS 的 `moal.ko`、`mlan.ko`、已核对的 NXP combo 固件和 PVT 校准配置均逐字节相同。旧模块的 vermagic 为 `4.19.205 SMP mod_unload modversions aarch64`，不能装进新内核。ROOTFS 中唯一的 `.dtsi` 后缀文件是 NXP `txpower.bin.dtsi`；整板 DTB 来自 boot。

## 首轮 6.12 基础编译的实际范围

参考 [Telstra 工程](https://github.com/dpusta/telstra-5g-modem-2/tree/8adb9009beebac45774d2e63239698423bb44c78)，提交固定为 `8adb9009beebac45774d2e63239698423bb44c78`。内核源码为官方 Linux 6.12.118，压缩包 SHA-256：

```text
08308460320e852ac0745b2be3c7ae1cd81bdad713506ed7d817ba1ec9e1a5a5
```

仅引入五个参考文件：`clk-mt6890.c`、`pinctrl-mt6880.c`、`pinctrl-mtk-mt6880.h` 及两个 clock/pinctrl binding 头文件，并单独注册 Kconfig、Makefile 和 Q10 DTS。没有执行参考项目的完整 `apply.py`、初始化、签名或刷写脚本。

候选 DTS 含 CPU/PSCI/GIC/timer、Q10 内存保留描述、固定时钟/时钟提供者、引脚控制、UART，以及 **disabled 的原厂 NANDX 节点**。NAND 的寄存器、中断、时钟引用和 pinmux 已与 Q10 原始树核对。没有导入 Telstra 的 eMMC、MT7915、PHY/交换机、LED、按键或 NTC 表。

首轮基础配置未启用 MTD、MMC、PCI、网络、基带、CPU 调频或深度休眠，也没有包含 initramfs。**首轮 `out/Image`/DTB 是后续驱动移植的编译基线，不是能进入 OpenWrt 的固件；不能据此宣称任何硬件已在 6.12 工作。** 新的内存诊断环境在 `out/ramdiag/`，详见 `RAMDIAG.md`。

编译版本为 `6.12.118-q10-stage1`。Image 文件 7,501,832 B，头部内存占用 7,929,856 B，DTB 5,388 B。大小检查参照本次 Q10 的加载地址与当前 pstore 起点 `0x42880000`；它不证明 LK 的全部加载/签名行为已经验证。产物哈希见 `out/SHA256SUMS`。

## Ubuntu 工作区与重编译

服务器为 `192.168.66.158`，Ubuntu 24.04.3，x86-64，12 vCPU、约 32 GiB 内存、8 GiB swap；完成后根卷约剩 33 GiB。当前基础编译足够，完整 OpenWrt 构建仍需单独规划磁盘空间。

工作区：`/home/ma/q10-kernel612`。通过 `ma` 的 sudo 安装构建工具，未修改或启用 root 登录。交叉编译器为 AArch64 GCC 13.3.0，Ubuntu DTC 为 1.7.0。APT 首次遇到翻译索引镜像同步错误，跳过翻译下载后正常完成校验与安装，没有关闭软件包校验。

在已准备好的 Ubuntu 工作区重编译：

```sh
cd /home/ma/q10-kernel612
JOBS=8 bash scripts/build_stage1.sh > build-stage1.log 2>&1
```

此脚本校验内核源码哈希，准备五个参考源文件，合并配置、核对配置是否生效，编译 Image 和单个 Q10 DTB，保存配置与哈希。它不连接 CPE、不打包 boot、不写分区。

Windows 上的设备树提取和验证脚本在 `scripts/`。`capture_live.py` 的密码来自环境变量 `Q10_SSH_PASSWORD` 或交互提示；`build_host.py` 对应 `Q10_BUILD_PASSWORD`。采集脚本是主动执行才会连接，没有后台轮询 CPE。

## 下一阶段的实施顺序

1. **验证 NANDX v2 / ECC / PMT。** 6.12 只读 API 移植、BBT/底层写入封锁和独立诊断目标集成已完成。下一步是在实机验证 ECC、BBT、PMT、DMA/中断及读取一致性；当前未 probe 硬件。详见 `NAND-AND-WIFI.md`。
2. **建立实机 RAM 启动入口。** 两份诊断目标均通过 QEMU 启动和加载位置探测，详见 `RAMDIAG.md`。已排除原厂 fastboot download/boot 和现成 kexec 路径；继续离线核查原厂 DA/Preloader 的 DRAM、ATF、执行状态与跳转约定。Q10 LK 的候选树动态修补、watchdog 和新内核早期日志仍需实测。
3. **适配 PCIe0 与 NXP 9098。** 从 Q10 的 enabled PCIe0 节点出发对照参考 PCIe host/PHY 回移植。NXP 源码固定在 `lf-6.12.49_2.2.0`、提交 `84ca65c9ff935d7f2999af100a82531c22c65234`。已完成单独 API 目标的 `mlan.ko`/`moal.ko` 编译和 16 项检查，尚未加载；PCIe host/PHY、旧固件、双 function、供电/复位、校准与 hostapd/nl80211 仍待适配与实测。
4. **接入 eCCCI/CCMNI 和 Q10 用户态。** 分别验证控制节点、共享内存、基带启动、MIPC、注册和数据链路，再验证原来的 Band/PCI 控制。先保留 Q10 本身的 modem 固件和校准。
5. **接入 NAND 上的 OpenWrt。** 在只读存储与分区验证后处理 UBI/ubiblock、SquashFS/UBIFS/overlay、init 顺序，以及完整 OpenWrt 构建、内核模块包和升级路径。
6. **补齐温控、电源、充电/电池、USB、屏幕及按钮，最后进行整机测试。** 只有各项硬件和恢复路径已验证后，才进入持久化试刷与升级验证。

NANDX v2、MT6880 ECC 与 PMT 的 6.12 严格只读 API 移植及诊断目标集成已完成，尚未进行硬件验证。设备树提取、最小目标编译和内存诊断仿真已完成；整机 6.12 设备树、NAND 启动和可刷写固件仍有上述工作。

## 参考来源

- [固定版本的 Telstra kernel-port 源码和记录](https://github.com/dpusta/telstra-5g-modem-2/tree/8adb9009beebac45774d2e63239698423bb44c78/kernel-port)
- [NXP 官方 6.12 分支驱动源码](https://github.com/nxp-imx/mwifiex/tree/84ca65c9ff935d7f2999af100a82531c22c65234)
- [Linux 6.12.118 官方源码](https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.12.118.tar.xz)
- [Windows DTC 包及官方 SHA-256](https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-dtc)
