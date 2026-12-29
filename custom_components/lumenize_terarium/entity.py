from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN

class LumenizeEntity(CoordinatorEntity):
    _attr_has_entity_name = True
    def __init__(self, coordinator, key, name, icon=None):
        super().__init__(coordinator)
        entry = coordinator.entry
        identifier = entry.unique_id or entry.entry_id
        self._attr_unique_id = f"{identifier}_{key}"
        self._attr_name = name
        if icon:
            self._attr_icon = icon
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, identifier)}, name="LumenIZE Terárium",
            manufacturer="Arcadia / LumenIZE Terárium", model="ProT5 39 W",
            configuration_url=coordinator.api.base + "/",
            sw_version=coordinator.data.get("controllerVersion"),
        )

    @property
    def data(self):
        return self.coordinator.data or {}

    @property
    def action_available(self):
        s = self.data
        return (self.available and not s.get("busy") and not s.get("connectionPaused")
                and not s.get("pinBlocked") and not s.get("manualRetrySeconds", 0)
                and not s.get("pendingWrite"))
