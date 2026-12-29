from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from homeassistant.helpers.entity import EntityCategory
from .const import DOMAIN
from .entity import LumenizeEntity

async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    specs = [
        ("daily", "Denní automatika", lambda d: bool(d.get("armed") and d.get("config", {}).get("auto")), None),
        ("outage", "Výpadek Bluetooth", lambda d: bool(d.get("outage", {}).get("ongoing")), BinarySensorDeviceClass.PROBLEM),
        ("missed", "Zmeškaný denní přenos", lambda d: bool(d.get("dailyMissed")), BinarySensorDeviceClass.PROBLEM),
        ("pin", "PIN odmítnut", lambda d: bool(d.get("pinBlocked")), BinarySensorDeviceClass.PROBLEM),
        ("pending", "Neověřený zápis", lambda d: bool(d.get("pendingWrite")), BinarySensorDeviceClass.PROBLEM),
        ("busy", "Probíhá operace", lambda d: bool(d.get("busy")), None),
    ]
    async_add_entities(LumenizeBinary(c, *s) for s in specs)

class LumenizeBinary(LumenizeEntity, BinarySensorEntity):
    def __init__(self, c, key, name, getter, device_class):
        super().__init__(c, key, name)
        self._getter = getter
        self._attr_device_class = device_class
        if key != "daily":
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self):
        return self._getter(self.data)
