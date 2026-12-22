# Lab43 · Q10 PPE 实验版

本版基于 [Lab42P 的实测结果](LAB42P-live.md)，仅构建一个 P20 实验版。默认开启 FW4 软件卸载，关闭 FW4 原生硬件卸载，未配置 Q10 PPE 新绑定。编入 MEDMCU，所以即使关闭绑定也保留实验收包路径。仅适用于已重排为 NAND v1 的本机。刷机说明见 [使用说明](../port/lab43/说明.txt)。

## 连接收尾

Lab42P 实机累计 65 个 EDMA 拒收，28 个为控制类，37 个为超时类。原日志只保存首次和最近一次事件，无法逐包确定 65 个包的内容。Lab43 在 [尾包判断](../port/lab43/ppe/tail.inc) 内允许通过校验的纯 ACK，保留已有带数据 ACK 分支。窗口从最近一次正常、已确认连接的 BIND 包开始，持续 1 秒。每条连接仍最多接收 512 个尾包，不允许尾包续期。不放宽地址、端口、连接标识、路径、同步和状态限制。FIN、SYN、RST 不走新增纯 ACK 分支。

系统 → PPE 诊断中，tail_ack_ok 和 tail_data_ok 分开统计入队结果。tail_extended 是其中超过旧窗口的部分。tail_ack_expired 和 tail_data_expired 用于判断剩余超时的类别。repeat_seq 记录最近连接中相邻数据段序号与长度重复，repeat_ack 记录没有新的硬件回包进展时重复的上行序号与确认号。两项都只是重传线索。初检和二次检查分别记录状态、策略、元组、表项、连接复检和预约失效。

## 流量

[EDMA 提交计数](../port/lab43/ppe/account.inc) 只在网桥发送接受后更新。IP 字节按 IPv4 总长或 IPv6 基本头加负载计算，二层帧长度另计。USB、Wi-Fi 和外接网卡分别累加，IPv6 与 UDP 是重叠子集。连接跟踪启用记账时更新回复方向。原始软件接收、硬件初检、拒收和发送失败不会额外记一笔硬件下行。

[CCMNI 统计](../port/lab43/ccmni.py) 在读取 ccmni2 的统计快照时合并硬件 IP 字节与包数，不写回软件计数。LuCI 蜂窝总量已经包含硬件路径。PPE 面板的速率以采样间隔和硬件字节增量单独计算。设备端执行 `/usr/libexec/q10-ppe-delta 10` 可采集 10 秒增量。硬件入队不能保证无线终端实际收到。总量与应用负载也会因协议头、重传和背景流量而不同。

## 验证与复测

- 两槽 boot 签名、UBIFS 回读、文件哈希、44 分区布局、开机地址和早期用户空间检查通过。升级包仅选择 boot_a、boot_b、rootfs_a。
- [尾包测试](../port/lab43/test-tail.py) 覆盖 150 毫秒的纯 ACK、500 毫秒的数据、1 秒到期、错误归属、未同步、额度耗尽和关闭状态。另测单次发送、PPE 看门狗、UDP、FW4 切换与基带恢复。
- [记账测试](../port/lab43/test-account.py) 覆盖发送失败、IP 与二层长度、连续读取 100 次、超过 4 GiB 与关闭连接记账。[镜像读回测试](../port/lab43/test-telemetry.py) 通过 ARM64 Lua 和 BusyBox 模拟 12 Mbps 总量、8 Mbps 硬件量，其中 USB 3.2 Mbps、Wi-Fi 4.8 Mbps。上述数字均为测试输入。
- [Lab43 实机验证](LAB43-live.md)已完成 USB 与 Wi-Fi 的 IPv4 下行对照、记账核对和短连接测试。连接中途取消仍有关闭后丢弃和冷却，尚需验证延长窗口和纯 ACK。未覆盖 90 分钟基带稳定性。

## 构建

在保留配套交叉编译树的 Ubuntu 环境中创建 out/lab43，依次执行 port/lab43/kernel.sh、build.sh、test-firmware.sh 和 stage.py。将 build.sh 输出保存至 out/lab43/firmware.log。Windows 端使用 tools/Q10Pack/build.ps1 的 -P20Lab43 选项，再运行 port/lab43/generate-update.ps1、release.py 和 verify_release.py --update-only。发布过程不写设备。
