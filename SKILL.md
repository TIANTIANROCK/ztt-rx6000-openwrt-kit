---
name: ztt-rx6000-flash
description: 给 AI Agent 执行的 ZTT RX6000（中国移动定制版，MT7621 + MT7915 AX1800）免拆刷机与救砖操作指南。仅在确认设备型号为 ZTT RX6000 时使用；内置 Breed 与 ztt_rx6k 专版 ImmortalWrt 固件，无需外部网盘下载。
---

# ZTT RX6000 免拆刷机 Runbook（AI 可执行）

本文件是给 AI Agent 读的操作协议。每一步都附「预期结果」和「失败分支」。**不要跳步，不要猜参数，不要在未备份时写入 Bootloader。**

## 0. 适用范围与身份核验

**只适用于**：机身标签为「中天宽带技术有限公司 / 型号 RX6000 / 中国移动定制」的设备，主板 `MT7621A + MX30LF1G18AC 128MB NAND + MT7915(AX1800)`，原厂网关 `192.168.10.1`。

**严禁用于**：中兴 ZTE RX6000、其他运营商同名 RX6000、任何非上述硬件的设备。这些设备可能同型号名但闪存/分区/无线校准完全不同，刷入即砖。

身份核验（Step 0）：
1. 让用户读机身标签并口述型号、制造商、MAC。
2. 用网线接路由器 **LAN 口**（不是 WAN 口）到电脑，电脑设 DHCP 或 `192.168.10.x/24`。
3. 执行 `ping -n 2 192.168.10.1` 与 `curl -sI http://192.168.10.1/cgi-bin/luci`。
4. 用标签上的默认账号密码登录原厂 LuCI（用户名通常为 `user`）。
5. 确认 `/proc/mtd` 含 `Bootloader` / `Factory` 分区、容量 128MB NAND。

任一不符 → **停止**。

## 1. 不可修改的硬参数

| 参数 | 值 | 来源 |
|---|---|---|
| 原厂管理 IP | `192.168.10.1` | 机身标签 |
| 原厂 ping 注入点 | `/cgi-bin/luci/;stok=<STOK>/api/ZRnetwork/ping?url=<payload>` | 原厂 LuCI |
| 免拆 root telnet | `192.168.10.1:2323` | `telnetd -l /bin/sh` |
| Breed IP / telnet | `192.168.1.1` / `23` | `breed-mt7621-xiaomi-r3g.bin` |
| Breed 进入方式 | 断电 → 按住 Reset 插电 → 保持 5 秒松开 | 人工动作 |
| 专版 kernel | `0x200000`，长度 `0x500000`（5 MiB） | `ztt_rx6k` DTS |
| 专版 rootfs | `0x700000`，UBI，128KB 对齐 | `ztt_rx6k` DTS |
| 开机自启 | `autoboot.command=boot flash 0x200000` | Breed env |
| 成品网关 / SSH | `192.168.10.1` / `root` + 标签或默认口令 | 专版固件 |

**禁止事项**：
- 禁止从原厂 Web 直接上传第三方固件（会覆盖 Breed）。
- 禁止刷 OpenWrt 官方 `jcg_q20` 固件（内核/DTS 与 Breed r3g 布局不匹配，实测起不来）。
- 禁止用 Breed Web 的 `xiaomi_r3g_*` 布局刷专版整包（布局不对）；必须用本仓库的 `stage2_firmware.py` 走 telnet + `nand write verify`。
- 禁止在备份 `factory`（含 MAC 与无线校准）之前写 Bootloader。

## 2. 环境准备

本仓库已打包全部二进制，无需访问任何网盘。

```bash
# 1) 查看本机有线网卡 IP（假设路由器在 192.168.10.x）
ipconfig | findstr /i "192.168.10"

# 2) 启动本地 HTTP 服务，把 SERVER_IP 设为该有线 IP
SERVER_IP=<本机有线IP> python scripts/serve.py --ip <本机有线IP>

# 3) 若本机 WLAN 也占用 192.168.1.0/24，额外设 HOST_IP 强制走有线
export SERVER_IP=<本机有线IP>
export HOST_IP=<本机有线IP>
```

新开终端执行后续命令，保持 `serve.py` 运行。

**隐私约束**：真实 MAC、标签密码、宽带账号、备份分区文件一律不得提交到 git、不得写入公开 issue、不得贴到聊天窗口。本仓库脚本全部通过环境变量接收这些值。

## 3. 决策树

```
原厂 LuCI 能登录？
├─ 是 → 免拆路线（本指南默认，Step 3 → 4 → 5 → 6 → 7）
└─ 否 → 硬件 TTL 路线（需 USB-TTL 夹 + 拆机，本仓库不覆盖；
         先取得原厂 root shell 后再从 Step 4 继续）
```

