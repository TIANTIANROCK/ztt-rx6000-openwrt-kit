# 安全公告：uhttpd ubus JSON-RPC 未认证 RCE（GHSA-788h-w5m4-j5xv）

发布日期：2026-12-27  
影响范围：本仓库打包的 `ztt_rx6k` 专版 ImmortalWrt 固件（默认出厂状态）

## 为什么发这份公告

2026-12-23 长亭安全应急响应中心通告了 OpenWrt `uhttpd` 的 ubus JSON-RPC `list` 方法未认证堆内存破坏漏洞（远程代码执行，PoC 未公开）：
- 安全公告：https://github.com/openwrt/uhttpd/security/advisories/GHSA-788h-w5m4-j5xv
- 修复提交：`93b05e0b65d91c23c5aa8fdde378df1f174ec71d`
- 官方修复版本：`uhttpd >= 2026.11.05~93b05e0b`（OpenWrt 25.12.7 起包含）

本仓库打包的固件基于 **ImmortalWrt 18.06-k5.4-SNAPSHOT（内核 5.10.109，2024-10-01 编译）**，实测命中全部前置条件，因此**刷完默认配置即带此漏洞**，必须在刷机后立刻按本文缓解。

## 本机实测证据

| 条件 | 实测值 | 是否命中 |
|---|---|---|
| `uhttpd < 2026.11.05~93b05e0b` | `uhttpd - 2020-11-23-f53a6399-2` | 命中 |
| 安装 `uhttpd-mod-ubus` | `uhttpd-mod-ubus - 2020-11-23-f53a6399-2` | 命中 |
| 暴露 HTTP `/ubus` | `/etc/config/uhttpd` 含 `option ubus_prefix '/ubus'`，进程带 `-u /ubus` | 命中 |
| 匿名访问 | `POST /ubus` 的 `list` 方法无需认证直接返回全部 ubus 对象 | 命中 |

**风险面**：默认防火墙 WAN `input REJECT`，外部网络无法直接触达；但 LAN 侧任意设备均可访问 `192.168.10.1:80/ubus` 触发。若将管理端口暴露到公网或接入不可信网段，即构成未认证 RCE。漏洞发生在认证之前的响应构造路径，**改管理员密码、开 HTTPS 都无法阻止**。

## 为什么不能直接升级修复

1. 官方修复进入 OpenWrt 25.12.7，本固件是 ImmortalWrt 18.06 分支，上游未提供回移植补丁。
2. 固件默认 `/etc/opkg/distfeeds.conf` 混用当前 `lede/snapshots`（内核 6.x）与 `18.06.9` 源，与 5.10 内核不匹配，无法直接 `opkg upgrade uhttpd`；强装内核模块会破坏系统。
3. 彻底修复需要自行交叉编译并回移植 `93b05e0b` 到 2020 版 uhttpd，或换用已修复的新版主线固件（需另写 `ztt_rx6k` DTS）。

## 已验证的缓解措施（刷机后必做）

删除 `ubus_prefix` 配置，让 uhttpd 不再暴露 HTTP `/ubus` 端点：

```bash
uci delete uhttpd.main.ubus_prefix
uci commit uhttpd
/etc/init.d/uhttpd restart
```

验证：`POST http://192.168.10.1/ubus` 应返回 `404 Not Found`，同时 LuCI 登录与页面正常（`HTTP 200`）。

**对本固件的实际影响：零。** 实测 `/www` 与 `/usr/lib/lua/luci` 中没有任何 HTTP `/ubus` 调用；LuCI 后端仅通过本地命令行 `/bin/ubus call` 走 Unix socket，不经过 uhttpd。系统内部 `ubusd` 与 `ubus` 命令完全不受影响。仅当外部程序/手机 App/未来安装的 JS 版 LuCI 插件直接 HTTP 调用 `/ubus` 时才会失效。

**回滚**（如需恢复 HTTP `/ubus`，会重新引入漏洞）：

```bash
uci set uhttpd.main.ubus_prefix='/ubus'
uci commit uhttpd
/etc/init.d/uhttpd restart
```

## 其他安全注意事项

- **默认口令**：`root` / 默认弱口令，刷完立刻 `passwd root`（Web 与 SSH 共用系统账号）。
- **老组件**：OpenSSL 1.1.1o（EOL）、dropbear 2020.81、内核 5.10.109，存在未修复的已知漏洞，不建议将管理口暴露公网或作为边界设备。
- **闭源 MTWiFi**：联发科闭源无线驱动直接编进内核，无源码可审计，是供应链层面的不可验证面。
- **校时**：WAN 未接入时 `sysntpd` 无法校时，系统时间停在 2024-10-01，会影响 HTTPS 证书校验；接上 WAN 后自动同步。
- **行为面审计**：已对运行时系统做启动项、cron、账号、SSH 公钥、进程、监听、外联与特征字符串排查，未发现恶意代码、后门或预置外联；但闭源驱动与编译环境无法逐字节验证。

## 参考

- https://github.com/openwrt/uhttpd/security/advisories/GHSA-788h-w5m4-j5xv
- https://github.com/openwrt/uhttpd/commit/93b05e0b65d91c23c5aa8fdde378df1f174ec71d
- https://lists.openwrt.org/pipermail/openwrt-announce/2026-December/000092.html
