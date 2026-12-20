# 早期开发备忘

这里记录的是 BASE1 到 PRODUCT12B 期间的问题和试验结果。要了解现在的硬件支持情况，请看 [Lab25 进展](docs/LAB25.md)。

开发基线：Q10-BASE1-20261213；固定闪存布局 compal-cat-q10-nand-v1。
依据：用户确认 REPART3 启动成功；USB SSH 确认 UBIFS rw、44 个分区，A/B boot 哈希均为 c17efe9f...。

以下为用户要求，仍需逐步实现；底包不宣称已经完成这些功能。

1. 优先恢复 5GHz AP。实机 uap0 存在但没有工作频道/SSID；2.4GHz muap0 在频道 1 / HT20。检查 COUNTRY_UPDATE、regulatory.db 早期加载及 hostapd 状态，不依靠重置分区解决。
2. LuCI 原生无线页显示两块无线设备，支持开关、SSID、密码和切换频道；沿用实际地区 CN。把现有手工 hostapd 启动流程接入统一配置和状态管理。
3. 中文完整集成，默认 zh_cn；设备名称显示 COMPAL CAT Q10；时区 Asia/Shanghai，系统时区值 CST-8；配置 NTP。当前设置中的 zh_cn 不等于已完整安装翻译资源。
4. 集成 Design、Argon 主题，确认配套资源、语言及 LuCI 版本兼容；主题可正常切换。
5. 显示实际 CPU 频率。目前 /sys/devices/system/cpu/cpufreq 不存在，需要补真实数据源或驱动；不能把猜测/固定值当成当前频率。
6. 集成 Passwall、OpenClash 及实际所需依赖。先核对当前 OpenWrt 包格式、aarch64 架构、内核 ABI、软件源，再处理 TUN/TProxy、nftables、DNS、运行库、核心程序和 LuCI 管理。维护升级和开机启动。
7. 基带管理页显示 SIM、注册状态、运营商、制式、信号、连接/IP/DNS 等；提供 APN 保存/应用、重拨、真实 AT 通道。当前 RAM 服务只有 cbnet 路径，需改为安全的参数化配置。
8. 网络接口页正确显示无线和蜂窝接口、状态与流量；与 netifd/ubus 集成。
9. 修复 IPv6：基带获取地址/路由、WAN6、DNS、LAN RA/DHCPv6/PD、防火墙及 LuCI 状态，区分内核支持与实际联网成功。
10. 持久化完善：跨重启配置、服务重连、升级保配置及新增坏块持久标记。逐项验证实际功能，不做重复的大量形式检查。

约束：后续常规开发保持 44 分区的名称、索引、起始地址与大小不变；rootfs_a 固定 mtd43 / 0x22080000 / 0x1de00000。PMT 与 NAND 尾部 BBT 维持现有范围。本机私有校准与身份数据不得当作通用发布数据。

11. 集成 WireGuard 内核、wireguard-tools、LuCI 协议及中文；随新内核提供真实依赖。未提供对端时不创建启用的隧道。


2026-12-13 PRODUCT1 集成进展（不改变 v1 布局）：
- 实机 5GHz 恢复 149/80 MHz；开机监管数据库及原生 netifd 无线配置已写入新包。
- 中文、时区、模型名称、Design/Argon、CPU PLL 只读数据源已集成。
- APN/重拨/AT/状态页面和原生 cellular/cellular6 协议已集成，待新包首次上板。
- Passwall/Xray、OpenClash/Mihomo、WireGuard、EasyTier、frpc/frps 均已加入，服务默认关闭；ARM64 程序检查通过。
- 实机广电公网 IPv6 已验证：原临时蜂窝区缺少控制报文规则；修复后收到公网 /64/默认路由，Cloudflare IPv6 ping 3/3。新固件原生 DHCPv6 和 LAN 公网 IPv6 仍待上板。
- 状态页已过滤 /tmp/q10-cell 内部绑定挂载，不改实际分区。
- 新内核签名包构建检查通过不等于本次新内核上板通过。新增坏块持久标记、保配置 sysupgrade 仍为后续工作，不使用未经适配的普通 sysupgrade 镜像。

2026-12-13 FIX1：修正 kmodloader 目录遗漏、监管数据库/签名混配及新版 netifd 停进程协议差异；移除 ASU 弹窗和入口。实机重启已验证 USB、双频 AP、蜂窝 IPv4/IPv6 自动上线；LAN 获得公网 /64 分配。WireGuard/TUN 创建通过；信道往返重载通过。修正后状态见 evidence/product1/fix1-post-reboot.txt。仍待 LAN 客户端端到端 IPv6、新增坏块标记和定制 sysupgrade。

2026-12-13 FIX2：修正桥接内核缺项 BRIDGE_VLAN_FILTERING，避免 vlan_filtering=0 返回 EOPNOTSUPP。此前 netifd 的 up 状态并不代表真实桥存在/UP，不能再据此宣称 Wi-Fi 客户端可用。当前设备临时双独立接口模式，用户确认两热点均可用 WPA2 密码连接及上网，hostapd 握手完成/DHCPACK 日志已存证。FIX2 正式单桥配置已完成内核实运行的 QEMU bridge 属性创建验证；新桥接模式还待首次上板手机验证。目标 sleep 只支持整数，退出等待已修正。


