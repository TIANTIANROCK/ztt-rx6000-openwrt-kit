"""Rescue helper: boot an initramfs image in RAM from Breed (no NAND writes).

Usage:
    python scripts/recover.py initramfs

If the NAND firmware is broken, this gets a live OpenWrt shell so you can
inspect /proc/mtd, restore backups, or reflash. It does NOT modify flash.
For restoring a stock bootloader/factory backup from Breed, follow
docs/TROUBLESHOOTING.md and verify the target partition name first.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import stage2_firmware

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INITRAMFS = os.path.join(ROOT, "firmware",
                         "immortalwrt-ramips-mt7621-ztt_rx6k-initramfs-kernel.bin")


def main():
    if len(sys.argv) != 2 or sys.argv[1] != "initramfs":
        raise SystemExit("usage: python scripts/recover.py initramfs")
    if common.sha256_file(INITRAMFS) != "6757000263c743ce66864a05d2185dca50da129e90b5f36398e1a2827319b2e6":
        raise SystemExit("initramfs SHA256 mismatch - abort")
    if not common.SERVER_IP:
        raise SystemExit("set SERVER_IP to the local address reachable from Breed")
    url = "http://%s:%d/files/immortalwrt-ramips-mt7621-ztt_rx6k-initramfs-kernel.bin" % (
        common.SERVER_IP, common.SERVER_PORT)
    stage2_firmware.run_breed([
        "wget %s" % url,
        "boot mem probe 0x80001000",
        "boot mem 0x80001000",
    ], timeout=180)
    print("initramfs booted; wait for SSH on %s:22" % common.ROUTER_IP, flush=True)


if __name__ == "__main__":
    main()
