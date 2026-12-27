"""Shared configuration and socket helpers for ZTT RX6000 flashing tools.

All network addresses are runtime configuration, never hardcoded device data.
"""
import os
import socket
import time

ROUTER_IP = os.environ.get("ROUTER_IP", "192.168.10.1")
ROUTER_TELNET_PORT = int(os.environ.get("ROUTER_TELNET_PORT", "2323"))
BREED_IP = os.environ.get("BREED_IP", "192.168.1.1")
BREED_TELNET_PORT = int(os.environ.get("BREED_TELNET_PORT", "23"))
SERVER_IP = os.environ.get("SERVER_IP", "")
SERVER_PORT = int(os.environ.get("SERVER_PORT", "8000"))
# Bind outbound sockets to a specific local address when the host has
# multiple interfaces in the same subnet (e.g. WLAN also uses 192.168.1.0/24).
HOST_IP = os.environ.get("HOST_IP", "")

KERNEL_OFFSET = 0x200000
ROOTFS_OFFSET = 0x700000
KERNEL_SIZE = 0x500000
NAND_ERASE_BLOCK = 0x20000
AUTOBOOT_COMMAND = "boot flash 0x200000"


def connect(host, port, timeout=1.0, attempts=1, delay=0.3):
    """Return a connected TCP socket, optionally bound to HOST_IP."""
    last_err = None
    for _ in range(attempts):
        s = socket.socket()
        s.settimeout(timeout)
        try:
            if HOST_IP:
                s.bind((HOST_IP, 0))
            s.connect((host, port))
            return s
        except Exception as e:
            last_err = e
            s.close()
            if attempts > 1:
                time.sleep(delay)
    raise last_err


def drain(sock, wait=0.4):
    """Read whatever is buffered without blocking long."""
    t0 = time.time()
    out = b""
    while time.time() - t0 < wait:
        try:
            chunk = sock.recv(65536)
            if not chunk:
                break
            out += chunk
        except socket.timeout:
            break
    return out


def clean_ansi(data):
    """Strip telnet negotiation bytes and carriage returns for readable logs."""
    import re
    data = re.sub(rb"\xff[\xfb\xfc\xfd\xfe].", b"", data)
    return data.decode("utf-8", "replace").replace("\r", "")


def sha256_file(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def align_up(n, block=NAND_ERASE_BLOCK):
    return (n + block - 1) // block * block