2026-12-13 UI1：实机已运行 FIX2 内核，br-lan 实际 UP、同时持有 78.1/79.1 地址；双频新名称 CAT-Q10-5G / CAT-Q10-2.4G 已读回。概览主机名 CAT Q10（DNS 主机名 CAT-Q10），型号 COMPAL CAT Q10，处理器 MediaTek MT6890 / Cortex-A55 ×4。无 cpufreq 当前频率，按用户要求省略，不用 PLL 冒充。
- 新增 q10-radio.lua、q10-radio-status 异步缓存、q10 RPC cpu/radio/presets、概览蜂窝块及服务→AT 工具（25 条 FG360/MTK 查询）。Chrome 实际渲染及 AT+COPS? 返回 OK 已验证。
- 实际当前中国广电 NR SA / n41 PCI783 / ARFCN504990 / 2524.95 MHz。RSRP/RSRQ 来自 ECSQ，SINR 使用 CESQ 量化值并标 ≈。
- 用户给出的 79+41（783+1005）仅为格式示例。CA 解码器已用明确 PCC/SCC 样例验证；本机原生固件的 GTCAINFO/GTCCINFO 返回 CME ERROR，ECAINFO 缺少 SCC 标识，当前不能宣称完整 CA 已实机支持。ECELL 的后续行是邻区，绝不能拿来拼聚合频段。cricli get_cell_info/signal_ext 会客户端崩溃，不继续循环探测。
- UI1 发布使用相同 FIX2 签名 boot，新的根镜像；固定 44 分区 v1 不变。脚本 scripts/build_ui1_root.sh / verify_ui1.py / package_ui1.py，目录 C:/q10-openwrt-ui1-20261213。当前 UI 源码已在线更新；新归档 UBI 尚未刷入。证据 evidence/product1/ui1-live-final.txt 与 ui1-browser-check.json。


2026-12-13 PRODUCT2：固定 v1 的 44 分区不变。新 ABI 6.12.118-q10-openwrt-product2。scripts/build_product2_kernel.sh → build_product2_image.sh，签名 out/product2-signed/boot-q10-product2-signed.img（fe4b78f19eb0dce2d67a77ec5d3f1cece42c793199b8cfd631f39a9f0c96b8de）。完整包 C:/q10-openwrt-product2-20261213，脚本 package_product2.py。新内核/传感器/无线速率驱动尚待首次上板。
- 当前 product1 实机已部署 UI2：四项 RSSI/RSRP/RSRQ/SINR 进度条、移除蜂窝块链接、QCI/5QI+AMBR 同行、服务/APN 四大运营商可手填、频段复选框+邻区按钮、CPU 温度及电池块接口。CPU/电池真实驱动需新内核。
- 已从 ROM_0 rootfs_a 的 UBI volume1 rootfs_data 提取旧增强功能。参考 reference/rom0-features（q10lockctl、modemstat、cellctl.htm、16_battery.js）。不是只有 volume0 的只读 squashfs。
- 原生 AT+EDMFAPP=6,4 确实能读 CA，当前 PCC41/783/504990，SCC79/530/721824；state1配置未激活、state2活动。空闲时可能返回255、0、0，不能从邻区推断。旧 FG360 GTCAINFO 不支持并不等于无原生 CA 接口。
- 5G QoS AT+C5GQOSRDP=1 曾实读 5QI9 DL1024000/UL102400 kbps；重拨后 may return empty ids/CME0，必须显示未报告，不能缓存旧值冒充新连接。按 =? 当前 CID / native data-call CID 查询。
- q10-control.lua 采用 EPBSEH / EMMCHLCK，已实测同频段写入并回读、恢复，以及当前 NR 11/504990/783 锁定读回 1,11,41,504990,783,0，解锁回0。更改会使原 PDP 消失，必须经 q10-control-redial 自动 ifdown/ifup；已恢复 IPv4/IPv6公网 ping。
- Lua5.1 tonumber(hex,16) 对 >0x7fffffff 会饱和 FFFFFFFF；用4位 nibble 编解码32bit分段，不能整词转数值。CPE无 stat 命令，radio cache 用 nixio.fs.stat。
- LuCI E 的 disabled:false 仍产生禁用属性；按钮创建后赋 DOM .disabled=false。用户指出后已修复，浏览器确认邻区按钮 enabled。
- TUN 原内核 CONFIG_TUN=y；/proc/misc 200 tun，/dev/net/tun 10:200，ip tuntap 创建/删除成功。/proc/devices 没独立 tun 正常。
- NXP patch：AP cfg80211 get/dump 原无速率。port/product2/q10_nxp_station.h 读固件 peer TX 0x0285，RX 从该站点最后 RxPD 保存；sta_stats 扩展的 mlan_decl.h 必须同步 mlan 与 mlinux 两份。新驱动仅编译，需新内核物理验证。
- 新增 I2C_MT65XX compal MT6890 v2/36bit profile，stock I2C4地址/IRQ/时钟；LVTS v5/校准来自 LK devinfo；RT9467 ADC 遥测不改充电策略或保护。PVT stock跳过BQ27426，未虚构该计量计。电池 NTC 原备份存在开路记录，无有效数据必须显示未知，禁止把 RT9467 结温当电池温度。
- 新包常规 Download Only，只 boot_a/boot_b/rootfs_a 配套；不重分区不格式化，rootfs 会重置配置。用户催快速出包，不扩大重复测试。当前实机仍 product1，勿称新驱动已实机修复。


