# P20 Lab19

## 参考文件与实现范围

参考文件为用户提供的 boot-verified.img 与 ubi-rootfs.squashfs。拆出的 Linux 4.19.205 模块 hw_nat.ko 的 SHA256 为 6665bd1d3bff7520c31c276d27d1a4bb47fb3cc944c5503f33e9cc9bde77ac55。下列偏移相对于该模块内函数入口，分析输出在 out/lab19/ref。

- ppe_rx_modem_handler +0x224 到 +0x268 和 set_rx_if_idx_md +0x1c 到 +0x2c 将基带通道加 40，写到第 9 字节高 6 位。FOE 标记占 12 字节。原 SDK 将通道加 8，使用 4 位。
- foe_format_create +0x28 设置 0x6789，+0x1ac 识别 MED 0x80 并指定来源端口 10。decide_which_ppe +0x18 使用 96 字节表项，来源端口 10 走第二张表，set_rxif_idx +0x2c 写 IPv4 表项偏移 92。
- set_rndis_info 的目的端口为 11 或 12。沿用原 SDK 的 EDMA0 和 EDMA1 交替分配。参考模块存在独立的无线入口。Q10 的当前无线驱动由 Linux 网桥交付，未接通 WED。
- 参照版固件仅有离线证据。识别模块、装载脚本、函数和表项结构不足以确认该固件实机命中率。

## 构建与验证

以 Ubuntu 的 out/lab18/tree、out/lab18/last 和 out/ppe/ppe-lab5-kernel-overlay.tar.gz 为基线。先执行 bash port/lab19/kernel.sh，再执行 python3 port/lab19/test-control.py、bash port/lab19/build.sh 和 bash port/lab19/smoke.sh。内核脚本按哈希核验工件并复用 PPE Lab6 的只读快照和 Lab7 的网桥适配。install.py 再应用 Lab19 修改。更换内核基线时使用新构建目录。
Linux 6.12 使用 skb_ext_add 暂存硬件标记，仅向独立的线性副本写入旧 SDK 所需的头部，原包交给内核。QEMU virt 自检对通道 2、表项 0x1234、原因 15 的字节布局、克隆、扩容、独立删除、越界和标记字段做断言。未在 QEMU 内模拟 MED 或 EDMA 寄存器。测试脚本与说明中均不将模拟结果记作硬件命中。
Windows 对回读结果执行 node port/lab19/test.cjs 和 node port/lab19/check-views.cjs。构建签名 boot 时用 out/lab19/p20-fdt.dtb 和对应 Image。生成器入口 tools/Q10Pack/build.ps1 -P20Lab19。最后用 port/lab19/generate-update.ps1 与 release.py 校验三分区输出。
