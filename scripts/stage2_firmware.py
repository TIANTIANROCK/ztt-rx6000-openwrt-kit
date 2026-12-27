"""Stage 2: flash the verified ZTT RX6000 ImmortalWrt image from Breed.

PREREQUISITES:
  1. Breed is running (192.168.1.1:23), entered by holding Reset at power-on.
  2. `python scripts/serve.py --ip <HOST_IP>` is running.
  3. If the host has another interface on 192.168.1.0/24, set HOST_IP to the
     Ethernet interface address so outbound sockets bind to the wired link.

Layout (verified on this model):
  kernel  @ 0x200000, size 0x500000 (5 MiB)
  rootfs  @ 0x700000, UBI (remainder of 128 MiB NAND)
  autoboot.command = "boot flash 0x200000"
"""
import os
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE = os.path.join(ROOT, "firmware",
                     "immortalwrt-ramips-mt7621-ztt_rx6k-squashfs-firmware.bin")
SERVE = os.path.join(ROOT, ".serve")
EXPECTED_SHA256 = "5091c890fa28212c5d5674ff953adfdffc0e846074f88959956eef71dde7392a"


def run_breed(cmds, timeout=240):
    s = common.connect(common.BREED_IP, common.BREED_TELNET_PORT, timeout=0.5)
    common.drain(s, 0.6)
    all_out = []
    for cmd in cmds:
        print("=== CMD:", cmd, flush=True)
        s.sendall((cmd + "\r\n").encode())
        out = b""
        t0 = time.time()
        last = time.time()
        while time.time() - t0 < timeout:
            try:
                d = s.recv(65536)
                if not d:
                    break
                out += d
                last = time.time()
                if out.rstrip().endswith(b"breed>"):
                    break
            except socket.timeout:
                if out.rstrip().endswith(b"breed>"):
                    break
                if time.time() - last > 2 and time.time() - t0 > 3:
                    break
        txt = common.clean_ansi(out)
        all_out.append(txt)
        lines = [l for l in txt.split("\n") if l.strip() and not l.startswith("[")]
        print("\n".join(lines)[-1200:], flush=True)
        if "breed>" not in txt:
            s.close()
            raise SystemExit("Breed prompt lost during: %s" % cmd)
        low = txt.lower()
        if "unrecognised command" in low or "error" in low or "fail" in low:
            s.close()
            raise SystemExit("Breed reported an error during: %s" % cmd)
    s.close()
    return all_out


def main():
    if not os.path.isfile(IMAGE):
        raise SystemExit("firmware image missing: %s" % IMAGE)
    if common.sha256_file(IMAGE) != EXPECTED_SHA256:
        raise SystemExit("firmware SHA256 mismatch - abort")
    if not common.SERVER_IP:
        raise SystemExit("set SERVER_IP to the local address reachable from Breed")

    blob = open(IMAGE, "rb").read()
    kernel = blob[:common.KERNEL_SIZE]
    root = blob[common.KERNEL_SIZE:]
    os.makedirs(SERVE, exist_ok=True)
    open(os.path.join(SERVE, "kernel.bin"), "wb").write(kernel)
    open(os.path.join(SERVE, "root.bin"), "wb").write(root)
    root_align = common.align_up(len(root))
    print("IMAGE=%d kernel=%d root=%d root_align=0x%X" % (
        len(blob), len(kernel), len(root), root_align), flush=True)

    base = "http://%s:%d/files/" % (common.SERVER_IP, common.SERVER_PORT)
    cmds = [
        "abstatus",
        "wget %skernel.bin" % base,
        "nand erase 0x%X 0x%X" % (common.KERNEL_OFFSET, common.KERNEL_SIZE),
        "nand write verify 0x80001000 0x%X 0x%X" % (common.KERNEL_OFFSET, common.KERNEL_SIZE),
        "wget %sroot.bin" % base,
        "nand erase 0x%X 0x%X" % (common.ROOTFS_OFFSET, root_align),
        "nand write verify 0x80001000 0x%X 0x%X" % (common.ROOTFS_OFFSET, root_align),
        'env set autoboot.command "%s"' % common.AUTOBOOT_COMMAND,
        "env set autoboot.disabled 0",
        "env set autoboot.delay 3",
        "env list",
        "env save",
        "reset",
    ]
    run_breed(cmds)

    print("WAITING FOR IMMORTALWRT on %s:22 ..." % common.ROUTER_IP, flush=True)
    for i in range(90):
        try:
            s = common.connect(common.ROUTER_IP, 22, timeout=0.8)
            banner = common.clean_ansi(s.recv(200))
            s.close()
            print("OPENWRT UP at t+%ds: %s" % (i + 1, banner.strip()[:80]), flush=True)
            print("LOGIN: ssh root@%s (default password: password - CHANGE IT)" %
                  common.ROUTER_IP, flush=True)
            return
        except Exception:
            time.sleep(1)
    raise SystemExit("No SSH after 90s; see docs/TROUBLESHOOTING.md")


if __name__ == "__main__":
    main()
