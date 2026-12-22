# Q10 P20 Lab45

基于 Lab44 的实验版。刷机范围、备份和切换方法见 [说明.txt](说明.txt)。本地打包物含设备相关数据，请勿上传。默认 Design、简体中文、FW4 软件卸载和自动充电电流。

## 修改与复核

- rpc-reply.py 修补 rpcd d99f703e 的 exec 和 plugin。Lab44 栈显示回复缓冲区为空，不能从单个栈还原首次清空原因。test-reply.c 检查空指针和零初始化缓冲区，test-rpc.py 在隔离 ubus 上检查并发、超时及会话保留。
- q10-sqm 仅接管蜂窝数据接口，双向 CAKE 默认使用设定速率的 90%。test-sqm.sh 使用 Linux 主机 tc、虚拟网卡和独立网络命名空间。未在 Q10 测量吞吐、CPU 或负载延迟。既有硬件连接需关闭或老化。
- 泰尔测速展示识别接口返回的 IP，各测试方向使用半秒采样，含预热。test-trend.cjs 复查打包页面。供电页、RPC 和驱动均移除手动电流试验。
- [Nightfall 1.30.33](https://github.com/Nikolai752/nightfall-openwrt/tree/b870d7f14526786fab880aced462f0ef7bac456d) 由 nightfall.py 装入并验证中文目录。保留 Q10 概览，未装监控服务，个性化仅本地保存。许可证和修改声明位于固件 /usr/share/doc/luci-theme-nightfall。

## 构建记录

在项目根目录执行。沿用 Lab28 内核和根文件系统基线、P20 签名脚本与 Lab44 运行库。Windows 侧执行 python port/lab45/prepare.py 后进入 out/lab45/taier 执行 go test ./...，再设置 CGO_ENABLED=0、GOOS=linux、GOARCH=arm64，执行 go build -trimpath -ldflags "-s -w" -o ../q10-taier-meter . 并将结果传至 Linux 同名输出目录。

构建缓存位于 out/lab45。vendor.tar 包含 OpenWrt 的 rpcd d99f703e、ubus 24864e78、libubox ff13b89e、uci 66127cd7、json-c 0.18、musl 1.2.5 和 iproute2 6.12.0 源码压缩包。分别解到 src，保留 rpcd.tar.gz。theme.tar.gz 用上面固定提交执行 git archive -o theme.tar.gz HEAD luci-theme-nightfall LICENSE NOTICE 生成。lmo.tar.gz 包含 LuCI openwrt-25.12 分支 modules/luci-base/src 下的 po2lmo.c、lib/lmo.c 与 lib/lmo.h。编译 po2lmo 只需要 lmo.c 中的 sfh_hash。

~~~sh
cd out/lab45
tar xf lmo.tar.gz
cd lmo
sed -e '/^#include "plural_formula.h"/d' -e '/^uint32_t lmo_canon_hash/,$d' lib/lmo.c >lib/hash.c
gcc -O2 po2lmo.c lib/hash.c -o po2lmo
cd ../src/musl-1.2.5
CC=aarch64-linux-gnu-gcc ./configure --target=aarch64-linux-musl --prefix="$PWD/../../musl" --disable-shared
make -j8 AR=aarch64-linux-gnu-ar RANLIB=aarch64-linux-gnu-ranlib
make install AR=aarch64-linux-gnu-ar RANLIB=aarch64-linux-gnu-ranlib
cd ../../../..
bash port/lab45/build-tc.sh
bash port/lab45/build-rpc.sh
bash port/lab45/kernel.sh >out/lab45/kbuild.log 2>&1
bash port/lab45/build.sh >out/lab45/firmware.log 2>&1
bash port/lab45/test-firmware.sh
sudo unshare --mount --net --propagation private sh -ec '
 mount -t tmpfs tmpfs /run
 mount -t tmpfs tmpfs /tmp
 mount -t sysfs sysfs /sys
 bash port/lab45/test-sqm.sh
 python3 port/lab45/test-rpc.py'
~~~

Windows 取回镜像、设备树、配置、测试报告与 LuCI 文件，执行 stage.py、tools/Q10Pack/build.ps1 -P20Lab45、generate-update.ps1。使用 release.py 对生成目录做签名检查并输出打包器，verify_release.py --update-only 对照 NAND v1 逐分区复核。不要用旧镜像搭配本版散列。
