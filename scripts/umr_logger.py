#!/usr/bin/env python3
"""
UMR Ultra telemetry logger.
Polls the UMR local JSON-RPC API every POLL_INTERVAL seconds and appends to CSV.

Usage:
    UMR_PASSWORD=yourpassword python3 umr_logger.py

Requirements:
    pip install requests
"""

import csv
import json
import os
import sys
import time
import urllib3
from datetime import datetime, timezone

import requests

# ── Configuration ─────────────────────────────────────────────────────────────

UMR_HOST      = "https://192.168.105.1"
USERNAME      = "ui"
PASSWORD      = os.environ.get("UMR_PASSWORD", "")
POLL_INTERVAL = 10        # seconds; UMR internal telemetry refreshes every 5s
OUTPUT_FILE   = "umr_telemetry.csv"

# ── Endpoints ─────────────────────────────────────────────────────────────────

SESSION_URL = f"{UMR_HOST}/ubus/call/session"
DATA_URL    = f"{UMR_HOST}/ubus/call/uimqtt"

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ── CSV columns ───────────────────────────────────────────────────────────────

COLUMNS = [
    "ts",
    # WAN
    "network_source",       # lte / wifiwan / ethernet
    "geo_ip",
    "geo_isp",
    "lte_ipv4_address",     # IP assigned on LTE (empty when on WiFi WAN)
    "apn",
    # LTE connection state (from GetDeviceStatus, human-readable)
    "lte_state",            # ready / connected / searching / etc.
    "lte_inet",             # connected / disconnected (lte as active WAN)
    # Cell signal (populated even when on WiFi WAN if SIM is registered)
    "operator_name",
    "iccid",
    "imsi",
    "band",
    "rx_channel",
    "tx_channel",
    "rssi",
    "rsrp",
    "rsrq",
    "signal_level",
    # WiFi WAN
    "wifi_wan_ssid",
    "wifi_wan_signal_level",
    # Throughput
    "download_speed",
    "upload_speed",
    # Latency
    "latency_avg_ms",
    "latency_max_ms",
    "latency_packet_loss_count",
    # Usage (cumulative bytes — resets when reset_usage_timestamp changes)
    "download_usage",
    "upload_usage",
    "total_usage",
    # Clients
    "client_numbers",       # total clients
    "wifi_clients",         # wifi client count
    "wired_clients",        # computed: client_numbers - wifi_clients
    # System
    "cpu",
    "memory",
    "uptime",
]


