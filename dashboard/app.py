import json
import subprocess
from collections import Counter, deque
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template

app = Flask(__name__)

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent.parent
PACKET_LOG = PROJECT_DIR / "logs" / "packets.jsonl"

# NetGuard network configuration
NETWORKS = [ # describes the 3 configured VLANs and IP subnets
    {
        "name": "IoT Network",
        "vlan": 10,
        "subnet": "192.168.10.0/24",
        "gateway": "192.168.10.1",
        "device": "192.168.10.10",
        "interface": "rt-eth.10",
        "trust": "Restricted"
    },
    {
        "name": "Secure Network",
        "vlan": 20,
        "subnet": "192.168.20.0/24",
        "gateway": "192.168.20.1",
        "device": "192.168.20.10",
        "interface": "rt-eth.20",
        "trust": "Trusted"
    },
    {
        "name": "Guest Network",
        "vlan": 30,
        "subnet": "192.168.30.0/24",
        "gateway": "192.168.30.1",
        "device": "192.168.30.10",
        "interface": "rt-eth.30",
        "trust": "Restricted"
    }
]


def get_packet_statistics(): # reads and summarizes Scapy packet observations
    """Read Scapy packet records and calculate statistics."""

    protocols = Counter()
    vlans = Counter()
    source_ips = Counter()
    destination_ips = Counter()
    tcp_flags = Counter()

    recent_packets = deque(maxlen=25)

    total_packets = 0
    total_bytes = 0
    invalid_records = 0
    error = None

    try:
        with PACKET_LOG.open("r", encoding="utf-8") as file:
            for line in file:
                try:
                    packet = json.loads(line)
                except json.JSONDecodeError:
                    invalid_records += 1
                    continue

                total_packets += 1
                total_bytes += packet.get("size", 0) or 0

                protocol = packet.get("protocol") or "Unknown"
                protocols[protocol] += 1

                vlan = str(packet.get("vlan", "Unknown"))
                vlans[vlan] += 1

                if packet.get("source_ip"):
                    source_ips[packet["source_ip"]] += 1

                if packet.get("destination_ip"):
                    destination_ips[packet["destination_ip"]] += 1

                if packet.get("tcp_flags"):
                    tcp_flags[packet["tcp_flags"]] += 1

                recent_packets.append(packet)

    except OSError as exc:
        error = str(exc)

    return {
        "total_packets": total_packets,
        "total_bytes": total_bytes,
        "protocols": dict(protocols.most_common()),
        "vlans": dict(vlans),
        "source_ips": dict(source_ips.most_common(10)),
        "destination_ips": dict(
            destination_ips.most_common(10)
        ),
        "tcp_flags": dict(tcp_flags.most_common()),
        "recent_packets": list(reversed(recent_packets)),
        "invalid_records": invalid_records,
        "error": error
    }

# retreives real firewall counters from nftables
def get_firewall_statistics():
    """Retrieve actual nftables firewall counters."""

    command = [
        "sudo",
        "-n",
        "/usr/sbin/ip",
        "netns",
        "exec",
        "router",
        "/usr/sbin/nft",
        "-j",
        "list",
        "chain",
        "inet",
        "netguard",
        "forward"
    ]

    accepted_packets = 0
    blocked_packets = 0
    accepted_bytes = 0
    blocked_bytes = 0
    rules = []

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            timeout=5
        )

        data = json.loads(result.stdout)

        for item in data.get("nftables", []):
            rule = item.get("rule")

            if not rule:
                continue

            packets = 0
            byte_count = 0
            action = "unknown"

            for expression in rule.get("expr", []):
                if "counter" in expression:
                    counter = expression["counter"]
                    packets = counter.get("packets", 0)
                    byte_count = counter.get("bytes", 0)

                if "accept" in expression:
                    action = "accept"

                elif "drop" in expression:
                    action = "drop"

            if action == "accept":
                accepted_packets += packets
                accepted_bytes += byte_count

            elif action == "drop":
                blocked_packets += packets
                blocked_bytes += byte_count

            rules.append({
                "name": rule.get("comment", "Unnamed rule"),
                "action": action,
                "packets": packets,
                "bytes": byte_count
            })

        return {
            "available": True,
            "accepted_packets": accepted_packets,
            "blocked_packets": blocked_packets,
            "accepted_bytes": accepted_bytes,
            "blocked_bytes": blocked_bytes,
            "total_packets": accepted_packets + blocked_packets,
            "rules": rules,
            "error": None
        }

    except (
        subprocess.SubprocessError,
        json.JSONDecodeError,
        OSError
    ) as exc:

        return {
            "available": False,
            "accepted_packets": None,
            "blocked_packets": None,
            "accepted_bytes": None,
            "blocked_bytes": None,
            "total_packets": None,
            "rules": [],
            "error": str(exc)
        }


@app.route("/")
def index():
    """Display the NetGuard dashboard."""

    return render_template("index.html")


@app.route("/api/stats")
def api_stats(): # provies network statistics to the dashboard through JSON
    """Provide live network statistics as JSON."""

    return jsonify({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "networks": NETWORKS,
        "traffic": get_packet_statistics(),
        "firewall": get_firewall_statistics()
    })


@app.route("/api/health") # checks whether the Flask application is responding
def health():
    """Check whether the Flask backend is responding."""

    return jsonify({
        "status": "online",
        "application": "NetGuard",
        "packet_log_exists": PACKET_LOG.exists()
    })


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False,
        threaded=False
    )