
# NetGuard - UDP Telemetry Client

import socket
import json

SERVER_IP = "192.168.10.10"
SERVER_PORT = 5005

client = socket.socket(
    socket.AF_INET,
    socket.SOCK_DGRAM
)

client.settimeout(3)

try:
    message = "GET_TELEMETRY"

    print(
        f"Sending request to "
        f"{SERVER_IP}:{SERVER_PORT}"
    )

    client.sendto(
        message.encode("utf-8"),
        (SERVER_IP, SERVER_PORT)
    )

    data, address = client.recvfrom(4096)

    print(f"Response received from {address}")

    telemetry = json.loads(data.decode("utf-8"))

    print(json.dumps(telemetry, indent=4))

except socket.timeout:
    print("Request timed out: no UDP response received.")
    raise SystemExit(1)

finally:
    client.close()

