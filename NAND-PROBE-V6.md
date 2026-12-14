# Q10 V6 NAND 只读探测

2026-12-12。V5 已上板，READ-ID 为 ad a3 81 16 20 02，但几何门禁主动拒绝，未注册 MTD。确认源代码 nandx_info.ids 从未填充；其他参数尚无日志，不能假定均正确。

V6 将实际 CS0 读取的前五个 ID 字节依次传过 nand_base、nand_chip 到 nandx_info，CS1 不覆盖 CS0；select/reset/read-ID 失败时终止主设备识别。新增 Q10 NAND geometry 日志，打印 ID、容量、页、块、OOB、ECC、sector、parity 和 FDM。设备树与 V5 完全相同，NFI okay、仍手动加载模块。

18 个写入封锁函数、命令白名单、BBT/PMT 源码及严格几何拒绝条件均保持不变。192 项产物检查、32 项主机异常测试、7 项实际生成 READ-ID 捕获函数测试（ASan/UBSan）、两次 QEMU 启动/模块加载及 23 项签名镜像核对通过。不能代替 Q10 NAND 实机测试。

Download-XML：C:\q10-trial-v6-20261212\flash-diagnostic-boot-a.xml
镜像：boot-q10-nand-probe-v6-signed.img
SHA256：5d7a4cf664c4577bc9792c3a1adc8f02920c7177b105fc54318a6c5d588e518e
Download Only，仅 boot_a。保持原电池接牢、USB 归 Windows，TTL 921600 8N1 无流控并保存完整日志。用户先点 Download 等待，再触发 Preloader 端口。

进入 shell 先执行 uname -r，确认为 6.12.118-q10-nand-ramdiag-v6；然后逐行执行：

```sh
insmod /lib/q10/q10_pmt_ro.ko
insmod /lib/q10/q10_nandx_ro.ko
cat /proc/mtd
dmesg | tail -n 100
```

第二条才开始实际 NAND probe。若卡住，保留完整 TTL，不重复加载或卸载。暂不挂载或读取整分区；先核对新增 geometry 日志、BBT/PMT 和分区表。加载后不运行要求 /dev/mtd0 不存在的启动自检。

原系统恢复：同目录 flash-restore-boot-a.xml；退回已验证诊断环境：C:\q10-trial-v4-20261212\flash-diagnostic-boot-a.xml。均仅 boot_a、Download Only。助手未操作刷机工具界面或设备。
