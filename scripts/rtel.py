"""Run a shell command on stock/ImmortalWrt root telnet (port 2323).

Usage:
    python scripts/rtel.py "cat /proc/mtd" 15
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

cmd = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()
timeout = float(sys.argv[2]) if len(sys.argv) > 2 else 15.0

s = common.connect(common.ROUTER_IP, common.ROUTER_TELNET_PORT, timeout=1.0)
s.settimeout(0.6)
common.drain(s, 0.25)
s.sendall(b"\xff\xfb\x01\xff\xfb\x03\xff\xfd\x18\xff\xfd\x1f")
s.sendall(b"stty -echo 2>/dev/null\n")
time.sleep(0.2)
common.drain(s, 0.25)

marker = "__RTEL_DONE__"
s.sendall((cmd + "\necho " + marker + "\n").encode())
out = b""
t0 = time.time()
while time.time() - t0 < timeout:
    try:
        d = s.recv(16384)
        if not d:
            break
        out += d
        if marker.encode() in out:
            break
    except socket.timeout:
        if marker.encode() in out:
            break
s.close()
txt = common.clean_ansi(out)
sys.stdout.write(txt.split(marker)[0].lstrip("\r\n"))
