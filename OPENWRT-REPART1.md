# Q10 REPART1：连续 478 MiB 根分区

2026-12-13：签名启动镜像、直接 UBIFS 根、18 项正向迁移和 20 项反向恢复文件已生成，等待首次实机重排。设备当前仍运行 STORE1，未更新 PMT。

实际试刷目录：C:/q10-openwrt-repart1-20261213。加载 flash-repartition.xml，使用 Firmware Upgrade；步骤见同目录刷机说明.txt。旧 out/repartition-draft/DRAFT-scatter-NO-DOWNLOAD.xml 仅为草案，不能用于刷机。

- 0–0x15580000：A 槽启动/基带、前部数据地址不变。
- 0x15580000–0x22080000：16 个迁移分区，内容来自逐项校验的本机备份。
- 0x22080000–0x3fe80000：rootfs_a，0x1de00000，478 MiB，单 UBI / UBIFS 可写根。
- 0x3fe80000–0x40000000：PMT 与 BBT 保留区。

删除原 rootfs_b、user_data 条目。两个 128 MiB rootfs 加 222 MiB user_data，合计 478 MiB。可用空间还需扣除 UBI、UBIFS 元数据及坏块预留。没有独立 data 扩容或 overlay 根。

证据：

- SPFT ROM_0 回读文件长度 0x3fefffff；偏移 0x3fe80000、0x3fec0000 有原 PMT/MPT，两份都是 47 项。保存的 PMT 主区不作为直接刷写镜像。
- 本机 preloader：0x5766a 按名称查 loader_ext，调用 0x61216，再经 0x61236 调用 part_get 0x610b4；后者以 32 字节步长、0x780 上限搜索 60 项，能覆盖新表的 loader_ext_a/b。PMT 解析按 96 字节记录动态复制名称/地址。反汇编在 bootchain/。
- 修复 Linux 6.12 mtd_write 通过 _write_oob 的数据写分派，以及 SDK 程序确认阶段 row=-1 的处理；真正 OOB/raw 写入仍不开放。
- 原 user_data 最后一个 256 KiB 块实际编程、读回、擦除、原样恢复通过。恢复 SHA256：4e350fd37e45b9349d5d5eec5cbf0641bb00b3c1f1a42735d4177112804b51f0；ECC 失败计数 0。见 nand-write-trial-fixed.txt。首次被拦截的写入留下了一个已擦除块，随后已经用修正模块写回并校验恢复，见 nand-write-restore-fixed.txt。
- 新 Image 完成 QEMU 地址放置、早期启动和救援 shell 命令检查。QEMU 不模拟 Q10 NAND，不能代替新布局实机启动验证。
- boot_a 签名 SHA256：ff29e33866a3d20a7bf5e114e819b681192f6cec27120ad6b489e0a03a500cba。
- 根镜像填满 478 MiB，尾部 FF，清除旧 UBI 标记。配置 XML 按工具自带 schema 校验通过。

早期 initramfs 只加载新 PMT/NAND 模块、暂停启动看门狗、启用根区写入、attach UBI、切换到 UBIFS 根。沿用 STORE1 USB/Wi-Fi/5G 模块 ABI，uname 仍为 6.12.118-q10-openwrt-store1；主机名 Q10-REPART1。

root 密码 password，无线密码 12345678，CN，cbnet。启动后检查 / 为 UBIFS rw，并跨重启验证 /root/persist-check。

尚待首次上板：DA 更新 PMT、迁移后启动链、UBIFS 根启动和跨重启持久化。实验 Linux 驱动没有新增坏块持久标记。B 槽原厂 rootfs 移除，不构成完整回退。恢复 XML、旧两个 rootfs、16 个迁移分区及最近 b047b9ae... user_data 备份已随包提供；恢复 boot_a 是已验证 STORE1。
