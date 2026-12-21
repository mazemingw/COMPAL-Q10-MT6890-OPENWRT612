# Lab32 的 PPE 改动与小周版对照

开发基准为下载目录「新建文件夹／新电源策略」中的 sysupgrade.bin。这里只记录固件分析与离线验证。真机的分协议命中率需要刷机后测量。

## 为什么要用升级包自带的内核

从 sysupgrade.bin 中取出 boot-verified.img 和 ubi-rootfs.squashfs，校验 UBI 头，按卷号和逻辑块号重组根文件系统，再分析 5.4.238 的模块、导出表和 ARM64 调用点。没有执行镜像内的脚本或模块。

| 对象 | SHA-256 |
| --- | --- |
| sysupgrade.bin | 11b6fd382bcf9bc2a36d533a67221b78824fc727f90753eaf5ea638521ef2c97 |
| 包内解压内核 | 9ef5ce6f6edc5b8e3e3ab54ca2e32252dae0e535aaf8324cb0c530f68cfacc73 |
| 同目录独立 boot 的解压内核 | 30b7c7fc0ce6e36b5da262991cfc3f494de490bd42f657fe25380a3673431977 |
| 包内 hw_nat.ko | dee1e1367ba2efdb8083d57a0d05454d986b8b09feb4b5fb77cb65cd2b46e42a |

包内 5 个模块引用的 34 项 PPE 相关符号版本校验均与包内内核匹配，按各模块引用次数统计，包含重复符号。独立启动镜像没有导出 dev_hnat_try_xmit 和 ppe_hook_generation。前者是 hw_nat.ko 的强引用，后者还被三种网卡模块引用。不要混用两份同名启动镜像，也不要将旧版 5.4 模块复制到 6.12 内核。

## 旧版实际做了什么

| 层次 | 升级包中的证据 | 作用和局限 |
| --- | --- | --- |
| 自动加载 | /etc/modules.d/70-hw_nat 包含 hw_nat。模块 init_module 引用 ppe_eng_init、两组 FOE 表初始化及网卡钩子 | 存在硬件实现和启动入口。需要现场计数确认具体设备上是否成功绑定 |
| 基带 | 内核 Image 偏移 0x4cad1c 和 0x4ccab8 分别引用 ppe_hook_rx_modem、ppe_hook_tx_modem | 收包与发包路径均有接入。仅凭调用点无法推算上下行命中率 |
| Wi-Fi | moal.ko 引用 ppe_hook_rx_wifi、ppe_hook_tx_wifi，woal_mtk_ppe_refresh 引用注册和代际标识 | 驱动参与设备注册与刷新 |
| USB 从机 | usb_net.ko 引用 ppe_hook_rx_rndis、ppe_hook_tx_rndis 和注册接口 | 对应电脑数据线共享 |
| USB 外接网卡 | r8152.ko 引用 ppe_hook_rx_ext、ppe_hook_tx_ext 和注册接口 | 外接网卡有单独的入口。不能只把接口名加到 Lab31 白名单就认为完成 |
| 连接统计 | nf_conntrack.ko 引用 ppe_get_conn_stats。hw_nat 的处理函数调用 get_hash_ipv4、get_hash_ipv6、check_flow_match 并读取两套 MIB | 统计时会核对连接和硬件表项。没有把读取统计直接当作连接续期的证据 |
| 协议 | ppe_parse_layer_med 与 ppe_parse_layer_info 有 TCP、UDP 分支及 IPv4、IPv6 分类，keep_alive_handler 会处理两种传输层头 | 没找到与 Lab31 等价的统一 TCP 443 限制。解析分支存在不保证每种流量都能绑定 |
| 快速发送 | hitbind_force_to_cpu_handler 引用 dev_hnat_try_xmit 和 dev_queue_xmit。模块初值 ql_fast_egress_mode 为 1 | 仍保留普通发送路径。统计脚本还区分忙、GSO 等回退条件 |
| 可选队列 | ql_txbuf_enable 初始值 0，/etc/config/hnat_download_queue 也为 0 | 页面上的下载队列默认关闭，不代表整个硬件 NAT 关闭 |

旧版防火墙文件同时写有 flow_offloading=0、flow_offloading_hw=1。它另有独立的厂商模块加载路径。只复制这两个选项无法在新内核复现厂商驱动。

## Lab31 的覆盖限制

