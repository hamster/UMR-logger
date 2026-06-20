DOMAIN = "umr_ultra"
DEFAULT_HOST = "192.168.105.1"
USERNAME = "ui"  # hardcoded in portal JS

CONF_HOST = "host"
CONF_PASSWORD = "password"

SESSION_TIMEOUT = 2129920   # ~24 days, matches portal default
SCAN_INTERVAL   = 10        # seconds; UMR internal refresh is 5s
STATUS_EVERY    = 6         # poll GetDeviceStatus every Nth cycle (~60s)
