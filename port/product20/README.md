# COMPAL CAT Q10 · P20 测试版
酷安@NVMEX夜莺 · nvmex.xn · 2026-12-17
内核 6.12.118-q10-openwrt-nvmex-P20

## 已重排机器从 P19 升级
P20 更换了内核和配套模块。更新前先备份配置、短信、通话记录及需要保留的文件。根卷会被覆盖。
确认是 Q10 v1 布局的 44 个数据分区。将 ZIP 解压至 D:\Q10-P20 等短英文路径，在该目录运行 Prepare.cmd，显示 OK 后用 SP Flash Tool 加载 flash-update.xml。用 Download Only，仅选 boot_a、boot_b、rootfs_a。不格式化。请勿直接上传 P20 UBI 至 P19。
原厂 46 分区请用 Q10Pack-P20.exe 和本机原始备份生成专属包。不要使用他人备份。默认后台 192.168.77.1，初始 root / password。CAT-Q10-5G 和 CAT-Q10-2.4G 初始密码 12345678。首次登录请更改。
Q10-P20-LuCI.ubi 仅适用于已安装 P20 同版内核的设备。同内核本地更新如选择保留配置，将一并保留原配置。

## 服务 → IMEI / 工厂调试
已回滚为 P19 版本：读取当前 IMEI 与 modem 写权限补丁状态（md1img_a 第 5 块 0x15efac / 0x1603bc 两个字节、块 MD5、写闸是否放行）。
“写 IMEI”通过 AT+EGMR 提交 15 位号码；需 modem 已解锁（补丁已生效）。
“打补丁（解锁写权限）”会先备份原块到 /root/imei_patch_bak，再擦写 md1img_a 第 5 块两个字节；“回滚”恢复原块。重启后生效。
写 IMEI 属于设备身份信息，请仅在自有设备、合法场景使用。
本版沿用 P19 USB 网卡与充电控制。尚未进行 P20 整包实机冷启动。
