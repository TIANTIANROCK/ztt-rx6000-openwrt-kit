# 来源、许可与免责声明

## 固件来源

| 文件 | 来源 |
|---|---|
| `firmware/immortalwrt-ramips-mt7621-ztt_rx6k-squashfs-firmware.bin` | 恩山论坛用户 vb1980 编译发布的 ZTT RX6000 专版 ImmortalWrt（`ZTT_RX6000-immortalwrt.zip` 内 `squashfs-firmware.bin`） |
| `firmware/immortalwrt-ramips-mt7621-ztt_rx6k-squashfs-sysupgrade.bin` | 同上包内 sysupgrade 镜像 |
| `firmware/immortalwrt-ramips-mt7621-ztt_rx6k-initramfs-kernel.bin` | 同上包内 initramfs 救援镜像 |
| `tools/breed-mt7621-xiaomi-r3g.bin` | Breed by HackPascal，`https://breed.hackpascal.net/breed-mt7621-xiaomi-r3g.bin` |

## 上游项目

- ImmortalWrt: https://github.com/immortalwrt/immortalwrt
- 社区 mtwifi 源码分支参考: https://github.com/padavanonly/immortalwrt (branch `mt7915_mtwifi`)
- 固件编译脚本参考: https://github.com/Bonnie2980/build_immortalwrt
- Breed: https://breed.hackpascal.net/

## 许可义务

ImmortalWrt / OpenWrt 组件遵循 **GPLv2**（部分组件为 BSD/MIT 等兼容许可）。本仓库为方便使用重新分发了编译后的二进制镜像：

- 再分发者须遵守 GPLv2，包括随附许可证文本与**对应完整源码或其获取方式**（见上述上游仓库）。
- 固件内含的 MediaTek MTWiFi 无线驱动为**闭源二进制**，由 MediaTek 授权随特定硬件/内核分发，不适用 GPL；不得逆向或单独再分发。
- Breed 为 HackPascal 专有免费软件，非 GPL；请勿将其用于商业售卖。

本仓库 `scripts/` 下的原创脚本按 MIT 许可提供。

## 免责声明

刷写 Bootloader 与 NAND 分区存在变砖风险。操作前必须备份 `factory` 分区并核对机身标签 MAC。作者与打包者不对设备损坏、数据丢失或配置错误承担责任。仅在合法拥有设备的前提下使用。
