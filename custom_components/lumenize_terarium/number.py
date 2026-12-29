from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.exceptions import HomeAssistantError
from .const import DOMAIN
from .entity import LumenizeEntity
from .model import percent

async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([LumenizeMax(c), LumenizeManual(c)])

class LumenizeNumber(LumenizeEntity, NumberEntity):
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

class LumenizeMax(LumenizeNumber):
    def __init__(self, c):
        super().__init__(c, "max", "Celkový maximální jas", "mdi:brightness-7")

    @property
    def native_value(self):
        return self.data.get("config", {}).get("max")

    async def async_set_native_value(self, value):
        await self.coordinator.set_max(round(value))

class LumenizeManual(LumenizeNumber):
    def __init__(self, c):
        super().__init__(c, "manual", "Ruční jas (vypne automatiku)", "mdi:brightness-6")

    @property
    def native_max_value(self):
        return self.data.get("config", {}).get("max", 0)

    @property
    def native_value(self):
        value = percent(self.data.get("deviceState", {}).get("raw"))
        return min(value, self.native_max_value) if value is not None else None

    async def async_set_native_value(self, value):
        if not self.action_available:
            raise HomeAssistantError("Svítidlo nyní nelze ovládat; zkontroluj tablet.")
        await self.coordinator.execute("activateMode", kind="brightness", brightness=round(value))
