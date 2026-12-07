# NetGuard

### VLAN-Based Network Segmentation, Stateful Firewall, and Live Traffic Monitoring

Computer Networks Final Project | CSCI 4345
University of Texas Rio Grande Valley

## Project Overview

NetGuard is a virtual network security and monitoring system that
demonstrates how network segmentation, routing, stateful firewall
policies, and packet monitoring can improve network security.

The project simulates a home network containing three separate
networks: an IoT network, a trusted secure network, and a guest
network. Each network is assigned its own VLAN and IPv4 subnet.

A virtual router provides inter-VLAN routing, while an nftables
firewall controls communication between the networks. Scapy
captures network traffic, and a Flask-based dashboard displays
packet statistics and firewall decisions.

## Project Objectives

- Implement isolated virtual networks using Linux network namespaces.
- Configure VLAN segmentation and IPv4 subnetting.
- Implement inter-VLAN routing and default gateways.
- Enforce stateful firewall policies.
- Demonstrate TCP, UDP, HTTP, and ICMP communication.
- Capture and analyze network packet metadata using Scapy.
- Display network activity through a live monitoring dashboard.
- Demonstrate secure remote access using SSH and port forwarding.

## Network Architecture

The project runs inside one Ubuntu Linux virtual machine using
four network namespaces: iot, secure, guest, and router.

Linux network namespaces provide separate network interfaces,
IP addresses, and routing tables without requiring multiple
resource-intensive virtual machines.

```text
                  NetGuard Router
                 Stateful Firewall
                         |
                    802.1Q Trunk
                   VLANs 10/20/30
                         |
                   br-netguard
                   Virtual Switch
                  /      |       \
                 /       |        \
             VLAN 10   VLAN 20   VLAN 30
               IoT      Secure     Guest
```

## Network Configuration

| Network | VLAN | Subnet | Device IP | Default Gateway |
|---|---:|---|---|---|
| IoT | 10 | 192.168.10.0/24 | 192.168.10.10 | 192.168.10.1 |
| Secure | 20 | 192.168.20.0/24 | 192.168.20.10 | 192.168.20.1 |
| Guest | 30 | 192.168.30.0/24 | 192.168.30.10 | 192.168.30.1 |

All three networks use a subnet mask of 255.255.255.0.

### Virtual Switch Interfaces

| Interface | Function |
|---|---|
| br-netguard | VLAN-aware Linux bridge |
| iot-sw | VLAN 10 access port |
| secure-sw | VLAN 20 access port |
| guest-sw | VLAN 30 access port |
| rt-sw | Tagged VLAN trunk |

### Router Interfaces

| Interface | IP Address |
|---|---|
| rt-eth.10 | 192.168.10.1/24 |
| rt-eth.20 | 192.168.20.1/24 |
| rt-eth.30 | 192.168.30.1/24 |

## Firewall Policy

The firewall uses connection tracking and a default-deny policy.

The following table describes whether a network can initiate
communication with another network.

| Source | Destination | Policy |
|---|---|---|
| Secure | IoT | Allow |
| Secure | Guest | Allow |
| IoT | Secure | Block |
| IoT | Guest | Block |
| Guest | Secure | Block |
| Guest | IoT | Block |

Established and related traffic is permitted, allowing responses
to previously permitted communication.

Invalid connection states and unmatched forwarded traffic are
dropped. Firewall rules maintain packet and byte counters.

## Network Services

| Service | Protocol | Port |
|---|---|---:|
| HTTP applications | TCP | 8080 |
| IoT telemetry | UDP | 5005 |
| Monitoring dashboard | TCP/HTTP | 5000 |
| SSH server | TCP | 22 |

## Technologies Used

- Ubuntu Linux
- Oracle VirtualBox
- Linux network namespaces
- Linux Bridge
- Virtual Ethernet interfaces
- IEEE 802.1Q VLANs
- iproute2
- nftables
- Python
- Scapy
- Flask
- HTML
- CSS
- JavaScript
- OpenSSH
- Git and GitHub

