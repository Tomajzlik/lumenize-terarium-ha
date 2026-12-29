from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import HomeAssistantError
from .const import DOMAIN
from .entity import LumenizeEntity

async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        LumenizeButton(c, "read", "Ověřit svítidlo nyní", "mdi:bluetooth-connect", "read"),
        LumenizeButton(c, "daily", "Spustit / aktualizovat dnešní automatiku", "mdi:calendar-refresh", "update"),
        LumenizeButton(c, "pause", "Pozastavit denní přenosy", "mdi:pause-circle-outline", "pauseAutomation"),
        LumenizeButton(c, "off", "Zhasnout (ruční režim)", "mdi:lightbulb-off-outline", "off"),
    ])

class LumenizeButton(LumenizeEntity, ButtonEntity):
    def __init__(self, c, key, name, icon, action):
        super().__init__(c, "button_" + key, name, icon)
        self.action = action

    async def async_press(self):
        if self.action == "pauseAutomation":
            await self.coordinator.execute("pauseAutomation")
            return
        if self.action == "read":
            await self.coordinator.execute("read")
            return
        if not self.action_available:
            raise HomeAssistantError("Svítidlo nyní nelze ovládat; zkontroluj tablet.")
        if self.action == "off":
            await self.coordinator.execute("activateMode", kind="brightness", brightness=0)
        elif self.action == "update":
            strategy = self.data.get("config", {}).get("strategy", "weather")
            await self.coordinator.execute("activateMode", kind="season" if strategy == "season" else "weather")
