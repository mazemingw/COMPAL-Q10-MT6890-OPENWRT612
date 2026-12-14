# Q10 Linux 6.12 诊断内核 V3 试启动

更新日期：2026-12-12。V1、V2 已由用户写入 boot_a，均停在原厂 LK，尚未观察到 Linux 启动。V3 已打包验签，尚未上板。本轮仍只写 boot_a。

## V2 的结果与 V3 修正

`Q10新启动4.log` 确认实际下载 V2 文件，两级证书通过，但 LK HALT。r8=`0x8401fd79` 是 14 个设备树回调共用的调度器返回地址，不能仅据此唯一确定具体回调。证据在 `evidence/partition-trial/v2-attempt/`。

执行本机原始 LK 代码离线复现：V2 缺 `/dramc` 会在 `dramc_common.c:96` 断言；提供有效 EMI 参数 magic 后，缺 `/emicen` 会在 `emi_info.c:140` 断言。EMI 后续还要求 `/emimpu` 和 `/emiisu`。V3 精确复制原厂 dramc、emicen、emimpu、emiisu、emichn 五个节点，emichn 用于保持 EMI phandle 引用完整。所有 V2 节点属性、FDT reservation map 和内核 Image 均不变；phandle 无重复，NFI 仍 disabled。本次 Linux 驱动目录未找到新增节点的原厂 compatible 匹配。

`scripts/audit_lk_fixups.py` 只跳过 printf，提供 DT 编辑空间及有效 EMI magic，执行实际 LK 回调代码。原厂树与 V3 的 14 个回调在同一条件下结果一致：8 个完整返回（含 DRAMC/EMI），6 个因堆、启动参数、芯片信息等平台环境未初始化而未完成。MEDMCU 解析独立探测也通过。结果见 `out/partition-trial-v3/lk-compatibility-test.json`，可用 `scripts/verify_lk_v3.py` 复核。**这不是整个 LK 的仿真，也不证明 V3 已在 Q10 启动。**

V1 缺 MEDMCU 的首次失败和 V2 当时说明分别保存在 `evidence/partition-trial/first-attempt/`、`evidence/partition-trial/v2-attempt/instructions-at-time.md`。

## 镜像与恢复

| 用途 | SP Flash Tool Download-XML |
| --- | --- |
| V3 诊断试启动 | `C:\q10-trial-v3-20261212\flash-diagnostic-boot-a.xml` |
| 原厂 boot 恢复 | `C:\q10-trial-v3-20261212\flash-restore-boot-a.xml` |

模式 **Download Only**，两份配置均只选择 boot_a（mtd25，起点 `0x13500000`，长度 `0x02000000`），其他 46 个 scatter 项均不选、文件 NONE。DA 为同目录原厂 `DA_BR.bin`。boot_b、misc、rootfs、校准和引导器分区不在写入配置内。未验证自动 B 槽回退。

候选文件 `boot-q10-nand-ramdiag-lkfix-v3.img` 为 33,554,432 B，SHA-256：

```text
b8acc610f841492ebced7f399488e6a4f8647c41a591ebcc1debee080c1c370e
```

内核仍为 `6.12.118-q10-nand-ramdiag`，Image SHA-256 为 `568e91de615af3ae3a95e6e5113812f54f2646760e0befcfece7163469720a64`。V3 仅更改 DTB，保留原厂 cert1、重签 cert2。23 项镜像/配置检查、独立 OpenSSL 验签、头部/内核/签名三种篡改拒绝测试通过；报告为 `out/partition-trial-v3/independent-verification.json`。这些检查不等于实机引导器已经接受 V3。

恢复文件 `boot-q10-original-restore.img` 同为 32 MiB，SHA-256 为 `612a2a7b0a68ec87967eb2778ba04476eb3e8646751f87cce9843e59cf385440`，与两槽原始完整回读逐字节一致。46 个注册 MTD 备份在 `evidence/preflash/20261211-212808/`，用户 SP Flash Tool 完整读回的 misc/boot_a/boot_b 对比证据在 `evidence/partition-plan/manual-readback/`。备份不含 OOB 或保留区 PMT/BBT，运行中可写文件系统并非原子快照。原厂完整写回恢复尚未实测。

## 用户执行的试启动步骤

1. 原电池保持接牢，TTL 921600、8N1、无流控，保存从上电开始的完整日志。USB-C 数据线接 Windows，VMware 对 Preloader/DA 端口的归属均选择 Windows 主机。
2. 加载 V3 的 `flash-diagnostic-boot-a.xml`，核对 **Download Only、仅 boot_a**，文件名为 `boot-q10-nand-ramdiag-lkfix-v3.img`。不选择 Firmware Upgrade 或 Format All。
3. 按已成功的时序，先点击 Download 等待，再触发设备重新上电，让工具捕获短暂 Preloader 端口；下载时保持原电池及数据线接牢。
4. 下载完成后正常上电，保存完整 TTL。成功标志为 `6.12.118-q10-nand-ramdiag`、`Q10_RAMDIAG_CONSOLE_READY`、`q10-ramdiag#`。本轮无网络/USB gadget，不能以 RNDIS/SSH 判断成功。
5. 若仍停在引导器或循环启动，先保存日志，再加载恢复 XML，以 Download Only、仅 boot_a 写回原厂恢复镜像。恢复应重新出现 4.19.205 及原系统连接方式。

根文件系统在 RAM，NFI 禁用，两个只读 NAND 模块不会自动加载。首次观察内核、串口、内存及 watchdog。

可复核：

```powershell
python q10-kernel612/scripts/verify_partition_trial.py --output-dir q10-kernel612/out/partition-trial-v3 --dtb q10-kernel612/out/partition-trial-v3/mt6890-q10-nand-ramdiag-lkfix-v3.dtb --stage-dir C:/q10-trial-v3-20261212
python q10-kernel612/scripts/verify_lk_v3.py
```

无需重新签名打包；RSA-PSS 随机 salt 会改变文件哈希。助手未执行 V3 下载或设备写入。
