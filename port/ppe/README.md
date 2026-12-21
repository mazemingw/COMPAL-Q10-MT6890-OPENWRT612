# COMPAL CAT Q10 · P20 PPE Lab 5　2026-12-17

Lab1 实机验证了两个独立问题。只读 protect 卸载后 UBI 设备暂忙可中止基带启动。MED 的 SSR1 使用协处理器地址 0x1d258fe0，主处理器地址为 0x6d258fe0，直接比较会拒绝队列。Lab2 为只读 protect/nvdata 增加有限等待，保留忙时拒绝。按 SDK 转换地址并核对 5780 个槽、HOST、PIT 数及 BID。Lab1 收包停顿后一次性归还积压未立即恢复，仍需持续联网测试。

Lab2 实机确认双地址和 BID 正常，但在 109 条后 MDMA 仍停收。Lab5 在蜂窝数据到达前初始化双 PPE 流表和端口。默认不绑定流，无需另刷 02。停收时请看 mdma_ctx 和 mdma_done 是否持续拉开。
仅供已装 P20 R3、v1 重排 44 数据分区、从 A 槽启动的这台 Q10 做硬件实验。尚未上板。请保留原机备份与 TTL 日志，先确认有 SP Flash Tool 回退条件。不要给原厂分区或旧内核使用。包内没有 UBI，不要上传 LuCI。

Lab4 修正 SDK 的 IPv4 HNAPT 流表三层填充返回值，增加连接检查、绑定和 EDMA 异常计数。stage=4 时可执行 echo 0 > /proc/q10_ppe_enable 暂停新增绑定，已有流需等待老化。重启清空实验状态。

Lab4 开启实验后在并发下载中触发 USB 发送完成回调引用计数异常，已停用。Lab5 将 USB 发送缓冲区与网络数据包分开，单独记录首个 BIND、EDMA RX、USB 入队和丢弃。发送多一次复制，可能增加 CPU 开销。本版仅供定位，测试时不要依赖此机进行重要联网操作。

## 首次测试

1. 解压到 D:\Q10PPE 等盘符根目录下的短英文目录，运行 Prepare.cmd，看到 OK 再继续。在 SP Flash Tool v6 加载该目录生成的 flash-01-med.xml。选 Download Only，核对只有 boot_a 勾选，地址 0x13500000，长度 0x02000000。不要格式化，不改 boot_b、rootfs、基带固件或校准分区。
2. 先点 Download，再连接关机设备，保留 TTL 921600 8N1。启动后等待蜂窝注册，确认 USB、Wi-Fi、外网和 DNS 正常。运行 cat /proc/q10_ppe_status。
3. 连续收包至少 5 分钟，确认 stage=2、errno=0、tables=1/1、usb_ifindex 非零，med_consumed 大于 1000 且持续增加，med_rejected、nonhost、bid_mismatch 均为零。此时 binding_enabled=0 和 skipped 增长均正常。若中途断网或计数卡死，跳过以下步骤，保留 status.sh 输出后回退。
4. 通过 USB 连接电脑且满足前述条件后，在 root 终端执行 echo 1 > /proc/q10_ppe_enable 临时启用实验。重启后恢复关闭。如报错请停止。等 2 秒后查看 cat /proc/q10_ppe_status。仅限 usb0 蜂窝 IPv4 NAT 下行。请使用新的 IPv4 TCP 连接下载测试，避免代理、VPN 或其他出口。
5. stage=4 只表示驱动已准备好。usb_tagged 是带标记的 USB 包，bind_transitions 是流表变为绑定态的次数。只有同时看到建表、edma_rx 和 usb_queued 持续增加，实测下载正常、edma_drops 没有持续增加，才有硬件回包证据。速度提升还需另做吞吐与 CPU 对照。Wi-Fi、上行、IPv6 未做卸载。现有 LuCI 加速页未修改。
6. 仅对 USB 客户端本地 TCP 52836–52855 端口访问 HTTPS 443 的 IPv4 下载尝试建表。将 test-window.sh 上传到 /tmp，运行 sh /tmp/test-window.sh，在 100 秒内用指定源端口发起单条下载。脚本仅临时排除测试端口的软件流量卸载，保留过滤策略，退出时还原并暂停新增硬件绑定。若规则与预期不符则退出。请不要同时变更防火墙。可用 curl --local-port 52836 -4 --noproxy "*" -o NUL https://mirrors.tuna.tsinghua.edu.cn/ubuntu/dists/jammy/main/binary-amd64/Packages.gz 在仅经 USB 联网的 Windows 测试。
7. 若重启或异常请停止，保留 /sys/fs/pstore 供本地排查，不要对外发送含设备隐私的原始日志。

## 回退

任何阶段异常，加载 flash-99-rollback.xml，Download Only 仅 boot_a。用随包 P20 R3 原签名 boot 恢复，SHA256 前缀 ac9752564e40ba1d。为兼容已有 NAND、Wi-Fi、USB 模块，uname -r 仍为 6.12.118-q10-openwrt-nvmex-P20，cat /proc/version 中包含 q10-ppe-lab5。

stage=0 表示平台尚未探测成功，1 表示等待 MED 和首条有效描述符，2 表示描述符已就绪，3 表示 EDMA 分配完成，4 表示允许建表。errno=-110 表示等候超时，-16 表示硬件资源已占用。请勿仅凭软件卸载开关或测速判断成功。

本包仅离线核验 ARM64 内核、QEMU 早期启动、签名、镜像内容与分区选择。QEMU 不模拟 Q10 的启动加载器、NAND、MEDMCU、基带、PPE 或 USB 控制器。实验只用于隔离测试，禁止用于承载生产流量。
