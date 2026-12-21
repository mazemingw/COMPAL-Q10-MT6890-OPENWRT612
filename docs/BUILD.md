# Q10 构建指南

| 版本 | 构建入口 | 所需输入 |
| --- | --- | --- |
| Lab25 | [GitHub Actions](../.github/workflows/build.yml) 或下文的本地命令 | 本仓库、上游 Linux 源码和工具链 |
| Lab36 | [实验版本构建流程](LAB36.md) | 额外需要 Lab28 构建树和配套固件等本地输入 |
| 已打包的历史版本 | [Q10Pack 归档说明](Q10PACK.md) | 重新下载对应打包器并核对 SHA-256 |

## 独立构建 P20 Lab25

如果只想修改驱动或 LuCI，先跑默认构建就够了。它不需要连接 Q10，也不需要上一版的构建目录、刷机备份或签名私钥。

## 准备环境

下面的命令在 Ubuntu 24.04 上运行。建议用普通用户，选一个路径里没有空格的目录。仓库目前需要访问权限，克隆前请先登录有权限的 GitHub 账号。

```bash
git clone https://github.com/mazemingw/COMPAL-Q10-MT6890-OPENWRT612.git
cd COMPAL-Q10-MT6890-OPENWRT612
git rev-parse HEAD
sudo apt-get update
sudo apt-get install -y build-essential gcc-aarch64-linux-gnu libc6-dev-arm64-cross \
  flex bison bc libssl-dev libelf-dev patch xz-utils device-tree-compiler \
  curl ca-certificates python3 nodejs
```

## 编译和校验

```bash
bash ci/lab25/test.sh
JOBS=4 bash ci/lab25/build.sh
out=$(cat out/source-lab25.last)
(cd "$out" && sha256sum -c SHA256SUMS)
```

`test.sh` 会用模拟寄存器和临时目录测试供电、USB、调频、跑分缓存和 LuCI 页面。它不会往设备写数据。`JOBS` 是并发编译任务数，内存紧张可以改成 2。

构建脚本每次都在 `build/` 下建一个新目录。它先校验上游源码，再应用 [Linux 补丁](../ci/linux.patch)，复制 [新增源码](../ci/linux)和 [Lab25 供电驱动](../port/lab25)，最后编译内核和外部模块。只应用补丁会缺文件，例如 NXP 的 Kconfig。请从 [build.sh](../ci/lab25/build.sh) 进入。

如果已有 Linux 6.12.118 的原始压缩包，可以离线构建。校验失败时，请核对压缩包版本和来源。

```bash
LINUX_TARBALL=/data/sources/linux-6.12.118.tar.xz JOBS=4 bash ci/lab25/build.sh
```

| 产物 | 用途 |
| --- | --- |
| `Image` | ARM64 内核，默认不嵌入早期根文件系统 |
| `mt6890-q10-lab25.dtb` | 从 [ci/q10.dts](../ci/q10.dts) 重新编译的板级设备树 |
| `modules.tar.gz` 和 `modules.list` | 内核树内模块和路径清单 |
| `external/` | NAND、PMT、CPU 时钟、调频、实频、温度、射频 PMIC、NXP mlan 和 moal 共 9 个模块 |
| `config`、`Module.symvers`、`kernel.release` | 排查模块与内核是否匹配 |
| `q10-root` | 早期启动时使用的 ARM64 静态工具 |
| `openwrt-overlay.tar.gz` | 启动脚本、RPC、Lua、LuCI 页面和访问权限配置 |
| `SHA256SUMS` | 核对这次构建的产物 |

请保留 Git 提交号和编译器版本。构建日期、编译器、设备树字符串表和卷标识都可能改变文件摘要。这套流程复现的是源码和编译步骤，不保证与原发布包逐字节相同。

## 修改 LuCI 或后台服务

有些文件和驱动一起维护，路径写在 [overlay.json](../ci/lab25/overlay.json) 中。找不到页面时先查这个文件。例如“基带与USB”对应 `port/lab25/overview.js`。其余文件放在 [overlay](../ci/lab25/overlay) 下，目录结构和设备一致。

只改页面时，可以单独组装覆盖目录，省去内核编译。目标目录必须尚不存在。

```bash
mkdir -p out
python3 ci/lab25/overlay.py out/my-overlay
bash ci/lab25/test.sh
```