## 4. Step 3 — 免拆获取 root shell

```bash
python scripts/probe.py --user user --password '<标签默认密码>'
```

原理：原厂 `api/ZRnetwork/ping` 的 `url` 参数未过滤，注入 `$(/usr/sbin/telnetd -l /bin/sh -p 2323 &)`。

- **预期**：`LOGIN OK` → `INJECT status=200` → `ROOT TELNET READY on 192.168.10.1:2323`
- **失败分支**：
  - 登录失败 → 核对标签密码；部分新批次（硬件 V1.0 / 软件 V1.0.2）取消了保留配置升级，仍不影响本注入点。
  - telnet 未开 → 确认设备确实为 ZTT RX6000 原厂系统，检查 `/usr/sbin/telnetd` 是否存在。

## 5. Step 4 — 强制备份（不可跳过）

```bash
# --mac 填机身标签 MAC，仅用于校验 factory 分区，不上传
python scripts/backup.py --mac <AA:BB:CC:DD:EE:FF> --server-ip <本机有线IP>
```

- **预期**：5 个分区落盘到 `backup/`，`mtd2_Factory.bin` 内含标签 MAC，输出 `BACKUP COMPLETE`。
- **失败分支**：任一分区 0 字节或 MAC 未命中 → **立即停止**，不要进入 Step 5。
- `backup/` 已在 `.gitignore` 中，绝不入库。

## 6. Step 5 — 写入 Breed（不可逆检查点）

```bash
SERVER_IP=<本机有线IP> python scripts/stage1_breed.py
```

脚本会先校验本地 Breed SHA256、传输后核对路由器端 MD5、写 `Bootloader` 后回读校验，全部通过才返回。

- **预期**：`BREED INSTALLED AND VERIFIED.`
- **失败分支**：任一校验失败 → 停止，保持原厂系统，用 TTL 排查。

### 6.1 人工动作（AI 无法代替）

> **拔电源等 5 秒 → 按住 Reset 插上电源 → 保持 5 秒松开。**

等待用户确认后，探测 `192.168.1.1:23`：

```bash
python scripts/breed_tel.py "abstatus"
```

- **预期**：返回 Breed 提示符 `breed>`。
- 若本机 WLAN 也占 `192.168.1.0/24`，必须设 `HOST_IP=<有线IP>` 再重试。

## 7. Step 6 — 刷入专版 ImmortalWrt

```bash
SERVER_IP=<本机有线IP> python scripts/stage2_firmware.py
```

脚本自动拆分 5M kernel / UBI rootfs，用 `wget` + `nand erase` + `nand write verify` 写入，并持久化 `autoboot.command`，最后 `reset` 等待 SSH 上线。

- **预期**：`OPENWRT UP at t+Ns`，`192.168.10.1` 可 SSH。
- **失败分支**：见 `docs/TROUBLESHOOTING.md`。

## 8. Step 7 — 交付校验

```bash
python scripts/rtel.py "cat /etc/openwrt_release; cat /proc/mtd; cat /sys/class/net/br-lan/address; iwinfo ra0 info | head -4; iwinfo rax0 info | head -4"
```

必须全部满足：
- `DISTRIB_ID='ImmortalWrt'`，`DISTRIB_RELEASE='18.06-k5.4-SNAPSHOT'`
- `mtd6 kernel 0x500000`、`mtd7 ubi 0x7800000`
- `br-lan` MAC 与机身标签一致（先比对后口头确认，不要在公开渠道打印真实 MAC）
- `ra0` = `RX6000-5G` ch149，`rax0` = `RX6000` ch6

### 8.1 强制安全加固（不可跳过，见 SECURITY.md）

本固件使用 `uhttpd 2020-11-23-f53a6399-2` 且默认暴露 `/ubus`，命中 `GHSA-788h-w5m4-j5xv`（未认证堆破坏 RCE）。刷完必须立刻执行：

```bash
python scripts/rtel.py "uci delete uhttpd.main.ubus_prefix; uci commit uhttpd; /etc/init.d/uhttpd restart"
```

验证 `POST http://<ROUTER_IP>/ubus` 返回 404，LuCI 登录与页面仍为 200。Lua 版 LuCI 不依赖 HTTP `/ubus`，关闭后零功能影响。

同时要求用户**立即修改默认 root 密码**（`passwd root`），Web 与 SSH 共用系统账号；改密码不能替代上述 `/ubus` 缓解。

## 9. 固件来源与许可

见 `NOTICE.md` 与 `SHA256SUMS`。刷机前必须核对固件 SHA256。
