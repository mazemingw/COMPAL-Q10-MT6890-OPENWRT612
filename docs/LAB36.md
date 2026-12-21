# P20 Lab36 实验记录

Lab36 延续 Lab35 的 USB 角色切换和 PPE 策略，优先处理 Lab34 运行期间反馈的 LuCI 概览卡顿。测试包适配已重排的 Q10 NAND v1 布局，内核基于 Linux 6.12.118。**目前只完成离线验证。**

## 概览为什么会等

旧页面在所有卡片和网络查询结束后才显示首屏。端口卡每轮还要读取内核日志、扫描连接表并获取电源数据。Lab34 日志没有浏览器逐项耗时，无法锁定当时最慢的请求。

| 改动 | 如何复测 |
| --- | --- |
| [概览入口](../port/lab36/index.js)按卡片独立显示，阻止同一卡片重复发起未完成的请求 | 在测速下载时打开概览，分别记录首张卡和最后一张卡显示的时间 |
| [后台采样](../port/lab36/q10-summary)按需更新电池和端口，快照满 4 秒后再查询会触发更新，超过 12 秒不再返回旧值 | 首次打开可能短暂等待读数。收起卡片后再展开，观察数据是否刷新 |
| [端口采集](../port/lab36/q10-ports)将无线功率和连接计数另缓存 15 秒 | 端口与连接数的采样时间可能不同。需要详细记录时到“5G 模组 → 基带与 USB”导出诊断 |
| [统计配置](../port/lab36/patch.py)将 nlbwmon 接收缓冲和系统接收上限设为 2 MiB，保留 30 秒刷新间隔 | Lab34 曾出现三次 Netlink 接收失败。按相似连接负载对比日志和统计完整性 |
| [快充跟踪](../port/lab36/fast.c)区分输入、电池、充电策略和温度等退档原因 | 退档时记录“供电管理”显示的原因、时间和对应日志。保护阈值保持不变 |

## 默认设置与边界

- 默认开启 5 GHz，关闭 2.4 GHz。默认软件流量卸载。启用 Q10 PPE 后需结合绑定数、回包入队和丢弃计数判断实际工作情况。fw4 原生硬件卸载与 Q10 PPE 分开统计。
- 有电池的普通版默认自动切换 USB 主从角色。P16 直供电版仅支持从机。切换保存的模式后需重启，实机插拔时可通过 Wi-Fi 观察状态。
- Wi-Fi 解除关联、基带启动提示、串口溢出与快充实际退档原因仍需实机复测。当前离线测试无法给出实机页面提速比例或硬件转发吞吐量。

## 如何运行检查

在 Linux 环境中，从仓库根目录运行以下源码测试。需要 Python 3、GCC、Bash 和 Node.js 22。脚本会使用临时目录和模拟输入。

```bash
bash port/lab36/test.sh
python3 port/lab36/test-xmit.py
node port/lab36/test-ui.cjs
node port/lab36/test.cjs
```

完整构建还需要保留原实验环境。以下步骤说明各脚本的依赖关系。

1. [kernel.sh](../port/lab36/kernel.sh) 从 `out/lab28/tree` 指向的配套内核树增量构建。需要 ARM64 交叉工具链、早期文件系统和 QEMU。
2. [build.sh](../port/lab36/build.sh) 使用 `out/lab28/last`、`out/p20-r4/last`、P19 验证工具、Lab34 测速组件及本地签名材料制作和回读根文件系统。测速组件的生成逻辑见 [prepare.py](../port/lab36/prepare.py)。
3. [test-early.py](../port/lab36/test-early.py) 和 [test-summary.py](../port/lab36/test-summary.py) 依赖生成的 ARM64 文件树。[test-index.cjs](../port/lab36/test-index.cjs) 和 [check-views.cjs](../port/lab36/check-views.cjs) 默认读取 `out/lab36` 下的页面文件。
4. [stage.py](../port/lab36/stage.py) 校验构建结果并封装启动镜像。随后在 Windows 运行 [Q10Pack 构建脚本](../tools/Q10Pack/build.ps1)，参数为 `-P20Lab36`，最后核对签名、分区表和文件摘要。

清理 Windows 工作区的 `out` 会移除本地编译结果及测试日志。需要重新生成升级目录时可直接使用[归档打包器](Q10PACK.md)。只下载 EXE 无法恢复上述 Linux 构建树。GitHub Actions 的 Lab25 测试结果仅覆盖 Lab25。