2026-12-13 PRODUCT2 FIX1：用户 V7 日志确认 Product2 已成功挂载 UBIFS；USB/Wi-Fi 失败不是模块目录，而是 /usr/sbin/q10-usb-up、q10-wifi-probe 及全部 q10-modem-* 的 uname case 仍匹配 *-q10-openwrt-product1。prepare_product1_root.py 之前只替换完整 release 字符串，漏掉了通配 suffix。现统一将 -q10-openwrt-(store1|product数字) 替换为 mods/kernelrelease 的 suffix，并在 verify_product2.py 用目标 ARM64 BusyBox 实际执行所有入口 case 模式（不执行硬件分支）。FIX1 只改 root，复用 Product2 signed boot；C:/q10-openwrt-product2-fix1-20261213/flash-fix-rootfs.xml 为 Download Only 仅 rootfs_a；标准3项update/44项full也保留。配置会重置。V7 还证实 LVTS 已读到本机校准并初始化，但 cpu_little0 无 trips 导致 id1 zone 不注册；RT9467 I2C probe -110 尚未解决。这两项不能宣称实机已完成。修复包USB/Wi-Fi上板恢复仍需读回日志验证。


2026-12-13 SDK3（进行中）：完整 SDK 已复制并 SHA256 匹配，Linux $HOME/fg360-sdk-decrypted.tar.gz（4390438251 bytes；a33469b870462492e52cc5dbbb6916fb2c837c329c381f0860b61649d045467b）。SDK 源码按需提取 $HOME/fg360-sdk-reference；MIPC API $HOME/fg360-mipc，主机 reference/sdk-mipc。
- IMS：原 --ims_set_config 3 仅注册短信能力 CIREG 2,1,4，第一次呼叫 CEER63 CM_SER_UNAVAILABLE、用户未收到。AT+EIMSCFG=1,0,0,0,1,1 后稳定 CIREG 2,1,5，第二次用户确认来电并接听。未抓到活动通话中的 RAT，不宣称 VoNR。所有测试呼叫已结束。
- 用户明确授权向其号码发送短信，测试 MIPC SMS_SEND_REQ 0x605 二进制 PDU 返回0/MR23，用户确认中文收到；用户回复已解码，内容正确。SMS 号码不写此文档；原对话中已授权的尾号1757。
- 本次镜像必须集成服务→短信收发：q10-sms.lua（UCS2发送、GSM7/UCS2接收、16/8bit长短信合并、发送记录50条）、q10-sms.js、ubus ACL，q10-ims-up 在每次 PDP 成功后恢复 IMS。C helper port/sdk3，Compal库校验 /proc/PID/cmdline，需 chroot /bin/sh -c exec -a /usr/bin/mipc_wan_cli；不能直接执行不同名称的 helper。q10-ims-profile auto 从 SIM 内部读 MCC/MNC，修复原厂 snprintf 漏一位（46015→4601）且不输出 IMSI。
- 右上角四个描边按钮：RAT+信号格+RSRP / IMS注册语音或短信能力 / 短信入口 / 电池图标和估算电量。Argon/Design footer 加载 q10-phone-header。IAB 实测 Argon 1280px 显示正常，边框solid，最右1135px未溢出，收件箱用户回复可见、发送按钮enabled，无控制台error。线上已持久化这些文件，尚未生成最终完整包。证据 evidence/sdk3/ims-sms-ui-live.json。
- I2C：q10_i2c_sdk.ko 基于6.12驱动补 SDK v2 MCU_INTR(+0x40=1，每次START前)及APDMA sync；配合 q10_impe_clock.ko 持有11c46e00 bit4 IMPE门，实机曾读 RT9467 rev94，VBAT4.08–4.10V、VBUS4.775V、IBUS0.55A。移除 IMPE 模块后 I/O 超时，重载/重绑未恢复，必须新启动再确认；已将 IMPE 模块持久化并置于 I2C绑定前。不要再在活动ADC采样时卸载该时钟。不得声称冷启动已通过。电池 NTC 仍无有效读数；旧 battery_temp DT 指向 richtek,rt9467-thermal，不能将充电芯片结温冒充电芯NTC。q10_power.c 已改成无VBUS也读取VBAT。
- USB3：新增 port/mt6890-q10-product2-sdk3.dts，U3 PHY11e30700，0x9c校准分片 intr bits8:5、rx0:4、tx4:4，maxsuper-speed、u3p-dis-msk0、u2/u3 phys；gadget bcdUSB0300/max_speed super-speed。用户确认线和电脑接口均USB3。mtu3.ko 增加 q10_usb2=1 恢复参数，q10-usb-up-sdk3 无UDC时自动以USB2重试。ABI保持6.12.118-q10-openwrt-product2，Image未改，仅DTB与根/模块更新。
- 当前准备好 C:/q10-sdk3-usb3-trial-20261213/flash-boot-a.xml（SPFT Download Only，仅boot_a，禁止格式化/不刷rootfs）。boot SHA b84bfc24feb9776e313fff4e407fc293157ac44201dd63255dda4de5f7c5ae87；这是USB3硬件验证启动镜像，不是已完成正式包。当前boot_a flags0只读，已通过异步问题要求用户SPFT写入并记录TTL，等待其启动恢复回复。新root准备在VM out/sdk3-root/root，UBI out/sdk3-kernel/rootfs.ubi；主机 out/sdk3-kernel/rootfs-sdk3.ubi 是前一次未含IMPE的旧拷贝，必须重新下载最新UBI后才能正式打包！正式包必须在 USB3 和冷启动电池验证后生成，用户明确要求先修这两项再出包。
- scripts/prepare_sdk3_root.py、prepare_sdk3_i2c.py、prepare_sdk3_usb.py、package_sdk3_usb_trial.py。完整底包保持layouts/compal-cat-q10-nand-v1.json44分区所有地址不变，最终发布另建目录，不覆盖原包。未调用 subagent。

