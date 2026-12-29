"""LumenIZE Terárium integration (local LAN, no Bluetooth on Home Assistant)."""
from datetime import timedelta
import logging
from pathlib import Path
from homeassistant.components.http import StaticPathConfig

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_USERNAME, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import Api, ApiError, AuthError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.NUMBER, Platform.SELECT, Platform.BUTTON]


class LumenizeCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, api):
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=timedelta(seconds=30))
        self.entry = entry
        self.api = api

    async def _async_update_data(self):
        try:
            return await self.api.state()
        except AuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ApiError as err:
            raise UpdateFailed(str(err)) from err

    async def execute(self, action, **data):
        try:
            result = await self.api.command(action, **data)
        except ApiError as err:
            raise HomeAssistantError(str(err)) from err
        self.async_set_updated_data(result)

    async def set_max(self, value):
        try:
            result = await self.api.set_max(value)
        except ApiError as err:
            raise HomeAssistantError(str(err)) from err
        self.async_set_updated_data(result)

    async def set_option(self, key, value):
        try:
            result = await self.api.set_option(key, value)
        except ApiError as err:
            raise HomeAssistantError(str(err)) from err
        self.async_set_updated_data(result)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Expose just the bundled dashboard JS, independently of BLE and config entries."""
    card = Path(__file__).parent / "static" / "lumenize-terarium-card.js"
    await hass.http.async_register_static_paths([
        StaticPathConfig("/lumenize_terarium/lumenize-terarium-card.js", str(card), False)
    ])
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    data = entry.data
    api = Api(async_get_clientsession(hass), data[CONF_HOST], data[CONF_PORT], data[CONF_USERNAME], data[CONF_PASSWORD])
    coordinator = LumenizeCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id, None)
        return True
    return False
