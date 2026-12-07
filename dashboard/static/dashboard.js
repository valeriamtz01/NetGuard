
// ==========================================
// NETGUARD - LIVE NETWORK DASHBOARD
// ==========================================

"use strict";

const REFRESH_INTERVAL = 5000;
let refreshing = false;


// ==========================================
// HELPER FUNCTIONS
// ==========================================

function getElement(id) {
    return document.getElementById(id);
}

function setText(id, value) {
    const element = getElement(id);

    if (element) {
        element.textContent = value;
    }
}

function formatNumber(value) {
    return Number(value ?? 0).toLocaleString();
}

function formatBytes(value) {
    const bytes = Number(value ?? 0);

    if (bytes < 1024) {
        return `${bytes} B`;
    }

    if (bytes < 1024 * 1024) {
        return `${(bytes / 1024).toFixed(2)} KB`;
    }

    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatTime(value) {
    if (!value) {
        return "-";
    }

    const date = new Date(value);

    return Number.isNaN(date.getTime())
        ? String(value)
        : date.toLocaleString();
}

function percentage(value, total) {
    return total > 0 ? (value / total) * 100 : 0;
}


// ==========================================
// CONNECTION STATUS AND ERRORS
// ==========================================

function updateStatus(message, state) {
    const status = getElement("connection-status");

    if (status) {
        status.textContent = message;
        status.className = `status-badge ${state}`;
    }
}

function showError(message) {
    const element = getElement("error-message");

    if (element) {
        element.textContent = message;
        element.hidden = false;
    }
}

function clearError() {
    const element = getElement("error-message");

    if (element) {
        element.textContent = "";
        element.hidden = true;
    }
}


// ==========================================
// OVERVIEW STATISTICS
// ==========================================

function updateOverview(data) {
    const traffic = data.traffic;
    const firewall = data.firewall;

    setText(
        "total-packets",
        formatNumber(traffic.total_packets)
    );

    setText(
        "total-bytes",
        formatBytes(traffic.total_bytes)
    );

    setText(
        "accepted-packets",
        firewall.available
            ? formatNumber(firewall.accepted_packets)
            : "N/A"
    );

    setText(
        "blocked-packets",
        firewall.available
            ? formatNumber(firewall.blocked_packets)
            : "N/A"
    );

    setText("total-vlans", "3");

    setText(
        "firewall-total",
        firewall.available
            ? formatNumber(firewall.total_packets)
            : "N/A"
    );

    setText(
        "invalid-records",
        formatNumber(traffic.invalid_records)
    );
}


// ==========================================
// DYNAMIC BAR CHARTS
// ==========================================

function createBarChart(id, values, type) {
    const container = getElement(id);

    if (!container) {
        return;
    }

    container.replaceChildren();

    const entries = Object.entries(values || {})
        .sort((a, b) => b[1] - a[1]);

    const total = entries.reduce(
        (sum, entry) => sum + Number(entry[1]),
        0
    );

    if (entries.length === 0) {
        const empty = document.createElement("p");
        empty.className = "empty-state";
        empty.textContent = "No traffic recorded yet.";
        container.appendChild(empty);
        return;
    }

    for (const [name, count] of entries) {
        const percent = percentage(count, total);

        const row = document.createElement("div");
        row.className = "chart-row";

        const label = document.createElement("span");
        label.className = "chart-label";

        label.textContent = type === "vlan"
            ? `VLAN ${name}`
            : name;

        const track = document.createElement("div");
        track.className = "chart-track";

        const fill = document.createElement("div");
        fill.className = "chart-fill";

        if (type === "vlan") {
            fill.classList.add(`vlan-${name}`);
        }

        if (type === "protocol") {
            fill.classList.add(
                `protocol-${name.toLowerCase()}`
            );
        }

        fill.style.width = `${percent}%`;

        const value = document.createElement("span");
        value.className = "chart-value";

        value.textContent =
            `${formatNumber(count)} (${percent.toFixed(1)}%)`;

        track.appendChild(fill);
        row.append(label, track, value);
        container.appendChild(row);
    }
}


// ==========================================
// FIREWALL DONUT CHART
// ==========================================

function updateFirewallChart(firewall) {
    const container = getElement("firewall-chart");

    if (!container) {
        return;
    }

    container.replaceChildren();

    if (!firewall.available) {
        container.textContent = "Firewall data unavailable.";

        setText("accepted-percent", "N/A");
        setText("blocked-percent", "N/A");
        return;
    }

    const accepted = Number(firewall.accepted_packets);
    const blocked = Number(firewall.blocked_packets);
    const total = accepted + blocked;

    const acceptedPercent = percentage(accepted, total);
    const blockedPercent = percentage(blocked, total);

    const donut = document.createElement("div");
    donut.className = "donut-chart";

    if (total > 0) {
        donut.style.background = `conic-gradient(
            var(--accepted) 0% ${acceptedPercent}%,
            var(--blocked) ${acceptedPercent}% 100%
        )`;
    }

    const center = document.createElement("div");
    center.className = "donut-center";

    const number = document.createElement("strong");
    number.textContent = formatNumber(total);

    const label = document.createElement("span");
    label.textContent = "Decisions";

    center.append(number, label);
    donut.appendChild(center);
    container.appendChild(donut);

    setText(
        "accepted-percent",
        `${acceptedPercent.toFixed(1)}%`
    );

    setText(
        "blocked-percent",
        `${blockedPercent.toFixed(1)}%`
    );
}


// ==========================================
// TABLE HELPER FUNCTIONS
// ==========================================

function getTableBody(id) {
    const element = getElement(id);

    if (!element) {
        return null;
    }

    if (element.tagName === "TABLE") {
        return element.tBodies[0] || element.createTBody();
    }

    return element;
}

function addTableRow(body, values) {
    const row = document.createElement("tr");

    for (const value of values) {
        const cell = document.createElement("td");

        if (value instanceof Node) {
            cell.appendChild(value);
        } else {
            cell.textContent = value ?? "-";
        }

        row.appendChild(cell);
    }

    body.appendChild(row);
}

function emptyTable(body, columns, message) {
    const row = document.createElement("tr");
    const cell = document.createElement("td");

    cell.colSpan = columns;
    cell.className = "empty-state";
    cell.textContent = message;

    row.appendChild(cell);
    body.appendChild(row);
}


// ==========================================
// NETWORK INFORMATION TABLE
// ==========================================

function updateNetworkTable() {
    const body = getTableBody("network-table");

    if (!body) {
        return;
    }

    body.replaceChildren();

    // Configured network topology.
    const networks = [
        {
            vlan: 10,
            name: "IoT Network",
            subnet: "192.168.10.0/24",
            device: "192.168.10.10",
            gateway: "192.168.10.1",
            interface: "rt-eth.10",
            trust: "Restricted"
        },
        {
            vlan: 20,
            name: "Secure Network",
            subnet: "192.168.20.0/24",
            device: "192.168.20.10",
            gateway: "192.168.20.1",
            interface: "rt-eth.20",
            trust: "Trusted"
        },
        {
            vlan: 30,
            name: "Guest Network",
            subnet: "192.168.30.0/24",
            device: "192.168.30.10",
            gateway: "192.168.30.1",
            interface: "rt-eth.30",
            trust: "Restricted"
        }
    ];

    for (const network of networks) {
        const trust = document.createElement("span");

        trust.className =
            `trust-${network.trust.toLowerCase()}`;

        trust.textContent = network.trust;

        addTableRow(body, [
            network.name,
            network.vlan,
            network.subnet,
            network.gateway,
            network.device,
            network.interface,
            trust
        ]);
    }
}


// ==========================================
// FIREWALL RULE TABLE
// ==========================================

function updateFirewallTable(firewall) {
    const body = getTableBody("firewall-table");

    if (!body) {
        return;
    }

    body.replaceChildren();

    if (!firewall.available) {
        emptyTable(body, 4, "Firewall data unavailable.");
        return;
    }

    for (const rule of firewall.rules || []) {
        const badge = document.createElement("span");

        const action = String(rule.action || "unknown");

        badge.className = `action-badge action-${action}`;
        badge.textContent = action.toUpperCase();

        addTableRow(body, [
            rule.name,
            badge,
            formatNumber(rule.packets),
            formatBytes(rule.bytes)
        ]);
    }
}


// ==========================================
// SOURCE AND DESTINATION IP TABLES
// ==========================================

function updateIPTable(id, addresses) {
    const body = getTableBody(id);

    if (!body) {
        return;
    }

    body.replaceChildren();

    const entries = Object.entries(addresses || {})
        .sort((a, b) => b[1] - a[1])
        .slice(0, 10);

    if (entries.length === 0) {
        emptyTable(body, 2, "No addresses recorded.");
        return;
    }

    for (const [address, count] of entries) {
        addTableRow(body, [
            address,
            formatNumber(count)
        ]);
    }
}


// ==========================================
// RECENT PACKET OBSERVATIONS
// ==========================================


function updatePacketTable(packets) {
    const body = getTableBody("packet-table");

    if (!body) {
        return;
    }

    body.replaceChildren();

    const recent = [...(packets || [])]
        .sort(
            (a, b) =>
                new Date(b.timestamp) - new Date(a.timestamp)
        )
        .slice(0, 30);

    if (recent.length === 0) {
        emptyTable(body, 14, "No packets recorded yet.");
        return;
    }

    for (const packet of recent) {
        const protocol = document.createElement("span");

        const protocolName = String(
            packet.protocol || "Unknown"
        );

        protocol.className =
            `protocol-badge protocol-${protocolName.toLowerCase()}`;

        protocol.textContent = protocolName;

        addTableRow(body, [
            formatTime(packet.timestamp),
            packet.vlan ?? "-",
            packet.interface ?? "-",
            protocol,
            packet.source_mac ?? "-",
            packet.destination_mac ?? "-",
            packet.source_ip ?? "-",
            packet.destination_ip ?? "-",
            packet.source_port ?? "-",
            packet.destination_port ?? "-",
            packet.tcp_flags ?? "-",
            packet.icmp_type ?? "-",
            packet.ttl ?? "-",
            formatNumber(packet.size)
        ]);
    }
}



// ==========================================
// UPDATE THE COMPLETE DASHBOARD
// ==========================================

function updateDashboard(data) {
    updateOverview(data);
    updateNetworkTable();

    createBarChart(
        "protocol-chart",
        data.traffic.protocols,
        "protocol"
    );

    createBarChart(
        "vlan-chart",
        data.traffic.vlans,
        "vlan"
    );

    createBarChart(
        "tcp-flags-chart",
        data.traffic.tcp_flags,
        "flags"
    );

    updateFirewallChart(data.firewall);
    updateFirewallTable(data.firewall);

    updateIPTable(
        "source-ip-table",
        data.traffic.source_ips
    );

    updateIPTable(
        "destination-ip-table",
        data.traffic.destination_ips
    );

    updatePacketTable(data.traffic.recent_packets);

    setText(
        "last-updated",
        `Last updated: ${formatTime(data.timestamp)}`
    );
}


// ==========================================
// REQUEST LIVE DATA FROM FLASK
// ==========================================

async function refreshDashboard() {
    // Prevent overlapping HTTP requests.
    if (refreshing) {
        return;
    }

    refreshing = true;

    const button = getElement("refresh-button");

    if (button) {
        button.disabled = true;
    }

    // every time it executes, the browser sends an HTTP GET request to the FLASK server. Flask collects the current statostic and returns a response containing JSON.
    try {
        const response = await fetch("/api/stats", {
            method: "GET",
            cache: "no-store",
            signal: AbortSignal.timeout(10000),
            headers: {
                "Accept": "application/json"
            }
        });

        if (!response.ok) {
            throw new Error(
                `HTTP error ${response.status}`
            );
        }

        const data = await response.json();

        updateDashboard(data);

        const errors = [
            data.traffic.error,
            data.firewall.error
        ].filter(Boolean);

        if (!data.firewall.available || errors.length > 0) {
            updateStatus("Limited data", "warning");

            showError(
                errors.join(" | ") ||
                "Firewall statistics unavailable."
            );
        } else {
            clearError();
            updateStatus("API connected", "online");
        }

    } catch (error) {
        updateStatus("Update failed", "offline");

        showError(
            `Unable to retrieve network statistics: ${error.message}`
        );

        console.error("NetGuard refresh error:", error);

    } finally {
        refreshing = false;

        if (button) {
            button.disabled = false;
        }
    }
}


// ==========================================
// INITIALIZE DASHBOARD
// ==========================================

document.addEventListener("DOMContentLoaded", () => {
    const button = getElement("refresh-button");

    if (button) {
        button.addEventListener(
            "click",
            refreshDashboard
        );
    }

    // Retrieve statistics immediately.
    refreshDashboard();

    // Automatically refresh every five seconds.
    setInterval(refreshDashboard, REFRESH_INTERVAL);
});