SDK3 补充：最新完整UBI已重新下载至主机 out/sdk3-kernel/rootfs-sdk3-final.ubi，SHA256 0349fbd0e3f1043ec59d2ac4c87a5cbbf2863a552785fb0dfd4bc749299cb555（包含IMPE时钟自启动）。scripts/package_sdk3.py 已准备，读取 evidence/sdk3/postboot.json，要求真实USB SuperSpeed和电池可用后才生成 C:/q10-openwrt-sdk3-20261213 全44分区及3项常规更新包；当前尚无postboot证据，未执行正式打包。异步问题仍等用户刷启动镜像回复，无运行中的复制/构建会话。

2026-12-14 SDK3 恢复进展（覆盖以上待确认状态）：
- 用户已刷 USB3 trial boot，Image/ABI 不变。USB3 UDC 存在但不枚举、RxDetect；不能把 UDC 存在视为成功。原厂 TPHY 调谐保留、GPIO92..95 Type-C 数据开关两种方向以及只读 VUSB 电源状态已检查，仍未解决 SuperSpeed。
- 已实际恢复 USB2 RNDIS，Windows 以太网14 Up，SSH 192.168.77.1 成功，UDC configured/high-speed。live /etc/q10/usb2-recovery 保留 USB2 模式。COM37 是 MobaXterm 正在记录，不抢占或关闭。
- q10-usb-up-sdk3 新增主机枚举超时检测：15秒仍未 configured，则解绑 gadget、重载 mtu3 q10_usb2=1、恢复 bcdUSB0200/high-speed 并重绑。已部署；当前 USB2 路径和 shell 语法通过。USB3→USB2 超时分支尚未用本次新脚本完整触发，手动同等恢复顺序已实机通过。
- 基带启动阻断原因为替换 q10_power/mtu3 模块后 SHA256SUMS 未同步。live manifest 已修正；prepare_sdk3_root 在模块覆盖完成后生成 manifest，VM candidate 的21个模块通过校验，live17个模块通过。恢复后 md1:4、注册 HOME、IPv4拨号 result0；正常重启曾验证自动完成。
- 电池冷启动/重启已实测 RT9467：VBAT4.08–4.10V、VBUS4.775–4.80V、IBUS0.55A。保持 IMPE 时钟和 SDK I2C 驱动，不在采样时卸载。电芯 NTC 仍无有效数据，充电芯片结温28℃不能当电池温度。
- q10cell 将 IMS 能力恢复移到数据激活前，避免异步更改影响 PDP。q10-ims-up 当前只恢复功能，不再自动写 IMS APN profile。诊断创建的 IMS profile ID1 已删除，原生查询 profile count0；当前 IMS 未注册，不能沿用早先成功来电状态宣称当前注册成功。
- 当前 cellular IPv4 UP，但公网 ICMP/TCP 不通、没有公网 IPv6；运营商 DNS 有真实请求和返回。关闭 IMS 的对比仍不通；直接 SDK DATA_ACT_CALL_REQ 的 q10-data 诊断也取得相同 IPv4-only 结果，已清理诊断 PDP 并恢复 native netifd cellular。不要把接口 UP 当公网可用，不要默认责怪 SIM/套餐。已询问用户 SIM/套餐是否变更。
- 主机及 VM 源码已同步（含曾遗漏的 port/usb1/q10-usb-config）。新候选 out/sdk3-kernel/rootfs-candidate-20261214.ubi，SHA b99e9f122065a1cf08733ad8eb19609df0cd52c6f95bf0a24ef178851b32f100。仅准备候选，未刷入，也未生成最终发布包。以上旧 rootfs-sdk3-final.ubi 现已过期；package_sdk3.py 仍是旧路径/哈希且受 SuperSpeed proof guard，必须修好 USB3后更新再运行。不得覆盖历史发布目录。
- 当前证据 evidence/sdk3/recovery-20261214.txt；设备上的 /tmp/q10/data-path-packets.txt 含抓包，可区分真实回包与发包。未再拨电话或发送短信。

