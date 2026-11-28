"""ETo FAO-56 Пенман–Монтейт для площадки «Шелек — Майское» (центр виноградника 43.5607, 78.2980).

Исходные данные (Open-Meteo Historical Weather API, 1995–2024, сутки):
  era5land_shelek.json — ERA5-Land (0,1°): Tmax, Tmin, Tdew, RHmin;
  era5_shelek.json     — ERA5 (0,25°, узел 43.50/78.25): суммарная КВ радиация Rs (МДж/м²), ветер 10 м (км/ч), осадки, ET0 Open-Meteo (для сверки).
ETo считается по сут. уравнению FAO-56 (eq. 6): Rso — eq. 37, Rnl — eq. 39, альбедо 0,23, ea = e°(Tdew) (eq. 48), u2 = u10·4,87/ln(67,8·10−5,42) (eq. 47).
Результат: месячные нормы (средние 1995–2024), значения 2015–2024 и 85-я перцентиль месячных сумм; JSON → eto_shelek_out.json
"""
import datetime as dt
import json
import math
from collections import defaultdict
from pathlib import Path

H = Path(__file__).resolve().parent
L = json.load(open(H / "era5land_shelek.json"))["daily"]
E = json.load(open(H / "era5_shelek.json"))["daily"]
assert L["time"] == E["time"]
LAT = math.radians(43.5607)
Z = 672.0
P = 101.3 * ((293 - 0.0065 * Z) / 293) ** 5.26          # eq. 7
GAM = 0.000665 * P                                       # eq. 8


def es(t):
    return 0.6108 * math.exp(17.27 * t / (t + 237.3))


def eto_day(date, tx, tn, td, rs, u10_kmh):
    t = (tx + tn) / 2
    ea = es(td)
    esv = (es(tx) + es(tn)) / 2
    d = 4098 * es(t) / (t + 237.3) ** 2
    J = date.timetuple().tm_yday
    dr = 1 + 0.033 * math.cos(2 * math.pi * J / 365)
    dec = 0.409 * math.sin(2 * math.pi * J / 365 - 1.39)
    ws = math.acos(-math.tan(LAT) * math.tan(dec))
    ra = 24 * 60 / math.pi * 0.0820 * dr * (ws * math.sin(LAT) * math.sin(dec) + math.cos(LAT) * math.cos(dec) * math.sin(ws))
    rso = (0.75 + 2e-5 * Z) * ra
    rns = 0.77 * rs
    rnl = 4.903e-9 * ((tx + 273.16) ** 4 + (tn + 273.16) ** 4) / 2 * (0.34 - 0.14 * math.sqrt(ea)) * (1.35 * min(rs / rso, 1.0) - 0.35)
    rn = rns - rnl
    u2 = u10_kmh / 3.6 * 4.87 / math.log(67.8 * 10 - 5.42)
    return (0.408 * d * rn + GAM * 900 / (t + 273) * u2 * (esv - ea)) / (d + GAM * (1 + 0.34 * u2)), u2, ea, es(tx)


mon = defaultdict(lambda: defaultdict(float))       # (y, m) -> sums
cnt = defaultdict(int)
for i, ts in enumerate(L["time"]):
    date = dt.date.fromisoformat(ts)
    e, u2, ea, esx = eto_day(date, L["temperature_2m_max"][i], L["temperature_2m_min"][i], L["dew_point_2m_mean"][i],
                             E["shortwave_radiation_sum"][i], E["wind_speed_10m_mean"][i])
    k = (date.year, date.month)
    m = mon[k]
    m["eto"] += e
    m["eto_om"] += E["et0_fao_evapotranspiration"][i]
    m["p"] += E["precipitation_sum"][i]
    m["tx"] += L["temperature_2m_max"][i]
    m["tn"] += L["temperature_2m_min"][i]
    m["t"] += L["temperature_2m_mean"][i]
    m["tx_e5"] += E["temperature_2m_max"][i]
    m["u2"] += u2
    m["rs"] += E["shortwave_radiation_sum"][i]
    m["rhmin"] += L["relative_humidity_2m_min"][i]
    cnt[k] += 1

YEARS = range(1995, 2025)
out = {"months": {}, "meta": {"period": "1995–2024", "lat": 43.5607, "lon": 78.2980, "z": Z}}
print("мес | Tmax Tmin Tср (ERA5-Land) | Tmax ERA5 | u2 м/с | Rs МДж | RHmin % | ETo мм/мес (ср) | мм/сут | ETo 2015–24 | ETo p85 | ETo Open-Meteo ERA5 | P мм")
for mth in range(1, 13):
    ks = [(y, mth) for y in YEARS]
    avg = lambda f: sum(mon[k][f] / cnt[k] for k in ks) / len(ks)
    tot = lambda f, yy=YEARS: sum(mon[(y, mth)][f] for y in yy) / len(list(yy))
    vals = sorted(mon[k]["eto"] for k in ks)
    p85 = vals[int(round(0.85 * (len(vals) - 1)))]
    nd = cnt[(2001, mth)]
    rec = dict(tx=avg("tx"), tn=avg("tn"), t=avg("t"), tx_era5=avg("tx_e5"), u2=avg("u2"), rs=avg("rs"), rhmin=avg("rhmin"),
               eto=tot("eto"), eto_d=tot("eto") / nd, eto_1524=tot("eto", range(2015, 2025)), eto_p85=p85,
               eto_p85_d=p85 / nd, eto_om=tot("eto_om"), p=tot("p"), days=nd)
    out["months"][mth] = rec
    print(f"{mth:>3} | {rec['tx']:.1f} {rec['tn']:.1f} {rec['t']:.1f} | {rec['tx_era5']:.1f} | {rec['u2']:.2f} | {rec['rs']:.1f} | {rec['rhmin']:.0f} | "
          f"{rec['eto']:.0f} | {rec['eto_d']:.2f} | {rec['eto_1524']:.0f} | {p85:.0f} | {rec['eto_om']:.0f} | {rec['p']:.0f}")
# пиковая декада июля: максимум 10-дневного скользящего среднего ETo по годам (среднее и p85)
json.dump(out, open(H / "eto_shelek_out.json", "w"), ensure_ascii=False, indent=1)
print("год ETo", round(sum(v["eto"] for v in out["months"].values())), "P", round(sum(v["p"] for v in out["months"].values())))
