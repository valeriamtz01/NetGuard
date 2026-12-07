#!/usr/bin/env bash

# NetGuard - Virtual Network Setup
# Recreates the VLAN-based network on Ubuntu Linux.

set -euo pipefail

cd "$(dirname "$0")"

# Require administrator privileges.
if [[ $EUID -ne 0 ]]; then
    echo "Run this script using sudo."
    exit 1
fi

# Prevent modification of an existing network.
for ns in iot secure guest router; do
    if ip netns list | awk '{print $1}' | grep -qx "$ns"; then
        echo "Namespace $ns already exists. Setup cancelled."
        exit 1
    fi
done

for dev in br-netguard iot-sw secure-sw guest-sw rt-sw \
           iot-eth secure-eth guest-eth rt-eth; do
    if ip link show "$dev" >/dev/null 2>&1; then
        echo "Interface $dev already exists. Setup cancelled."
        exit 1
    fi
done

# Create isolated network namespaces.
for ns in iot secure guest router; do
    ip netns add "$ns"
    ip -n "$ns" link set lo up
done

# Create the VLAN-aware virtual switch.
ip link add br-netguard type bridge vlan_filtering 1 vlan_default_pvid 0
ip link set br-netguard up

# Configure endpoint access ports.
for entry in iot:10 secure:20 guest:30; do
    ns="${entry%:*}"
    vlan="${entry#*:}"

    ip link add "$ns-eth" type veth peer name "$ns-sw"
    ip link set "$ns-eth" netns "$ns"

    ip link set "$ns-sw" master br-netguard
    bridge vlan add dev "$ns-sw" vid "$vlan" pvid untagged
    ip link set "$ns-sw" up

    ip -n "$ns" addr add "192.168.$vlan.10/24" dev "$ns-eth"
    ip -n "$ns" link set "$ns-eth" up
    ip -n "$ns" route add default via "192.168.$vlan.1"
done

# Create the router trunk connection.
ip link add rt-eth type veth peer name rt-sw
ip link set rt-eth netns router
ip link set rt-sw master br-netguard
ip link set rt-sw up
ip -n router link set rt-eth up

# Configure tagged VLANs and router subinterfaces.
for vlan in 10 20 30; do
    bridge vlan add dev rt-sw vid "$vlan"

    ip -n router link add link rt-eth \
        name "rt-eth.$vlan" type vlan id "$vlan"

    ip -n router addr add "192.168.$vlan.1/24" \
        dev "rt-eth.$vlan"

    ip -n router link set "rt-eth.$vlan" up
done

# Enable IPv4 packet forwarding.
ip netns exec router sysctl -w net.ipv4.ip_forward=1

# Apply the stateful firewall.
ip netns exec router nft -f firewall.nft

# Display the resulting network configuration.
echo "NetGuard network setup completed."
bridge vlan show
ip -n router -br addr
