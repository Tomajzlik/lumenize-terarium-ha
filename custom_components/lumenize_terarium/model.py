"""Interpret the cached state; planned brightness is not a physical measurement."""
from datetime import datetime
from math import floor

RAW = (0,45,46,46,47,47,48,48,49,49,50,51,51,52,52,53,53,54,54,55,56,56,57,57,58,58,59,59,60,60,61,62,62,63,63,64,64,65,65,66,67,67,68,68,69,69,70,70,71,71,72,73,73,74,74,75,75,76,76,77,78,78,79,79,80,80,81,81,82,82,83,84,84,85,85,86,86,87,87,88,89,89,90,90,91,91,92,92,93,93,94,95,95,96,96,97,97,98,98,99,100)
WEATHER = ("Slunečno", "Polojasno", "Zataženo", "Deštivo", "Bouřka")
SEASONS = ("Jaro", "Léto", "Podzim", "Zima")
MODES = ("Podle počasí", "Roční období", *(f"{s} – ruční cyklus" for s in SEASONS))
LINKS = {"idle": "Úsporný režim", "connected": "Připojeno", "connecting": "Připojování",
         "scanning": "BLE diagnostika", "outage": "Výpadek", "paused": "Pozastaveno",
         "pin": "PIN odmítnut", "unknown": "Neověřeno"}


def percent(raw):
    if not isinstance(raw, int) or raw < 0 or raw > 100 or 0 < raw < 45:
        return None
    if raw == 0:
        return 0
    return min(range(1, len(RAW)), key=lambda i: abs(RAW[i] - raw))


def observed_mode(data):
    st = data.get("deviceState")
    if not st:
        return None
    if not st.get("auto"):
        return "Ruční jas"
    mode = st.get("mode")
    if mode == 6:
        return {"weather": MODES[0], "season": MODES[1]}.get(data.get("lastPlan", {}).get("kind"), "Uložená automatika")
    if isinstance(mode, int) and 2 <= mode <= 5:
        return MODES[mode]
    if mode in (0, 1):
        return f"Vestavěný cyklus {mode + 1}"
    return None


def last_weather(data):
    plan = data.get("lastPlan", {})
    w = plan.get("weather")
    return WEATHER[w] if plan.get("kind") == "weather" and isinstance(w, int) and 0 <= w < len(WEATHER) else None


def timestamp(text):
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def mode_command(option):
    if option == MODES[0]:
        return {"kind": "weather"}
    if option == MODES[1]:
        return {"kind": "season"}
    if option in MODES[2:]:
        return {"kind": "profile", "profile": MODES.index(option) - 2}
    raise ValueError("Neznámý režim")


def current_brightness(data):
    """Use the verified active program, not the forecast or the raw AUTO byte.

    The tablet supplies the current minute and the new API calculation. A
    legacy API-2 tablet can be evaluated from the same explicit snapshot.
    """
    unknown = {"source": "unknown", "percent": None, "measured": False, "minute": data.get("minute")}
    if data.get("pendingWrite") or data.get("writing") or data.get("selfRunning"):
        return unknown
    st = data.get("deviceState")
    minute = data.get("minute")
    if not isinstance(st, dict) or type(minute) is not int or not 0 <= minute < 1440:
        return unknown
    if "currentBrightness" in data:
        v = data["currentBrightness"]
        if not isinstance(v, dict) or v.get("minute") != minute or v.get("measured") is not False:
            return unknown
        source, value = v.get("source"), v.get("percent")
        if type(value) is not int or not 0 <= value <= 100:
            return unknown
        if source == "manual" and st.get("auto") is False:
            return dict(unknown, source=source, percent=value)
        if source == "program" and st.get("auto") is True and v.get("planSync") == data.get("lastSync") and data.get("lastSync"):
            return dict(unknown, source=source, percent=value, planDate=v.get("planDate"), planSync=v.get("planSync"))
        return unknown
    if st.get("auto") is False:
        value = percent(st.get("raw"))
        return dict(unknown, source="manual", percent=value) if value is not None else unknown
    if st.get("auto") is not True:
        return unknown
    plan = data.get("lastPlan") or {}
    mode = st.get("mode")
    kind = plan.get("kind")
    if not data.get("lastSync") or mode != plan.get("mode"):
        return unknown
    if not (mode == 6 and kind in ("weather", "season") or mode in (2, 3, 4, 5) and kind == "profile"):
        return unknown
    points = plan.get("points")
    if not isinstance(points, list) or not points:
        return unknown
    prev = -1
    for p in points:
        if not isinstance(p, dict) or type(p.get("t")) is not int or type(p.get("v")) is not int:
            return unknown
        t, v = p["t"], p["v"]
        if not prev < t < 1440 or not 0 <= v <= 100:
            return unknown
        prev = t
    raw_value = points[0]["v"]
    if minute > points[0]["t"]:
        for a, b in zip(points, points[1:]):
            if minute <= b["t"]:
                raw_value = a["v"] + (b["v"] - a["v"]) * (minute - a["t"]) / (b["t"] - a["t"])
                break
        else:
            raw_value = points[-1]["v"]
    return dict(unknown, source="program", percent=floor(raw_value + .5),
                planDate=plan.get("date"), planSync=data.get("lastSync"))
