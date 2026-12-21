COMPAL CAT Q10 · PRODUCT15 测试版 · 2026-12-16

只适用于 COMPAL CAT Q10 MT6890，v1 重排后 44 个分区，mtd43 为 rootfs_a，起点 0x22080000，长度 0x1DE00000。
原厂 46 分区不能直接刷此更新包。请用 Q10Pack.exe 选择本机备份，校验后生成专属包。不要分享专属包或使用别人的 nvdata。
若原备份 nvdata 结构异常，仅可补充同一台设备原机单独回读的 44 MiB nvdata，起点 0x08400000，长度 0x02C00000。没有有效回读时停止。

一、从旧内核完整升级
先备份配置、短信、通话记录和个人文件。以下完整更新会清空根分区。
把 ZIP 解压到 D:\Q10-P15 这样的短英文目录。运行 Prepare.cmd，提示 OK 后加载 flash-update.xml。
SP Flash Tool 选择 Download Only，仅勾选 boot_a、boot_b、rootfs_a。不要格式化，不写分区表。目录移动后重新运行 Prepare.cmd。
flash-rootfs.xml 仅写 rootfs_a，只供已有 P15 修复内核的设备使用。
本版保留 6.12.118-q10-openwrt-product2 ABI，boot 回移 Linux v6.12.121 的 net/ipv6/ipv6_sockglue.c 改动，移除 IPV6_ADDRFORM，保留 IPv6。
参见 https://security-tracker.debian.org/tracker/CVE-2026-143466
本版 boot 可使用 grep q10p15 /proc/version 核对构建标记。旧 boot 仅升级 UBI 不会得到此内核修复。

二、LuCI 日常更新
系统 → Q10 本地升级。选择单独提供的 Q10-P15-LuCI.ubi 或后续配套签名文件。不要上传 images 内的裸 UBI，不要把 LuCI 专用镜像交给 SP Flash Tool。
上传后核对版本与摘要，选择是否保留配置，确认后等待自动重启。保持稳定供电，单根卷没有断电自动回滚。出现异常应使用串口查看原因，必要时使用完整包恢复。
只更新根卷，适用于同内核和分区布局。保留项包括 /etc/config、登录密码、SSH 主机密钥、HTTPS 证书、计划任务、hosts、rc.local 和 sysupgrade.conf。请另存软件数据、短信、通话记录和流量历史。
P14 需要先安装一次升级入口时，把本目录 Q10-bridge.tar.gz 上传到 /tmp，SSH 或串口执行
cd /tmp && tar xzf Q10-bridge.tar.gz && sh Q10-bridge/install.sh
看到 P14 bridge installed 后重启，使用 HTTPS 进入。此路径不会更新 boot，旧内核仍需单独更新。本次建议使用完整升级。

三、首次登录与检查
USB 管理 https://192.168.77.1/ ，无线 https://192.168.78.1/ 或 https://192.168.79.1/ 。
初始 root / password，CAT-Q10-2.4G 与 CAT-Q10-5G 初始密码 12345678，请立即更改。
管理界面支持 HTTP 和 HTTPS。通过 http://192.168.77.1/ 打开时使用 HTTP 和 WS，口令和命令明文传输，仅限可信网络。终端只允许管理网 IPv4，按需打开，使用 7681 端口，协议跟随管理页面，单连接 15 分钟。若提示证书错误，请在新窗口核对设备证书，避免同时开两个终端。
服务 → 流量统计使用 nlbwmon，流量卸载可能影响计数。5 GHz 默认 HE80，2.4 GHz 保留 HT20。连接模式还取决于客户端和无线固件。
Q10 基带状态显示 USB 对端推测。DHCP 特征不足时可从 USB 管理地址打开页面辅助判断。主机模式会识别已枚举的外接网卡，模式仍需手动保存并重启。
切换 SIM 时会确认状态、清理缓存并限次重拨。自定义 APN 请核对运营商。频段与小区控制页顶部显示当前主频段、CA 组合、PCI 和信号，留意采样时间。
已做 QEMU 启动、模拟 NAND 卷更新和 HTTP、HTTPS WebSocket 登录提示测试。尚未实机验证整套升级、射频及换卡。
