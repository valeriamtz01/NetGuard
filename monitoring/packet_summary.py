
# NetGuard - Packet Capture Summary

import json
from collections import Counter
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
LOG_FILE = PROJECT_DIR / "logs" / "packets.jsonl"

protocols = Counter()
vlans = Counter()
sources = Counter()
destinations = Counter()
tcp_flags = Counter()

total_packets = 0
total_bytes = 0

with LOG_FILE.open("r", encoding="utf-8") as file:

    for line in file:

        try:
            packet = json.loads(line)

        except json.JSONDecodeError:
            continue

        total_packets += 1
        total_bytes += packet["size"]

        protocols[packet["protocol"]] += 1
        vlans[packet["vlan"]] += 1

        if packet["source_ip"]:
            sources[packet["source_ip"]] += 1

        if packet["destination_ip"]:
            destinations[packet["destination_ip"]] += 1

        if packet["tcp_flags"]:
            tcp_flags[packet["tcp_flags"]] += 1


def display_counts(title, counts):

    print(f"\n{title}")
    print("-" * 40)

    for name, count in counts.most_common():
        print(f"{str(name):25} {count}")


print("=" * 50)
print("NETGUARD - NETWORK TRAFFIC SUMMARY")
print("=" * 50)

print(f"Total packet observations: {total_packets}")
print(f"Total observed bytes: {total_bytes}")

display_counts("PROTOCOL DISTRIBUTION", protocols)
display_counts("VLAN DISTRIBUTION", vlans)
display_counts("SOURCE IP ADDRESSES", sources)
display_counts("DESTINATION IP ADDRESSES", destinations)
display_counts("TCP FLAGS", tcp_flags)

print("\n" + "=" * 50)
