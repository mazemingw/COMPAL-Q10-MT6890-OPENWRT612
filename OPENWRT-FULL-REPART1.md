# Q10 FULL-REPART1 完整恢复包

已生成 C:/q10-openwrt-full-repart1-20261213（44 分区新布局，46 分区 ROM_0 原布局恢复）。
用户要求可先格式化再全量恢复；没有由助手执行格式化或新的刷入。

DA_Q10_FULL_RECOVERY.bin 从原厂 f5e7668a... DA 派生；修改数据区默认策略 AUTH 位（文件偏移 0x5bfe2，02->00），并更新 DA1 内的 DA2 SHA256（0x2f63c）。共 33 字节变化，可执行指令和已知固件分区策略不变。新 DA SHA256 7abe0b8ccc01ec3f25036f1d44f48b2ed8c35f6a6409e5c15a4d924fa70e50c4。只完成离线检查，尚未上板。

ROM_0 SHA256 91a8338a4d9c901c2b24da1cfa03de55016fd1d10f8d13bb0b29d870c03bf9a9，长度 0x3fefffff。提取 PMT 所述 46 个数据分区。两个原始 preloader 区域的偏移 0x40000 均包含逐字节相同的官方 244280 字节 preloader；供 SPFT 的是该 SV5 输入文件，原 NFIINFO/BRLYT 由 DA 原厂路径生成。

保留最后 1 MiB NAND BBT 区 0x3ff00000–0x40000000；手动格式化范围 0x0 + 0x3ff00000，覆盖所有数据分区及 PMT。ROM_0 不含 BBT 尾区，因此不能宣称该文件是含 OOB/BBT 的 1 GiB 物理克隆。

正向 XML：flash-full-repartition.xml，44 项全部选中，A/B boot 都使用签名 REPART1 镜像，统一 rootfs_a；B 槽启动未实测。已有表用 Firmware Upgrade；上述范围格式化后用 Download Only，先点下载再重进下载端口。
反向 XML：flash-full-original-layout.xml，46 项，恢复 ROM_0 当时数据，包括原 boot/rootfs/user_data，而非保证出厂系统。

设备状态修正：用户已执行上一版 FLASH-UPDATE，工具发送到 persist_data 第 14/18 项时报 Security deny。此前 13 项已完成传输，不能再假设设备仍完整运行 STORE1；实际 PMT/物理写入范围未回读。原图像文件无需重签。现场主机日志已归档 partial-repartition-attempt-host.log。

根镜像沿用已生成的 478 MiB UBIFS 根，用户密码 password / 12345678，cbnet；使用 -U -F 生成，保留原厂基带私有数据的 RAM 隔离。实验 NAND 驱动新增坏块标记仍未实现。
