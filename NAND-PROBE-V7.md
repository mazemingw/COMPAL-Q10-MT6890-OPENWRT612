# Q10 V7 ECC 与空白页复测

2026-12-12。V6 已读出 boot_b（32 MiB）、rootfs_b（128 MiB），均与原始完整备份 SHA256 相同；rootfs_b 的 ECC 计数从 0/0 增至 6213392/200432，统计验证未通过，不能据哈希宣称 ECC 全部正常。

V7 保留 V6 ID 修复、同一 V5 probe DTB、手动加载只读模块。修正如下：不可纠正标记 31 不计入 corrected；每次控制器读取清理当前状态；按操作汇总各页 ECC 统计，在正返回和负返回时也累计 MTD 计数；使用硬件 empty-page 标志归一化空白页的 ECC-only 失败，保留非空白页的不可纠正错误及任何传输/超时错误。第一次遇到原始 ECC 失败而硬件标记为空白页时打印 Q10 RO ECC 日志。额外修复非零起始 sector 的计数寄存器读取及 PIO/FER 计数。

只读命令白名单、18 个写入封锁函数、严格 BBT/PMT 与几何门禁均未改变。193 项产物检查、32 项主机异常测试、7 项 ID 回归、17 类 ECC 主机测试（执行生成的解码函数、统计 helper 与 MTD read 包装，ASan/UBSan）、两次 QEMU 启动和 23 项签名镜像校验通过。QEMU 不具备 Q10 NAND，空白页实际硬件归类仍需上板日志核对。

Download-XML：C:\q10-trial-v7-20261212\flash-diagnostic-boot-a.xml
候选：boot-q10-nand-probe-v7-signed.img
SHA256：122a8389add3cbbf4cfaa39258dc1c63dad225296e82216f23ba85bb4d2679f6
Download Only、仅 boot_a。原电池接牢，USB 归 Windows，TTL 921600 8N1 无流控，保存完整日志。由用户先点击 Download 等待，再触发 Preloader。助手未操作界面或设备。

启动后 uname -r 应为 6.12.118-q10-nand-ramdiag-v7，随后逐行执行：

```sh
insmod /lib/q10/q10_pmt_ro.ko
insmod /lib/q10/q10_nandx_ro.ko
cat /sys/class/mtd/mtd40/name
cat /sys/class/mtd/mtd40/corrected_bits /sys/class/mtd/mtd40/ecc_failures
sha256sum /dev/mtd40
cat /sys/class/mtd/mtd40/corrected_bits /sys/class/mtd/mtd40/ecc_failures
dmesg | tail -n 100
```

名称必须为 rootfs_b 后才读 mtd40。SHA256 预期 c83709fbef1f02a07c2180e8d45855d47d562558465157b603753d65837cf441。直接流式计算，不向 /tmp 保存镜像；该目录限额 64 MiB。记录读取前后 corrected/failed，正常纠正计数可以非零，失败计数应无新增，且不能只以 hash 成功断言统计正确。若出现读错、卡住或不同哈希，保留日志不重复加载模块。

恢复原系统：同目录 flash-restore-boot-a.xml；退回已验证基础诊断：C:\q10-trial-v4-20261212\flash-diagnostic-boot-a.xml。两者均 Download Only、仅 boot_a。V7 尚未实机验证。
