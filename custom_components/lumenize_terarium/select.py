from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import HomeAssistantError
from .const import DOMAIN
from .entity import LumenizeEntity
from .model import MODES, WEATHER, SEASONS, observed_mode, mode_command

async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        LumenizeMode(c),
        LumenizeOption(c, "climate", "Klima", {"Čtyři roční období":"temperate", "Tropický prales":"tropical"}),
        LumenizeOption(c, "season", "Výběr sezóny", {"Automaticky podle data":-1, **{s:i for i,s in enumerate(SEASONS)}}),
        LumenizeOption(c, "tropicalPreset", "Typ tropického klimatu", {"Sezónní prales":"seasonal", "Celoročně vlhký prales":"humid"}),
        LumenizeOption(c, "weatherOverride", "Počasí dnes (náhled)", {"Náhodná volba":-1, **{w:i for i,w in enumerate(WEATHER)}}),
    ])

class LumenizeMode(LumenizeEntity, SelectEntity):
    _attr_options = list(MODES)
    def __init__(self, c):
        super().__init__(c, "set_mode", "Světelný cyklus", "mdi:calendar-clock")

    @property
    def current_option(self):
        mode = observed_mode(self.data)
        return mode if mode in MODES else None

    async def async_select_option(self, option):
        if not self.action_available:
            raise HomeAssistantError("Svítidlo nyní nelze ovládat; zkontroluj tablet.")
        await self.coordinator.execute("activateMode", **mode_command(option))


class LumenizeOption(LumenizeEntity, SelectEntity):
    def __init__(self, c, key, name, choices):
        super().__init__(c, key, name, "mdi:tune")
        self.key = key
        self.choices = choices
        self._attr_options = list(choices)

    @property
    def current_option(self):
        config = self.data.get("config", {})
        value = (config.get("overrides",{}).get(self.data.get("date"),-1)
                 if self.key == "weatherOverride" else config.get(self.key))
        return next((label for label, item in self.choices.items() if item == value), None)

    async def async_select_option(self, option):
        if option not in self.choices or not self.available or self.data.get("busy"):
            raise HomeAssistantError("Změnu nyní nelze provést.")
        await self.coordinator.set_option(self.key, self.choices[option])
