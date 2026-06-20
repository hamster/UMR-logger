# UMR Ultra — API Reference

> **Firmware caveat**: Everything here was reverse-engineered from the UMR Ultra JS bundle on **firmware 1.17.11**. Ubiquiti has not documented this API and can change it in any firmware update. If something breaks after an upgrade, see [When things break after a firmware update](#when-things-break-after-a-firmware-update) below.

Reverse-engineered from `/umr-local-portal.index.js` on firmware 1.17.11. The portal is a single-page app; the JS bundle at that path contains all API calls.

## Endpoints

| | URL |
|---|---|
| Login | `POST https://192.168.105.1/ubus/call/session` |
| Data | `POST https://192.168.105.1/ubus/call/uimqtt` |

- **Content-Type**: `application/x-www-form-urlencoded` with a JSON string body (unusual but confirmed)
- **Auth**: Bearer token — login returns `ubus_rpc_session`; subsequent requests add `Authorization: Bearer <token>`
- **Username**: hardcoded as `"ui"` in the JS bundle
- **SSL**: self-signed cert; disable verification

Note: `/overview` (old endpoint, found via browser dev console) still responds but uses cookie-based session auth. `/ubus/call/uimqtt` is the canonical programmatic path.

## Login

```
POST https://192.168.105.1/ubus/call/session
Content-Type: application/x-www-form-urlencoded

{"jsonrpc":"2.0","method":"login","params":{"username":"ui","password":"<PASSWORD>","timeout":2129920}}
```

Response:
```json
{"jsonrpc":"2.0","id":null,"result":{"ubus_rpc_session":"<TOKEN>","expires":...,"timeout":...}}
```

Error code `6` in the response `error` object means invalid password.

## Data calls

```
POST https://192.168.105.1/ubus/call/uimqtt
Content-Type: application/x-www-form-urlencoded
Authorization: Bearer <TOKEN>

{"jsonrpc":"2.0","method":"InfoHighDump","params":{}}
```

Error codes `-32002` and `6` indicate an expired or invalid session — re-authenticate and retry.

## Known methods

| Method | Description |
|---|---|
| `InfoLowDump` | Basic status snapshot |
| `InfoMediumDump` | Medium detail |
| `InfoHighDump` | Full telemetry — cell signal, WAN, speeds, latency, usage, clients |
| `InfoClientDump` | Per-client detail (wired/wifi client list) |
| `GetDeviceStatus` | Activation/online state with readable LTE state strings |
| `GetDeviceInfo` | Hardware/firmware info |
| `GetStatus` | Basic status |
| `GetRadioCapability` | WiFi radio capabilities |
| `GetVpnStatus` | VPN connection status |
| `GetSimProfile` | SIM info (ICCID/IMSI also present in `InfoHighDump`) |

## `InfoHighDump` fields (confirmed live, firmware 1.17.11)

| Field | Example | Description |
|---|---|---|
| `network_source` | `"wifiwan"` | Active WAN: `lte`, `wifiwan`, or `ethernet` |
| `geo_ip` | `"136.60.x.x"` | Current WAN IP |
| `geo_isp` | `"Google Fiber"` | Current ISP name |
| `lte_ipv4_address` | `""` | IP on LTE (empty when on WiFi WAN) |
| `apn` | `"VZWINTERNET"` | Active APN |
| `operator_name` | `"US Mobile"` | Carrier name |
| `iccid` | `"8914800001..."` | SIM ICCID — no need to call `GetSimProfile` |
| `imsi` | `"311480186..."` | SIM IMSI |
| `band` | `"eutran-4"` | Active LTE band — **populated even on WiFi WAN** |
| `rx_channel` | `2050` | LTE RX channel (EARFCN) |
| `tx_channel` | `20050` | LTE TX channel (EARFCN) |
| `rssi` | `-54` | Cellular RSSI (dBm) — populated even on WiFi WAN |
| `rsrp` | `-88` | Reference Signal Received Power |
| `rsrq` | `-13` | Reference Signal Received Quality |
| `signal_level` | `4` | Signal bars (0–4) |
| `lte_state` | `4` | Modem state (integer) — see `GetDeviceStatus` for readable string |
| `download_speed` | `0` | Current download throughput (B/s) |
| `upload_speed` | `0` | Current upload throughput (B/s) |
| `latency_avg_ms` | `21` | Average latency (ms) |
| `latency_max_ms` | `21` | Max latency (ms) |
| `latency_packet_loss_count` | `0` | Packet loss count in 5s sample window |
| `download_usage` | `0` | Cumulative download bytes (LTE only; 0 on WiFi WAN) |
| `upload_usage` | `0` | Cumulative upload bytes |
| `total_usage` | `0` | Cumulative total bytes |
| `client_numbers` | `4` | Total connected clients |
| `wifi_clients` | `1` | WiFi clients; wired = `client_numbers - wifi_clients` |
| `wifi_wan_ssid` | — | WiFi WAN SSID (when `network_source` is `wifiwan`) |
| `wifi_wan_signal_level` | `2` | WiFi WAN signal strength |
| `cpu` | `50` | CPU usage % |
| `memory` | `41` | Memory usage % |
| `uptime` | `59421` | Uptime in seconds |
| `sample_interval_second` | `5` | Internal telemetry refresh rate — polling faster gets stale data |

Cell signal fields remain populated on WiFi WAN as long as the SIM is registered on the network.

## `GetDeviceStatus` response

Polled less frequently (every ~60s) to get readable LTE state strings.

```json
{
  "inet_source": { "lte": "connected", "lan": "disconnected", "wifi": "active" },
  "lte": { "state": "ready", "sim_present": true, "pin_lock": false, "band": "eutran-4" },
  "activated": true,
  "online": true
}
```

## Sample `InfoHighDump` response (at home, WiFi WAN)

```json
{
  "network_source": "wifiwan",
  "rssi": 0, "rsrp": 0, "rsrq": 0, "signal_level": 4,
  "band": "", "operator_name": "",
  "download_usage": 4923324517,
  "upload_usage": 403411331,
  "latency_avg_ms": 20, "latency_max_ms": 20,
  "latency_packet_loss_count": 0,
  "cpu": 13, "memory": 41,
  "wifi_wan_ssid": "se", "wifi_wan_signal_level": 2
}
```

## Other notes

- SSH is not available (port 22 refused)
- Port 8443 does not serve the standard UniFi Controller API

## When things break after a firmware update

Since this entire API is reverse-engineered and undocumented, Ubiquiti can silently change endpoints, field names, or auth flow in any update. Here's how to re-derive things if that happens.

### Step 1 — Check if the endpoints still respond

Try the login call manually (curl or Postman). If you get a JSON-RPC response (even an error), the endpoint is still alive. If you get a 404 or connection refused, the endpoint path has changed — proceed to Step 2.

```bash
curl -k -X POST https://192.168.105.1/ubus/call/session \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d '{"jsonrpc":"2.0","method":"login","params":{"username":"ui","password":"YOUR_PASSWORD","timeout":2129920}}'
```

### Step 2 — Pull the new JS bundle

Open the UMR local portal in a browser (`https://192.168.105.1`), open DevTools → Network, reload, and find the JS bundle (a large `.js` file, probably still named `umr-local-portal.index.js` or similar). Download it.

Search the bundle for:
- `ubus/call` — finds the API endpoint paths
- `jsonrpc` — finds all RPC call sites
- `ubus_rpc_session` — finds the auth token field name
- `InfoHighDump`, `GetDeviceStatus` — confirms method names still exist or reveals replacements
- `Bearer` — confirms auth header scheme

A one-liner to dump all string literals that look like API paths or method names:
```bash
grep -oP '(?<=")(ubus/[^"]+|Info[A-Z][^"]+|Get[A-Z][^"]+)(?=")' umr-local-portal.index.js | sort -u
```

### Step 3 — Re-validate field names

If the endpoints work but sensors show `unavailable`, a field was likely renamed. Grab a raw response and diff it against the field table above:

```bash
curl -k -s -X POST https://192.168.105.1/ubus/call/uimqtt \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"jsonrpc":"2.0","method":"InfoHighDump","params":{}}' | python -m json.tool
```

Compare the keys in the response against the field names in `sensor.py`. Update `const.py` / `sensor.py` to match and bump the version in `manifest.json`.
