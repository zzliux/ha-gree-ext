"""Gree Extended: 化霜状态 binary sensor (Defrost column)."""

from __future__ import annotations

from typing import override

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DISPATCH_DEVICE_DISCOVERED
from .coordinator import DeviceDataUpdateCoordinator, GreeConfigEntry
from .entity import GreeEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GreeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Gree defrost binary sensor."""

    @callback
    def init_device(coordinator: DeviceDataUpdateCoordinator) -> None:
        """Register the defrost sensor for a device."""
        async_add_entities([GreeDefrostSensor(coordinator)])

    for coordinator in entry.runtime_data.coordinators:
        init_device(coordinator)

    entry.async_on_unload(
        async_dispatcher_connect(hass, DISPATCH_DEVICE_DISCOVERED, init_device)
    )


class GreeDefrostSensor(GreeEntity, BinarySensorEntity):
    """化霜中: on when the outdoor unit is in defrost (Defrost == 1)."""

    _attr_name = "化霜中"
    _attr_device_class = BinarySensorDeviceClass.RUNNING
    _attr_icon = "mdi:snowflake-melt"

    def __init__(self, coordinator: DeviceDataUpdateCoordinator) -> None:
        """Initialize the entity."""
        super().__init__(coordinator, "defrost")

    @property
    @override
    def available(self) -> bool:
        """Only available once the device actually reported Defrost."""
        return super().available and "Defrost" in (self.coordinator.data or {})

    @property
    @override
    def is_on(self) -> bool | None:
        """Return true while defrosting."""
        value = (self.coordinator.data or {}).get("Defrost")
        return None if value is None else bool(value)