1. nft 流表仲裁和 EDMA 回包验证分别写有 443 条件。这里只按 TCP 端口筛选，未识别 TLS 内容。
2. 驱动只接入特定 IPv4 源 NAT 下行，限制到 ccmni2 与 br-lan。桥端口识别只接受 usb0、uap0 和 muap0。q10_lan_egress 最终走 ppe_tx_rndis_handler。
3. 新连接只有 3 秒等待硬件建表。原绑定失效时进入软件路径。Lab31 的 sw_return 同时记录多种情况，无法据它断定具体老化原因。
4. 本机业务、未建立的连接、带策略标记、需要连接辅助处理的流量，都不应靠取消身份和策略校验来追求命中率。

## Lab32 的实现

以小周的接口分工和协议分类为依据，在 6.12 的 MED、FOE 和 EDMA 路径实现。仍经 br-lan 发送，保留 conntrack、邻居、FDB、接口和连接归属校验。外接网卡通过 USB 父接口的 r8152 驱动识别。当前没有旧版的 LAN 注入队列和完整的上行硬件元数据通路。上行大流量在等待阶段可提前转软件。
 
/proc/q10_ppe_flows 只记录最近 256 次成功绑定的序号、表项、路径、端口、计数和时间等，不含 IP。路径 1、2、3 分别代表 USB 从机、无线和外接 r8152。仅供本机诊断，不作为转发依据。

原厂和参考版设备树含 crypto@10320000。6.12 板级电源控制器尚未覆盖其电源域 8。ARM64 的内核加密实现与独立引擎分开。OpenClash 代理核心的加密选择需单独验证。

CAT Q10 P20-Lab32 测试版

请先选对供电版本

普通版是默认选项。有电池的 Q10 请用普通版。测试 USB 自动主从切换、RTL8156 或单板早期快充也请用普通版。
直供电版（目录名含 DirectPower）只供无电池单板等特殊需求使用。它沿用 P16 供电策略，仅支持 USB 从机。不能给外接网卡供电，不提供手动调流，无电池时不会主动请求 9 V。实际稳定性仍需上板验证。
两版都默认只开 CAT-Q10-5G。要用 2.4 GHz，请到「网络 → 无线」启用 CAT-Q10-2.4G 并保存。重启时保留手动选择。首次登录后请修改后台和无线密码。

从 Lab31 升级

先备份设置、短信和重要文件，保留上个版本的三分区包。刷写 rootfs 会清空配置和运行记录。
已重排为 44 分区的 P20 设备可用三分区包。在 SP Flash Tool 加载所选目录的 flash-update.xml，选择 Download Only，核对只勾选 boot_a、boot_b 和 rootfs_a。请勿格式化、移动生成目录或混用两套镜像。
生成完整包时，在 Q10Pack-P20-Lab32.exe 右上角选择供电版本，选择全量模式，提供目标机自己的 NAND-WHOLE 完整备份，校验通过后再生成。完整包包含设备身份和校准数据，只供对应设备使用。日常升级请用三分区包。

验证流量加速

到「网络 → 流量加速」选择「Q10 PPE 硬件加速（自动回退软件）」并保存应用。等待蜂窝联网和 MED 就绪后，从电脑新建下载。先分别测试 Wi-Fi 和 USB 数据线，再换普通版的 RTL8156。建议每条路径测试 TCP 443、其他 TCP 端口、持续双向 UDP 和原生 IPv6。路由器本机测速不能验证转发加速。
本版扩展的是下行回包。IPv4 要求源 NAT，原生 IPv6 限全局单播且无扩展头。UDP 需要已确认的双向连接和非零校验和。端口、接口和协议统计可能重叠。绑定数增加后还应看到对应入队数增长，并确认客户端收到正确数据。
上行仍由 Linux 转发。等待建表时连续积累 4 个至少 1024 字节的上行包，将优先交给软件流表。已绑定连接不强制切换。无回包及持续停滞会暂停新绑定，健康检查后重试。严重的身份或元数据错误仍会锁定。
OpenClash 的 UCI 开关开启时，控制器暂停新增 PPE 绑定。内核跳过有策略标记的包或连接。切换时旧连接可能仍有效，请重新建立连接再测试分流。未内置 OpenClash，未开启 EIP97 硬件加密。不能把 PPE 入队计数当作 VPN 加密命中。
如果卡住，请在「网络 → 流量加速」底部进入 PPE 诊断导出记录，同时保留内核和系统日志，记下时间、接入方式、测试协议和并发数。
