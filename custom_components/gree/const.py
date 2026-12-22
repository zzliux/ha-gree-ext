"""Constants for the Gree Climate integration."""

DISCOVERY_SCAN_INTERVAL = 300
DISCOVERY_TIMEOUT = 8
DISPATCH_DEVICE_DISCOVERED = "gree_device_discovered"

DOMAIN = "gree"

FAN_MEDIUM_LOW = "medium low"
FAN_MEDIUM_HIGH = "medium high"

MAX_ERRORS = 2

TARGET_TEMPERATURE_STEP = 1

UPDATE_INTERVAL = 15  # ha-gree-ext: 官方 60 秒，加快到 15 秒以便及时发现化霜
MAX_EXPECTED_RESPONSE_TIME_INTERVAL = UPDATE_INTERVAL * 4  # 60s：4 个周期无响应才警告
