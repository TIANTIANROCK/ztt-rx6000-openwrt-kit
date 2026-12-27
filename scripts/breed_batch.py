"""Run multiple Breed commands in one telnet session, stopping on failure.

Usage:
    BREED_TIMEOUT=180 python scripts/breed_batch.py "abstatus" "env list" "boot flash probe 0x200000"
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

cmds = sys.argv[1:]
timeout = int(os.environ.get("BREED_TIMEOUT", "120"))
s = common.connect(common.BREED_IP, common.BREED_TELNET_PORT, timeout=0.5)


def read_until_prompt(max_wait):
    out = b""
    t0 = time.time()
    last = time.time()
    while time.time() - t0 < max_wait:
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
    return out


read_until_prompt(3)
for cmd in cmds:
    print("=== CMD:", cmd, flush=True)
    s.sendall((cmd + "\r\n").encode())
    txt = common.clean_ansi(read_until_prompt(timeout))
    lines = [l for l in txt.split("\n") if l.strip() and not l.startswith("[")]
    print("\n".join(lines)[-2500:], flush=True)
    if "breed>" not in txt:
        print("[NO PROMPT - device may have rebooted]", flush=True)
        break
s.close()
