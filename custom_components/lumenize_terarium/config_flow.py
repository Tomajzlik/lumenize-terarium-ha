"""Set up using the tablet's local address and existing credentials."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_USERNAME, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import Api, ApiError, AuthError
from .const import DOMAIN, DEFAULT_PORT, DEFAULT_USERNAME, DEFAULT_PASSWORD


class LumenizeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                api = Api(async_get_clientsession(self.hass), user_input[CONF_HOST],
                          user_input[CONF_PORT], user_input[CONF_USERNAME], user_input[CONF_PASSWORD])
                state = await api.state()
                identifier = state.get("selected")
                if not identifier:
                    raise ApiError("Tablet nemá vybrané svítidlo.")
            except AuthError:
                errors["base"] = "invalid_auth"
            except ApiError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(identifier.lower())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="LumenIZE Terárium", data=user_input)
        defaults = user_input or {}
        schema = vol.Schema({
            vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, "")): str,
            vol.Required(CONF_PORT, default=defaults.get(CONF_PORT, DEFAULT_PORT)): vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535)),
            vol.Required(CONF_USERNAME, default=defaults.get(CONF_USERNAME, DEFAULT_USERNAME)): str,
            vol.Required(CONF_PASSWORD, default=defaults.get(CONF_PASSWORD, DEFAULT_PASSWORD)): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)


    async def async_step_reconfigure(self, user_input=None):
        """Change only the network endpoint of the existing tablet."""
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input is not None:
            # Credentials are read from this config entry, never from the form.
            host = user_input[CONF_HOST].strip()
            port = int(user_input[CONF_PORT])
            try:
                api = Api(async_get_clientsession(self.hass), host, port,
                          entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD])
                state = await api.state()
                identifier = state.get("selected")
                if not isinstance(identifier, str) or not identifier:
                    raise ApiError("Tablet nemá vybrané svítidlo.")
            except AuthError:
                errors["base"] = "invalid_auth"
            except ApiError:
                errors["base"] = "cannot_connect"
            else:
                if identifier.lower() != entry.unique_id:
                    errors["base"] = "wrong_device"
                else:
                    await self.async_set_unique_id(identifier.lower())
                    self._abort_if_unique_id_mismatch()
                    return self.async_update_reload_and_abort(
                        entry, data_updates={CONF_HOST: host, CONF_PORT: port}
                    )
        defaults = user_input if user_input is not None else entry.data
        schema = vol.Schema({
            vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, "")): str,
            vol.Required(CONF_PORT, default=defaults.get(CONF_PORT, DEFAULT_PORT)):
                vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535)),
        })
        return self.async_show_form(step_id="reconfigure", data_schema=schema, errors=errors)
