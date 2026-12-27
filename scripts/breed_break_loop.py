"""Race Breed's telnet window to interrupt a failed autoboot loop.

If a wrong kernel is flashed, Breed tries to boot it, fails, and falls back to
Breed for a short window. This polls port 23 and erases the first NAND block of
the kernel area to make Breed stop retrying and stay in its shell.

Usage:
    python scripts/breed_break_loop.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

CMD = "nand erase 0x200000 0x20000\r\n"
DEADLINE = float(os.environ.get("BREED_RACE_SECONDS", "90"))
t0 = time.time()
tries = 0
while time.time() - t0 < DEADLINE:
    tries += 1
    try:
        s = common.connect(common.BREED_IP, common.BREED_TELNET_PORT, timeout=0.8)
        print("CONNECTED at %.1fs (try %d)" % (time.time() - t0, tries), flush=True)
        time.sleep(0.2)
        common.drain(s, 0.2)
        s.sendall(CMD.encode())
        time.sleep(0.5)
        out = common.clean_ansi(common.drain(s, 0.8))
        print("RESP:", out[-400:], flush=True)
        s.close()
        break
    except Exception:
        time.sleep(0.2)
else:
    print("NO BREED TELNET WINDOW IN %.0fs" % DEADLINE, flush=True)
