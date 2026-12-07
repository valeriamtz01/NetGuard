
# NetGuard - Real-Time Network Packet Monitor

import json
from datetime import datetime, timezone
from pathlib import Path

from scapy.all import (
    sniff, # captures live network packets
    Ether,
    IP,
    IPv6,
    TCP,
    UDP,
    ICMP,
    ARP,
    Dot1Q
)

INTERFACES = [ 
    "rt-eth.10",
    "rt-eth.20",
    "rt-eth.30"
]

VLAN_MAP = {
    "rt-eth.10": 10,
    "rt-eth.20": 20,
    "rt-eth.30": 30
}

PROJECT_DIR = Path(__file__).resolve().parent.parent
LOG_FILE = PROJECT_DIR / "logs" / "packets.jsonl"

packet_count = 0


def analyze_packet(packet):

    global packet_count

    packet_count += 1

    interface = getattr(
        packet, "sniffed_on", "unknown"
    )

    record = {
        "id": packet_count,
        "timestamp": datetime.fromtimestamp(
            float(packet.time),
            tz=timezone.utc
        ).isoformat(),
        "interface": interface,
        "vlan": VLAN_MAP.get(interface),
        "source_mac": None,
        "destination_mac": None,
        "source_ip": None,
        "destination_ip": None,
        "protocol": "OTHER",
        "source_port": None,
        "destination_port": None,
        "tcp_flags": None,
        "icmp_type": None,
        "ttl": None,
        "size": len(packet)
    }

    # Ethernet header
    if Ether in packet: # checks for an ethernet headers
        record["source_mac"] = packet[Ether].src
        record["destination_mac"] = packet[Ether].dst

    # VLAN header, when visible
    if Dot1Q in packet:
        record["vlan"] = int(packet[Dot1Q].vlan)

    # IPv4 header
    if IP in packet: # checks for an IPv4 headers
        record["source_ip"] = packet[IP].src
        record["destination_ip"] = packet[IP].dst
        record["ttl"] = int(packet[IP].ttl)
        record["protocol"] = "IPv4"

    # IPv6 header
    elif IPv6 in packet:
        record["source_ip"] = packet[IPv6].src
        record["destination_ip"] = packet[IPv6].dst
        record["ttl"] = int(packet[IPv6].hlim)
        record["protocol"] = "IPv6"

    # TCP header
    if TCP in packet:
        record["protocol"] = "TCP"
        record["source_port"] = int(packet[TCP].sport)
        record["destination_port"] = int(packet[TCP].dport)
        record["tcp_flags"] = str(packet[TCP].flags)

    # UDP header
    elif UDP in packet:
        record["protocol"] = "UDP"
        record["source_port"] = int(packet[UDP].sport)
        record["destination_port"] = int(packet[UDP].dport)

    # ICMP header
    elif ICMP in packet:
        record["protocol"] = "ICMP"
        record["icmp_type"] = int(packet[ICMP].type)

    # ARP packet
    elif ARP in packet:
        record["protocol"] = "ARP"
        record["source_ip"] = packet[ARP].psrc
        record["destination_ip"] = packet[ARP].pdst

    # Save packet metadata
    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")

    source = record["source_ip"] or record["source_mac"]
    destination = (
        record["destination_ip"]
        or record["destination_mac"]
    )

    if record["source_port"] is not None:
        source = f"{source}:{record['source_port']}"

    if record["destination_port"] is not None:
        destination = (
            f"{destination}:{record['destination_port']}"
        )

    flags = record["tcp_flags"] or "-"

    print(
        f"[{record['id']:04d}] "
        f"VLAN {record['vlan']} | "
        f"{record['protocol']:5} | "
        f"{source} -> {destination} | "
        f"Flags: {flags} | "
        f"{record['size']} bytes",
        flush=True
    )


if __name__ == "__main__":

    LOG_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 60)
    print("NETGUARD - LIVE PACKET MONITOR")
    print("=" * 60)
    print("Monitoring interfaces:", INTERFACES)
    print("Saving packet metadata to:", LOG_FILE)
    print("Press Ctrl+C to stop monitoring.")
    print("=" * 60, flush=True)

    try:
        sniff(
            iface=INTERFACES, # selects the three VLAN interfaces
            prn=analyze_packet, # process each captured packets
            store=False # prevents Svapy from retaining all packets in memory
        )

    except KeyboardInterrupt:
        pass

    finally:
        print(
            f"\nTotal packet observations: {packet_count}",
            flush=True
        )
