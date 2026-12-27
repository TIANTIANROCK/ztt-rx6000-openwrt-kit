# 排错与恢复

## 1. 断电重启后进不去系统，停在 Breed

`autoboot.command` 未保存或被清空。进 Breed telnet（`192.168.1.1:23`）执行：

```
env set autoboot.command "boot flash 0x200000"
env set autoboot.disabled 0
env set autoboot.delay 3
env save
reset
```

## 2. 刷完内核起不来，Breed 反复重启循环

Breed 每次尝试引导失败后又回到 Breed，窗口极短。先抢连打断：

```bash
python scripts/breed_break_loop.py
```

成功后重跑 `stage2_firmware.py`。若仍失败，用 initramfs 救援（不写 NAND）：

```bash
python scripts/recover.py initramfs
```

进入临时 OpenWrt 后检查 `/proc/mtd`、`dmesg`，再决定重刷或恢复备份。

## 3. 能ping通但 Breed Web / telnet 连不上

本机常有多个网卡在 `192.168.1.0/24`（例如 WLAN 网关是 `192.168.1.1`），导致流量走错接口。

- 给有线网卡设静态 `<HOST_IP>/24`，并设 `HOST_IP=<HOST_IP>`（所有脚本会把出站 socket 绑定到该地址）。
- 或降低有线接口 metric：`Set-NetIPInterface -InterfaceIndex <idx> -InterfaceMetric 1`。
- 确认网线插在 **LAN 口**，且路由器确实处于 Breed（按住 Reset 上电 5 秒）。

## 4. MAC 丢失 / 无线异常

**不要试图在 Breed 里改 MAC**（该机型 Breed 修改 MAC 不生效）。从本地备份恢复：

原厂 `backup/mtd2_Factory.bin`（512K）对应 ImmortalWrt 的 `mtd3 factory`：

```bash
# 在 ImmortalWrt 的 root telnet 2323 下
cat /tmp/mtd2_Factory.bin > /dev/mtd3
```

传输文件可用 `serve.py` + `wget`。恢复后重启，核对 `cat /sys/class/net/br-lan/address` 与机身标签一致。

## 5. WiFi 搜不到 5G

固件默认 5G 信道 149（非 DFS），部分地区客户端需手动指定信道或开启「国家代码」。检查：

```bash
python scripts/rtel.py "iwinfo ra0 info; iwinfo rax0 info; uci show wireless"
```

## 6. opkg 装包失败

默认 feeds 与 5.10 内核不匹配，见 `docs/HARDWARE.md`。不要强装内核模块；需要额外功能请优先用已编译进固件的组件（`xt_TPROXY`、`xt_bpf`、`mtkhnat`、frpc、eqos-mtk 等）。

## 7. 回退原厂 Bootloader

仅在 Breed 下操作，且必须确认本地 `backup/mtd0_Bootloader.bin` 是刷机前从本机备份的：

```
nand erase 0x0 0x80000
wget http://<HOST_IP>:8000/files/mtd0_Bootloader.bin
nand write verify 0x80001000 0x0 0x80000
```

注意：把备份文件放入 `serve.py` 的读取目录（如 `.serve/`）后才能被 `wget` 取到；恢复 Bootloader 不自动恢复原厂固件，仍需有原厂固件镜像才能完整回退。
