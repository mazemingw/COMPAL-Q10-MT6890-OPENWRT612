# Q10 内存诊断环境与启动链核查

更新至 2026-12-12：V2 已实际刷入，但仍停在原厂 LK 设备树回调，未启动 Linux。V3 补回原厂 DRAMC、EMI 所需节点及引用，内核 Image 不变，NFI 仍 disabled；23 项镜像检查通过。原版 LK 离线探测中 8 个回调完整返回，其余 6 个因平台状态未初始化而未完成，两种 DT 的结果一致；不代表完整 LK 或实机启动已验证。当前试启动目录为 `C:\q10-trial-v3-20261212`。详见 [试启动与恢复清单](PARTITION-TRIAL.md)。下文 V1/V2 等状态为历史记录。

最新进展：用户已试刷 V1，启动停在 LK 的 `0x8400a7b0` HALT 循环。使用本机原厂 LK 离线复现到 `medmcu.c:48`，原因是最小 DTB 缺少 `mediatek,medmcu` 节点；V2 已补回该原厂节点，保持内核及其余节点不变，并通过精确 LK 函数解析对照与 23 项镜像检查。V2 尚待上板，清单见 [PARTITION-TRIAL.md](PARTITION-TRIAL.md)。下文“尚未写入”等为较早阶段状态。

更新日期：2026-12-11（北京时间）。已构建两份独立的 Linux 6.12.118 内存诊断目标，完成 QEMU 启动和原厂启动链离线核查；现已生成签名诊断 boot 候选镜像，完成一次普通重启、原厂 DA 加载及完整下载通道读回。尚未写入新内核或在 Q10 上启动 6.12。首次单分区试启动和恢复清单见 [PARTITION-TRIAL.md](PARTITION-TRIAL.md)。下文较早记录按当时状态理解。

## 12 月 11 日晚：完整读回核对通过

46 个注册分区已通过 SSH 备份。用户随后使用 SP Flash Tool 完整读回 misc、boot_a、boot_b，三个文件与 SSH 备份逐字节一致，各为 1 MiB、32 MiB、32 MiB；证据在 `evidence/partition-plan/manual-readback/verification.json`。原厂 DA 两个阶段已在实机加载成功。此前自动读取中断及 VMware USB 归属提示均已记录，原因没有独立归定为 DA 缺陷。

