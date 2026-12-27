# 中天科技 ZTT RX6000 刷机包（OpenWrt / ImmortalWrt 免拆刷机，AI 可执行）

> 中文检索关键词：中天宽带 RX6000、中天科技 RX6000、中国移动定制路由器刷机、ZTT RX6000 刷 OpenWrt、ImmortalWrt 专版固件、Breed 不死引导、免拆刷机、MT7621、MT7915、AX1800、恩山固件打包

面向 **中天宽带技术有限公司 ZTT RX6000（中国移动定制版）** 的一站式刷机工具包。固件、Breed、脚本全部打包在本仓库，**不需要再去蓝奏云或论坛翻帖下载**。

`SKILL.md` 是给 AI Agent 读的操作协议（含决策树、检查点、预期输出、失败分支）；人类可直接按同一文件顺序执行。

## 硬件

MT7621A 双核 880MHz / 256MB DDR3 / 128MB NAND / AX1800（MT7915 + MT7975DN/MT7905DEN），1 WAN + 3 LAN 千兆，无 USB。

## 目录

```
SKILL.md                          AI 可执行操作指南（核心）
SECURITY.md                       安全公告：uhttpd /ubus RCE（GHSA-788h-w5m4-j5xv）与必做缓解
README.md                         本文件
NOTICE.md                         固件来源、许可与免责声明
SHA256SUMS                        所有二进制校验值
firmware/                         ztt_rx6k 专版 ImmortalWrt（主固件 / sysupgrade / initramfs）
tools/                            Breed breed-mt7621-xiaomi-r3g.bin
scripts/
  serve.py                        本地 HTTP 分发服务（含 POST 回传）
  probe.py                        原厂 LuCI 注入 → 开 root telnet 2323
  backup.py                       备份 5 个关键 MTD 分区并校验 factory MAC
  rtel.py                         在 root telnet 2323 执行命令
  stage1_breed.py                 校验并写入 Breed 到 Bootloader
  stage2_firmware.py              校验并写入专版固件 + 设置开机自启
  breed_tel.py / breed_batch.py   Breed telnet 命令工具
  breed_break_loop.py             打断启动循环、抢回 Breed 控制台
  recover.py                      Breed 下启动 initramfs 救援系统
  payload/shell.sh                手动兜底载荷模板
docs/
  HARDWARE.md                     硬件细节、为何不用 OpenWrt 主线、闭源 MTWiFi 说明
  TROUBLESHOOTING.md              常见故障与恢复
```

## 快速开始（摘要，完整流程见 SKILL.md）

```bash
# 0. 网线接 LAN 口，本机拿到 192.168.10.x；从机身标签读取默认密码与 MAC
# 1. 启动本地服务（<HOST_IP> 填本机有线 IP）
SERVER_IP=<HOST_IP> python scripts/serve.py --ip <HOST_IP>

# 2. 免拆拿 root shell
python scripts/probe.py --user user --password '<标签默认密码>'

# 3. 强制备份（未通过不得继续）
python scripts/backup.py --mac <AA:BB:CC:DD:EE:FF> --server-ip <HOST_IP>

# 4. 写 Breed
SERVER_IP=<HOST_IP> python scripts/stage1_breed.py

# 5. 人工：断电 → 按住 Reset 插电 → 保持 5 秒松开
#    若本机 WLAN 也占 192.168.1.0/24，先设置 HOST_IP=<HOST_IP>

# 6. 刷专版固件并设置开机自启
SERVER_IP=<HOST_IP> python scripts/stage2_firmware.py

# 7. 安全加固（必做）：关闭 HTTP /ubus 并改密码
python scripts/rtel.py "uci delete uhttpd.main.ubus_prefix; uci commit uhttpd; /etc/init.d/uhttpd restart"
passwd root
```

## 安全公告（v1.1 新增）

打包的固件默认命中 `GHSA-788h-w5m4-j5xv`（OpenWrt uhttpd ubus JSON-RPC 未认证堆破坏 RCE）：`uhttpd 2020-11-23-f53a6399-2` + `/ubus` 暴露。WAN 默认拦截，LAN 侧可触发；改密码和 HTTPS 无法阻止。**刷完必须删除 `ubus_prefix` 并重启 uhttpd**，详见 `SECURITY.md`。

## 关键限制

- 这不是 OpenWrt 官方主线固件，是 ImmortalWrt 18.06-k5.4-SNAPSHOT（`ztt_rx6k` 专版），无线使用 MediaTek 闭源 MTWiFi 驱动。
- 分区布局为 `kernel 0x200000(5M)` + `ubi 0x700000`，非标准；后续升级只认同布局固件。
- 官方主线 OpenWrt 没有该设备的 DTS 定义；`jcg_q20` 官方固件在本机实测无法启动。
- 固件 opkg 软件源与 5.10 内核不匹配，安装额外软件包前需自行匹配归档源。

## 隐私

仓库不含任何真实 MAC、宽带账号、标签密码、分区备份或个人数据。真实备份保存在本地 `backup/`（已 gitignore）。
