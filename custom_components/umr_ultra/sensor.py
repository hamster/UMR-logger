"""UMR Ultra sensor platform."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    UnitOfDataRate,
    UnitOfInformation,
    UnitOfTime,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import UMRCoordinator


@dataclass(frozen=True, kw_only=True)
class UMRSensorDescription(SensorEntityDescription):
    """Extends SensorEntityDescription with an optional value transform."""
    transform: Any = None  # callable(raw_value) -> display_value


SENSORS: tuple[UMRSensorDescription, ...] = (
    # ── WAN / connection ──────────────────────────────────────────────────────
    UMRSensorDescription(
        key="network_source",
        name="WAN Source",
        icon="mdi:wan",
    ),
    UMRSensorDescription(
        key="lte_state_str",
        name="LTE State",
        icon="mdi:signal-cellular-3",
    ),
    UMRSensorDescription(
        key="lte_inet",
        name="LTE Internet",
        icon="mdi:network",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    UMRSensorDescription(
        key="operator_name",
        name="Operator",
        icon="mdi:sim",
    ),
    UMRSensorDescription(
        key="apn",
        name="APN",
        icon="mdi:sim-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    UMRSensorDescription(
        key="band",
        name="LTE Band",
        icon="mdi:radio-tower",
    ),
    UMRSensorDescription(
        key="rx_channel",
        name="RX Channel (EARFCN)",
        icon="mdi:arrow-down-circle-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    UMRSensorDescription(
        key="tx_channel",
        name="TX Channel (EARFCN)",
        icon="mdi:arrow-up-circle-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),

    # ── Cell signal ───────────────────────────────────────────────────────────
    UMRSensorDescription(
        key="rssi",
        name="Cell RSSI",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    ),
    UMRSensorDescription(
        key="rsrp",
        name="Cell RSRP",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="dBm",
        icon="mdi:signal",
    ),
    UMRSensorDescription(
        key="rsrq",
        name="Cell RSRQ",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="dB",
        icon="mdi:signal",
    ),
    UMRSensorDescription(
        key="signal_level",
        name="Signal Bars",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:signal",
    ),

    # ── WiFi WAN ──────────────────────────────────────────────────────────────
    UMRSensorDescription(
        key="wifi_wan_ssid",
        name="WiFi WAN SSID",
        icon="mdi:wifi",
    ),
    UMRSensorDescription(
        key="wifi_wan_signal_level",
        name="WiFi WAN Signal",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:wifi-strength-2",
    ),

    # ── Throughput ────────────────────────────────────────────────────────────
    UMRSensorDescription(
        key="download_speed",
        name="Download Speed",
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfDataRate.BYTES_PER_SECOND,
    ),
    UMRSensorDescription(
        key="upload_speed",
        name="Upload Speed",
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfDataRate.BYTES_PER_SECOND,
    ),

    # ── Latency ───────────────────────────────────────────────────────────────
    UMRSensorDescription(
        key="latency_avg_ms",
        name="Latency (Avg)",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
    ),
    UMRSensorDescription(
        key="latency_max_ms",
        name="Latency (Max)",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        device_class=SensorDeviceClass.DURATION,
    ),
    UMRSensorDescription(
        key="latency_packet_loss_count",
        name="Packet Loss Count",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:alert-network-outline",
    ),

    # ── Data usage ────────────────────────────────────────────────────────────
    UMRSensorDescription(
        key="download_usage",
        name="Download Usage",
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        icon="mdi:download",
    ),
    UMRSensorDescription(
        key="upload_usage",
        name="Upload Usage",
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        icon="mdi:upload",
    ),
    UMRSensorDescription(
        key="total_usage",
        name="Total Usage",
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        icon="mdi:swap-vertical",
    ),

    # ── Clients ───────────────────────────────────────────────────────────────
    UMRSensorDescription(
        key="client_numbers",
        name="Total Clients",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:devices",
    ),
    UMRSensorDescription(
        key="wifi_clients",
        name="WiFi Clients",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:wifi",
    ),
    UMRSensorDescription(
        key="wired_clients",
        name="Wired Clients",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:ethernet",
    ),

    # ── System ────────────────────────────────────────────────────────────────
    UMRSensorDescription(
        key="cpu",
        name="CPU Usage",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:cpu-64-bit",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    UMRSensorDescription(
        key="memory",
        name="Memory Usage",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:memory",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    UMRSensorDescription(
        key="uptime",
        name="Uptime",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),

    # ── Identity (diagnostic) ─────────────────────────────────────────────────
    UMRSensorDescription(
        key="iccid",
        name="SIM ICCID",
        icon="mdi:sim",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    UMRSensorDescription(
        key="imsi",
        name="SIM IMSI",
        icon="mdi:sim-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    UMRSensorDescription(
        key="geo_isp",
        name="ISP",
        icon="mdi:domain",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: UMRCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(UMRSensor(coordinator, description) for description in SENSORS)


class UMRSensor(CoordinatorEntity[UMRCoordinator], SensorEntity):
    """A single UMR Ultra sensor."""

    entity_description: UMRSensorDescription
    _attr_has_entity_name = True

    def __init__(self, coordinator: UMRCoordinator, description: UMRSensorDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.config_entry.entry_id)},
            name="UMR Ultra",
            manufacturer="Ubiquiti",
            model="UMR-Ultra-US",
            sw_version=coordinator.fw_version,
        )

    @property
    def native_value(self) -> Any:
        if not self.coordinator.data:
            return None
        value = self.coordinator.data.get(self.entity_description.key)
        if value is None or value == "":
            return None
        if self.entity_description.transform:
            return self.entity_description.transform(value)
        return value
