# Q10 V5 NAND 只读探测准备

2026-12-12。V4 已实机进入诊断 shell，自检通过；用户报告运行超过 6 分钟，并已在 NFI disabled 条件下成功加载两个模块。此时只证明模块加载，未执行 NAND probe。

V5 使用同一 LK 兼容树，仅将 NFI status 从 disabled 改为 okay；内核增加 V5 版本标识，init 显示实际 NFI 状态，仍不自动 insmod。192 项产物检查、32 项主机异常测试、两次 QEMU 启动及模块加载、23 项签名镜像检查通过。均不能替代 NAND 实机探测。

SP Flash Tool Download-XML：C:\q10-trial-v5-20261212\flash-diagnostic-boot-a.xml
镜像：boot-q10-nand-probe-v5-signed.img
SHA256：35f9b1579b6b1af069dc8510aa7c8a682348ea7dbb022b3763f552bac8a5996a
模式 Download Only，仅 boot_a。原电池接牢，USB 端口归 Windows，TTL 921600 8N1 无流控。仍由用户操作 Download，先等待下载，再触发短暂 Preloader 端口。

进入 shell 后先确认：

```sh
uname -r
cat /sys/firmware/devicetree/base/nfi@11005000/status; echo
```

预期 6.12.118-q10-nand-ramdiag-v5 与 okay。保存完整 TTL，并确认版本后才开始手动 probe：

```sh
insmod /lib/q10/q10_pmt_ro.ko
insmod /lib/q10/q10_nandx_ro.ko
```

第二条执行 NAND 初始化、ID/几何、BBT 和 PMT 读取。驱动永久阻止 program/erase/markbad，BBT 缺失或不一致时失败且不创建/修复。芯片设置与控制器寄存器仍会进行初始化，尚未验证实际 ECC、DMA、中断与时序。

若返回命令行，逐行收集：

```sh
lsmod
cat /proc/mtd
dmesg | tail -n 100
```

暂不读取整分区或挂载 UBI，不在这里执行写擦除工具。若加载卡住或报错，先保留完整日志，不反复卸载/重试。模块加载后的 q10-selftest 不适用：它专门断言尚无 /dev/mtd0。

恢复原系统用同目录 flash-restore-boot-a.xml；退回已通过诊断的 V4 用 C:\q10-trial-v4-20261212\flash-diagnostic-boot-a.xml。两者均 Download Only、仅 boot_a。V5 未在设备上写入或 probe，助手未操作刷机界面。