2026-12-14 继续工作：用户指出基础功能未修好不能结束，并明确“暂停 IMS，优先网络和 USB”。保持任务进行，未交付完成版。
- 公网故障发现运营商直接证据：只筛查 10099/10086/10010/10001 的账户/网络通知，SIM 中广电短信 12-13 22:47 提示欠费0.10元及主叫停机。已告知用户并询问是否已充值，充值由用户自行处理；不要代缴或替用户承诺网络已恢复。短信诊断脚本 scripts/q10_carrier_notice.lua 不打印其他个人短信、不发送。
- 已排查：IPv4 DNS 有真实回包；发出 TCP SYN 的 IP/TCP 校验和均正确。LTE 与 NR 均不通公网，已恢复 RAT21。SDK DATA_GET_CONFIG 为 mobile1/roaming0/domestic0/international0；启用国内漫游对比无效，已恢复0。DATA_GET_PACKET_FILTER CID0/1/2 的 count 都0。SDK --prefer/--fresh 激活仍返回同一个 IPv4 CID1；当前 netifd cellular 正常维护该上下文。诊断 q10-data 只在 RAM chroot /usr/bin，不作为最终拨号方案。
- 本机实际 Type-C：原厂完整启动日志明确 SGM7220 I2C4:0x47，ORIENT 为 GPIO18（CC2高/CC1低）。之前检查 GPIO92..95 的 PTN/FUSB 是通用 DT 中另一组器件，不能替代本机 GPIO18。新增 port/sdk3/q10_sgm7220.c，验证芯片8字节ID，寄存器只读，每秒同步 GPIO18，不改电流广告/充电。实机插头翻转 CC1/status90/level0→CC2/statusb0/level1 通过。模块已持久化 /lib/q10，manifest/link 已更新；q10-hardware 将 USB 放在 SDK I2C及方向驱动之后，首次重启也读到CC2。prepare_sdk3_root.py 同步该顺序。
- USB3 方向修正后仍 RxDetect。按 SDK 补齐 USB2共享PLL及原厂 init/power函数的完整 PHY 试验也未改善，卸载后影响 USB2枚举；已经回退旧 /lib/q10/q10_tphy_sdk.ko 并正常 reboot 清理寄存器。该试验仅 RAM /tmp/q10_tphy_sdk-full.ko，未覆盖发布模块。prepare_sdk3_tphy.py 的完整 USB2序列现在必须 --full-usb2-trial 才启用，默认仍原保守版本。没有把试验版作为修复发布。
- 当前 USB 状态必须重新核验：重启后 UDC high-speed/addressed，Windows没有 RNDIS网卡，不能沿用早前configured宣称当前已恢复。SSH 通过 Wi-Fi 192.168.78.1 可用，CAT-Q10-5G 正常连接。root/password。当前gadget临时serial Q10-SDK3、bcdDevice0101用于排除缓存，原值已存 /etc/q10/usb-{serial,bcd}-before-cache-fix；源脚本仍原值。
- Windows Q10 所在物理 USB端口4挂 VMware USB Device，VID0E0F/PID0001（registry Service vmusb，class0059，Port0004.Hub0001）；端口17另有重置失败（class0035）。VMX日志明确这条物理path1/0/3的Q10曾在VMware代理/真实1D6B0104间转换。VMUSBArbService 已停止（原为运行/自动），Ubuntu构建 VM 已正常 soft stop，磁盘文件已保存；不要忘记后续恢复构建VM和原服务状态。Ubuntu内此前lsusb没有Q10。VMware GUI只检查菜单，没有连接弹窗；已恢复最小化。没有触碰 COM37/MobaXterm。
- Windows pnputil重启端口4的代理长时间挂起，已取消该进程；只读Get-PnpDeviceProperty全属性查询也挂起，已取消。没有未完成的PnP命令。scripts/windows_usb_ports.py 用Windows SDK IOCTL只读检查hub（2秒超时），physical root hub index0=4&163cf0f；port4缓存描述符VID/PID0，statusConnected，port17 FailedEnumeration。对经registry/VM日志核实Q10端口4的一次CYCLE_PORT返回433（无此设备）。没有重置整个USB控制器/其他端口，没有移除驱动包，没有重启Windows。已异步请用户再拔插一次以释放旧代理，尚等回复。
- 原厂已留证据 evidence/live/boot-log.txt：max_speed super-speed 后实际 high-speed config #1，不能据此证明这台原厂已经实测SuperSpeed，也不能反向断言PCB不支持。SDK/root完整包仍不能宣称USB3已修好。
- 新候选 b99e9f12… 是此次 SGM 模块和启动顺序之前的产物，再次过期；未刷入。待基础功能完成再重新生成，不覆盖历史包。当前源码/VM同步尚有未同步的最新SGM/rootprepare/IMS脚本变更，VM现已关闭，勿误用旧候选。

2026-12-15 USB3 根因（对话重建后继续）：
- 主线 phy-mtk-tphy 每个 PHY 实例用 clk_bulk_get_optional 取两个时钟："ref" + "da_ref"（analog）。我们的 usb3-phy@11e30700 只有 ref=<&clk26m>，缺 da_ref；原厂 tphy 用 u3phya_ref=clk26m。U3 PHY analog 参考时钟从未使能 -> SS 训练永远停在 RxDetect（ltssm 0x1、opstate 0x0，device not attached；主机侧看到 SS 终端电阻后按 USB3 规范不回退 HS）。
- 实机试验（不刷机，在线 reload mtu3）：q10_usb_switch.ko 手工 insmod 后 GPIO92-95 被配置（对比 LK 默认引脚值确实变了）；SS 模式 + gadget super-speed 仍 not attached 20s；gadget 只声称 USB2（bcdUSB 0x200）时 2 秒 HS 枚举成功。U3 电源状态位正常、clk26m 已使能、efuse 校准值 intr16/rx8/tx8 已写入。
- 已修：DTB 在 usb3-phy@11e30700 节点补 clocks=<clk26m,clk26m>、clock-names="ref","da_ref"（out/sdk3-kernel/mt6890-q10-usb3fix-daref.dtb，只改这两属性）。pack_repartition_boot.py 重签 -> out/sdk3-usb3fix-daref/ boot sha256 2ab02f9a37c9c1542ebffc5ad1c01e904465f019e8af5752d9857539cc86c8ed（kernel Image 未变）。scripts/package_product6_bootfix.py -> C:/q10-openwrt-product6-bootfix-20261215/flash-bootonly.xml（只 boot_a+boot_b）。commit ab82d72。
- q10_usb_switch.ko 开机自动加载：port/product1/q10-usb-up-sdk3 在 q10_usb_guard 之后 insmod /lib/q10/q10_usb_switch.ko；已在线推送设备 /usr/sbin/q10-usb-up（rootfs 持久化），/lib/q10/q10_usb_switch.ko 及 SHA256SUMS 已含它；prepare_sdk3_root.py 两处模块清单补上 q10_usb_switch.ko。commit 39fc0ea。
- 状态：等待用户刷 PRODUCT6 boot-only 包后读 current_speed 与 dmesg。若仍 high-speed 则 da_ref 之外还有 U3 PHY/PLL 问题待查。

