
# NetGuard - Simulated UDP IoT Telemetry Server

import socket
import json
from datetime import datetime, timezone

HOST = "192.168.10.10"
PORT = 5005

server = socket.socket(
    socket.AF_INET, # uses IPv4
    socket.SOCK_DGRAM # created a UDP socket
)

server.bind((HOST, PORT)) # associates the socket with an IP and port

print(
    f"UDP telemetry server listening on {HOST}:{PORT}",
    flush=True
)

while True:
    data, client_address = server.recvfrom(1024) # received a datagram and sender address 

    request = data.decode("utf-8", errors="replace") # coverted bytes into text

    print(
        f"Received '{request}' from {client_address}",
        flush=True
    )

    telemetry = {
        "device": "Smart Home Sensor",
        "temperature_c": 23.5,
        "humidity_percent": 48,
        "status": "online",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    response = json.dumps(telemetry).encode("utf-8") # converts text into bytes

    server.sendto(response, client_address) # sends a diagram to a destination

    # unlike a TCP server, this UDP serves doesn't need listen() or accept()
