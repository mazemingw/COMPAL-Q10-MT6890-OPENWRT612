# Q10：NAND 源码与 NXP 9098 编译进展

最新阶段（2026-12-12）：第一版 OpenWrt 25.12.6 RAM 用户空间已与 Linux 6.12.118 集成，QEMU 常规/加载地址测试及签名包核对通过。尚未上板；首轮仍通过 TTL，Q10 USB/网口/Wi-Fi/5G 未接入本镜像。见 [OpenWrt RAM1 说明](OPENWRT-RAM1.md)。以下为历史记录。

最新实机结果（2026-12-12）：V7 启动、NAND 几何/BBT/46 分区注册通过；完整读取 128 MiB rootfs_b 哈希匹配原始备份，ECC corrected/failed 均为读取前 0/0、读取后 0/0，观测到硬件空白页归一化日志。本轮只读基线验证通过，尚未验证实机错误注入、写入或 UBI 集成。证据为 evidence/partition-trial/v7-probe/。以下为历史记录。

最新状态（2026-12-12）：V6 的 boot_b/rootfs_b 哈希均匹配原始备份，但 ECC 计数异常。V7 修正 ECC 统计及硬件空白页状态归一化，保留真实错误传播和全部只读屏障，已签名校验，待实机复测。见 [V7 说明](NAND-PROBE-V7.md)。以下为历史记录。

最新状态（2026-12-12）：V5 已读出 NAND ID，因未填充的 info.ids 被几何门禁拒绝。V6 修正 ID 传递并增加参数日志，保留所有只读保护；已签名校验，待上板。见 [V6 说明](NAND-PROBE-V6.md)。以下记录为历史状态。

最新状态（2026-12-12）：V4 已在 Q10 启动至诊断 shell、自检通过，两个模块在 NFI 禁用时加载成功；NAND 尚未实机 probe。V5 手动只读探测包已签名校验，见 [V5 操作说明](NAND-PROBE-V5.md)。以下早期状态为历史记录。

记录日期：2026-12-11（北京时间）。源码提取和模块编译阶段未连接 CPE；12 月 11 日补充了只读 SSH 实机核对。没有安装/加载模块或刷机。

## NAND 源码已取得