## 编译用户空间工具

安装 Go 后即可编译只读工厂信息工具、语音服务、终端适配器、UBI 工具和文件传输服务。GitHub Actions 也会执行这一步。

```bash
sudo apt-get install -y golang-go
bash ci/lab25/userspace.sh
```

程序和校验清单会写入 `out/helpers-lab25.*`。对有自己签名环境的开发者，`Q10_PUBLIC_KEY_HEX` 可以传入 64 位十六进制的 Ed25519 **公钥**，用来编译 `q10-image`。请勿传入私钥。另可设置 `SQLITE_SRC`，指向包含 `sqlite3.c` 和 `sqlite3.h` 的 SQLite amalgamation 目录，以编译历史记录和身份信息工具。

## 需要内嵌启动环境时

准备一个本地目录，放入静态 ARM64 `busybox`、`regulatory.db` 和配套的 `regulatory.db.p7s`。BusyBox 需要支持 [initramfs 清单](../ci/initramfs.list) 中的命令，包括 `insmod` 和 `switch_root`。

```bash
Q10_INIT_FILES=/data/q10/early JOBS=4 bash ci/lab25/build.sh
```

这一步会把本次编译的两个 NAND 模块、`q10-root` 和 [启动脚本](../port/lab25/init) 一起放进内核。输出仍然是 Linux `Image`，还没有封装为设备引导器使用的 `boot.img`。

## 从已有的 Lab25 根目录生成 UBI

这个选项适合手里已经有干净构建目录的维护者。需要匹配 P20 的完整 ARM64 OpenWrt 根目录，其中已经装好 LuCI、12 个配套模块、CoreMark、基带运行环境、NXP 固件和原生服务。普通 OpenWrt 的空白根目录不具备这些条件。不要把正在使用的路由器根目录或含个人配置的备份当作发布底包。

```bash
sudo apt-get install -y mtd-utils
bash ci/lab25/rootfs.sh /data/q10/lab25-clean-root "$(cat out/source-lab25.last)"
```

脚本复制一份底包，再合入覆盖文件和新模块，更新模块链接及校验清单。输出在 `out/unsigned-lab25.*/rootfs.ubi`。该文件没有 LuCI 升级签名，也没有经过上机验证。脚本会保留输入根目录中的其他内容，分享前应另外检查隐私数据。

## Windows 上编译 Q10Pack

[Q10Pack](../tools/Q10Pack) 用于把已经配套的镜像封装为 Windows 生成器。它需要 .NET SDK 的 Roslyn 编译器和 .NET Framework 4.x 的 WPF 组件。下面的命令在仓库根目录用 PowerShell 执行。

| 位置 | 需要准备的文件 |
| --- | --- |
| `out\lab25\boot\` | Lab25 配套的 `boot.img` |
| `out\lab25\` | 同一版本的 `rootfs.ubi` |
| `-BaseDir` | 对应 44 分区布局的 `scatter-full.xml` |
| `-FirmwareDir` | `flash-update.xml`、`DA_Q10_FULL_RECOVERY.bin`、`flash.xsd` |

```powershell
powershell.exe -NoProfile -File .\tools\Q10Pack\build.ps1 -P20Lab25 `
  -BaseDir D:\Q10\base -FirmwareDir D:\Q10\flash
```

产物是 `out\q10pack\Q10Pack-P20-Lab25.exe`。脚本按发布时登记的哈希检查镜像和配套资源。重新构建的 UBI 摘要通常会变化，不能直接替换原版文件。若看到 `Asset mismatch`，请先核对文件来源和版本配对。

## 仓库里没有哪些东西

仓库包含 NXP [mwifiex](https://github.com/nxp-imx/mwifiex) 的 GPL-2.0 驱动源码，基线提交为 `84ca65c9ff935d7f2999af100a82531c22c65234`，适配步骤见 [wifi.py](../ci/lab25/wifi.py)。Wi-Fi 芯片仍需单独的运行固件。

厂商基带程序、无线固件、刷机 DA、设备备份、校准分区、发布私钥和完整发布镜像都不随源码分发。仓库根目录下旧版 `port/*/build.sh` 里有增量构建和签名流程，供追溯历史使用。首次构建请使用本文的 `ci/lab25/` 脚本。