class UMRClient:
    def __init__(self, host, username, password):
        self.host     = host
        self.username = username
        self.password = password
        self.token    = None
        self.session  = requests.Session()
        self.session.verify = False

    def _call_session(self, body):
        return self.session.post(
            SESSION_URL,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data=json.dumps(body),
            timeout=10,
        )

    def _call(self, method, params=None):
        r = self.session.post(
            DATA_URL,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Authorization": f"Bearer {self.token}",
            },
            data=json.dumps({"jsonrpc": "2.0", "method": method, "params": params or {}}),
            timeout=10,
        )
        r.raise_for_status()
        body = r.json()
        err = body.get("error")
        if err:
            raise RuntimeError(f"{method} error: {err}")
        return body.get("result", {})

    def login(self):
        r = self._call_session({
            "jsonrpc": "2.0",
            "method": "login",
            "params": {"username": self.username, "password": self.password, "timeout": 2129920},
        })
        r.raise_for_status()
        body = r.json()
        err = body.get("error")
        if err:
            raise RuntimeError(f"Login failed: {err}")
        self.token = body["result"]["ubus_rpc_session"]
        print(f"[{now()}] Authenticated (token: {self.token[:8]}…)")

    def ensure_auth(self):
        if not self.token:
            self.login()

    def _retry_on_auth_error(self, fn):
        try:
            return fn()
        except RuntimeError as e:
            if "AccessDenied" in str(e) or "6" in str(e):
                print(f"[{now()}] Session expired, re-authenticating…")
                self.token = None
                self.login()
                return fn()
            raise

    def poll(self, dev_status=None):
        self.ensure_auth()

        high = self._retry_on_auth_error(lambda: self._call("InfoHighDump"))

        client_numbers = high.get("client_numbers", 0)
        wifi_clients   = high.get("wifi_clients", 0)
        wired_clients  = max(0, client_numbers - wifi_clients)

        # GetDeviceStatus gives human-readable LTE state (polled separately)
        lte_state = ""
        lte_inet  = ""
        if dev_status:
            lte_state = dev_status.get("lte", {}).get("state", "")
            lte_inet  = dev_status.get("inet_source", {}).get("lte", "")

        return {
            "ts":                        datetime.now(timezone.utc).isoformat(),
            "network_source":            high.get("network_source", ""),
            "geo_ip":                    high.get("geo_ip", ""),
            "geo_isp":                   high.get("geo_isp", ""),
            "lte_ipv4_address":          high.get("lte_ipv4_address", ""),
            "apn":                       high.get("apn", ""),
            "lte_state":                 lte_state,
            "lte_inet":                  lte_inet,
            "operator_name":             high.get("operator_name", ""),
            "iccid":                     high.get("iccid", ""),
            "imsi":                      high.get("imsi", ""),
            "band":                      high.get("band", ""),
            "rx_channel":                high.get("rx_channel", ""),
            "tx_channel":                high.get("tx_channel", ""),
            "rssi":                      high.get("rssi", ""),
            "rsrp":                      high.get("rsrp", ""),
            "rsrq":                      high.get("rsrq", ""),
            "signal_level":              high.get("signal_level", ""),
            "wifi_wan_ssid":             high.get("wifi_wan_ssid", ""),
            "wifi_wan_signal_level":     high.get("wifi_wan_signal_level", ""),
            "download_speed":            high.get("download_speed", ""),
            "upload_speed":              high.get("upload_speed", ""),
            "latency_avg_ms":            high.get("latency_avg_ms", ""),
            "latency_max_ms":            high.get("latency_max_ms", ""),
            "latency_packet_loss_count": high.get("latency_packet_loss_count", ""),
            "download_usage":            high.get("download_usage", ""),
            "upload_usage":              high.get("upload_usage", ""),
            "total_usage":               high.get("total_usage", ""),
            "client_numbers":            client_numbers,
            "wifi_clients":              wifi_clients,
            "wired_clients":             wired_clients,
            "cpu":                       high.get("cpu", ""),
            "memory":                    high.get("memory", ""),
            "uptime":                    high.get("uptime", ""),
        }

    def get_device_status(self):
        self.ensure_auth()
        try:
            return self._call("GetDeviceStatus")
        except Exception as e:
            print(f"[{now()}] GetDeviceStatus failed: {e}")
            return {}


def now():
    return datetime.now().strftime("%H:%M:%S")


def main():
    if not PASSWORD:
        print("ERROR: set UMR_PASSWORD environment variable or edit PASSWORD in this script.")
        sys.exit(1)

    client = UMRClient(UMR_HOST, USERNAME, PASSWORD)

    write_header = not os.path.exists(OUTPUT_FILE)
    csvfile = open(OUTPUT_FILE, "a", newline="", encoding="utf-8")
    writer  = csv.DictWriter(csvfile, fieldnames=COLUMNS, extrasaction="ignore")
    if write_header:
        writer.writeheader()
        csvfile.flush()

    print(f"[{now()}] Logging to {OUTPUT_FILE} every {POLL_INTERVAL}s — Ctrl-C to stop")
    print(f"[{now()}] UMR internal telemetry refresh interval: 5s")

    dev_status      = {}
    status_poll_at  = 0  # fetch device status on first poll and every 60s

    try:
        while True:
            t0 = time.monotonic()

            if time.monotonic() >= status_poll_at:
                dev_status     = client.get_device_status()
                status_poll_at = time.monotonic() + 60

            try:
                row = client.poll(dev_status=dev_status)
                writer.writerow(row)
                csvfile.flush()

                src = row["network_source"]
                if src == "lte":
                    sig = (f"band={row['band']} rx={row['rx_channel']} tx={row['tx_channel']} "
                           f"RSSI={row['rssi']} RSRP={row['rsrp']} RSRQ={row['rsrq']}")
                elif src == "wifiwan":
                    sig = f"SSID={row['wifi_wan_ssid']} sig={row['wifi_wan_signal_level']}"
                else:
                    sig = ""
                print(f"[{now()}] {src}  {sig}  "
                      f"latency={row['latency_avg_ms']}ms  loss={row['latency_packet_loss_count']}  "
                      f"clients={row['client_numbers']}(w:{row['wired_clients']} wifi:{row['wifi_clients']})")
            except Exception as e:
                print(f"[{now()}] Poll error: {e}")

            elapsed = time.monotonic() - t0
            time.sleep(max(0, POLL_INTERVAL - elapsed))

    except KeyboardInterrupt:
        print(f"\n[{now()}] Stopped. Data in {OUTPUT_FILE}")
    finally:
        csvfile.close()


if __name__ == "__main__":
    main()