2026-12-15 PRODUCT7: da_ref 实测生效（运行 DT clock-names=ref da_ref，clk26m 出现 da_ref 消费者）但 SS 仍失败（开机 CC1、orientation=1 正确、q10_usb_switch 已自动加载）。新线索：主线 phy_parse_property 只有 mediatek,force-mode 才让 u3_phy_instance_init 执行「强制 USB 模式 + PHY 复位重上电」（驱动注释：默认 PCIe RC 模式）。已在 DTB usb3-phy@11e30700 节点补 mediatek,force-mode（保留 da_ref），boot sha256 913e317ccfd7341db3d1691c8501d7fabe2c8fa821c04648f72b4529920fe767，out/sdk3-usb3fix-forcemode；package_product7_bootfix.py -> C:/q10-openwrt-product7-bootfix-20261215（只 boot_a/boot_b）。commit 4bd9840。待用户刷入验证；user 换过线缆仍 USB2。

2026-12-15 PRODUCT7 实测仍失败（22.09s super-speed pullup → 37.16s 回退 high-speed）。后续（对话重建后继续）：
- 发现 VM 可用（Q10_BUILD_PASSWORD 环境变量可跑 build_host.py；凭据不写入仓库）。在 VM 上试了 no-op tphy：把生成源 port/sdk3/q10_tphy_sdk.c 的 u3_phy_instance_init 调用注释（35552 字节，sha c66810ef…34e706），在线重载 tphy+mtu3（gadget 先设 0x0300/super-speed）→ 仍 20 秒 not attached/ltssm 1/opstate 0。无改善。备份在 VM /tmp/q10_tphy_sdk_clean.{c,ko}。
- 用自写 q10_usbdump.ko（VM 上编译，6032 字节；ioremap 0x11e30700 0x900）实机 dump U3 PHY：TOP1=0x4b000003（PHY_MODE=1 FORCE=1）、IMPCAL0/1=0x88020805（force=1 tx=8 rx=8）、RSV=0x1000（auto_load_dis=1）、LFPS1=0x00340150（FWAKE 0x34）、RXDET1/2 字段 0x10、CDR1/PHYA/XTALCTL3 均主线值 → 主线 PHY 初始化+force-mode+校准确已生效。
- 注意：da_ref 是 clk26m（fixed-clock，常开无门控）→ 加 da_ref 只是 clk 记账，物理上 26M 一直在；不是真正根因。
- 主机侧（Windows）证据：Kernel-PnP/Configuration 日志在 01:40-02:25 所有 SS 尝试期间没有任何 400/410/430 事件；旧「未知 USB 设备(端口重置失败)」幽灵 LastArrival=12/14 08:48:19（昨天旧实验，非本轮）。02:16:02 换线/重启时见到 VID_0E8D&PID_2000（MediaTek Preloader，正常启动瞬态）+ VMware Vid_0E0F 代理。→ 本轮主机从未看到 SS 设备存在。
- 设备已恢复 /lib/q10/q10_tphy_sdk.ko 为干净版 6a9398c1…（SHA256SUMS 重建）；当前运行内存仍是 noop 版，重启后加载干净版。当前 UDC configured/high-speed。
- 下一步建议：验证旧固件(4.19 op-gaibanbao/原厂)当前是否仍能 USB3（确认硬件/线缆/主机口）；或找 MT6890 专用 PHY/PLL 初始化差异。
2026-12-15 03:00：用户刷回旧 OP（192.168.2.1 root/password，4.19.205）实测 USB3 正常：UDC state=configured current_speed=super-speed；dmesg 有 USB3_EN=1、LINK[1]、LTSSM[20]。=> 硬件/线缆/口 OK。旧固件 SSH 需旧 ssh-rsa host key（paramiko monkeypatch _preferred_keys/_key_info/_verify_key）。
旧固件工作态对比（evidence/sdk3/oldop-working-usb-regs.txt）: link-state opstate 0x0 ltssm 0xd；DEVICE_CONF 0x29040004；LTSSM_INTR 0xd2c1；COMMON_USB_INTR_ENABLE 0x207；PW_CTRL1 0；U3_CTRL_0P 0x88（含 BIT7 DUAL_MODE）；U2_CTRL_0P 0x18c8（OTG_SEL/FORCE_IDDIG/RG_IDDIG）。我们 peripheral 模式: ltssm 1、DEVICE_CONF 0、LTSSM_INTR 0；U3_CTRL 0x8、U2_CTRL 0x48、PW_CTRL1 1、COMMON_USB_INTR_ENABLE 0x7。旧固件 CONFIG_DEVMEM/KPROBES 未开，无法 devmem/kprobe。
已编 IPPC 位试验模块 port/ippcbits/q10_ippcbits.ko（sha f9228ca2…，VM 上编译，写 U3_CTRL|=0x80、U2_CTRL|=0x1880）待用户切回 6.12 后做在线 reload 试验（需先刷 PRODUCT5 full + PRODUCT7 boot 恢复 6.12，然后重做 q10_usb_switch 的 rootfs 在线部署）。
2026-12-15 03:30 续：重启后回 USB2。trial9 组合位（IPPC U3|=0x80/U2|=0x1880 + 清 PW_CTRL1 bit0 + COMMON_USB_INTR_ENABLE|=0x200）→ 仍 ltssm 1 失败（注意 mtu3_intr_enable 会把 COMMON_USB_INTR_ENABLE 重写为 0x7；回退正常）。trial10：USBPHYACR2 (0x11e30308) 0x44→0x1844 设 vendor CLKREF_REV_PLL_POSDIV=1/FBKSEL=1 → 仍失败。trial8 的 -2 回退 bind 失败未复现（偶发）。
重要发现：我们 6.12 config: CONFIG_EXTCON is not set, CONFIG_USB_ROLE_SWITCH is not set, CONFIG_TYPEC is not set, CONFIG_USB_MTU3_HOST is not set, CONFIG_USB_MTU3_GADGET=y → mtu3 被强制 dr_mode=PERIPHERAL。旧固件 dmesg 4.39s: EXTCON USB GPIO vbus=1 id=1 → EXTCON_USB_HOST false → EXTCON_USB true → 4.69 mtu3 switch_port_to_device / mailbox VBUS_VALID / max_speed super-speed。旧固件 OS 是 OTG + extcon 路径。下一步候选：重编内核启用 EXTCON+EXTCON_USB_GPIO+DUAL_ROLE，DT 加 extcon_usb (linux,extcon-usb-gpio, id GPIO40, vbus GPIO42) + dr_mode otg；工作量较大需重编 Image。
2026-12-15 03:35 PRODUCT8：按旧固件 OTG+extcon 路线重编内核。VM config 改：EXTCON=y, EXTCON_USB_GPIO=y, USB_XHCI_HCD=y, USB_MTU3_DUAL_ROLE=y (unset GADGET/HOST), USB_ROLE_SWITCH=y（显式）。新 Image sha 8664f818… (16556040B，原1cbc8ec4…/16422920)；mtu3.ko 92064B sha 9e0f46a5…；xhci-mtk-hcd.ko 30784B sha d78e2bfc…。DTS：product2-sdk3.dts 加 extcon_usb 节点（linux,extcon-usb-gpio，id-gpio=<&pio 40 0>，vbus-gpio=<&pio 42 1>）+ q10_ssusb dr_mode="otg" + extcon=<&q10_extcon_usb>；保留 da_ref/force-mode。DTB 22385B sha e8abe832…（VM make mediatek/mt6890-q10-usb3fix.dtb，Makefile 补了 usb3fix dtb 条目）。QEMU placement probe（probe_product1_boot.py Q10_KERNEL_OUTPUT=out/usb3otg-kernel）passed，out/usb3otg-kernel/*。pack_repartition_boot → out/sdk3-usb3otg boot sha 0e09c3f4e12e01d85b42f426151b20cb6155c3bebafd9365bdd3243d78568bcd。package_product8_bootfix.py → C:/q10-openwrt-product8-bootfix-20261215。已 SSH 部署 /lib/q10/mtu3.ko(新) + xhci-mtk-hcd.ko + 重建 SHA256SUMS。注意：部署后必须刷 PRODUCT8 boot（旧 Image 没 USB_ROLE_SWITCH，装新 mtu3.ko 会失败）。
2026-12-15 03:41 PRODUCT8 完整 boot log（%USERPROFILE%\Downloads\PRODUCT-V8.log）：dr_mode3 OTG、extcon_usb probed（extcon0 USB=1 USB-HOST=0, consumer platform:11201000.usb）、xHCI platform device register success、PW_CTRL1=0、U2_CTRL=0x18c8；但 SS 仍 21.75s super-speed pullup→36.81s 回退 high-speed（u3p_dis_msk 1）。日志无新线索（mtk-tphy device link efuse 报错仍在，bootloader CMD:CAN-HIGHER-USB-SPEED 是 SP Flash DA 命令不支持，无关）。结论：OTG+extcon 路线也未能让 SS 起来；全部已试方向：主线init/force-mode/da_ref/noop/pureLK/IPPC OTG位/PW_CTRL1/INTR位/AUTO_LOAD_DIS/USBPHYACR2 CLKREF/OTG+extcon。建议用户切回旧固件。设备当前 PRODUCT8 + 回退 USB2 high-speed（/lib/q10/mtu3.ko 已是 dual-role 92064 版）。
2026-12-15 03:55 用户已切回旧固件（192.168.2.1，super-speed 正常）。趁旧固件在抓最后对比：旧 clk_summary USB 时钟与我们一致（ifrao_ssusb/ifrao_ssusb_xhci 124.8M 使能；usb20_192m_ck、usb20_pll_d2/d4 均 0 users 关闭）；mtu3 模块参数只有 max_isr/profile_interval/qmu_isr_*/total_isr_debug 等 debug 参数，无额外速度/PHY 参数；u3_phy sysfs 仅 loopback_test（未读，怕触发测试）。无新差异。USB3 6.12 问题最终未定位，用户已切回旧固件。
2026-12-15 04:17 trial11：回 6.12 后（重刷 PRODUCT5 rootfs → boot 里 mtu3.ko 是旧的 81760 gadget-only，PRODUCT8 内核 + OTG DT 下 probe 失败 error -19 couldn't get extcon device（旧模块没编 EXTCON，extcon stub 返回 -ENODEV）→ 无 UDC、无 gadget，但 WiFi br-lan 192.168.78.1 可达（host key 又变回 IAi1MRcpz…）。经 78.1 SSH 上传新 dual-role mtu3.ko 9e0f46a5 等，trial11：rmmod old mtu3 → insmod new (UDC OK) → rmmod q10_usb_switch → insmod q10_muxsleep (GPIO92/94/95 output low) → q10-usb-config 建 gadget 绑 UDC → SS 20s 仍 ltssm 1 失败（regs 同前）→ 回退 USB2 configured high-speed。pins after muxsleep: 92=0100001110, 93=0010001110, 94=0100001100, 95=0100001110 vs 旧固件 92=0100001110,93=1001001110,94=0100001110,95=0100001110（差 93 pinmux1→0、94 pullen1→0）。结论：mux sleep 态也无效，mux 不是原因。旧固件全量 dump 已存 evidence/sdk3/oldfw/（14 文件，含 config/clk/regulator/pinctrl/pmic/dmesg 等）。旧 config 有 MTK_USB_TYPEC=y/MTK_USB_TYPEC_U3_MUX=y/USB_CC_SGM7220=y/USB_CC_FUSB303=y；MTU3_MD_USB_EP0_CTRL not set；旧 gadget bcdUSB=0x0320 idVendor=0e8d idProduct=0x2028；旧 vusb=3000mV enabled。
2026-12-15 08:55 PRODUCT9（full-usb2-trial 试验包）：VM 恢复（IP 回 192.168.66.158；中途曾 78.210/77.210 均不通）。确认 6.12.118 xhci.h 已有 allow_single_roothub/xhci_get_usb3_hcd（虽 single-roothub 是 host 侧 bug 且我们 Q10 是 device，无关）。新试验：prepare_sdk3_tphy.py --full-usb2-trial 重新生成（SDK sdk-telephony 的 u2 init/power_on/off/exit/props_set 整套）→ tphy 37312B sha fb1f579f…（原 clean 37080 6a9398c1）。在 VM 用 ubireader 解包 C:\q10-tmp\product5-rootfs.ubi（sha cc2b1c40）→ out/p9-root/1541505599/rootfs，叠加：新 tphy、dual-role mtu3(9e0f46a5)、xhci-mtk-hcd(d78e2bfc)、q10_usb_switch(e3284f32)、q10-usb-up autoload(efd3869b)、SHA256SUMS 25 行 → mkfs.ubifs -U -F -r tree -m 4096 -e 253952 -c 1950 → ubinize -p 262144 -m 4096 -s 4096 -O 4096 → rootfs-p9.ubi 132644864B sha 5a874d9f…（解包回读校验通过）。package_product9.py → C:\q10-openwrt-product9-20261215（boot 用 PRODUCT8 0e09c3f4；rootfs 新）→ 待用户刷（Download Only: boot_a+boot_b+rootfs_a, 全量 rootfs 会重置配置）。设备当前仍 6.12，77.1 RNDIS 可达（78.1 WiFi 这次 ping 不通了）。

