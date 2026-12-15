# Q10 当前开发基线

用户已确认 REPART3 在重排后的闪存布局成功启动，并要求后续都基于此布局开发。

- 固定布局定义：layouts/compal-cat-q10-nand-v1.json。44 个数据分区；rootfs_a 为 mtd43，offset 0x22080000，size 0x1de00000。
- 常规功能适配和发包保持布局定义中所有名称、索引、地址、大小不变。不要套用历史 46 分区旧表；历史原布局恢复工具仍可保留。
- 当前基线是 out/repartition3-signed 的签名 boot，以及原完整包中的 478 MiB 初始 UBIFS 根。A/B 实机 boot SHA256 已匹配；kernel ABI 仍为 6.12.118-q10-openwrt-store1。
- NAND 控制器分区数量检查应为 44，与 PMT 解析器返回数量一致；保留 prepare_nand_repartition1.py 中对此的修正。
- 底包生成脚本：scripts/package_base_v1.py；分区布局必须匹配固定定义。当前底包路径 C:/q10-openwrt-base1-20261213。
- 用户要求和已知问题见 DEVELOPMENT-BACKLOG.md；下一优先项是 5GHz AP 恢复。
- 保留本机身份及校准数据，打包时明确仅供本台设备。NAND 最后 1 MiB 为 BBT 保留区。
- 用户要求尽快交付，避免重复的大量测试；完成与实际改动相关的必要检查，准确区分已实现、已验证和待办。

- BASE1 是固定恢复归档；后续版本另建发布目录，不覆盖 BASE1。分区布局保持 v1，内核和功能代码可继续演进。

- 最新功能包：C:/q10-openwrt-product1-20261213；生成脚本 scripts/package_product1.py。内核 ABI 6.12.118-q10-openwrt-product1，须配套更新 boot_a、boot_b、rootfs_a，不能仅刷旧 root 上的新内核。
- PRODUCT1 尚待首次上板。当前实机仍运行 store1 ABI；本轮已实测恢复双频 AP，并修复旧 q10_cell 区控制报文规则后验证 WAN 公网 IPv6 3/3 ping。
- PRODUCT1 构建：build_product1_kernel.sh → product1_capabilities.sh → build_product1_image.sh；根树 out/product1-root/root。最终构建配置在 out/product1-kernel/config，签名在 out/product1-signed-final。
- EasyTier/WireGuard/frpc/frps 已加入本轮范围。代理与组网服务默认关闭，需用户提供对端/订阅。CPU 为只读 PLL 来源，不能冒充经过 CPU 分频后的动态频率。

- PRODUCT1-V4 故障已定位：OpenWrt insmod 指向 kmodloader，即使给完整 .ko 路径也必须存在 /lib/modules/$(uname -r)。新根必须创建该目录与每个 /lib/q10 模块的对应相对链接，并检查符号/ABI。
- APK wireless-regdb 的修改版 DB 与继承的上游 .p7s 不匹配；从 reference/wireless-regdb-2026.09.03 整对复制，并用 openssl cms 验证。不要仅更新其中一个文件；软件包版本已固定。
- 新版 ucode wireless-device.uc 已移除 legacy PROCESS_KILL_ALL=3。原生无线 teardown 必须自行核验 hostapd 执行文件及精确配置参数、只终止本 radio，并等待退出；common for_each_interface 不传播回调失败，须单独记录失败标志。
- 用户要求禁用 ASU 在线固件检查弹窗。删除其状态 include 与菜单/旧残留文件，不使用官方 ASU 为自定义内核生成固件。

- 当前设备已在线修复并实测重启：USB、双频 AP、cellular/cellular6 自动 UP，IPv4/IPv6 ping 成功；见 evidence/product1/fix1-post-reboot.txt。无线 149→153→149 的原生重载通过；WireGuard/TUN 原生创建与密钥设置通过。
- 新归档目录 C:/q10-openwrt-product1-fix1-20261213，脚本 package_product1_fix1.py。同一 PRODUCT1 ABI；新 boot 只修复内嵌监管 DB 配对，首次刷入该签名镜像仍待验证。已运行设备的修正持久化，无须为了恢复功能立即重刷。

- FIX1 的 AP 仅处于广播状态不等于认证通过：V5 发现 BRIDGE_VLAN_FILTERING=n，netifd 下发 vlan_filtering=0 也会返回 EOPNOTSUPP/DEVICE_CLAIM_FAILED。hostapd 另建桥后桥 DOWN，造成 EAPOL 握手不完成、手机报密码错误。必须启用 BRIDGE_VLAN_FILTERING 并验证真实桥 IFF_UP 和地址，不能仅看 ifstatus.up。
- 当前设备已临时切到独立 uap0=192.168.79.1、muap0=192.168.78.1，用户确认两个热点均可连接上网，WPA2/12345678 未变。原桥接配置在 /etc/q10/before-wifi-auth-fix。新 FIX2 包仍用双频单桥的正式配置。
- 当前 BusyBox sleep 不支持小数，teardown 的 sleep 0.1 已改整数 sleep 1/最多 10 次。不要再引入浮点 sleep，除非先验证目标二进制支持。
- FIX2：内核新增 BRIDGE_VLAN_FILTERING；scripts/probe_product1_bridge.py 在新内核 QEMU 下实际创建含 vlan_filtering=0/mcast_snooping=0 的桥，检查 IFF_UP。测试二进制只放临时外部 initrd，不写发布根。新桥接内核仍需首次物理刷入和手机认证验证。

