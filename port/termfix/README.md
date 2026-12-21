# Q10 P20 TerminalFix · 2026-12-17

原版独立 ttyd 的日志出现 “refuse to serve WS client from different origin due to the --check-origin option”。旧页面加载后会停在 Press ↵ to Reconnect。新页面使用本地 xterm.js，通过 LuCI 的 q10term RPC 访问设备上的伪终端。无需开放 7681 端口或在终端内重复登录。页面不保存密码。仅向完全受信任的管理员授予 q10-pty-admin 写权限，授予后可执行 root 命令。优先用 HTTPS，HTTP 会明文传输命令和输出。

## 修复已经装好的 P19、P20

如已安装热修复，只需在浏览器强制刷新 LuCI。旧会话未取得新权限时，请退出并重新登录 LuCI 一次。

手动安装时先核对下载文件 SHA256。将 Q10-TerminalFix-P19-P20.tar.gz 上传到 /tmp，再通过 SSH 或串口执行下面的命令。不要将热修复压缩包上传到固件升级页。

    d=$(mktemp -d /tmp/q10term.XXXXXX) && cd "$d" && tar xzf /tmp/Q10-TerminalFix-P19-P20.tar.gz && sh install.sh

安装会备份旧页面到 /etc/q10/terminal-before-fix，停止旧的 q10-terminal 实例，重载 rpcd，无需重启系统。进入「系统 → 命令行终端」点击「开启终端」。单次最长 15 分钟，停止请求 45 秒后回收，每台设备同时最多两个窗口。退出使用后请点「关闭终端」。

## P20 镜像选择

已安装原版 P20 可在「系统 → 备份与更新」上传 Q10-P20-TerminalFix-LuCI.ubi。请先备份重要数据。
P19 仅修复终端可安装上面的热修复。如要完整升级至 P20，已重排的 44 分区机器使用 Q10-P20-TerminalFix.zip，按包内 README 操作，更新 boot_a、boot_b、rootfs_a，不格式化。原厂 46 分区使用 Q10Pack-P20-TerminalFix.exe 和本机原始备份生成专属包。

实机 P19 已验证 HTTP、HTTPS 管理员登录、终端输入与输出、窄屏调整、Ctrl+C 和关闭。P20 已验证镜像回读、离线签名及分发包一致性，尚未整机刷入冷启动。
