# 硬件与固件说明

## 实测硬件（编译后系统内读取）

| 部件 | 参数 |
|---|---|
| SoC | MediaTek MT7621 ver:1 eco:3，双核 MIPS 1004Kc 880MHz（SMT 四线程，BogoMIPS 666.41） |
| 内存 | 256MB DDR3（系统可见约 237.7 MiB） |
| 闪存 | MX30LF1G18AC 128MB NAND |
| 有线 | 1 WAN + 3 LAN 千兆；`switch0` VLAN1=`1 2 3 6`（LAN），VLAN2=`4 5`（WAN）；`mtkhnat` 硬件 NAT |
| 无线 | MT7915 + MT7975DN/MT7905DEN，AX1800 WiFi 6；`ra0`(5G) / `rax0`(2.4G) / `apcli0`(STA) |
| USB | 无 |
| 天线 | IPEX1 可拆 |

## 分区布局（ImmortalWrt 下 `/proc/mtd`）

```
mtd0 00080000 Bootloader   (512K, Breed)
mtd1 00040000 Nvram        (256K)
mtd2 00040000 Bdata        (256K)
mtd3 00080000 factory      (512K, 无线校准 + MAC)
mtd4 00040000 crash        (256K)
mtd5 00040000 crash_log    (256K)
mtd6 00500000 kernel       (5M)
mtd7 07880000 ubi          (120M)
```

原厂系统的分区命名不同（`Bootloader` / `Config` / `Factory` / `zrsave` / `config2`），备份时按 `/proc/mtd` 的 **label** 动态定位，不要硬编码 mtd 号。原厂 `mtd2 Factory` 对应 ImmortalWrt 的 `mtd3 factory`。

## 为什么不能用 OpenWrt 官方主线

`openwrt/openwrt` 的 `target/linux/ramips/image/mt7621.mk` 中**没有** `ztt` / `rx6k` / `rx6000` 设备定义。硬件 MT7621 + MT7915 主线支持，但缺少板级 DTS：分区偏移、网口顺序、LED/按键 GPIO、`factory` 分区中无线校准与 MAC 的偏移都没有声明，因此官方不产出该设备镜像。

借同方案 `jcg_q20` 官方镜像不可行：主线 Q20 为 `$(Device/nand)`（4M kernel + UBI），而本机专版为 5M kernel + UBI，Breed r3g 默认 FSP 按 4M 探测，实测内核无法启动。

## 闭源 MTWiFi 是什么

固件使用 MediaTek **闭源无线驱动**（mtwifi，直接编进内核，`luci-app-mtwifi` 提供配置界面），而非 OpenWrt 主线的开源 `mt76`：

- 优点：MT7915 的 WiFi 6 特性（OFDMA / MU-MIMO / 1024-QAM / 硬件加速）完整开启，配置项丰富，稳定性较好。
- 缺点：驱动源码不公开，与 Linux 5.10.109 内核强绑定；无法单独升级驱动或自行修复漏洞，固件作者停更即无安全维护。

## 成品系统已知限制

- `ImmortalWrt 18.06-k5.4-SNAPSHOT`，内核 5.10.109（2024-10-01 编译），OpenSSL 1.1.1o 已 EOL，dropbear 2020.81。
- 默认 `/etc/opkg/distfeeds.conf` 混用 `lede/snapshots`（当前内核 6.x）与 `18.06.9` 源，与 5.10 内核不匹配；安装额外包前需自行准备匹配归档源，勿直接混装内核模块。
- 默认 `uhttpd` 暴露 HTTP `/ubus`，命中 `GHSA-788h-w5m4-j5xv`（未认证 RCE）；刷机后必须按 `SECURITY.md` 关闭。
- WAN 未接入外网时 `sysntpd` 无法校时，系统时间会停在编译日期，影响 HTTPS 证书校验。
- 无 USB 口、MIPS 32 位 + 237MB 内存：不支持 Docker、网络存储、4G 网卡；软件加密 VPN 吞吐有限。
