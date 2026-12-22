# 在仁宝 CAT Q10 上运行 OpenWrt

这个仓库记录了我们把 Linux 6.12 移植到仁宝 CAT Q10（MediaTek MT6890）的过程。最新实验版本为 **P20 Lab45**，内核基于 Linux 6.12.118。默认 GitHub Actions 仍然构建 Lab25 的独立源码基线。

## P20 Lab45

[Lab45 源码与构建记录](port/lab45/README.md)包含 rpcd 异步回复修复、双向 CAKE 整形、泰尔测速曲线和 Nightfall 简体中文主题。供电管理使用自动电流策略。默认主题为 Design，默认转发为 FW4 软件卸载。软件低延迟和 PPE 硬件加速按需切换。

Lab45 已完成离线并发、故障注入、虚拟网卡队列及镜像校验。实际蜂窝负载延迟和 LuCI 长时间稳定性仍需上机验证。完整固件依赖本地构建树、厂商组件与签名材料。刷机前请阅读[配套说明](port/lab45/说明.txt)，备份配置与短信。

| 版本 | 源码和验证记录 |
| --- | --- |
| Lab37 至 Lab39 | [软件转发与短信](port/lab37/说明.txt) · [21700/50E](docs/LAB38.md) · [网页通话和电池曲线](docs/LAB39.md) |
| Lab40 至 Lab42P | [Lab40](port/lab40) · [Lab41](port/lab41) · [基带恢复与 TCP 建连](docs/LAB42.md) · [PPE 实测](docs/LAB42P-live.md) |
| Lab43 至 Lab45 | [尾包与统计](docs/LAB43.md) · [Lab43 实测](docs/LAB43-live.md) · [Lab44 概览](port/lab44/说明.txt) · [Lab45](port/lab45) |

## P20 Lab36

[Lab36 源码](port/lab36)包含 LuCI 概览分卡加载、按需采样、流量统计缓冲调整和快充退档诊断。离线验证范围与上机注意事项见[测试说明](port/lab36/说明.txt)。本次归档包含早期实验和 Lab26 至 Lab36 的源码，保留各版本原有的本地构建路径。

Lab36 的内核和根文件系统脚本依赖本地 Lab28 构建树、历史固件、测速组件和签名材料。仅克隆仓库无法生成完整可刷镜像。仓库不收录原机备份、构建缓存及签名私钥。

[Q10Pack 历史打包器](https://github.com/mazemingw/COMPAL-Q10-MT6890-OPENWRT612/releases/tag/q10pack-through-lab36)按原文件名和 SHA-256 归档。打包器内嵌固件，限配套设备使用，请保持仓库私有。旧版的分区和供电要求需逐版核对。

如果你手上只有一台电脑，也可以跑完默认构建。它会生成 ARM64 内核、Q10 设备树、内核模块和 OpenWrt 文件覆盖包。**这些文件不能直接交给刷机工具。** 完整固件还需要匹配的根文件系统、厂商固件和签名材料。

| 目标 | 从这里开始 |
| --- | --- |
| 测试 Lab36 的概览、USB 和流量统计 | [Lab36 变化、验证范围与复测步骤](docs/LAB36.md) |
| 在干净的 Linux 环境编译 | [Lab25 构建说明](docs/BUILD.md) |
| 下载历史打包器并核对文件 | [归档清单与恢复方法](docs/Q10PACK.md) |
| 查看项目分工和提交记录 | [贡献者](CONTRIBUTORS.md) |

## 从干净环境构建 Lab25

有仓库访问权限的同学可以直接打开 [GitHub Actions](https://github.com/mazemingw/COMPAL-Q10-MT6890-OPENWRT612/actions/workflows/build.yml)，选择 **Run workflow**。任务成功后，在运行页面底部下载 `q10-p20-lab25-linux-6.12.118`。

本地编译推荐用 Ubuntu 24.04。进入仓库根目录后执行下面几条命令，第一次构建会下载并校验 Linux 源码。

```bash
sudo apt-get update
sudo apt-get install -y build-essential gcc-aarch64-linux-gnu libc6-dev-arm64-cross \
  flex bison bc libssl-dev libelf-dev patch xz-utils device-tree-compiler \
  curl ca-certificates python3 nodejs
bash ci/lab25/test.sh
JOBS=4 bash ci/lab25/build.sh
(cd "$(cat out/source-lab25.last)" && sha256sum -c SHA256SUMS)
```

具体产物、离线构建、附加工具和 Windows 生成器见[构建说明](docs/BUILD.md)。

## Lab25 改了什么

Lab24 上有人遇到插入 RTL8156 后概览停在加载页，重启后 CPU 调频也一直处于暂停状态。Lab25 把 USB 主控的初始化提前到开机阶段，给概览的供电和 USB 查询加了超时，并区分正常关机、调频校验中断和跑分失败。

我们已经在干净的 Linux 源码上编译过这套改动。网卡长时间带载、主从反复切换、无电池冷启动和 PPE 硬件转发，还需要在真机上分别确认。[测试记录与复测方法](docs/LAB25.md)里写了该看哪些数据。

## 从哪里读代码

| 想了解的内容 | 入口 |
| --- | --- |
| 内核补丁、配置和设备树 | [内核改动](ci/linux.patch) · [新增驱动](ci/linux) · [配置](ci/config) · [DTS](ci/q10.dts) |
| 充电、OTG 和 USB 角色切换 | [Lab36 供电驱动](port/lab36/q10_power.c) · [USB 切换服务](port/lab36/q10-role) · [USB 3 问题定位](USB3-ROOT-CAUSE.md) |
| CPU 调频和跑分 | [调频驱动](port/lab18/q10_dvfs.c) · [启动校验](port/lab25/q10-dvfs) · [CoreMark](port/lab25/q10-bench) |
| 基带、PPE 和 Wi-Fi | [CCCI](ci/linux/drivers/misc/mediatek) · [PPE](ci/linux/drivers/net/q10ppe) · [NXP](ci/nxp-mwifiex) |
| LuCI 页面和后台服务 | [Lab36 概览](port/lab36/index.js) · [采样脚本](port/lab36/q10-summary) · [Lab25 文件映射](ci/lab25/overlay.json) |
| NAND 和 Windows 打包 | [44 分区布局](layouts/compal-cat-q10-nand-v1.json) · [Q10Pack](tools/Q10Pack) |

## 如果准备上机

先核对机器和分区表。这个分支针对已经重排的 44 分区布局，`rootfs_a` 是 `mtd43`。原厂 46 分区设备不能照搬这里的地址。请单独保管自己的完整备份，切勿混用其他机器的身份、校准或分区数据。

[早期移植记录](HISTORY.md)和[开发备忘](DEVELOPMENT-BACKLOG.md)保留了当时的试验过程。旧记录里的路径、版本号和刷写方法只适用于对应阶段。
