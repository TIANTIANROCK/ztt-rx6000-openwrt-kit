"""Stage 1: write Breed to mtd0 from stock root telnet.

PREREQUISITES:
  1. `python scripts/backup.py --mac <label MAC>` completed successfully.
  2. `python scripts/serve.py --ip <HOST_IP>` is running and reachable from router.

This script only writes the bootloader after verifying the local Breed image
against SHA256SUMS and verifying the transferred copy's MD5 on the router.
"""
import hashlib
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BREED = os.path.join(ROOT, "tools", "breed-mt7621-xiaomi-r3g.bin")
EXPECTED_SHA256 = "05ebb31fd889b148022346179346d91c60a1b4518bdc4d8b9717a62aec638bed"


def rtel(cmd, timeout=30):
    s = common.connect(common.ROUTER_IP, common.ROUTER_TELNET_PORT, timeout=1.0)
    s.settimeout(0.6)
    common.drain(s, 0.25)
    s.sendall((cmd + "\n").encode())
    out = b""
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            d = s.recv(16384)
            if not d:
                break
            out += d
        except socket.timeout:
            break
    s.close()
    return common.clean_ansi(out)


def main():
    if common.sha256_file(BREED) != EXPECTED_SHA256:
        raise SystemExit("Breed image SHA256 mismatch - abort")
    data = open(BREED, "rb").read()
    local_md5 = hashlib.md5(data).hexdigest()
    print("BREED size=%d md5=%s" % (len(data), local_md5), flush=True)

    if not common.SERVER_IP:
        raise SystemExit("set SERVER_IP to the local address reachable from the router")
    url = "http://%s:%d/files/breed-mt7621-xiaomi-r3g.bin" % (
        common.SERVER_IP, common.SERVER_PORT)
    print("TRANSFER %s" % url, flush=True)
    out = rtel("wget -q -O /tmp/breed.bin %s; ls -l /tmp/breed.bin; md5sum /tmp/breed.bin" % url)
    print(out.strip(), flush=True)
    if local_md5 not in out or str(len(data)) not in out:
        raise SystemExit("transfer verification failed - abort before flashing")

    out = rtel("mtd unlock Bootloader; mtd write /tmp/breed.bin Bootloader; "
               "echo WRITE_RC=$?; dd if=/dev/mtd0 of=/tmp/mtd0_check.bin 2>/dev/null; "
               "md5sum /tmp/mtd0_check.bin", timeout=90)
    print(out.strip(), flush=True)
    if "WRITE_RC=0" not in out or local_md5 not in out:
        raise SystemExit("Bootloader write/verify failed - do NOT reboot")

    print("=" * 60, flush=True)
    print("BREED INSTALLED AND VERIFIED.", flush=True)
    print("HUMAN ACTION REQUIRED: power cycle, hold Reset while powering on for 5s,", flush=True)
    print("then release. Breed console will appear at http://%s (192.168.1.1)." % common.BREED_IP,
          flush=True)
    print("After that, run: python scripts/stage2_firmware.py", flush=True)


if __name__ == "__main__":
    main()
