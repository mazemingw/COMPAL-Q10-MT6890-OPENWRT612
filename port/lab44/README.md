# Lab44 概览增量

在下一版 rootfs 的 Lab43 基础补丁之后、生成 LuCI 缓存之前运行一次。保持 Lab43 镜像、签名和原版校验不变。

```sh
python3 port/lab44/patch.py "$r"
node port/lab44/test-overview.cjs "$r/www/luci-static/resources/view/status/include"
```

此处 r 指向待打包的解包根目录。Lua 测试使用设备自带的 luci.jsonc 和 /proc/stat，读取已应用补丁的 q10-radio.lua。以下命令在测试系统的根目录下运行，test 指向 test-overview.lua。只在内存中载入模块。

```sh
{ echo 'local radio=(function()'
  cat /usr/lib/q10/q10-radio.lua
  echo
  echo 'end)()'
  cat "$test"
} | lua -
```

下版复制 Lab43 的全量回读测试时，将 check-views.cjs 中要求展示调频行的旧断言替换为本目录的隐藏及采样断言。CPU 使用率按相邻快照的总时钟差扣除 idle 和 iowait 计算。初次打开、计数重置或超过 30 秒未刷新时重新采样。没有新增轮询、等待或 AT 命令。频段展示复用原生载波顺序，保留重复频段与 PCI。带宽解码依据 [联发科 MIPC 头文件](../../reference/sdk-mipc/include/common/mipc_msg_tlv_const.h#L11011)，只用于 EDMFAPP，其他来源缺少带宽时不做推断。
