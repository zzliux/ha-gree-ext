"""Gree Extended: extra sensors from status columns the core integration ignores."""

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DISPATCH_DEVICE_DISCOVERED
from .coordinator import DeviceDataUpdateCoordinator, GreeConfigEntry
from .entity import GreeEntity


@dataclass(kw_only=True, frozen=True)
class GreeExtraSensorDescription(SensorEntityDescription):
    """Describes an extra Gree status-column sensor."""


EXTRA_SENSORS: tuple[GreeExtraSensorDescription, ...] = (
    GreeExtraSensorDescription(
        key="PM2P5",
        name="PM2.5",
        icon="mdi:blur",
        native_unit_of_measurement="µg/m³",
        device_class=SensorDeviceClass.PM25,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    GreeExtraSensorDescription(
        key="rssi",
        name="WiFi 信号",
        icon="mdi:wifi",
        native_unit_of_measurement="dBm",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    GreeExtraSensorDescription(
        key="hid",
        name="固件版本",
        icon="mdi:chip",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    GreeExtraSensorDescription(
        key="AllErr",
        name="故障码",
        icon="mdi:alert-circle-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    GreeExtraSensorDescription(
        key="ElcEn",
        name="电辅热（原始值）",
        icon="mdi:heat-wave",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    GreeExtraSensorDescription(
        key="AppTimer",
        name="定时（原始值）",
        icon="mdi:timer-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    GreeExtraSensorDescription(
        key="Dfltr",
        name="滤网清洁（原始值）",
        icon="mdi:air-filter",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    GreeExtraSensorDescription(
        key="Wet",
        name="Wet（原始值）",
        icon="mdi:water-percent",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    GreeExtraSensorDescription(
        key="LigSen",
        name="光照（原始值）",
        icon="mdi:brightness-6",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    GreeExtraSensorDescription(
        key="Add0.5",
        name="0.5℃精度（原始值）",
        icon="mdi:thermometer-lines",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    GreeExtraSensorDescription(
        key="time",
        name="设备时间",
        icon="mdi:clock-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    GreeExtraSensorDescription(
        key="host",
        name="云主机",
        icon="mdi:cloud-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    GreeExtraSensorDescription(
        key="ver",
        name="协议版本",
        icon="mdi:tag-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    GreeExtraSensorDescription(
        key="vender",
        name="厂商码",
        icon="mdi:factory",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    GreeExtraSensorDescription(
        key="MidType",
        name="机型码",
        icon="mdi:identifier",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GreeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Gree extended sensors."""

    @callback
    def init_device(coordinator: DeviceDataUpdateCoordinator) -> None:
        """Register sensors for a device."""
        entities: list[SensorEntity] = [GreeRoomTemperatureSensor(coordinator)]
        entities.extend(GreeExtraSensor(coordinator, desc) for desc in EXTRA_SENSORS)
        async_add_entities(entities)

    for coordinator in entry.runtime_data.coordinators:
        init_device(coordinator)

    entry.async_on_unload(
        async_dispatcher_connect(hass, DISPATCH_DEVICE_DISCOVERED, init_device)
    )


class GreeRoomTemperatureSensor(GreeEntity, SensorEntity):
    """室内温度: decoded from TemSen (same value climate uses)."""

    _attr_name = "室内温度"
    _attr_icon = "mdi:thermometer"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: DeviceDataUpdateCoordinator) -> None:
        """Initialize the entity."""
        super().__init__(coordinator, "room_temperature")

    @property
    @override
    def available(self) -> bool:
        """Only available when the device reported a room temperature."""
        return super().available and self.coordinator.device.current_temperature is not None

    @property
    @override
    def native_value(self) -> int | None:
        """Return the decoded current temperature."""
        return self.coordinator.device.current_temperature


class GreeExtraSensor(GreeEntity, SensorEntity):
    """Raw status column exposed as a sensor."""

    entity_description: GreeExtraSensorDescription

    def __init__(
        self,
        coordinator: DeviceDataUpdateCoordinator,
        description: GreeExtraSensorDescription,
    ) -> None:
        """Initialize the entity."""
        self.entity_description = description
        super().__init__(coordinator, f"ext_{description.key}")
        self._attr_name = description.name
        self._attr_icon = description.icon
        self._attr_device_class = description.device_class
        self._attr_native_unit_of_measurement = description.native_unit_of_measurement
        self._attr_state_class = description.state_class
        self._attr_entity_category = description.entity_category
        self._attr_entity_registry_enabled_default = (
            description.entity_registry_enabled_default
        )

    @property
    @override
    def available(self) -> bool:
        """Only available when the column is present in the device reply."""
        if self.entity_description.key == "hid":
            # greeclimate pops hid out of raw_properties into device.hid
            return super().available and getattr(self.coordinator.device, "hid", None) is not None
        return super().available and self.entity_description.key in (self.coordinator.data or {})

    @property
    @override
    def native_value(self) -> int | float | str | None:
        """Return the raw column value."""
        if self.entity_description.key == "hid":
            return getattr(self.coordinator.device, "hid", None)
        value = (self.coordinator.data or {}).get(self.entity_description.key)
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, (int, float, str)):
            return value
        return None