## Repository Structure

```text
NetGuard/
├── dashboard/
│   ├── app.py
│   ├── static/
│   │   ├── dashboard.js
│   │   └── style.css
│   └── templates/
│       └── index.html
├── monitoring/
│   ├── packet_monitor.py
│   └── packet_summary.py
├── services/
│   ├── http_server.py
│   ├── udp_client.py
│   └── udp_server.py
├── firewall.nft
├── setup_network.sh
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation

The project requires an Ubuntu Linux environment with administrator
privileges and support for network namespaces and VLAN interfaces.

The original implementation was developed in an Ubuntu virtual
machine using VirtualBox.

Install the required system packages:

```bash
sudo apt update
sudo apt install -y iproute2 nftables python3 python3-venv \
    python3-pip curl iputils-ping openssh-server git
```

From the repository directory, create the Python environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p logs
```

## Network Setup

On a fresh Linux environment without an existing NetGuard network:

```bash
chmod +x setup_network.sh
sudo ./setup_network.sh
```

The script creates the namespaces, virtual Ethernet interfaces,
VLAN-aware bridge, router interfaces, IP addresses, routes,
and firewall configuration.

The setup script is based on the working network configuration.
Its complete execution on a fresh VM has not been independently
validated.

Do not run the setup script over an existing NetGuard network.

## Starting the Network Services

Run each server in a separate terminal from the project directory.

### IoT HTTP Server

```bash
sudo ip netns exec iot .venv/bin/python \
    services/http_server.py --role iot
```

### Secure HTTP Server

```bash
sudo ip netns exec secure .venv/bin/python \
    services/http_server.py --role secure
```

### Guest HTTP Server

```bash
sudo ip netns exec guest .venv/bin/python \
    services/http_server.py --role guest
```

### UDP Telemetry Server

```bash
sudo ip netns exec iot .venv/bin/python \
    services/udp_server.py
```

### UDP Telemetry Client

```bash
sudo ip netns exec secure .venv/bin/python \
    services/udp_client.py
```

## Packet Monitoring

Start the Scapy packet monitor in the router namespace:

```bash
sudo ip netns exec router .venv/bin/python -u \
    monitoring/packet_monitor.py
```

The monitor observes traffic on the router's VLAN interfaces and
records packet metadata in logs/packets.jsonl.

Collected information includes:

- Timestamp
- Network interface
- VLAN identifier
- Source and destination MAC addresses
- Source and destination IP addresses
- Network protocol
- Source and destination ports
- TCP flags
- ICMP type
- Time to live
- Packet size

Generate a packet summary using:

```bash
.venv/bin/python monitoring/packet_summary.py
```

## Monitoring Dashboard

The Flask application provides a web-based interface for observing
network activity and firewall statistics.

Start the dashboard:

```bash
.venv/bin/python dashboard/app.py
```

The dashboard listens on:

```text
http://127.0.0.1:5000
```

The dashboard requires permission to retrieve nftables counters.
The original implementation uses a restricted sudo permission
for the read-only firewall inspection command.

On a fresh installation, use visudo to configure a narrowly
scoped permission for the dashboard user:

```bash
sudo visudo -f /etc/sudoers.d/netguard-monitor
```

Example entry, replacing YOUR_USERNAME with the actual Linux user:

```text
YOUR_USERNAME ALL=(root) NOPASSWD: /usr/sbin/ip netns exec router /usr/sbin/nft -j list chain inet netguard forward
```

Verify that the executable paths and command arguments match
the dashboard's implementation before configuring this permission.

Do not grant unrestricted passwordless sudo access.

### Dashboard Features

- Network topology and configuration
- Packet observation statistics
- Protocol distribution
- VLAN traffic distribution
- Accepted and blocked firewall packets
- Firewall rule counters
- TCP flag statistics
- Source and destination IP statistics
- Recent packet observations
- Automatic data refresh