- 最新包 C:/q10-openwrt-product1-fix2-20261213，生成脚本 package_product1_fix2.py，boot SHA256 3d6e0e42c8804ba488a2d05a89c19a253317527ad90e67c0139134b4be6074a6。完整 44 分区和仅 boot_a/boot_b/rootfs_a 更新入口均保留；未改变布局。新正式桥接模式尚待刷入手机认证验证。
- 两热点 WPA 握手完成、DHCPACK 及用户成功上网确认已存 evidence/product1/fix2-live-stations.txt / fix2-auth-live.json；仅证明当前独立接口方式的手机连通，不能替代新桥接内核的实机认证测试。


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

- SDK3 当前进度及待办见 DEVELOPMENT-BACKLOG.md 末尾；等待用户刷 C:/q10-sdk3-usb3-trial-20261213/flash-boot-a.xml 后确认实际SuperSpeed和I2C冷启动，再生成最终包。原Product2 ABI不变，44分区布局不变。主机 rootfs-sdk3.ubi 是未含IMPE的旧拷贝，须重新从VM下载最新UBI。

- SDK3 最新根已另存 out/sdk3-kernel/rootfs-sdk3-final.ubi，SHA0349fbd0…99cb555，含IMPE；上条旧rootfs-sdk3.ubi仍不可用。最终打包脚本scripts/package_sdk3.py需实机postboot证据。

- 2026-12-14 最新状态以 DEVELOPMENT-BACKLOG.md 末尾为准。USB2 RNDIS/SSH77 已恢复并持久化，USB3仍未枚举；COM37是用户的MobaXterm，不抢占。电池I2C重启已验证。基带启动manifest遗漏已修正，但当前公网数据和IMS仍异常。新候选rootfs-candidate-20261214.ubi（b99e9f12…b32f100）替代以上旧final候选；尚未发布或刷入，固定布局不变。

## 2026-12-15 PRODUCT10 · USB 3.0 实机打通
原厂 4.19 出货 Image 在 USB3_EN 前对 MAC+0xc84 设置 VBUS_FRC_EN | VBUS_ON，SDK 通用 mtu3_ss_func_set 缺失此操作。见 USB3-ROOT-CAUSE.md 和 port/sdk3/mtu3-q10-ss-vbus.patch，后续重编须保留。PRODUCT8 OTG boot 0e09c3f4 + TPHY 6a9398c1 + 新 mtu3.ko c19aa22c，热加载后 1 秒 configured/super-speed，Windows 端口19 V2 flags=3，77.1 RNDIS 实测通过。已保存到本机 /lib/q10，25项校验通过，原模块和原清单在 /etc/q10/backup-mtu3-20261215/。未重启，未刷入整包。USB 无主机 15 秒仍会回退 HS。不要再用 PRODUCT9 的 full-U2 和无执行权限的提取树重打包。新包 C:/q10-openwrt-product10-20261215/flash-update.xml，固定 v1 布局，Download Only 仅 boot_a boot_b rootfs_a，含本机数据。构建脚本 scripts/build_q10_vbus_compare.py、scripts/build_q10_product10.sh、scripts/package_product10.py，完整回读通过。IMS 不在本轮范围。

## 2026-12-15 PRODUCT11 测试包
C:/q10-openwrt-product11-20261215/flash-update.xml。沿用 PRODUCT10 USB3、本机固定 v1 布局和签名 boot，Download Only 仅 boot_a、boot_b、rootfs_a。rootfs SHA256 b589db5fb1dc59fc9db5377fe23a115f89d69482a514a632daabb2c485a744d7。已在线部署并校验 11 个文件与 25 个模块，未刷机或冷启动。新 RT9467 NTC 实机 25.2 ℃，Design 右侧状态栏、未读角标和拨号盘已更新。用户暂不方便试话，CCCI 语音仅模拟往返验证，未实测双方有声，未实现共享内存模式；实机未读为 0，非零仅模拟。说明见 PRODUCT11.md。构建使用 scripts/q10_p11_overlay.py、scripts/build_q10_product11.sh、scripts/package_product11.py。实机旧文件备份在 /etc/q10/p11-backup/original.tar。

## 2026-12-15 PRODUCT12B
C:/q10-openwrt-product12b-20261215/flash-update.xml。v1 原布局 Download Only 三项，同目录内镜像文件名沿用 product12，rootfs SHA256 66258ed6c9ae797d220deeedfd66eabe35b638fec43600c59fffc83c377f255d。下载目录 Q10Pack.exe 支持 12B 内置及 12A/12/11/10/9 配对注入，完整包 Q10_P12B_20261215_224912_903d。实机 P11 上已部署 UI、语音、短信 SQLite 和 AMBR 等，原始备份 /etc/q10/ui-before-p12-1797345024，后两轮备份 1797345643、1797346044。未刷写、未冷启动、未实测通话和 SIM 删除。联通 CID2 5QI 6 和 1000/100 Mbps，IMS 49 不取。详见 PRODUCT12B.md。
实验 HNAT 在 VM out/p12/hnat-port，脚本 scripts/p12_hnat_compile.py。旧 SDK out/p13/release_sdk/mtk/ext_kernel-4.19，需 MEDMCU rv33/v02、DPMAIF MED、EDMA、PPE hooks 配合；当前 modpost 缺 arch_setup_dma_ops 与 medmcu_hnat_info_host_base_virt。真实 SDK Makefile 为 HASH1，编译探针 HASH3 仅检查 API。未装载。12B 仅启用软件 flow_offloading。
