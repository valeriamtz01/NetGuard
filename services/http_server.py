
# NetGuard - Simulated HTTP Network Services

# create one reusable HTTP server that behaves differently depending on which device runs it, instead of creating 3 separate programs

import argparse
from flask import Flask, jsonify

app = Flask(__name__) # creates the web application

DEVICES = { # stores simulated device information
    "iot": {
        "device": "Smart Home Sensor",
        "vlan": 10,
        "ip": "192.168.10.10",
        "service": "IoT Device API",
        "temperature_c": 23.5,
        "humidity_percent": 48,
        "status": "online"
    },
    "secure": {
        "device": "Secure Personal Computer",
        "vlan": 20,
        "ip": "192.168.20.10",
        "service": "Private Internal Server",
        "message": "Protected internal resource",
        "status": "online"
    },
    "guest": {
        "device": "Guest Computer",
        "vlan": 30,
        "ip": "192.168.30.10",
        "service": "Guest Web Server",
        "message": "Welcome to the guest network",
        "status": "online"
    }
}

device_role = "iot"


@app.route("/") # defines the main HTTP endpoint
def home():
    return jsonify(DEVICES[device_role])


@app.route("/health") # defines a service health endpoint
def health():
    return jsonify({ # returns information is JSON format
        "device": device_role,
        "status": "online"
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="NetGuard HTTP Server"
    )

    parser.add_argument(
        "--role",
        choices=["iot", "secure", "guest"],
        required=True
    )

    args = parser.parse_args() # allows to select the device role
    device_role = args.role

    app.run(
        host=DEVICES[device_role]["ip"], # specificies the server's IP address
        port=8080, # specifies the TCP listening port
        debug=False
    )