公开的 SDK image 测试私钥已与 Q10 原厂证书公钥核对，生成了保留原 cert1、重签 cert2 的 6.12 诊断候选 boot；25 项检查、独立 OpenSSL 验签和三个篡改拒绝测试通过。候选与恢复文件位于 `out/partition-trial/` 和 `C:\q10-trial-20261211\`，具体哈希见上述试启动清单。下载通道完整读取已验证，写回恢复和新镜像的引导器接受情况仍待实测；不能据此宣称 6.12 已上板。

## 12 月 11 日：只读 NAND 诊断目标与 RAM 启动入口

新目标 `6.12.118-q10-nand-ramdiag` 在独立目录 `out/nand-ramdiag/`，Image 为 8,024,072 B，头部内存占用 8,454,144 B；SHA-256 为 `568e91de615af3ae3a95e6e5113812f54f2646760e0befcfece7163469720a64`。旧的 `out/ramdiag/Image` 哈希保持不变。

新目标启用 MTD 基础设施，将 ABI 匹配的 `q10_pmt_ro.ko`、`q10_nandx_ro.ko`、模块哈希表和静态 BusyBox 的 insmod/lsmod 包含在 initramfs 中。BLOCK、UBI、MMC、PCI、网络保持关闭。Q10 DTB 的 NFI 使用专属 `q10,mt6880-nfc-ro` compatible，初次启动仍为 disabled；init 不自动加载模块。这样先验证内核、内存、串口和 watchdog，再单独安排 NAND 控制器 probe。

192 项产物/源码检查通过，32 项真实 BBT/PMT 主机异常测试通过 ASan/UBSan。QEMU virt 常规启动和实际 `0x40080000` 加载地址探测均到达 shell、成功加载两个模块、自检通过并关机。**QEMU 使用 virt 的设备树，没有 Q10 NAND 硬件；这些结果不能证明 Q10 DTB 能启动或 ECC/DMA/中断工作。** 内核和模块构建无 warning/error；完整日志保留一条 BusyBox 上游 usage 生成工具忽略 write 返回值的警告。

实机 USB 已确认是 VID:PID `0e8d:2028`，RNDIS、ADB 及 ETS/ELT 接口已枚举，ADB root 可读取原系统 `4.19.205`。只读备份了 `lk_a`、`lk_b`，各 1 MiB，哈希均为 `74b1d50f2110db30736333540fafb977f81918ba0732c3786a9c62169dd1bfb5`；两份主程序均与官方 LK 文件一致。

| RAM 启动入口 | 本轮结果 |
| --- | --- |
| 原厂 fastboot | 离线反汇编核对命令注册函数 `0x840030be`：只注册 getvar:、reboot、reboot-bootloader；扩展表起止均为 `0x840448a8`，共 0 项。没有标准 download/boot 处理器，不能使用 fastboot boot。未切到 fastboot 实测 |
| 原系统 kexec | 新采集的 `/proc/config.gz` 明确为 `# CONFIG_KEXEC is not set`；安装用户态工具不足以建立入口 |
| Telstra 工程 RAM 脚本 | 切换 tmpfs/chroot 用户空间，继续使用已有内核，不能用于验证新 6.12 内核 |
| 原厂 DA 的 BOOT-TO | 原文件确有该命令字符串；[公开 XML 客户端](https://github.com/bkerler/mtkclient/blob/main/mtkclient/Library/DA/xmlflash/xml_lib.py)用同名命令加载 DA 第二阶段。尚未证明此 Q10 DA 支持 ARM64 Linux、FDT、ATF/PSCI 交接，也未验证认证或初始化是否写持久存储；没有上传或执行 DA |

结论是：诊断系统集成和仿真完成，**尚未建立可验证的 Q10 无刷写内核启动路径**。下一步围绕原厂 DA/Preloader 的 DRAM、执行状态、ATF 和跳转约定做离线分析；在这些问题解决前保持原系统运行。当前无需操作 SP Flash Tool。

证据在 `evidence/ramboot/`：原始 LK、配置、命令注册反汇编、`ramboot-audit.json`、`da-offline-audit.json`、USB 状态及 ADB 查询记录。新产物检查在 `out/nand-ramdiag/verification.json`，两次完整仿真日志亦保存在该目录。

```sh
cd /home/ma/q10-kernel612
JOBS=8 bash scripts/build_nand_ramdiag.sh > build-nand-ramdiag.log 2>&1
python3 scripts/test_ramdiag_qemu.py --output-dir out/nand-ramdiag --load-nand-modules
python3 scripts/test_ramdiag_qemu.py --output-dir out/nand-ramdiag --load-nand-modules --placement-probe
```

Windows 上运行 `python q10-kernel612/scripts/verify_nand_ramdiag.py` 和 `python q10-kernel612/scripts/audit_ramboot.py` 可复核本轮产物与启动入口证据。

## 可复核的结果

| 项目 | 结果 | 证据 |
| --- | --- | --- |
| 静态 ARM64 BusyBox 1.37.0 | 已编译；ELF64/AArch64，无动态解释器或 PT_DYNAMIC；可在 qemu-user 执行 | `out/ramdiag/busybox.elf.txt`、`busybox-user-test.txt` |
| 内置 initramfs | `/init`、控制台、BusyBox、报告/自检脚本均包含在 Image 内；另保存独立 CPIO/GZIP | `out/ramdiag/initramfs.*`、`verification.json` |
| 常规启动 | 同一诊断 Image 在 QEMU virt、4× Cortex-A55、GICv3、1 GiB RAM 下运行到交互 shell，自检通过后正常关机 | `out/ramdiag/qemu-test.json`、`qemu-serial.log` |
| Q10 加载地址探测 | QEMU 内实际 `Kernel code` 起点为 `0x40080000`；四核、shell、自检仍通过 | `out/ramdiag/qemu-placement-test.json`、`qemu-placement-serial.log` |
| 产物检查 | 89 项通过，包括嵌入归档、静态 ELF、最终配置、DTB、加载范围和实际串口输出标记 | `out/ramdiag/verification.json` |
| 原厂 boot 校验 | 官方 boot 与实机 A/B 两槽的 Android ID、头部哈希、内容哈希、两级 RSA-PSS 签名均一致 | `evidence/boot-chain/audit.json` |
| LK 子镜像 | `lk`、`aee_lk`、`lk_main_dtb` 三个签名组均通过内部一致性检查 | 同上 |
| LK 内置设备树 | 656 个节点，与 boot 中原始设备树的属性差异为 0 | `evidence/boot-chain/q10-lk-main.dtb`、`boot-to-lk-main.diff.json` |
| 实物调试条件 | 用户已定位 TTL，CH340 的 3V3 模式可收原系统日志；电压未实测、焊盘位置未归档，文本仍有字符损坏 | `evidence/serial/20261211/analysis.json` |

诊断 Image 为 7,825,416 B，头部声明内存占用 8,257,536 B；从 `0x40080000` 计算，其范围低于原厂 boot 头部的 DTB 地址 `0x41f00000` 和已采集的 pstore 起点 `0x42880000`。这些范围检查不替代实际 LK 执行验证。

## 诊断系统的行为

`ramdiag/init` 作为 PID 1，挂载 proc、sysfs、devtmpfs、devpts 和内存 tmpfs，生成 `/tmp/boot-report.txt`，随后启动本地控制台 shell。退出 shell 后 PID 1 会重新启动 shell。没有自动重启、换根、挂载闪存、网络服务或基带启动程序。

可在诊断控制台执行：

```sh
q10-report
q10-selftest
dmesg
cat /proc/iomem
cat /proc/interrupts
```

`q10-report` 显示内核、CPU、内存、挂载、设备树内存/保留区和 watchdog 的 sysfs 信息。`q10-selftest` 只写 `/tmp`，核对 4 个 CPU、控制台、内存文件系统及闪存/网络设备缺席。启动和自检都不打开 `/dev/watchdog`。

内核明确关闭 BLOCK、MTD、MMC、PCI、NET，因此当前不会进入 NAND 上的 OpenWrt，也没有 Wi-Fi、5G 或 USB 管理通道。PL011 控制台仅供 QEMU virt 验证；Q10 DTS 使用自身的 MT6577 UART0。

## QEMU 验证的边界

第一次测试使用原始诊断 Image 和 QEMU 生成的 virt DTB，验证真实的内核到 PID 1、shell、四核和 tmpfs 工作流程。它没有加载 Q10 DTB，因此不验证 Q10 的时钟、引脚、中断连线或保留区修补。

第二次测试针对 LK 的 `0x40080000` 加载位置：测试脚本复制 Image，仅把临时输入的 header `text_offset`（第 8–15 字节）改为 `0x80000`，让 QEMU 加载器放置同一份代码/数据。实际 guest `/proc/iomem` 记录 `Kernel code` 从 `0x40080000` 开始，自检和关机仍通过。主产物 `out/ramdiag/Image` 没有改动。临时输入保存在 `out/ramdiag/qemu-inputs/`，只供加载位置探测。

该探测说明这份可重定位内核能在仿真机器上的相同物理地址运行；它不验证 Q10 LK 的 CPU 状态、DMA、缓存、固件保留区或多核固件行为。

测试脚本按独立完整行检查 5 个成功标记，不把控制台回显的命令当成执行成功。QEMU 退出码为 0，且日志中无 kernel panic。

## 启动链与 watchdog

- 从 Q10 原厂 LK 的主程序中提取了引用 `/memory` 和 `/reserved-memory` 的 Thumb 指令窗口，见 `evidence/boot-chain/lk-selected-disassembly.txt`。同一程序的 `mb_kernel` 分配路径附近含 `0x02800000`（40 MiB）常量及条件分支，作为继续保守控制镜像大小的本机证据。
- 在主机 libfdt 上，`/memory` 能查到候选树的 `memory@40000000`。这是符合 libfdt 省略 unit address 的查找行为，减少了首轮对节点改名的担忧；本轮没有运行 Q10 LK，仍保留动态修补待验证项。
- 候选保留原始 7 个静态/动态保留区描述，不复制本次 live 新增的 19 个 mblock。Q10 LK 后续插入它们的全过程仍需执行验证。
- 增加的 watchdog 节点来自 Q10 原始 DTB：`0x10007000`，兼容串包含 `mediatek,mt6880-wdt`、`mediatek,mt6589-wdt`。Linux 6.12 通过后者匹配。
- 主线 `mtk_wdt_init()` 在发现固件已启用 watchdog 时设置 HW_RUNNING 并更新 timeout；启用 `WATCHDOG_HANDLE_BOOT_ENABLED` 和 `WATCHDOG_OPEN_TIMEOUT=0`，让内核框架持续服务继承的 watchdog。诊断 userspace 不主动启动或停止它。该寄存器实现是否与 Q10 完全一致，尚未进行硬件验证；QEMU virt 没有模拟这个 MediaTek watchdog。
- 编译了 ramoops/console/pmsg 支持。是否能与原厂 4.19 共用相同记录布局、捕获多早的日志，以及重启后如何读回，需要专项核对。

## 签名校验说明

Q10 使用带 MediaTek 扩展字段的 DER 证书，不能直接当成普通 X.509 交给标准解析器。`scripts/audit_boot_chain.py` 解析其原始 TBS、SPKI、扩展哈希字段和签名，用 `cryptography` 验证 RSA-PSS/SHA-256、MGF1-SHA-256、32 字节 salt。

cert1 携带 root 与授权 image 公钥；cert1 的签名可用其中的 root 公钥验证，cert2 的签名可用授权 image 公钥验证。boot 的头部与内容哈希、mkbootimg SHA-1 ID，以及 LK 三个子镜像的头部/对齐后内容哈希均匹配。

**这证明所提供文件的内部密码学一致性，不证明 eFuse 信任根、实际 secure boot 状态，也不证明私钥可用或新镜像会被设备接受。** 本轮没有取得或使用任何私钥，也没有签名、打包新 boot。

## 调试途径与进度安排

仍可继续：NANDX/ECC/PMT 的 6.12 移植、PCIe/NXP 9098 的系统集成、基带 ABI 核对、USB 控制器与 PHY 依赖分析，以及 LK/镜像格式的离线分析。缺少串口不妨碍这些工作。后续已取得 MTD 源码并编译通过 NXP 模块，见 `NAND-AND-WIFI.md`。

上板前需要解决早期日志和恢复两件事。候选途径的证据边界如下：

| 途径 | 已知线索 | 当前缺口 |
| --- | --- | --- |
| 物理 UART0 | 原始设备树和本次 ATF 日志均为 `0x11002000`；用户已找到 TTL 并收取原系统日志 | GPIO171/172 function 1 与 GPIO231/233 function 4 是 SoC 复用选项，不是板上焊盘编号；实际焊盘映射和实测电平未归档，早期内核输出仍缺失 |
| USB ACM | 原厂 4.19 配置启用了 USB gadget serial/ACM | 不等于 USB 是 UART 转接，更不等于早期日志可读；6.12 USB host/device、PHY、时钟/角色控制尚未移植 |
| ramoops | 原厂与诊断内核均具备 pstore/ramoops 支持，已有本机保留地址线索 | 初始化前的崩溃无保证；布局、日志读回和可靠回退均待确认 |
| fastboot/RAM boot | LK 主程序包含 fastboot 引擎 | 12 月 11 日已核对命令表，没有 download/boot；其他 DA 路径仍未建立，详见本文最新记录 |
| kexec | 原厂配置已有证据 | 当前原厂内核 `CONFIG_KEXEC` 未启用，不能直接通过安装 userspace 工具解决 |

原厂运行命令行还含 `mtk_printk_ctrl.disable_uart=1`。即使定位到焊盘，也应核实原厂打印控制对各启动阶段的影响。不能根据已有 `ttyS0` 就断言外露焊盘必然打印日志。

本轮公开检索没有取得可核验的 Q10 主板 UART 焊盘位置图；检索结果里有大量其他设备或同名 Q10，不能套用其针脚。主板正反面的清晰照片和 PCB 版本丝印，可用于进一步缩小候选位置；电平及信号仍需测量确认。

目录中的 `guanfang-yuanbanbao/FG360.pdf` 实际为《FG360 AT 命令用户手册 V3.9》，共 198 页扫描图。本轮已渲染并核对封面和目录，它不是 FG360 硬件设计/引脚手册，不能把它当作 Q10 主板焊盘图。预览在 `evidence/debug-access/pdf-preview/`。

## 2026-12-11 原系统串口交叉核对

用户已找到 TTL，并报告 CH340 切至 3V3 后工作正常。电压尚未实测，焊盘照片未归档。`evidence/serial/20261211/q10-mobaxterm.log` 为用户提供的终端文本，30,746 B、461 行，SHA-256 为 `7dc2b3497dfb0d72d3a4dcbb16ad647f2e231c5c4cb92de84b1c6eec6af6a38e`；逐项证据和行号见同目录 `analysis.json`。

- 日志含前一次运行约 329–346 秒的输出、一次新 Preloader/ATF 启动和 OpenWrt 19.07-SNAPSHOT 的 root shell。不能据此判为自动循环重启。原系统进入 shell 不等于 6.12 已上板验证。
- ATF 明确记录内核交接 `pc=0x40080000, r0=0x42f00000`。`r0` 是实际 FDT 指针的候选线索，尚未独立读取该地址；它与 Android boot 头中的 `dtb_addr=0x41f00000` 不同，不能把头部地址当作最终交接地址，也不据此直接修改头部或候选树。
- ATF `BL31_BASE=0x42c01000, BL31_TZRAM_SIZE=0x1ff000`，ATF log 为 `0x43e00000 + 0x40000`。与此前运行中 FDT 的 `mblock-4-atf-reserved`（`0x42c00000 + 0x200000`）和 `mblock-5-atf-log-reserved` 完全对上。
- 原系统出现 zone 2 / `0x42c00000 + 0x200000` 的 MPU 配置错误 `rc=0x1001`，后续仍进入 shell。保留该错误为基线，原因待核实，不能擅改安全内存布局。
- ATF 后直接出现用户空间脚本和 shell，缺少 LK 内存修补详细输出、Linux version/早期内核日志、NAND/ECC/UBI 初始化；日志对启动链的覆盖不完整。
- 导出文件全为 ASCII，但重复日志中的 `kworker`、`brightness`、`debug_flag` 存在异常字符和缺失，不能认定无误码，也不能从文本导出计算串口误码率。`board_detect` 的 MAC 文件读取失败路径亦有字符异常，应由匹配同次启动的 dmesg 和实际文件状态复核。

下一步补采同次启动的 dmesg、`/proc/cmdline` 和运行中 FDT；若终端文本仍损坏，再采原始接收字节。6.12 首次上板仍需确认镜像加载方式、LK 修补和恢复路径。

### 同日无电池外电启动对照

用户随后提供 `q10-external-power-no-battery.log`（同一证据目录，124,694 B、3,016 行，SHA-256 `2388849f3cb0a6198324fd08e6228c20ef286f17c241d928fcd86814826d2141`）。其中 `Pll init start...` 出现 36 次：第一轮 ATF 已交接内核 `0x40080000`，紧接着重新进入 Preloader；后续大部分轮次只留下早期 PLL/RGU/SPMI 初始化。未出现 OpenWrt/root 提示，未找到明确的无电池、欠压或关机原因。外电端口、电源档位和线材情况待用户补充，不能据此断定 Q10 必须带电池，亦不能把 WDT 初始化或 `SPMI_P=0` 当成复位原因。

该日志 `r0=0x42f0000` 含疑似缺失数字，与其它文本损坏一起原样保留，不据此覆盖上一份 `0x42f00000` 的候选地址。详细行号和结论边界见 `q10-external-power-no-battery.analysis.json`。先保持原电源、线材、串口接法一致，恢复原电池做对照；无电池供电问题与 6.12 设备树验证分开处理。

### 原电池加短暂 USB-C 触发启动

用户补充无电池试验使用原 USB-C 输入口，观察到输入电流不到 0.2 A；这不是适配器额定电流，不能单独证明电源供电能力不足。随后装回原电池，单独电池未触发开机，短暂接入 USB-C 数秒再拔除后，用户报告能够开机。

新文件归档为 `evidence/serial/20261211/q10-battery-usbc-trigger.log`（原名“Q10-仅电池启动.log”，实际步骤应按用户描述理解），12,693 B、231 行，SHA-256 `5fe1d64e01e36f300b4fcb2207dc69724def8d445b3d5a91ac4493b3086b5792`。仅一轮 Preloader，随后 ATF 明确记录 `pc=0x40080000, r0=0x42f00000`，最后为 `root@Cat_Q10:/#`。这独立复核了首次成功日志中的候选 FDT 地址；仍没有从该地址直接读取 FDT。

这份日志确证进入 shell，但没有标注 USB-C 拔除时刻，也没有长期电池运行记录，不能据此认定纯电池冷启动已验证或查明 PMIC/按键故障。`BOOT_REASON: 1` 暂不解码为具体启动源。MAC 读取失败路径本次清晰为 `/mnt/vendor/nvcfg/mac0` 和 `/mnt/vendor/nvcfg/mac1`，需要结合挂载和网络配置核对。下一步从该 root shell 采集版本、命令行、uptime 和 dmesg，填补早期内核日志缺口。

### 同日串口 dmesg 已取得

`evidence/serial/20261211/q10-postboot-console-dmesg.log` 归档用户的“Q10-启动后内核信息.log”，712,921 B、8,566 行，SHA-256 `dc5f5a84f8bac273f9bcf87c41f191caa4f15d812527afc0c1410939f63c572d`。第 819 行执行 dmesg，第 820 行起出现时间 0 的内核启动输出，因此此前“尚未取得早期内核输出”的缺口在这份导出中得到补充；文本仍有损坏、并与实时 printk 交错，不能用于替换完整二进制 FDT 或直接接受异常数值。

日志包含 NAND 初始化（第 2726 行报告 47 个 PMT 分区，与先前 /proc/mtd 的数量差异待核对）、UBIFS rootfs_data 挂载及 recovery completed、多个 UBI attach。可读的 PEB/LEB/最小 I/O/VID/data 参数与原有 262144/253952/4096/4096/8192 字节基线相符，不据此改变分区或 ECC 设置。`uname`、`cat /proc/cmdline` 的部分尝试混入 `xterm-256color` 并报错，不能一概认为命令都执行成功。建议先临时设置 `echo 0 > /proc/sys/kernel/printk`，减少常规内核控制台刷屏，再补采短命令；不清空 dmesg、不持久化设置。详细证据见同名 `.analysis.json`。

### 同日通过 SSH 取得干净基线

网络恢复后完成只读采集，路径 `evidence/ssh-followup/20261211-203044/`。完整 dmesg 1,178,120 B、13,525 行，从内核时间 0 开始；同时保存了 cmdline、MTD、iomem、运行中 FDT、MTD ECC/sysfs、UART、挂载和电源状态。10 份采集文件完成哈希核对，87 项一致性检查通过。可选的 `stty -F /dev/ttyS0 -a` 查询返回命令不存在（127），没有安装工具或修改串口速度。

- 46 个注册 MTD 分区与之前 SSH 记录完全一致；干净 dmesg 亦报告 47 个解析项。官方 scatter 尾项保留 pmt 和 SDK 全局跳过尾项代码可解释二者差异，详见 `NAND-AND-WIFI.md`；不是本轮改动了分区。
- 运行中 FDT 仍为 675 个节点，唯一属性差异是 `/chosen/bootargs` 内 `bootprof.lk_t=7786` 变为 `7789`；硬件节点和 reservation map 均未变化。
- NAND ID 为 `ad a3 81 16 20 02`，MTD 上报 ECC 12 bit/512 B；BBT 位于 `0x3ffc0000`、`0x3ff80000`。SDK 的 ID 前缀及 OOB 导出逻辑已找到匹配，未写闪存验证。
- 当前 printk 为 `0 4 1 7`，运行中 `mtk_printk_ctrl.disable_uart` 为 0，尽管 cmdline 原值为 1；不能仅凭启动参数推断当前打印开关。串口文本损坏与 SSH 干净数据有明确差别，后续精确地址以 SSH/二进制证据为准。
- 电源驱动这次快照报告 `Charging`、RT9467，不能用这份快照证明之前拔 USB-C 的时刻或纯电池持续运行；厂商导出的 capacity 值也未解码为百分比。

本次未重启、加载模块或改写 CPE 参数。当前诊断内核和候选 DTS 未改动，NAND 仍禁用；6.12 实机启动、LK 候选树修补及恢复路径仍未验证。

## 重编译与复验

Ubuntu 工作区：`/home/ma/q10-kernel612`。本轮额外安装 AArch64 libc 开发文件、qemu-user、qemu-system-arm；未更改 root 登录设置。

BusyBox 源码从官方站点获取，SHA-256 与官方 `.sha256` 文件一致：

```text
3311dff32e746499f4df0d5df04d7eb396382d7e108bb9250e7b519b837043a4
```

```sh
cd /home/ma/q10-kernel612
JOBS=8 bash scripts/build_ramdiag.sh > build-ramdiag.log 2>&1
python3 scripts/test_ramdiag_qemu.py
python3 scripts/test_ramdiag_qemu.py --placement-probe
```

构建在独立 `build/ramdiag/` 中进行，首轮 `out/Image` 和首轮配置保留。所有本轮输出在 `out/ramdiag/`。`build-ramdiag.log` 保留一条 BusyBox 上游宿主工具 `applets/usage.c` 忽略 `write()` 返回值的编译警告；内核编译没有发现 warning/error，该警告没有被静默屏蔽。

Windows 本地复核：

```powershell
python q10-kernel612/scripts/verify_ramdiag.py
python q10-kernel612/scripts/audit_boot_chain.py
python q10-kernel612/scripts/audit_debug_access.py
```

参考：[固定版本 ARM64 启动约定](https://github.com/torvalds/linux/blob/v6.12/Documentation/arch/arm64/booting.rst)、[initramfs 文档](https://docs.kernel.org/filesystems/ramfs-rootfs-initramfs.html)、[BusyBox 官方源码](https://busybox.net/downloads/busybox-1.37.0.tar.bz2)。
