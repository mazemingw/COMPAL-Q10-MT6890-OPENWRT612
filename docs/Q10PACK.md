# Q10Pack 历史打包器

[下载私有归档](https://github.com/mazemingw/COMPAL-Q10-MT6890-OPENWRT612/releases/tag/q10pack-through-lab36) · [打包器源码](../tools/Q10Pack) · [Lab36 说明](LAB36.md)

归档收录 35 个 `Q10Pack*.exe`，合计 4,097,305,600 字节，约 3.82 GiB。附件按原文件名单独保存，可只下载需要的版本。其余 `Check*.exe` 为自动测试程序，`.gz` 为构建缓存，均未收录。发布包内嵌设备相关固件，限本机使用。请保持归档私有。

| 文件 | 数量 | 用途 |
| --- | ---: | --- |
| `Q10Pack-P20-Lab36.exe` | 1 | Lab36 离线测试版 |
| `Q10Pack-P20-Lab8.exe` 至 `Q10Pack-P20-Lab35.exe` | 28 | 对照历史实验版本 |
| `Q10Pack-P20-PPE-Lab6.exe`、`Lab6-AB`、`Lab7-AB` | 3 | 早期 PPE 试验 |
| `Q10Pack.exe`、`Q10Pack-P20-R3.exe`、`Q10Pack-P20-TerminalFix.exe` | 3 | 早期打包工具 |

## 下载与校验

从 Release 下载所需的 EXE 和 `Q10Pack-SHA256SUMS.txt`，在下载目录打开 PowerShell。以下示例只校验文件，不运行程序。

```powershell
$name = 'Q10Pack-P20-Lab36.exe'
$rows = @(Get-Content -LiteralPath .\Q10Pack-SHA256SUMS.txt |
    Where-Object { ($_ -split '  ', 2)[1] -ceq $name })
if ($rows.Count -ne 1) { throw '找不到唯一的校验记录' }
$expected = ($rows[0] -split '  ', 2)[0]
$actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $name).Hash
if ($actual -ne $expected) { throw '文件校验失败' }
Write-Output "校验通过 $name"
```

## 清理构建目录后如何使用

只需重新生成配套升级目录时，下载并校验目标版本即可。已有升级目录中的 XML 使用绝对路径。移动目录后应重新生成，避免引用失效。

Lab36 普通版适用于有电池且已重排为 [44 分区 v1](../layouts/compal-cat-q10-nand-v1.json) 的 Q10。升级前独立备份配置、短信和个人文件。使用 Download Only 模式加载 `flash-update.xml`，确认仅选择 `boot_a`、`boot_b`、`rootfs_a`。写入根分区会清空其中的数据。不要格式化。旧版本的分区、USB 和供电条件需分别核对。

## Lab36 普通版文件摘要

| 文件 | SHA-256 |
| --- | --- |
| Windows 打包器 | `64d4c94895d8aa0ea71e18dc6bdad6a40b7f5168b4c5884f9600900bbaf39fea` |
| 两个启动分区共用的 boot.img | `42648b90b83c3a3deb94f58faa33bc421012bf61892757fdf34f12bc4f964278` |
| rootfs.ubi | `7ec8d8756273aaeee37d7ff5419a0267af5ee9cf30088de172cc6661126692b4` |

校验通过表示文件与归档一致。Lab36 尚未实机启动，本次归档没有逐版重新测试历史程序。
