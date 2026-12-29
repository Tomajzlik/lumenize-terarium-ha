from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.const import PERCENTAGE
from homeassistant.helpers.entity import EntityCategory
from .const import DOMAIN
from .entity import LumenizeEntity
from .model import LINKS, percent, observed_mode, last_weather, timestamp
from .forecast import build_forecast

def monitor_latest(d):
    return (d.get("brightnessMonitor") or {}).get("latest") or {}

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
        ("monitor_raw", "Kontrola jasu – hlášená hodnota raw", lambda d: monitor_latest(d).get("raw"), "mdi:brightness-6", None, None),
        ("monitor_expected", "Kontrola jasu – očekávaná hodnota raw", lambda d: monitor_latest(d).get("expectedRaw"), "mdi:chart-line", None, None),
        ("monitor_delta", "Kontrola jasu – odchylka raw", lambda d: monitor_latest(d).get("deltaRaw"), "mdi:compare", None, None),
    ]
    async_add_entities([*(LumenizeSensor(c, *spec) for spec in specs), LumenizeForecast(c), LumenizeBrightnessMonitor(c)])

class LumenizeSensor(LumenizeEntity, SensorEntity):
    def __init__(self, c, key, name, getter, icon, unit, device_class):
        super().__init__(c, key, name, icon)
        self._getter = getter
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        if key in {"link", "last_sync", "last_seen", "last_error", "ok24", "fail24", "monitor_raw", "monitor_expected", "monitor_delta"}:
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


class LumenizeBrightnessMonitor(LumenizeEntity, SensorEntity):
    """Read-only evidence from the tablet, not an alarm or physical measurement."""
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, c):
        super().__init__(c, "brightness_monitor", "Kontrola průběhu jasu", "mdi:chart-timeline-variant")

    @property
    def native_value(self):
        return "Sběr dat – neověřeno" if isinstance(self.data.get("brightnessMonitor"), dict) else "Vyžaduje aplikaci 1.11"

    @property
    def extra_state_attributes(self):
        m = self.data.get("brightnessMonitor")
        if not isinstance(m, dict):
            return {"validated": False, "status": "unsupported"}
        # A regular 30-min heartbeat generates <= 50 samples/day. Keep the
        # attribute payload bounded; the full seven-day record remains in APK.
        rows = m.get("samplesToday") or []
        keys = ("minute", "reportedPct", "raw", "expectedRaw", "deltaRaw", "planPct", "candidate", "planSync", "date", "time")
        return {"validated": False, "status": "collecting", "date": m.get("date"),
                "count": m.get("count", 0), "latest": m.get("latest"),
                "days": (m.get("days") or [])[-7:],
                "samples_today": [{k: r.get(k) for k in keys} for r in rows[-64:] if isinstance(r, dict)]}
