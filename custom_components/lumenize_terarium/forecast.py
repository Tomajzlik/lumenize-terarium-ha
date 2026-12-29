"""A read-only seven-day preview using the tablet's deterministic 1.9 algorithm.
The last verified lamp program always comes from the actual tablet API.
"""
from datetime import date, timedelta
from math import floor
from .model import WEATHER, SEASONS

def rnd(seed):
    h = 2166136261
    for ch in seed:
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    while True:
        h = (h * 1664525 + 1013904223) & 0xFFFFFFFF
        yield h / 4294967296

def rounded(x):
    return floor(x + .5)

def clip(x):
    return min(1, max(0, x))

def interpolate(points, t):
    for i, b in enumerate(points):
        if t <= b["t"]:
            if i == 0: return b["v"]
            a = points[i-1]
            return a["v"] + (b["v"]-a["v"])*(t-a["t"])/(b["t"]-a["t"])
    return points[-1]["v"]

def bounds(points):
    seen = [i for i, q in enumerate(points) if q["v"] > 0]
    return (points[max(0, seen[0]-1)]["t"], points[min(len(points)-1, seen[-1]+1)]["t"]) if seen else (0,0)

def choose(weights, q):
    n = q * sum(weights)
    for i,w in enumerate(weights):
        if i == len(weights)-1 or n < w: return i
        n -= w
    return 0

def month_add(y,m,n):
    total = y*12 + m-1 + n
    return date(total//12,total%12+1,1)

def wetness(config,d):
    if config.get("tropicalPreset") == "humid": return 1000
    start, months, transition = config.get("rainStart",5),config.get("rainMonths",6),config.get("transitionDays",21)
    best = 0
    for year in range(d.year-1,d.year+2):
        a,b = date(year,start,1),month_add(year,start,months)
        best = max(best,clip(min(((d-a).days+transition)/(2*transition),((b-d).days+transition)/(2*transition))))
    return rounded(best*1000)

def forecast_day(c,d):
    key = d.isoformat();cap = int(c["max"]);salt=c.get("salts",{}).get(key,0)
    strategy=c.get("strategy","weather")
    phase=None;w=0
    if strategy=="weather" and c.get("climate")=="tropical":
        wet=wetness(c,d);dry=c.get("dryWeights",[40,35,15,8,2]);rain=c.get("wetWeights",[10,20,30,30,10])
        weights=[a*(1000-wet)+b*wet for a,b in zip(dry,rain)]
        r=rnd(f"tropical:{key}:{salt}");gate=next(r);q=next(r)
        if salt==0 and gate<c.get("tropicalPersistence",65)/100:
            q=next(rnd(f"tropical-spell:{(d-date(1970,1,1)).days//3}"))
        w=c.get("overrides",{}).get(key,choose(weights,q))
        phase="Období dešťů" if wet>=900 else "Období sucha" if wet<=100 else "Přechodné období"
        start=c.get("tropicalSunrise",420);length=c.get("tropicalDayMinutes",720);end=start+length
        temp=[(0,0),(start,0),(start+60,rounded(cap*.2)),(start+120,rounded(cap*.6)),(start+180,cap),(end-180,cap),(end-120,rounded(cap*.6)),(end-60,rounded(cap*.2)),(end,0),(1439,0)]
        base=[{"t":t,"v":v} for t,v in temp];points=base
        if w:
            r=rnd(f"tropical-curve:{key}:{salt}")
            center=start+rounded(length*(.55+.18*next(r)));span=rounded(length*(.20+.10*next(r)))
            hi=[0,.94,.76,.76,.72][w];lo=[0,.60,.48,.25,.16][w]
            times={p["t"] for p in base}|set(range(start+60,end,60))|{t for t in (center-span,center,center+span) if start<t<end}
            points=[]
            for t in sorted(times):
                x=clip(abs(t-center)/span);smooth=x*x*(3-2*x);f=lo+(hi-lo)*smooth
                points.append({"t":t,"v":min(cap,rounded(interpolate(base,t)*f))})
        climate="tropical"
    else:
        idx=c.get("season",-1)
        if idx<0:idx=0 if 3<=d.month<=5 else 1 if 6<=d.month<=8 else 2 if 9<=d.month<=11 else 3
        phase=SEASONS[idx];climate="temperate";wet=-1
        src=c["profiles"][idx]["points"];peak=max((x["v"] for x in src),default=0)
        base=[{"t":p["t"],"v":rounded(p["v"]*cap/peak) if peak else 0} for p in src]
        points=base
        if strategy=="weather":
            r=rnd(f"{key}:{salt}:{idx}");w=c.get("overrides",{}).get(key,choose(c["weights"][idx],next(r)))
            if w:
                factor=[0,.83,.66,.43,.34][w];times={p["t"] for p in base};start,end=bounds(base)
                for t in range(start+45,end,75):
                    if len(times)>=48:break
                    times.add(t)
                points=[]
                for t in sorted(times):
                    f=min(.95,max(.5,factor+(next(r)-.5)*.49)) if w==1 else max(.2,factor+(next(r)-.5)*.2)
                    points.append({"t":t,"v":min(cap,rounded(interpolate(base,t)*f))})
    return {"date":key,"kind":strategy,"climate":climate,"phase":phase,"weather":w,"wetness":wet,
            "points":points,"base":base,"peak":max((q["v"] for q in points),default=0),"title":WEATHER[w] if strategy=="weather" else phase}

def build_forecast(data):
    try:
        start=date.fromisoformat(data["date"])
        return [forecast_day(data["config"],start+timedelta(days=i)) for i in range(7)]
    except (KeyError,ValueError,TypeError,IndexError,ZeroDivisionError):
        return []