## 2026-12-15 PRODUCT10 · USB 3.0 实机打通
原厂 4.19 出货 Image 在 USB3_EN 前对 MAC+0xc84 设置 VBUS_FRC_EN | VBUS_ON，SDK 通用 mtu3_ss_func_set 缺失此操作。见 USB3-ROOT-CAUSE.md 和 port/sdk3/mtu3-q10-ss-vbus.patch，后续重编须保留。PRODUCT8 OTG boot 0e09c3f4 + TPHY 6a9398c1 + 新 mtu3.ko c19aa22c，热加载后 1 秒 configured/super-speed，Windows 端口19 V2 flags=3，77.1 RNDIS 实测通过。已保存到本机 /lib/q10，25项校验通过，原模块和原清单在 /etc/q10/backup-mtu3-20261215/。未重启，未刷入整包。USB 无主机 15 秒仍会回退 HS。不要再用 PRODUCT9 的 full-U2 和无执行权限的提取树重打包。新包 C:/q10-openwrt-product10-20261215/flash-update.xml，固定 v1 布局，Download Only 仅 boot_a boot_b rootfs_a，含本机数据。构建脚本 scripts/build_q10_vbus_compare.py、scripts/build_q10_product10.sh、scripts/package_product10.py，完整回读通过。IMS 不在本轮范围。

## 2026-12-15 PRODUCT11 测试包
C:/q10-openwrt-product11-20261215/flash-update.xml。沿用 PRODUCT10 USB3、本机固定 v1 布局和签名 boot，Download Only 仅 boot_a、boot_b、rootfs_a。rootfs SHA256 b589db5fb1dc59fc9db5377fe23a115f89d69482a514a632daabb2c485a744d7。已在线部署并校验 11 个文件与 25 个模块，未刷机或冷启动。新 RT9467 NTC 实机 25.2 ℃，Design 右侧状态栏、未读角标和拨号盘已更新。用户暂不方便试话，CCCI 语音仅模拟往返验证，未实测双方有声，未实现共享内存模式；实机未读为 0，非零仅模拟。说明见 PRODUCT11.md。构建使用 scripts/q10_p11_overlay.py、scripts/build_q10_product11.sh、scripts/package_product11.py。实机旧文件备份在 /etc/q10/p11-backup/original.tar。
