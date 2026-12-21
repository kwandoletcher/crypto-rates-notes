"""Network probe for the refusal-coverage CI: run inside the test namespace, it must fail to connect to a public address."""
import socket

try:
    socket.create_connection(("140.82.112.3", 443), 5)
    print("COV probe connected")
except OSError as e:
    print("COV probe connect_failed", e.errno, e.strerror)
