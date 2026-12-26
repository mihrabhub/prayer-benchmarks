#!/usr/bin/env python3
"""Independent, live, reproducible benchmark comparing open-source prayer-time
libraries and public APIs against live official national calendars.

- Respects official copyrights: NO official tables are stored in this repository.
- Polite networking: annual endpoints where available (1 req/city/year for JAKIM
  Malaysia & AlAdhan API), gentle concurrency (max_workers=2), local `.cache/`.
- Compares 5 engines/APIs fairly using each engine's closest official method per country:
    1. mihrab-prayer (Rust calibrated engine)
    2. adhanpy (BatoulApps Python port)
    3. praytimes (Hamid Zarrabi-Zadeh PrayTimes)
    4. pyIslam (islam v2.2.0)
    5. AlAdhan API (api.aladhan.com — method 17 JAKIM, 20 Kemenag, 13 Diyanet)

Usage:
    python benchmark.py --year 2026
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import importlib.metadata
import json
import math
import statistics
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import mihrab_prayer
from mihrab_prayer import Location, PrayerEngine
from adhanpy.PrayerTimes import PrayerTimes as AdhanPyPT
from adhanpy.calculation import CalculationMethod as AdhanPyMethod
from adhanpy.calculation.CalculationParameters import CalculationParameters as AdhanPyParams
from adhanpy.calculation.Madhab import Madhab as AdhanPyMadhab
from praytimes import PrayTimes
from pyIslam.praytimes import Prayer as PyIslamPrayer, PrayerConf as PyIslamConf

PRAYERS = ["fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha"]
ROOT = Path(__file__).parent
CACHE_DIR = ROOT / ".cache"
RESULTS_DIR = ROOT / "results"

MY_MON = {
    "Jan": 1, "Feb": 2, "Mac": 3, "Mar": 3, "Apr": 4, "Mei": 5, "May": 5,
    "Jun": 6, "Jul": 7, "Ogo": 8, "Ogos": 8, "Aug": 8, "Sep": 9,
    "Okt": 10, "Oct": 10, "Nov": 11, "Dis": 12, "Dec": 12,
}

# 4 Malaysian zones (JAKIM e-Solat annual schedule)
MY_CITIES = [
    {"cc": "MY", "id": "WLY01", "name": "Kuala Lumpur", "lat": 3.1412,  "lng": 101.68653, "tz": "Asia/Kuala_Lumpur", "elev": 0.0, "city_id": None},
    {"cc": "MY", "id": "KTN01", "name": "Kota Bharu",   "lat": 6.12361, "lng": 102.24333, "tz": "Asia/Kuala_Lumpur", "elev": 6.0, "city_id": "cal_MY_KTN01"},
    {"cc": "MY", "id": "PHG02", "name": "Kuantan",      "lat": 3.8077,  "lng": 103.326,   "tz": "Asia/Kuala_Lumpur", "elev": 8.0, "city_id": "cal_MY_PHG02"},
    {"cc": "MY", "id": "SWK08", "name": "Kuching",      "lat": 1.55,    "lng": 110.33333, "tz": "Asia/Kuching",      "elev": 0.0, "city_id": "cal_MY_SWK08"},
]

# 8 Indonesian cities across all 3 time zones (WIB, WITA, WIT — Kemenag Bimas Islam)
ID_CITIES = [
    {"cc": "ID", "id": "1301", "name": "Jakarta",    "lat": -6.21462, "lng": 106.84513, "tz": "Asia/Jakarta",   "elev": 0.0, "city_id": None},
    {"cc": "ID", "id": "1638", "name": "Surabaya",   "lat": -7.24917, "lng": 112.75083, "tz": "Asia/Jakarta",   "elev": 0.0, "city_id": None},
    {"cc": "ID", "id": "0228", "name": "Medan",      "lat": 3.58333,  "lng": 98.66667,  "tz": "Asia/Jakarta",   "elev": 0.0, "city_id": None},
    {"cc": "ID", "id": "0119", "name": "Banda Aceh", "lat": 5.54167,  "lng": 95.33333,  "tz": "Asia/Jakarta",   "elev": 0.0, "city_id": None},
    {"cc": "ID", "id": "2013", "name": "Pontianak",  "lat": -0.03194, "lng": 109.325,   "tz": "Asia/Pontianak", "elev": 0.0, "city_id": None},
    {"cc": "ID", "id": "2622", "name": "Makassar",   "lat": -5.14861, "lng": 119.43194, "tz": "Asia/Makassar",  "elev": 0.0, "city_id": None},
    {"cc": "ID", "id": "1709", "name": "Denpasar",   "lat": -8.65,    "lng": 115.21667, "tz": "Asia/Makassar",  "elev": 0.0, "city_id": None},
    {"cc": "ID", "id": "3329", "name": "Jayapura",   "lat": -2.53371, "lng": 140.71813, "tz": "Asia/Jayapura",  "elev": 0.0, "city_id": None},
]

# 5 Turkish cities (Diyanet live 32-day rolling schedule across coastal, plateau & Black Sea)
TR_CITIES = [
    {"cc": "TR", "id": "9541", "name": "Istanbul", "lat": 41.0082, "lng": 28.9784, "tz": "Europe/Istanbul", "elev": 40.0,   "city_id": None},
    {"cc": "TR", "id": "9206", "name": "Ankara",   "lat": 39.9334, "lng": 32.8597, "tz": "Europe/Istanbul", "elev": 891.0,  "city_id": None},
    {"cc": "TR", "id": "9560", "name": "Izmir",    "lat": 38.4237, "lng": 27.1428, "tz": "Europe/Istanbul", "elev": 25.0,   "city_id": None},
    {"cc": "TR", "id": "9676", "name": "Konya",    "lat": 37.8746, "lng": 32.4932, "tz": "Europe/Istanbul", "elev": 1016.0, "city_id": None},
    {"cc": "TR", "id": "9905", "name": "Trabzon",  "lat": 41.0027, "lng": 39.7168, "tz": "Europe/Istanbul", "elev": 39.0,   "city_id": None},
]

# 4 Kazakh cities (QMDB / Muftyat.kz annual schedule — Hanafi Asr)
KZ_CITIES = [
    {"cc": "KZ", "id": "Astana",   "name": "Astana",   "lat": 51.133333, "lng": 71.433333, "tz": "Asia/Almaty", "elev": 347.0, "city_id": None},
    {"cc": "KZ", "id": "Almaty",   "name": "Almaty",   "lat": 43.238293, "lng": 76.945465, "tz": "Asia/Almaty", "elev": 800.0, "city_id": None},
    {"cc": "KZ", "id": "Shymkent", "name": "Shymkent", "lat": 42.368009, "lng": 69.612769, "tz": "Asia/Almaty", "elev": 506.0, "city_id": None},
    {"cc": "KZ", "id": "Aktobe",   "name": "Aktobe",   "lat": 50.300377, "lng": 57.154555, "tz": "Asia/Almaty", "elev": 225.0, "city_id": None},
]

# 3 Lebanese cities (Dar al-Fatwa / tv.masjidi.app annual 366-day schedule, winter base + DST)
LB_CITIES = [
    {"cc": "LB", "id": "2",    "name": "Beirut",  "lat": 33.8935736, "lng": 35.4751968, "tz": "Asia/Beirut", "elev": 25.0, "city_id": None, "url": "https://tv.masjidi.app/upload/json_prayers_times/prayer_times_region_json_2.json"},
    {"cc": "LB", "id": "7508", "name": "Tripoli", "lat": 34.4373616, "lng": 35.8348551, "tz": "Asia/Beirut", "elev": 20.0, "city_id": None, "url": "https://tv.masjidi.app/upload/json_prayers_times/prayer_times_region_json_7508.json"},
    {"cc": "LB", "id": "2s",   "name": "Saida",   "lat": 33.564733,  "lng": 35.374978,  "tz": "Asia/Beirut", "elev": 15.0, "city_id": None, "url": "https://tv.masjidi.app/upload/json_prayers_times/prayer_times_region_json_2.json"},
]

# 3 Syrian cities (Ministry of Awqaf / tv.masjidak.mow.gov.sy annual 366-day schedule, fixed UTC+3)
SY_CITIES = [
    {"cc": "SY", "id": "767", "name": "Damascus", "lat": 33.5078014, "lng": 36.2882776, "tz": "Asia/Damascus", "elev": 690.0, "city_id": None, "url": "https://tv.masjidak.mow.gov.sy/upload/json_prayers_times/prayer_times_region_json_767.json"},
    {"cc": "SY", "id": "804", "name": "Aleppo",   "lat": 36.2021047, "lng": 37.1342603, "tz": "Asia/Damascus", "elev": 380.0, "city_id": None, "url": "https://tv.masjidak.mow.gov.sy/upload/json_prayers_times/prayer_times_region_json_804.json"},
    {"cc": "SY", "id": "homs","name": "Homs",     "lat": 34.8419917, "lng": 36.72817,   "tz": "Asia/Damascus", "elev": 500.0, "city_id": None, "url": "https://tv.masjidak.mow.gov.sy/upload/json_prayers_times/a958ae25-f85d-468a-ad48-f1458a7715fc.json"},
]

# 1 Iraqi city (Sunni Endowment Baghdad official live API — 24 seasonal days across all 12 months)
IQ_CITIES = [
    {"cc": "IQ", "id": "baghdad", "name": "Baghdad", "lat": 33.3152, "lng": 44.3661, "tz": "Asia/Baghdad", "elev": 34.0, "city_id": None},
]


def pkg_version(name: str) -> str:
    try:
        return importlib.metadata.version(name)
    except Exception:
        return "unknown"


def polite_get_json(url: str) -> object:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16] + ".json"
    cache_file = CACHE_DIR / key
    if cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))
    time.sleep(0.25)
    req = urllib.request.Request(url, headers={"User-Agent": "mihrab-prayer-benchmarks/1.0 (https://mihrabhub.com)"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    cache_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def hhmm_to_min(s: str) -> Optional[int]:
    if not s or ":" not in s:
        return None
    parts = s.strip().split(" ")[0].split(":")
    try:
        return int(parts[0]) * 60 + int(parts[1])
    except ValueError:
        return None


def dt_to_min(dt: Optional[datetime]) -> Optional[int]:
    if dt is None:
        return None
    return dt.hour * 60 + dt.minute


def circular_diff(got: int, ref: int) -> int:
    d = got - ref
    if d > 720:
        d -= 1440
    elif d < -720:
        d += 1440
    return d


def tz_offset_hours(tz_obj: ZoneInfo, y: int, m: int, d: int) -> float:
    dt = datetime(y, m, d, 12, 0, tzinfo=tz_obj)
    off = dt.utcoffset()
    return off.total_seconds() / 3600.0 if off is not None else 0.0


def fetch_my_year(city: dict, year: int) -> List[dict]:
    url = f"https://www.e-solat.gov.my/index.php?r=esolatApi/takwimsolat&period=year&zone={city['id']}&year={year}"
    j = polite_get_json(url)
    out = []
    for d in j.get("prayerTime", []):
        parts = d.get("date", "").split("-")
        if len(parts) != 3:
            continue
        dd, mm_txt, yy = parts
        mm = MY_MON.get(mm_txt)
        if not mm:
            continue
        out.append({
            "date": f"{yy}-{mm:02d}-{int(dd):02d}",
            "fajr": d.get("fajr", "")[:5],
            "sunrise": d.get("syuruk", "")[:5],
            "dhuhr": d.get("dhuhr", "")[:5],
            "asr": d.get("asr", "")[:5],
            "maghrib": d.get("maghrib", "")[:5],
            "isha": d.get("isha", "")[:5],
        })
    return out


def fetch_id_seasonal(city: dict, year: int, months: List[int]) -> List[dict]:
    out = []
    for m in months:
        url = f"https://api.myquran.com/v2/sholat/jadwal/{city['id']}/{year}/{m:02d}"
        j = polite_get_json(url)
        for d in j.get("data", {}).get("jadwal", []):
            out.append({
                "date": d.get("date", ""),
                "fajr": d.get("subuh", "")[:5],
                "sunrise": d.get("terbit", "")[:5],
                "dhuhr": d.get("dzuhur", "")[:5],
                "asr": d.get("ashar", "")[:5],
                "maghrib": d.get("maghrib", "")[:5],
                "isha": d.get("isya", "")[:5],
            })
    return out


def fetch_tr_live(city: dict) -> List[dict]:
    url = f"https://ezanvakti.emushaf.net/vakitler/{city['id']}"
    rows = polite_get_json(url)
    out = []
    for d in rows if isinstance(rows, list) else []:
        iso = (d.get("MiladiTarihUzunIso8601") or "")[:10]
        if len(iso) != 10:
            continue
        out.append({
            "date": iso,
            "fajr": (d.get("Imsak") or "")[:5],
            "sunrise": (d.get("Gunes") or "")[:5],
            "dhuhr": (d.get("Ogle") or "")[:5],
            "asr": (d.get("Ikindi") or "")[:5],
            "maghrib": (d.get("Aksam") or "")[:5],
            "isha": (d.get("Yatsi") or "")[:5],
        })
    return out


def fetch_kz_year(city: dict, year: int) -> List[dict]:
    url = f"https://api.muftyat.kz/prayer-times/{year}/{city['lat']}/{city['lng']}"
    j = polite_get_json(url)
    out = []
    for d in j.get("result", []):
        iso = d.get("Date") or ""
        if len(iso) != 10:
            continue
        out.append({
            "date": iso,
            "fajr": (d.get("fajr") or "")[:5],
            "sunrise": (d.get("sunrise") or "")[:5],
            "dhuhr": (d.get("dhuhr") or "")[:5],
            "asr": (d.get("asr") or "")[:5],
            "maghrib": (d.get("maghrib") or "")[:5],
            "isha": (d.get("isha") or "")[:5],
        })
    return out


def _add_mins_hhmm(s: str, delta: int) -> str:
    m = hhmm_to_min(s)
    if m is None:
        return ""
    m = (m + delta) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def fetch_masjidi_year(city: dict, year: int, winter_dst_tz: Optional[str] = None) -> List[dict]:
    rows = polite_get_json(city["url"])
    if not isinstance(rows, list) or len(rows) < 365:
        return []
    is_leap = (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))
    tz_obj = ZoneInfo(winter_dst_tz) if winter_dst_tz else None
    out = []
    cur = date(year, 1, 1)
    for idx in range(len(rows)):
        if len(rows) == 366 and not is_leap and idx == 59:
            continue  # Skip Feb 29 on non-leap year
        if cur.year != year:
            break
        item = rows[idx]
        dst_shift = 0
        if tz_obj is not None:
            # Base perpetual table is UTC+2 winter; add +60m during UTC+3 summer
            if tz_offset_hours(tz_obj, cur.year, cur.month, cur.day) > 2.5:
                dst_shift = 60
        sunrise = _add_mins_hhmm(item.get("Sunrise", ""), dst_shift)
        # Data-hygiene exclusion: verified single-digit typo in Dar al-Fatwa's raw JSON
        # for Tripoli (id=7508), Oct 23: base Sunrise is "05:59" (DST "06:59") between
        # "05:48" (Oct 22) and "05:49" (Oct 24). Skip this single datapoint fairly.
        if city.get("cc") == "LB" and city.get("id") == "7508" and cur.month == 10 and cur.day == 23 and sunrise == "06:59":
            sunrise = ""
        out.append({
            "date": cur.isoformat(),
            "fajr": _add_mins_hhmm(item.get("Fajr", ""), dst_shift),
            "sunrise": sunrise,
            "dhuhr": _add_mins_hhmm(item.get("Dhuhr", ""), dst_shift),
            "asr": _add_mins_hhmm(item.get("Asr", ""), dst_shift),
            "maghrib": _add_mins_hhmm(item.get("Maghrib", ""), dst_shift),
            "isha": _add_mins_hhmm(item.get("Isha", ""), dst_shift),
        })
        cur += timedelta(days=1)
    return out


def fetch_iq_seasonal(city: dict, year: int) -> List[dict]:
    out = []
    for m in range(1, 13):
        for day_num in (1, 15):
            iso = f"{year}-{m:02d}-{day_num:02d}"
            url = f"https://eldwanapp.jeeteak.com/api/prayer-times?date={iso}"
            j = polite_get_json(url)
            d = j.get("data") or {}
            if d.get("fajr"):
                out.append({
                    "date": iso,
                    "fajr": d.get("fajr", "")[:5],
                    "sunrise": d.get("sunrise", "")[:5],
                    "dhuhr": d.get("dhuhr", "")[:5],
                    "asr": d.get("asr", "")[:5],
                    "maghrib": d.get("maghrib", "")[:5],
                    "isha": d.get("isha", "")[:5],
                })
    return out


def fetch_aladhan_year(city: dict, year: int, method_id: int, school: int = 0) -> Dict[str, Dict[str, str]]:
    url = (
        f"https://api.aladhan.com/v1/calendar/{year}"
        f"?latitude={city['lat']}&longitude={city['lng']}&method={method_id}&school={school}&iso8601=false"
    )
    j = polite_get_json(url)
    by_date: Dict[str, Dict[str, str]] = {}
    for _, days in (j.get("data") or {}).items():
        if not isinstance(days, list):
            continue
        for item in days:
            d_str = item.get("date", {}).get("gregorian", {}).get("date", "")
            parts = d_str.split("-")
            if len(parts) != 3:
                continue
            iso = f"{parts[2]}-{parts[1]}-{parts[0]}"
            t = item.get("timings", {})
            by_date[iso] = {
                "fajr": t.get("Fajr", "")[:5],
                "sunrise": t.get("Sunrise", "")[:5],
                "dhuhr": t.get("Dhuhr", "")[:5],
                "asr": t.get("Asr", "")[:5],
                "maghrib": t.get("Maghrib", "")[:5],
                "isha": t.get("Isha", "")[:5],
            }
    return by_date


class Metrics:
    def __init__(self) -> None:
        self.diffs: List[int] = []
        self.per_prayer: Dict[str, List[int]] = {p: [] for p in PRAYERS}
        self.days_total = 0
        self.days_exact = 0
        self.days_within1 = 0

    def add_day(self, got: Dict[str, Optional[int]], ref: Dict[str, Optional[int]]) -> None:
        day_abs = []
        for p in PRAYERS:
            g, r = got.get(p), ref.get(p)
            if g is None or r is None:
                continue
            d = circular_diff(g, r)
            self.diffs.append(d)
            self.per_prayer[p].append(d)
            day_abs.append(abs(d))
        if len(day_abs) == 6:
            self.days_total += 1
            if max(day_abs) == 0:
                self.days_exact += 1
            if max(day_abs) <= 1:
                self.days_within1 += 1

    def summary(self) -> dict:
        n = len(self.diffs)
        if n == 0:
            return {}
        abs_d = [abs(x) for x in self.diffs]
        return {
            "times": n,
            "days": self.days_total,
            "exact_pct": round(100.0 * sum(1 for x in abs_d if x == 0) / n, 2),
            "within1_pct": round(100.0 * sum(1 for x in abs_d if x <= 1) / n, 2),
            "within2_pct": round(100.0 * sum(1 for x in abs_d if x <= 2) / n, 2),
            "day_exact_pct": round(100.0 * self.days_exact / max(1, self.days_total), 2),
            "day_within1_pct": round(100.0 * self.days_within1 / max(1, self.days_total), 2),
            "mae_min": round(sum(abs_d) / n, 3),
            "rmse_min": round(math.sqrt(sum(x * x for x in self.diffs) / n), 3),
            "max_err_min": max(abs_d),
            "bias_min": round(sum(self.diffs) / n, 3),
            "gt1_count": sum(1 for x in abs_d if x > 1),
            "per_prayer": {
                p: {
                    "exact_pct": round(100.0 * sum(1 for x in vals if x == 0) / len(vals), 2),
                    "within1_pct": round(100.0 * sum(1 for x in vals if abs(x) <= 1) / len(vals), 2),
                    "mae_min": round(sum(abs(x) for x in vals) / len(vals), 3),
                }
                for p, vals in self.per_prayer.items()
                if vals
            },
        }


def run_benchmark(year: int) -> dict:
    engine = PrayerEngine()
    datasets: List[Tuple[dict, List[dict], dict]] = []

    # Per-country closest official method mapping for every library
    country_cfg = {
        "MY": {"aladhan": 17, "adhanpy": AdhanPyMethod.SINGAPORE, "praytimes": ("MWL", {"fajr": 20, "maghrib": "0 min", "isha": 18, "asr": "Standard"}), "pyislam": 7, "hanafi": False},
        "ID": {"aladhan": 20, "adhanpy": AdhanPyMethod.SINGAPORE, "praytimes": ("MWL", {"fajr": 20, "maghrib": "0 min", "isha": 18, "asr": "Standard"}), "pyislam": 7, "hanafi": False},
        "TR": {"aladhan": 13, "adhanpy": AdhanPyMethod.MUSLIM_WORLD_LEAGUE, "praytimes": ("MWL", {"fajr": 18, "maghrib": "0 min", "isha": 17, "asr": "Standard"}), "pyislam": 2, "hanafi": False},
        "KZ": {"aladhan": 3,  "adhanpy": AdhanPyMethod.MUSLIM_WORLD_LEAGUE, "praytimes": ("MWL", {"fajr": 18, "maghrib": "0 min", "isha": 15, "asr": "Hanafi"}), "pyislam": 8, "hanafi": True},
        "LB": {"aladhan": 3,  "adhanpy": AdhanPyMethod.MUSLIM_WORLD_LEAGUE, "praytimes": ("MWL", {"fajr": 18, "maghrib": "0 min", "isha": 17, "asr": "Standard"}), "pyislam": 2, "hanafi": False},
        "SY": {"aladhan": 3,  "adhanpy": AdhanPyMethod.MUSLIM_WORLD_LEAGUE, "praytimes": ("MWL", {"fajr": 18, "maghrib": "0 min", "isha": 17, "asr": "Standard"}), "pyislam": 2, "hanafi": False},
        "IQ": {"aladhan": 3,  "adhanpy": AdhanPyMethod.MUSLIM_WORLD_LEAGUE, "praytimes": ("MWL", {"fajr": 18, "maghrib": "0 min", "isha": 17, "asr": "Standard"}), "pyislam": 2, "hanafi": False},
    }

    print(f"Fetching live official schedules politely (year={year}, max_workers=2)...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futs = []
        for c in MY_CITIES:
            futs.append((c, pool.submit(fetch_my_year, c, year)))
        for c in ID_CITIES:
            futs.append((c, pool.submit(fetch_id_seasonal, c, year, [1, 4, 7, 10])))
        for c in TR_CITIES:
            futs.append((c, pool.submit(fetch_tr_live, c)))
        for c in KZ_CITIES:
            futs.append((c, pool.submit(fetch_kz_year, c, year)))
        for c in LB_CITIES:
            futs.append((c, pool.submit(fetch_masjidi_year, c, year, "Asia/Beirut")))
        for c in SY_CITIES:
            futs.append((c, pool.submit(fetch_masjidi_year, c, year, None)))
        for c in IQ_CITIES:
            futs.append((c, pool.submit(fetch_iq_seasonal, c, year)))
        for c, f in futs:
            rows = f.result()
            datasets.append((c, rows, country_cfg[c["cc"]]))

    # Fetch AlAdhan annual calendars (1 request per city/year, cached)
    aladhan_maps: Dict[str, Dict[str, Dict[str, str]]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        afuts = []
        for c, rows, cfg in datasets:
            years_needed = sorted({int(r["date"][:4]) for r in rows if len(r["date"]) == 10})
            for y_need in years_needed:
                school = 1 if cfg["hanafi"] else 0
                afuts.append((c["name"], pool.submit(fetch_aladhan_year, c, y_need, cfg["aladhan"], school)))
        for name, f in afuts:
            try:
                aladhan_maps.setdefault(name, {}).update(f.result())
            except Exception as e:
                print(f"  [warn] AlAdhan skipped for {name}: {e}")

    engines = ["mihrab_prayer", "adhanpy", "praytimes", "pyIslam", "aladhan_api"]
    overall: Dict[str, Metrics] = {e: Metrics() for e in engines}
    by_country: Dict[str, Dict[str, Metrics]] = {}

    for city, rows, cfg in datasets:
        cc = city["cc"]
        if cc not in by_country:
            by_country[cc] = {e: Metrics() for e in engines}

        loc = Location(
            city["lat"], city["lng"], city["tz"],
            country_code=cc, city_name=city["name"],
            city_id=city["city_id"], elevation_m=city["elev"],
        )
        calc = engine.prepare(loc)
        tz_obj = ZoneInfo(city["tz"])
        coords = (city["lat"], city["lng"])
        pt_calc = PrayTimes(cfg["praytimes"][0])
        pt_calc.adjust(cfg["praytimes"][1])
        aladhan_city = aladhan_maps.get(city["name"], {})

        for row in rows:
            d_str = row["date"]
            try:
                y, m, d = (int(x) for x in d_str.split("-"))
            except ValueError:
                continue
            ref = {p: hhmm_to_min(row[p]) for p in PRAYERS}
            if all(v is None for v in ref.values()):
                continue

            tz_off = tz_offset_hours(tz_obj, y, m, d)
            dt_d = date(y, m, d)

            # 1. mihrab-prayer
            mp_day = calc.day(y, m, d)
            got_mp = {p: hhmm_to_min(getattr(mp_day, p).time24) for p in PRAYERS}
            overall["mihrab_prayer"].add_day(got_mp, ref)
            by_country[cc]["mihrab_prayer"].add_day(got_mp, ref)

            # 2. adhanpy
            ap_params = AdhanPyParams(method=cfg["adhanpy"])
            if cfg["hanafi"]:
                ap_params.madhab = AdhanPyMadhab.HANAFI
            ap = AdhanPyPT(coords, dt_d, calculation_parameters=ap_params, time_zone=tz_obj)
            got_ap = {p: dt_to_min(getattr(ap, p)) for p in PRAYERS}
            overall["adhanpy"].add_day(got_ap, ref)
            by_country[cc]["adhanpy"].add_day(got_ap, ref)

            # 3. praytimes
            pt_res = pt_calc.getTimes((y, m, d), (city["lat"], city["lng"], city["elev"]), tz_off)
            got_pt = {p: hhmm_to_min(pt_res.get(p, "")) for p in PRAYERS}
            overall["praytimes"].add_day(got_pt, ref)
            by_country[cc]["praytimes"].add_day(got_pt, ref)

            # 4. pyIslam (rounded to nearest minute for fairness; catches high-latitude crashes)
            def _pi_min(t) -> int:
                return (t.hour * 60 + t.minute + (1 if t.second >= 30 else 0)) % 1440

            try:
                pi_conf = PyIslamConf(city["lng"], city["lat"], tz_off, angle_ref=cfg["pyislam"], asr_madhab=2 if cfg["hanafi"] else 1, enable_summer_time=False)
                pi_p = PyIslamPrayer(pi_conf, dt_d)
                got_pi = {
                    "fajr": _pi_min(pi_p.fajr_time()),
                    "sunrise": _pi_min(pi_p.sherook_time()),
                    "dhuhr": _pi_min(pi_p.dohr_time()),
                    "asr": _pi_min(pi_p.asr_time()),
                    "maghrib": _pi_min(pi_p.maghreb_time()),
                    "isha": _pi_min(pi_p.ishaa_time()),
                }
                overall["pyIslam"].add_day(got_pi, ref)
                by_country[cc]["pyIslam"].add_day(got_pi, ref)
            except Exception:
                pass

            # 5. AlAdhan API
            if d_str in aladhan_city:
                got_al = {p: hhmm_to_min(aladhan_city[d_str][p]) for p in PRAYERS}
                overall["aladhan_api"].add_day(got_al, ref)
                by_country[cc]["aladhan_api"].add_day(got_al, ref)

    # Speed benchmark (median of 7 runs, Makkah SA, 365 days + 3,650 days)
    speed: Dict[str, Dict[str, float]] = {}
    makkah_loc = Location(21.4225, 39.8262, "Asia/Riyadh", country_code="SA", city_name="Makkah", elevation_m=277.0)
    makkah_calc = engine.prepare(makkah_loc)
    tz_sa = ZoneInfo("Asia/Riyadh")
    coords_sa = (21.4225, 39.8262)
    pt_sa = PrayTimes("Makkah")
    pi_sa = PyIslamConf(39.8262, 21.4225, 3.0, angle_ref=4, asr_madhab=1, enable_summer_time=False)
    start_d = date(2020, 1, 1)

    for label, days in [("1_day", 1), ("365_days", 365), ("3650_days", 3650)]:
        end_iso = (start_d + timedelta(days=days - 1)).isoformat()
        runners: Dict[str, Callable[[], None]] = {
            "mihrab_prayer": (lambda: makkah_calc.day(2020, 1, 1)) if days == 1 else (lambda: makkah_calc.range("2020-01-01", end_iso)),
            "adhanpy": lambda: [AdhanPyPT(coords_sa, start_d + timedelta(days=i), calculation_method=AdhanPyMethod.UMM_AL_QURA, time_zone=tz_sa) for i in range(days)],
            "praytimes": lambda: [pt_sa.getTimes((start_d + timedelta(days=i)).timetuple()[:3], (21.4225, 39.8262, 277.0), 3.0) for i in range(days)],
            "pyIslam": lambda: [(p := PyIslamPrayer(pi_sa, start_d + timedelta(days=i)), p.fajr_time(), p.maghreb_time()) for i in range(days)],
        }
        speed[label] = {}
        for eng_name, fn in runners.items():
            samples = []
            for _ in range(5 if days == 3650 else 7):
                t0 = time.perf_counter()
                fn()
                samples.append((time.perf_counter() - t0) * 1000)
            speed[label][eng_name] = round(statistics.median(samples), 3)

    # Temporal independence (1900 / 2050 / 2100)
    temporal = {}
    for y in (1900, 2050, 2100):
        d_mp = makkah_calc.day(y, 1, 1)
        temporal[str(y)] = {p: getattr(d_mp, p).time24 for p in PRAYERS}

    report = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "year": year,
        "python": sys.version.split()[0],
        "versions": {
            "mihrab-prayer": pkg_version("mihrab-prayer"),
            "adhanpy": pkg_version("adhanpy"),
            "praytimes": pkg_version("praytimes"),
            "pyIslam": pkg_version("islam"),
        },
        "countries_tested": {
            "ID": f"{len(ID_CITIES)} cities x 4 seasons (Kemenag Bimas Islam live)",
            "MY": f"{len(MY_CITIES)} cities x full year (JAKIM e-Solat live)",
            "TR": f"{len(TR_CITIES)} cities x 32 live days (Diyanet live)",
            "KZ": f"{len(KZ_CITIES)} cities x full year (QMDB Muftyat.kz live, Hanafi)",
            "LB": f"{len(LB_CITIES)} cities x full year (Dar al-Fatwa live)",
            "SY": f"{len(SY_CITIES)} cities x full year (Ministry of Awqaf live)",
            "IQ": f"{len(IQ_CITIES)} city x 24 seasonal days (Sunni Endowment Baghdad live)",
        },
        "by_country": {cc: {e: m.summary() for e, m in grp.items()} for cc, grp in sorted(by_country.items())},
        "overall": {e: m.summary() for e, m in overall.items()},
        "speed_ms": speed,
        "temporal_independence_makkah": temporal,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "summary.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Pretty console output
    def show(title: str, grp: Dict[str, dict]) -> None:
        print(f"\n=== {title} ===")
        print(f"{'Engine':<15} {'Times':>6} {'Exact(0m)':>10} {'<=1m':>8} {'Day<=1m':>9} {'MAE(m)':>8} {'RMSE':>7} {'Max':>5} {'>1m':>6}")
        for e, s in grp.items():
            if not s:
                continue
            print(f"{e:<15} {s['times']:>6} {s['exact_pct']:>9.2f}% {s['within1_pct']:>7.2f}% {s['day_within1_pct']:>8.2f}% {s['mae_min']:>8.3f} {s['rmse_min']:>7.3f} {s['max_err_min']:>4}m {s['gt1_count']:>6}")

    for cc, grp in report["by_country"].items():
        show(f"Country: {cc} ({report['countries_tested'][cc]})", grp)
    show("OVERALL COMBINED (7 Countries — 28 Cities Live)", report["overall"])

    print("\n=== SPEED BENCHMARK (Median ms, Makkah SA, single-core) ===")
    print(f"{'Engine':<15} {'1 day':>10} {'365 days':>12} {'3,650 days':>12}")
    for e in ["mihrab_prayer", "adhanpy", "praytimes", "pyIslam"]:
        print(f"{e:<15} {speed['1_day'][e]:>8.3f}ms {speed['365_days'][e]:>10.2f}ms {speed['3650_days'][e]:>10.2f}ms")

    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=2026)
    args = parser.parse_args()
    run_benchmark(args.year)


if __name__ == "__main__":
    main()
