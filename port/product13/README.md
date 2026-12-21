COMPAL CAT Q10 · PRODUCT13 基带启动修复候选版 · 2026-12-16

仅适用于已完成 Q10 v1 重排的 44 分区设备。原厂布局不能使用这些升级 XML。
先保留本机原始全盘备份。确认原来用的是这台设备自己的备份生成的专属包。
如果曾刷过其他机器的整包、校准区已丢失或不确定数据归属，请停止。升级包无法恢复已被覆盖的原机数据。
请保留出错日志，勿传播旧镜像、完整分区备份、基带私有文件或生成器输出的个人专属包。

一、优先安装小补丁，保留当前配置
适用于内核 6.12.118-q10-openwrt-product2，根目录为 UBIFS 的旧 PRODUCT。请等设备启动完成。
将 Q10-fix.tar.gz 上传至路由器 /tmp/。通过 SSH 或串口执行

cd /tmp && tar -xzf Q10-fix.tar.gz && sh Q10-fix/install.sh

只有见到 Q10_P13_INSTALLED_REBOOT_REQUIRED 后才执行 reboot。
预检时会校验文件并尝试只读读取本机的基带数据，不启动第二套基带。预检失败时保留原系统，勿强行跳过。
补丁更新基带启动组件并移除旧内置私有包，不改变内核或配置。每次启动只在内存中创建基带工作副本。

二、完整升级，和小补丁二选一
升级将覆盖根分区，清除原设置及本机保存的短信、通话记录等，请先备份需要的内容。不要还原旧系统的 /lib/q10 和启动脚本。
将 ZIP 完整解压到短英文路径，例如 D:\Q10-P13。双击 Prepare.cmd，显示 OK 后加载对应 XML。移动目录后须重新运行。
使用 SP Flash Tool v6 的 Download Only。不要格式化，不要刷 PMT，不要在 LuCI 中上传裸 UBI。
已用本版配套 PRODUCT12B boot 的设备，可加载 flash-rootfs.xml，仅勾选 rootfs_a，文件 images/rootfs-p13.ubi。
其他已确认 v1 重排的 PRODUCT 版本可用 flash-update.xml，勾选 boot_a、boot_b、rootfs_a 三项，使内核和模块匹配。
核对 rootfs_a 起始 0x22080000，长度 0x1DE00000。其他分区均不应勾选。
新版默认 USB 后台 192.168.77.1，无线 192.168.78.1 或 192.168.79.1。后台 root / password。
无线 CAT-Q10-2.4G、CAT-Q10-5G，密码 12345678。首次登录请更改默认密码。

三、重启后验证
等待约两分钟，执行

cat /tmp/q10/state
cat /sys/kernel/ccci/boot
grep -E 'Q10_|TIMEOUT|FAILED' /tmp/q10/autostart.log | tail -25
ifstatus cellular | grep -E '"up"|"pending"|"available"'

Q10_LOCAL_FACTORY_READY 说明原机数据导入成功。md1:4 表示基带就绪，蜂窝接口还需 up 为 true，并在客户端关闭移动数据后验证上网。
若仍是 md1:5，记录上述输出和 dmesg | grep -E 'early exception|filename =|line =|assert para'，排查本机 NV 数据、基带固件与硬件版本。
若提示 Q10_PROTECT_READ_FAILED、Q10_NVDATA_READ_FAILED 或 Q10_LOCAL_NVDATA_INCOMPLETE，请停止，核对原机备份。不要借用他人分区。
勿上传完整备份、含号码的短信、设备标识或校准文件。

已知日志在约 37.53 秒出现 early exception，51.88 秒记录 nvram_main.c 第 3362 行断言，早于正常数据拨号。
旧版内置固定基带工作副本。本版从本机 protect、nvdata 只读提取四个卷，并读取本机 nvram、para、proinfo 到内存。
无法仅凭断言确定唯一原因。仍需故障实机验证网络注册和数据连接。
