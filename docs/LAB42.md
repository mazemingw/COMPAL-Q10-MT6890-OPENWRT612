# Lab42 基带恢复、TCP 建连和 PPE 实验

普通版和实验版从 Ubuntu 上的完整 Lab41 目录派生，共用 [Lab42 源码](../port/lab42)。普通版不含 MEDMCU 和 PPE，保留 DPMAIF 直连收包。Lab42P 编入 MEDMCU 和 PPE，默认关闭新绑定。两版的 FW4 软件卸载均开启，原生硬件卸载关闭。升级会清空 rootfs_a，先备份配置、短信及个人文件。仅限本机 44 分区布局。

## 复盘

Lab41 的第一次异常在启动后 4867.7 秒发生，MCU_core5 / VPE10 报 0x1D，ccmni2 链路掉线。约 17 秒后 ccci_fsd 退出。重新握手时 RAM 中 136 项受保护文件有一项校验失败。随后才出现 HS2 超时和 ccismcore_ccci.c 第 2031 行断言。历史 [Lab31 报告](../port/lab31/实测与分析.md)也有相同的第二次断言，但首个异常不同。不能将两次崩溃合并为同一根因。

本地内核的 mdee_dumper_v5.c 记录基带上报的错误码，没有给出 0x1D 对应的固件函数。当前基带两槽抽样与参考样本不同，现有证据无法区分基带内部缺陷与具体配置的影响。没有改写基带、校准或身份分区，也没有关闭完整性保护。

[恢复监测](../port/lab42/q10-md-recover)仅在基带和两个守护进程持续就绪 12 秒后启用。异常后先让 CCCI 和原文件服务监控重试。恢复就绪后按用户开关请求重新拨号，避免使用 netifd 残留的 up 标记。若首次观测到异常至少 90 秒后仍处于状态 5，检查升级锁及写入进程，保存筛选后的异常记录并请求正常重启。自动重启会断开 USB 和无线并清空临时改动。跨启动保护在基带和服务稳定 6 小时后解除。无 SIM、搜网失败或一般掉线不触发重启。详情见 [使用说明](../port/lab42/说明.txt)。

## TCP 对照

Lab41 上两条网卡绑定各自源地址和接口，交替连接同一域名解析出的两个 IPv4 地址的 443 端口，每路 6 次。仅测 TCP connect，单次超时 3.6 秒。全程保持 FW4 软件卸载。首轮抓取握手时间，发出的 SYN 从 br-lan 到 ccmni2 约 0.1 毫秒。随后短时调整 gro_normal_batch 做对照，完成后核实已恢复为 8。

| Lab41 设置 | 成功 | 超时 | 成功耗时 |
|---|---:|---:|---:|
| 原值 8 | 6/12 | 6 | 33–44 ms |
| 临时设为 1 | 12/12 | 0 | 30–64 ms |
| 恢复 8 | 6/12 | 6 | 39–64 ms |

Linux 6.12 的 napi_gro_flush 仅处理聚合队列。普通包进入 rx_list，标准 NAPI 完成路径还会调用 gro_normal_list。旧的 CCMNI 工作队列没有配套交付，低流量 TCP 容易等到下一批包。两版均通过 [ccmni.py](../port/lab42/ccmni.py) 在 GRO_NORMAL 和两条刷新路径补齐交付，保留全局默认值及数据聚合。两版 ARM64 目标文件均包含三处接收列表提交调用。Lab41 的参数实验支持该判断，仍需在 Lab42 重复同一测试。

## 验证与复现

- 在已准备好的 Q10 编译机上运行 `bash port/lab42/kernel.sh` 和 `bash port/lab42/ppe-kernel.sh`。根文件系统分别用 `Q10_PPE=0 bash port/lab42/build.sh` 和 `Q10_PPE=1 bash port/lab42/build.sh`，将输出分别保存到 out/lab42 和 out/lab42p 的 firmware.log。两个目录需要预先创建。
- 分别运行 port/lab42 和 port/lab42p 中的 stage.py。Windows 的 tools/Q10Pack/build.ps1 使用 -P20Lab42 或 -P20Lab42P。对应版本的 generate-update.ps1 生成下载目录，再运行 release.py 并传入生成的目录路径。
- 通过 ARM64 早期启动和地址放置测试、UBIFS 回读与执行权限检查、签名、两槽 boot 和 rootfs_a 哈希、固定分区表检查。常规版回归覆盖语音桥、短信、供电和状态缓存。恢复监测通过 [13 组模拟场景](../port/lab42/test-recovery.py)。PPE 控制器、超时回退、尾包、连接跟踪、配置和 EDMA 单次发送通过离线测试。
- 先用普通版连续运行至少 90 分钟。再用实验版分别测 FW4 和手动开启 PPE 后的新连接，核对系统 → PPE 诊断中绑定和 EDMA 回包增量，同时记录失败率和吞吐量。两版尚未刷机，模拟测试不能确认基带在真实异常下恢复或 PPE 硬件命中。
