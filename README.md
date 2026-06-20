# UMR Ultra — Home Assistant Integration

Local polling integration for the **Ubiquiti UMR Ultra** cellular router. Pulls telemetry directly from the device's local API — no Ubiquiti cloud account required.

## Features

- Cell signal metrics: RSSI, RSRP, RSRQ, signal bars, LTE band, operator
- WAN source tracking: LTE, WiFi WAN, or Ethernet
- Real-time throughput: download and upload speed
- Latency and packet loss
- Data usage counters (download, upload, total)
- Connected client counts (total, WiFi, wired)
- System health: CPU %, memory %, uptime
- Diagnostic sensors: APN, SIM ICCID/IMSI, LTE state, ISP, WAN IP

Polled locally every 10 seconds over HTTPS. No cloud dependency.

## Requirements

- Home Assistant 2024.1.0 or newer
- UMR Ultra on firmware 1.17.11 (other versions untested)
- Network access to the UMR's local portal (default `192.168.105.1`)
- The password you set when you first configured the UMR

## Installation

### HACS (recommended)

1. In HACS → Integrations → ⋮ → **Custom repositories**
2. Add this repository URL, category **Integration**
3. Install **UMR Ultra** and restart Home Assistant

### Manual

Copy the `custom_components/umr_ultra/` directory into your Home Assistant `config/custom_components/` folder and restart.

## Configuration

Settings → Integrations → **Add Integration** → search **UMR Ultra**

| Field | Default | Description |
|---|---|---|
| Host | `192.168.105.1` | IP or hostname of the UMR Ultra |
| Password | — | Password from initial UMR setup |

The integration uses the same credentials as the UMR local web portal. Username is always `ui` (hardcoded by Ubiquiti).

## Sensors

| Sensor | Unit | Notes |
|---|---|---|
| WAN Source | — | `lte`, `wifiwan`, or `ethernet` |
| LTE State | — | Human-readable modem state (`ready`, `connected`, …) |
| LTE Internet | — | Diagnostic — LTE inet source status |
| Operator | — | Carrier name |
| LTE Band | — | e.g. `eutran-4`; present even on WiFi WAN |
| Cell RSSI | dBm | Cellular signal strength |
| Cell RSRP | dBm | Reference Signal Received Power |
| Cell RSRQ | dB | Reference Signal Received Quality |
| Signal Bars | 0–4 | |
| WiFi WAN SSID | — | When on WiFi WAN backhaul |
| WiFi WAN Signal | — | |
| Download Speed | B/s | Current throughput |
| Upload Speed | B/s | Current throughput |
| Latency (Avg) | ms | |
| Latency (Max) | ms | |
| Packet Loss Count | — | Count in 5s sample window |
| Download Usage | bytes | LTE cumulative; 0 when on WiFi WAN |
| Upload Usage | bytes | |
| Total Usage | bytes | |
| Total Clients | — | |
| WiFi Clients | — | |
| Wired Clients | — | |
| CPU Usage | % | Diagnostic |
| Memory Usage | % | Diagnostic |
| Uptime | s | Diagnostic |
| APN | — | Diagnostic |
| RX Channel (EARFCN) | — | Diagnostic |
| TX Channel (EARFCN) | — | Diagnostic |
| SIM ICCID | — | Diagnostic |
| SIM IMSI | — | Diagnostic |
| ISP | — | Diagnostic — current WAN ISP name |

## Notes

- The UMR's internal telemetry refreshes every 5 seconds; polling faster returns stale data
- Cell signal fields stay populated on WiFi WAN as long as the SIM is registered on the network
- The SSL certificate on the UMR is self-signed; the integration disables verification automatically

---

For API internals and reverse-engineering notes, see [DEVELOPMENT.md](DEVELOPMENT.md).