Packet observations and firewall decisions are separate metrics.
A forwarded packet can be observed on both ingress and egress
interfaces, while other captured traffic may not traverse the
firewall's forwarding chain.

## Remote Dashboard Access

The original implementation uses VirtualBox NAT port forwarding
to map Windows host port 2222 to Ubuntu guest SSH port 22.

The dashboard is accessed through an encrypted SSH tunnel.

From Windows PowerShell:

```bash
ssh -N -L 127.0.0.1:8888:127.0.0.1:5000 \
    -p 2222 vboxuser@127.0.0.1
```

Enter the command on one line when using PowerShell.

Open the following address in the Windows web browser:

```text
http://127.0.0.1:8888
```

The SSH username and port configuration may differ in other
environments.

## Testing and Demonstration

### Allowed ICMP Communication

```bash
sudo ip netns exec secure ping -c 5 -W 1 192.168.10.10
```

Observed result:

- 5 packets transmitted
- 5 packets received
- 0% packet loss
- Average round-trip time: 2.314 ms

### Blocked ICMP Communication

```bash
sudo ip netns exec iot ping -c 5 -W 1 192.168.20.10
```

Observed result:

- 5 packets transmitted
- 0 packets received
- 100% packet loss

### Firewall Verification

```bash
sudo ip netns exec router nft list chain inet netguard forward
```

### HTTP Communication Test

```bash
sudo ip netns exec secure curl --max-time 5 \
    http://192.168.10.10:8080/
```

### Live Monitoring Results

The following statistics were recorded during a live
demonstration of allowed and blocked ICMP traffic.

| Metric | Before | After |
|---|---:|---:|
| Packet observations | 98 | 135 |
| Accepted packets | 64 | 74 |
| Blocked packets | 40 | 45 |
| Firewall decisions | 104 | 119 |

These results demonstrate that network traffic is captured,
firewall policies are enforced, and the dashboard displays
updated network activity.

## Computer Networks Concepts

NetGuard demonstrates practical applications of:

- Network architecture and topology
- Protocol layering
- Ethernet and VLAN segmentation
- IPv4 addressing and subnetting
- Routing and packet forwarding
- TCP and UDP transport protocols
- HTTP application-layer communication
- ICMP and connectivity testing
- Packet headers and metadata
- Stateful packet filtering
- Network Address Translation
- SSH and local port forwarding
- Client-server communication

## Limitations

- The project is an educational virtual network rather than a
  production enterprise security system.
- Network namespaces share the Linux kernel of one virtual machine.
- The virtual network configuration is not automatically persistent
  across a system reboot.
- The dashboard observes traffic on selected router interfaces.
- Packet observations do not represent unique end-to-end packets.
- IPv4 is the primary routed protocol demonstrated.
- The dashboard's network configuration display represents the
  configured topology rather than automatic network discovery.
- The setup script requires further testing on a fresh environment.

## Future Improvements

- Persistent network configuration and automated service startup
- IPv6 routing and security testing
- Historical traffic visualization
- Automated security alerts
- Expanded firewall policy management
- Additional virtual network devices

## References and Technical Resources

- Rosenbaum, O. (2022, December 21). How to Use Scapy -
  Python Networking Tool Explained. freeCodeCamp.
  https://www.freecodecamp.org/news/how-to-use-scapy-python-networking/

- Scapy Documentation:
  https://scapy.readthedocs.io/

- nftables Documentation:
  https://wiki.nftables.org/

- Linux Network Namespace Manual:
  https://man7.org/linux/man-pages/man8/ip-netns.8.html

- Flask Documentation:
  https://flask.palletsprojects.com/

- Oracle VirtualBox Documentation:
  https://www.virtualbox.org/manual/

- OpenSSH Documentation:
  https://www.openssh.com/manual.html

## Academic Purpose

Developed as a final project for CSCI 4345 Computer Networks
at the University of Texas Rio Grande Valley.

NetGuard demonstrates how computer networking concepts can be
combined to implement a functional virtual network security
and traffic monitoring environment.
