"""Send one command to Breed's built-in telnet shell (192.168.1.1:23).

Usage:
    python scripts/breed_tel.py "abstatus"
    BREED_TIMEOUT=60 python scripts/breed_tel.py "wget http://<HOST_IP>:8000/files/kernel.bin"
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

cmd = " ".join(sys.argv[1:])
timeout = float(os.environ.get("BREED_TIMEOUT", "15"))

s = common.connect(common.BREED_IP, common.BREED_TELNET_PORT, timeout=0.8)
common.drain(s, 0.6)
s.sendall((cmd + "\r\n").encode())
out = b""
t0 = time.time()
while time.time() - t0 < timeout:
    try:
        d = s.recv(16384)
        if not d:
            break
        out += d
        if out.rstrip().endswith(b"breed>"):
            break
    except socket.timeout:
        if out.rstrip().endswith(b"breed>"):
            break
s.close()
sys.stdout.write(common.clean_ansi(out))