通过 [参考工程所引的公开论坛](https://forums.whirlpool.net.au/archive/3qr16pkj)，定位到 [FG360 SDK 压缩包](https://drive.google.com/file/d/1WDaQ2WBBdXkKtGuPg7y7dOeRZW4NpbfD/view)。页面文件名为 `fg360-sdk-decrypted.tar.gz`，全包 4,390,438,251 B。

从经过连续下载的压缩流中，已完整遍历 `release_sdk/mtk/ext_kernel-4.19/drivers/mtd/`，提取并记录 348 个源码、构建配置和许可说明文件，其中 NANDX 目录有 41 个文件。14 个在 SDK 当前配置下启用的 NANDX C 编译输入全部存在。原始内容位于 `reference/fg360-sdk-nand/`，未做修改；现已在独立目标中完成只读版本的 6.12 API 编译，见下文，尚未加载到 Q10。

已核对：

- Kconfig 中存在 `MTD_NANDX_V2`。
- `Nandx.config` 指定 `mt6880`、kernel、SLC、SPI、ECC 和 BBT 支持。
- 驱动匹配 `mediatek,mt6880-nfc`，与 Q10 一致。
- 读取两块寄存器资源和两路中断，与 Q10 NFI/ECC 节点的资源形态一致。
- 实际申请的四个时钟名 `dma_cg`、`nfi_cg`、`nfi_clk_sel`、`nfi_parent156m` 均出现在 Q10 原始 DTB。
- 包含 `core/nfi/nfiecc.c` 的 MT6880 ECC 实现及 `pmtpart.c` 的厂商 PMT 分区解析器。

这些匹配足以确立具体移植起点，但不证明此版本与 Q10 4.19.205 的 NAND 实现逐字节或行为相同；物理 OOB/ECC、时序及读写兼容性仍需核实。

## 12 月 11 日 SSH 实机 NAND 基线

干净记录位于 `evidence/ssh-followup/20261211-203044/`，包含完整 dmesg、MTD/sysfs、运行中 FDT、UART 和电源状态。`analysis.json` 的 87 项哈希、分区和 FDT 一致性核对通过。没有重启 CPE 或更改设备参数。

| 项目 | 实机读取结果 |
| --- | --- |
| NAND ID | `ad a3 81 16 20 02` |
| MTD 导出的 page / OOB / erase | 4096 / 64 / 262144 B |
| MTD 上报 ECC strength / step | 12 bit / 512 B；这是驱动上报能力，尚未完成 6.12 ECC 解码验证 |
| BBT 副本 | `0x3ffc0000`、`0x3ff80000`，均为 version 1 |
| 保留块 | 4092、4093、4094、4095 |
| PMT 解析数 / 最终注册数 | 47 / 46；注册的 mtd0–45 与此前 SSH 表完全一致 |
| rootfs UBI | mtd27 / rootfs_a，PEB 262144、LEB 253952、VID 4096、data 8192 B |

SDK `core/nand/device_slc.c` 中 `JSFDDQ5QHAFGD-405I` 条目按前 5 个 ID 字节匹配，与实机一致；其几何为 4096 blocks × 256 KiB = 1 GiB，page 4 KiB、physical spare 256 B。这是源码候选匹配，不是实物丝印识别。`core/nand_chip.c` 的导出 OOB 计算为 `fdm_size × page_size / sector_size`，可解释 8 × 4096/512 = 64 B 的 MTD OOB；不能将 sysfs 的 64 B 直接当作物理 spare，也不能把表内 256 B 当作已由原始 OOB 读取验证。

47/46 的来源已找到一致解释：官方 scatter 共 47 项，SYS46 为保留 `pmt`；SDK `drivers/mtd/mtdpart.c:883` 在打印解析总数后无条件跳过最后一项。运行中 PMT 尾记录未直接导出、内核二进制与 SDK 也未证明完全相同，但这三份证据的行为一致。6.12 适配应在 PMT 解析边界明确处理保留项、验证实际 46 项布局，不能把这条影响所有分区表的全局 skip-last 修改照搬到主线 MTD。scatter 的 `0xFFFF0004` 是特殊编码，不能作为物理地址读取。

按 SDK 的 `master_size - 6 * erasesize` 规则，候选 PMT 副本地址为 `0x3fe80000`、`0x3fec0000`，之后四块为 BBT 保留区；实机 user_data 恰好止于 `0x3fe80000`。这里只是源码/布局交叉推导，没有读取或写入 PMT 尾区。

## SDK 下载与来源的边界

提取所需 MTD 目录后停止下载，保留 1,677,721,600 B 的连续可续传前缀；没有下载剩余 SDK，也没有执行 SDK 自带的工具或脚本。保留前缀 SHA-256 为：

```text
1369dc23c329025c48098d70d119c6c64ba524da63b3094445cd7d1b4b4cc194
```

全包未下载完，因此没有全包哈希或 gzip 尾部 CRC 验证。当前证据为：下载来源、HTTP 范围记录、连续前缀哈希、完整 MTD 子目录遍历记录，以及每个完整提取文件的大小和 SHA-256。没有找到独立发布的全包校验值；不能将本轮自计算哈希当成厂商签名认证。

证据文件：`evidence/nand-research/sdk-mtd-sources.json`、`source-audit.json`、`sdk-archive-index.jsonl`。未提取私钥、工具二进制或 modem blobs。

## 第一项必须处理的 NAND 行为

原驱动的 `probe` 会调用 `scan_bbt()`；若发现 BBT 描述缺失或无效，后续路径会调用 `write_bbt()`，内部包含 `nandx_erase()` 和 `nandx_write()`。因此，“只执行读取命令”或“以只读方式挂载文件系统”不能保证驱动初始化不写闪存。

本轮已实现下面的只读编译版本：阻止底层 program/erase 和 markbad 写入，也阻止 BBT 的自动创建/修复；遇到未能可信读取的坏块表时明确失败，不假定所有块正常。实际硬件 probe、ECC 数据解码、时序及读取一致性仍待具备日志与恢复条件后验证。

原始 `out/ramdiag/` 目标未编译 MTD/BLOCK，保持不变。新的 `out/nand-ramdiag/` 已集成 MTD 和只读模块，NAND 节点初次启动仍为 `disabled`，详见下节。

## NANDX 严格只读版本已编译

独立目标为 `6.12.118-q10-nand-ro-api`，文件位于 `build/nand-readonly/` 和 `out/nand-readonly/`。`scripts/prepare_nand_readonly.py` 从原始 SDK 生成修改副本及完整差异，不改 reference；`scripts/build_nand_readonly.sh` 重新校验内核源码哈希后编译。14 个 C 输入、链接和 modpost 均通过，最终构建零 warning/error。

- 18 个写入入口永久返回 `-EROFS`，涵盖核心 API、芯片/base 层、SLC/SPI 编程和擦除入口以及 MTD 回调。BBT 标坏/取消标坏也拒绝写入；没有可切换为可写的模块参数。
- NFI 命令入口另设平行 ONFI 读操作白名单，阻止 program/erase 命令到达命令寄存器；仍允许初始化所需的复位、读取和易失性 feature 设置。这不等于完全不写控制器寄存器。
- BBT 读取必须找到两个不同位置、同版本且内容一致的副本；缺失、读取失败、不一致或重复描述符均失败，不创建/修复 BBT。保留块仅在 RAM 中标记。sysfs 输出限制在 PAGE_SIZE 内。
- PMT 模块只接受 Q10 的 1 GiB/256 KiB/4 KiB 几何、47 项且末项为保留 pmt 的布局，校验名称终止、范围、连续性、擦除块对齐和 user_data 尾界，只注册前 46 项。通过显式依赖调用解析器，失败时不回退注册整片 master；没有修改主线全局 MTD 分区代码。
- 驱动使用独立 `q10,mt6880-nfc-ro` compatible，原厂和现有诊断 DTS 均不会自动匹配。probe 还核对 ID 前五字节、页/块/OOB/ECC 参数。
- 修正旧 IRQ 单参数回调与 Linux `(int irq, void *data)` ABI 不匹配的问题，移除函数指针强转；补齐 IRQ 释放、DMA 地址类型和映射失败处理、MTD/平台 remove API、时间换算和关键退出路径。
- 首轮诊断绑定期间保持控制器时钟开启，不启用 runtime autosuspend；尚未验证休眠/恢复，不能作为生产电源管理实现。

产物为 `q10_nandx_ro.ko`、`q10_pmt_ro.ko`，前者强依赖后者。两者仅适用于上述 API 配置；**不能加载到原系统 4.19.205，也不能直接加载到配置和 localversion 不同的现有 ramdiag 目标**。没有安装、insmod、probe、上板读取或刷写行为。

验证结果：

| 验证 | 结果 |
| --- | --- |
| ARM64 模块、vermagic、alias、依赖、输入与产物哈希、只读入口 | 87 项通过，`out/nand-readonly/verification.json` |
| 真实 BBT 源码及全部命令字节的主机测试 | 17 项，ASan/UBSan 通过 |
| 真实生成 PMT 解析器的主机测试 | 15 项，ASan/UBSan 通过；包含实机 46 项布局、无效尾项、越界、短读、分配失败 |
| 三个公共核心写入 API 的 ARM64 反汇编 | 均只有返回 `-30` 和 ret，见 `mutator-disassembly.txt` |
| 原 RAM 诊断 Image | 哈希保持不变，NAND 仍禁用 |

异常测试执行实际 BBT/PMT 源码，底层读由模拟数据提供；没有硬件访问，不能替代实机 ECC、BBM/OOB、DMA/中断或时钟验证。

## 只读诊断内核已集成

独立目标 `6.12.118-q10-nand-ramdiag` 已构建到 `out/nand-ramdiag/`：内置 RAM 根文件系统及匹配 ABI 的两个只读模块，启用 MTD，关闭 BLOCK/UBI/MMC/PCI/网络。初次 Q10 DTB 的 NFI 保持 disabled，init 不自动加载模块；新目标没有替换此前 API 模块或无 MTD 诊断产物。

192 项产物/源码检查和 32 项主机异常测试通过；QEMU 常规及 `0x40080000` 地址启动都成功加载两个模块并完成自检。QEMU 没有 NAND 控制器，尚未执行 Q10 硬件 probe 或读取。构建脚本为 `scripts/build_nand_ramdiag.sh`，本地检查脚本为 `scripts/verify_nand_ramdiag.py`。

原厂 LK 两槽读回与官方主程序一致，离线命令表审计确认没有 fastboot download/boot；原内核也未启用 kexec。DA 的 BOOT-TO 仍仅是未验证的候选入口。因此目前已完成诊断系统集成，尚未在实机启动 6.12；没有切模式、重启、上传 DA 或刷写。详见 [RAM 启动入口核查](RAMDIAG.md)。

## 刷写路线与责任

本轮没有生成新的 boot.img、SP Flash Tool 下载包或可刷 rootfs。当前已完成驱动 API 编译及诊断内核仿真，仍待建立实机 RAM 启动路径。

升级内核不能只刷 rootfs：官方 scatter 中 boot_a/boot_b 指向 `boot-verified.img`，包含内核和 DTB；rootfs_a/rootfs_b 指向 `ubi-rootfs.squashfs`，存放用户空间、模块及固件。6.12 模块需匹配新内核配置，旧 4.19 模块不能直接复用。首轮采用带 initramfs 的诊断系统，原则上先保留原 rootfs。

优先核实 LK 的 RAM 启动入口和实际命令，不能因有 fastboot 字符串便认定支持 `fastboot boot`。若必须写入 boot，先确认 A/B 切换和恢复路径、完成设备专属分区备份，并验证新 Android v2 镜像的封装与启动链接受条件。原厂 boot 的 MTK 扩展签名已通过离线内部一致性核对，但新镜像如何被本机 LK 接受尚未解决；不能照抄原签名后替换内核。

由助手准备和校验镜像、匹配的 scatter、文件哈希及明确选区清单；SP Flash Tool 的设备断电、插拔、上电和实际下载操作由用户按该清单配合执行。当前原厂目录已有 Q10 的 `download_agent/DA_BR.bin` 和 scatter，但尚未用本次设备验证恢复通道。不得把原厂 scatter 默认勾选状态作为实验清单，也不执行 Format All：原设备的 nvram、nvdata、protect、oeminfo 等持久数据应保留。

## NXP 9098 的 6.12 编译适配

使用已固定的 [NXP 官方源码提交](https://github.com/nxp-imx/mwifiex/tree/84ca65c9ff935d7f2999af100a82531c22c65234)，另建 `build/wifi-api/` 和 `out/wifi-api/`，目标内核版本为 `6.12.118-q10-wifi-api`。这份配置只用于模块 API 编译，未替换内存诊断 Image。

修正了两个实际集成问题：

1. Linux 6.12.118 的 `cfg80211_ops.set_monitor_channel` 已含 `struct net_device *` 参数，而该 NXP 分支原先只在版本号达到 6.13 时加入此参数。现在由准备脚本检查当前内核头文件中的真实签名，并适配函数声明、定义两个位置；未用函数指针强制转换或关闭类型检查。
2. 原始 PCIe 驱动虽然含 9098 双 function 的设备表，但未导出 `MODULE_DEVICE_TABLE`。补充导出后，已在产物的 `modinfo` 中核实 `1b4b:2b43`、`1b4b:2b44` 两个 PCI alias，以支持后续按设备匹配自动加载。

此外处理了 Windows checkout 的 Kconfig CRLF 行尾，并在编译配置启用 `RTC_CLASS`/RTC 库依赖，解决驱动调用 `rtc_ktime_to_tm` 时的 modpost 未定义符号。仅启用 PCIe 9098，关闭其他 SDIO/USB 芯片、i.MX 平台钩子、制造命令和 Wi-Fi Direct 支持。STA/uAP 的 cfg80211 路径保留。

产物和证据在 `out/wifi-api/`：`mlan.ko`、`moal.ko`、最终内核配置、`modinfo`、`Module.symvers`、`compat.json`、完整补丁 `nxp-linux612-compat.patch`、`SHA256SUMS` 与本地复核结果。完整日志为 `build-wifi-api.log`。

编译和 modpost 退出码为 0；本地 16 项检查通过，包含传输哈希、ARM64 ELF、vermagic、PCI alias、模块依赖及实际配置。没有安装或加载这些模块。

**模块编译通过不等于 Q10 无线可用。** PCIe host/PHY、供电复位、原厂固件/校准、双 function 协同、AP/STA、hostapd/nl80211 及稳定性尚未实测。这些模块也不能加载到原来的 4.19.205 或配置不同的 ramdiag 内核。

该最小 API 配置关闭 PM，日志保留上游两条 PCIe suspend/resume 函数未使用警告。未静默屏蔽编译警告。

## 复验

Ubuntu：

```sh
cd /home/ma/q10-kernel612
JOBS=8 bash scripts/build_nand_readonly.sh > build-nand-readonly.log 2>&1
python3 scripts/verify_nand_readonly.py
```

NXP 模块：

```sh
cd /home/ma/q10-kernel612
JOBS=8 bash scripts/build_wifi_api.sh > build-wifi-api.log 2>&1
```

Windows：

```powershell
python q10-kernel612/scripts/verify_wifi_api.py
python q10-kernel612/scripts/audit_nand_sources.py
```

后续硬件测量由用户另行安排。用户已找到 TTL 并收取日志；焊盘映射、电平实测和稳定无误码的早期接收仍待归档。
