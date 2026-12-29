from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.const import PERCENTAGE
from homeassistant.helpers.entity import EntityCategory
from .const import DOMAIN
from .entity import LumenizeEntity
from .model import LINKS, percent, observed_mode, last_weather, timestamp
from .forecast import build_forecast

async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    specs = [
        ("mode", "Poslední ověřený režim", observed_mode, "mdi:weather-partly-cloudy", None, None),
        ("weather", "Počasí uloženého programu", last_weather, "mdi:weather-sunny", None, None),
        ("phase", "Období uloženého programu", lambda d: d.get("lastPlan", {}).get("phase"), "mdi:leaf", None, None),
        ("brightness", "Poslední odečtený jas", lambda d: percent(d.get("deviceState", {}).get("raw")), "mdi:brightness-6", PERCENTAGE, None),
        ("link", "Bluetooth stav", lambda d: LINKS.get(d.get("linkState"), "Neznámý"), "mdi:bluetooth", None, None),
        ("transfer", "Poslední nahraný den", lambda d: d.get("lastDay") or None, "mdi:calendar-check", None, None),
        ("last_sync", "Poslední ověřený přenos", lambda d: timestamp(d.get("lastSync")), "mdi:clock-check-outline", None, SensorDeviceClass.TIMESTAMP),
        ("last_seen", "Poslední ověření svítidla", lambda d: timestamp(d.get("lastSeen")), "mdi:clock-outline", None, SensorDeviceClass.TIMESTAMP),
        ("last_error", "Poslední chyba", lambda d: (d.get("error") or "Bez hlášené chyby")[:240], "mdi:alert-circle-outline", None, None),
        ("ok24", "Úspěšná ověření za 24 h", lambda d: d.get("outage", {}).get("successful", 0), "mdi:check-circle-outline", None, None),
        ("fail24", "Chyby za 24 h", lambda d: d.get("outage", {}).get("failed", 0), "mdi:alert-outline", None, None),
    ]
    async_add_entities([*(LumenizeSensor(c, *spec) for spec in specs), LumenizeForecast(c)])

class LumenizeSensor(LumenizeEntity, SensorEntity):
    def __init__(self, c, key, name, getter, icon, unit, device_class):
        super().__init__(c, key, name, icon)
        self._getter = getter
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        if key in {"link", "last_sync", "last_seen", "last_error", "ok24", "fail24"}:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return self._getter(self.data)


class LumenizeForecast(LumenizeEntity, SensorEntity):
    """The preview is calculated from stored config; no BLE requests."""
    def __init__(self,c):
        super().__init__(c, "forecast", "Světelný plán", "mdi:chart-line")
    @property
    def native_value(self):
        return self.data.get("date")
    @property
    def extra_state_attributes(self):
        d = self.data
        cfg = d.get("config", {})
        return {"forecast": build_forecast(d), "last_plan": d.get("lastPlan", {}),
                "climate": cfg.get("climate"), "strategy": cfg.get("strategy"),
                "run_time": cfg.get("runTime"), "selected": d.get("selected"),
                "link_state": d.get("linkState"), "paused": d.get("connectionPaused",False),
                "pin_blocked": d.get("pinBlocked",False), "retry_seconds": d.get("manualRetrySeconds",0),
                "busy": d.get("busy",False), "daily_missed": d.get("dailyMissed",False),
                "pending_write": d.get("pendingWrite",False),
                "outage": d.get("outage",{}), "last_seen": d.get("lastSeen"),
                "last_sync": d.get("lastSync"), "last_day": d.get("lastDay")}
