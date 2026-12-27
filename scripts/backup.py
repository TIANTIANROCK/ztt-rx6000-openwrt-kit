"""Back up critical stock MTD partitions over root telnet before flashing.

Starts local TCP listeners, then asks the router to stream each partition with
`cat /dev/mtdN | nc`. Never skip this step: mtd2/factory holds the Wi-Fi
calibration data and the device MAC.

Usage:
    python scripts/backup.py [--mac <MAC from device label>] [--server-ip <local IP>]
"""
import argparse
import os
import re
import socket
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "backup")
os.makedirs(OUT, exist_ok=True)

TARGETS = [
    ("Bootloader", "mtd0_Bootloader.bin"),
    ("Config", "mtd1_Config.bin"),
    ("Factory", "mtd2_Factory.bin"),
    ("zrsave", "mtd8_zrsave.bin"),
    ("config2", "mtd9_config2.bin"),
]


def local_ip_for(remote):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((remote, 80))
        return s.getsockname()[0]
    finally:
        s.close()


def recv_one(port, path, results):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("", port))
    s.listen(1)
    s.settimeout(90)
    try:
        c, _ = s.accept()
        c.settimeout(30)
        data = b""
        while True:
            try:
                chunk = c.recv(65536)
                if not chunk:
                    break
                data += chunk
            except socket.timeout:
                break
        c.close()
        with open(path, "wb") as f:
            f.write(data)
        results[port] = len(data)
        print("BACKUP %s %d bytes sha256=%s" % (
            os.path.basename(path), len(data), common.sha256_file(path)), flush=True)
    except Exception as e:
        results[port] = 0
        print("BACKUP ERROR %s: %s" % (os.path.basename(path), e), flush=True)
    finally:
        s.close()


def rtel(cmd, timeout=20):
    s = common.connect(common.ROUTER_IP, common.ROUTER_TELNET_PORT, timeout=1.0)
    common.drain(s, 0.3)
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--mac", default="", help="MAC printed on device label, for verification")
    ap.add_argument("--server-ip", default=common.SERVER_IP)
    args = ap.parse_args()

    server_ip = args.server_ip or local_ip_for(common.ROUTER_IP)
    print("HOST_IP=%s ROUTER=%s" % (server_ip, common.ROUTER_IP), flush=True)

    mtd = rtel("cat /proc/mtd")
    print(mtd.strip(), flush=True)
    mapping = {}
    for line in mtd.splitlines():
        m = re.search(r'mtd(\d+):\s+[0-9a-f]+\s+[0-9a-f]+\s+"([^"]+)"', line)
        if m:
            mapping[m.group(2)] = int(m.group(1))

    plan = []
    for i, (label, filename) in enumerate(TARGETS):
        if label not in mapping:
            print("WARN partition %s not found, skipping" % label, flush=True)
            continue
        plan.append((mapping[label], label, filename, 4440 + i))

    results = {}
    threads = [threading.Thread(target=recv_one, args=(port, os.path.join(OUT, fn), results))
               for _, _, fn, port in plan]
    for t in threads:
        t.start()
    time.sleep(0.5)

    for idx, (mtd_no, label, fn, port) in enumerate(plan):
        cmd = "cat /dev/mtd%d | nc -w 5 %s %d" % (mtd_no, server_ip, port)
        print("TX %s: %s" % (label, cmd), flush=True)
        rtel(cmd, timeout=10)
        time.sleep(0.5)

    for t in threads:
        t.join()

    if any(results.get(port, 0) == 0 for _, _, _, port in plan):
        raise SystemExit("BACKUP INCOMPLETE - do NOT flash")

    if args.mac:
        mac = args.mac.replace(":", "").replace("-", "").lower()
        factory = os.path.join(OUT, "mtd2_Factory.bin")
        data = open(factory, "rb").read()
        ok = bytes.fromhex(mac) in data
        print("FACTORY MAC %s in mtd2: %s" % (args.mac, "OK" if ok else "MISSING"), flush=True)
        if not ok:
            raise SystemExit("MAC mismatch - stop and inspect backup")
    print("BACKUP COMPLETE -> %s" % OUT, flush=True)


if __name__ == "__main__":
    main()
