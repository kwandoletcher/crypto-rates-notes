"""Exits 0 if a TCP connection to a public address succeeds, 1 if it does not."""
import socket
import sys

try:
    socket.create_connection(("140.82.112.3", 443), 5)
except OSError as e:
    print("no connection:", e.strerror)
    sys.exit(1)
print("connected")
