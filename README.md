# prayer-benchmarks

Independent, live, reproducible benchmark comparing open-source Islamic prayer-time libraries and public APIs against **live official national prayer-time calendars**.

- **Zero stored official schedules:** No copyrighted ministry tables are committed to this repository. Every run fetches live official data directly from public endpoints and caches it locally in `.cache/` (gitignored).
- **Polite networking:** Uses annual endpoints where available (1 request/city/year for Malaysia JAKIM, Kazakhstan Muftyat.kz, Lebanon Dar al-Fatwa, Syria Awqaf, and AlAdhan API), low concurrency (`max_workers=2`), and gentle pacing (`0.25s`).
- **Fair configuration:** Every library is configured with its closest documented official calculation method and Asr madhab (`Hanafi` for Kazakhstan `KZ`, `Standard` elsewhere), with `tzdata` up to date (`Asia/Almaty = UTC+5` since March 2024) and nearest-minute rounding for `pyIslam`.

---

## Engines Tested

| Engine | Version | Type | Configuration per Country |
| :--- | :--- | :--- | :--- |
| **[mihrab-prayer](https://github.com/mihrabhub/mihrab-prayer)** | `1.0.8` | Rust-backed native Python extension (offline) | Auto-calibrated by `country_code` (`ID`, `IQ`, `KZ`, `LB`, `MY`, `SY`, `TR`) |
| **adhanpy** | `1.0.5` | Pure Python port of BatoulApps Adhan (offline) | `SINGAPORE` (`MY`/`ID`), `MUSLIM_WORLD_LEAGUE` (`TR`/`KZ`/`LB`/`SY`/`IQ`) + `Madhab.HANAFI` for `KZ` |
| **praytimes** | `1.0.1` | Pure Python PrayTimes (offline) | `MWL` adjusted to `20°/18°` (`MY`/`ID`), `18°/15°` Hanafi (`KZ`), `18°/17°` (`TR`/`LB`/`SY`/`IQ`), `maghrib: 0 min` |
| **pyIslam (`islam`)** | `2.2.0` | Pure Python (offline) | Method `7` JAKIM/Kemenag (`MY`/`ID`), Method `8` Hanafi (`KZ`), Method `2` (`TR`/`LB`/`SY`/`IQ`), nearest-minute rounded |
| **AlAdhan API** | Live HTTP | Public REST API (`api.aladhan.com`) | Method `17` JAKIM (`MY`), `20` Kemenag (`ID`), `13` Diyanet (`TR`), `3` MWL (`KZ`/`LB`/`SY`/`IQ`) + `school=1` for `KZ` |

> **Note on PyPI `adhan` package:** Tested during setup and excluded from Eastern-hemisphere accuracy tables due to an upstream longitude sign bug in `adhan.calculations.compute_zuhr_utc` (`12 + abs(longitude)/15`), which shifts all Eastern-hemisphere cities by `2 × longitude / 15` hours.

---

## Live Official Sources (7 Countries, 28 Cities, 37,668 Official Prayer Times)

| Country | Official Authority | Sample Scope | Times |
| :--- | :--- | :--- | ---: |
| **Indonesia (`ID`)** | Kemenag Bimas Islam (`api.myquran.com`) | 8 cities across WIB / WITA / WIT × 4 seasons (Jan, Apr, Jul, Oct 2026) | 5,904 |
| **Malaysia (`MY`)** | JAKIM e-Solat (`e-solat.gov.my`, annual) | 4 cities × full year 2026 (365 days) | 8,760 |
| **Kazakhstan (`KZ`)** | QMDB / Muftyat.kz (`api.muftyat.kz`, annual, Hanafi) | 4 cities (Astana, Almaty, Shymkent, Aktobe) × full year 2026 | 8,760 |
| **Lebanon (`LB`)** | Dar al-Fatwa (`tv.masjidi.app`, annual) | 3 cities (Beirut, Tripoli, Saida) × full year 2026 | 6,570 |
| **Syria (`SY`)** | Ministry of Awqaf (`tv.masjidak.mow.gov.sy`, annual) | 3 cities (Damascus, Aleppo, Homs) × full year 2026 | 6,570 |
| **Turkey (`TR`)** | Diyanet (`ezanvakti.emushaf.net`, live) | 5 cities × 32 live rolling days | 960 |
| **Iraq (`IQ`)** | Sunni Endowment (`eldwanapp.jeeteak.com`, live) | Baghdad × 24 seasonal days (2 days/month across 2026) | 144 |
| **Total** | **7 national authorities** | **28 cities** | **37,668** |

---

## Accuracy Results (Run on 2026-12-15, Python 3.11.1)

### Overall Combined (7 Countries — 28 Cities, 37,668 Live Official Times)

| Engine | Times Evaluated | Exact (0 min) | ≤ 1 min | Full Day ≤ 1 min | MAE (min) | RMSE (min) | Max Error | Errors > 1 min |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **mihrab-prayer** | **37,668** | **70.01%** | **95.44%** | **87.05%** | **0.347** | **0.667** | **10 min** | **1,718** |
| **praytimes** | 37,668 | 14.90% | 33.77% | 0.00% | 3.820 | 8.831 | 121 min | 24,947 |
| **pyIslam**\* | 37,512 | 14.30% | 30.88% | 2.30% | 3.175 | 5.448 | 105 min | 25,929 |
| **AlAdhan API** | 37,668 | 14.12% | 30.39% | 5.07% | 3.910 | 6.232 | 38 min | 26,222 |
| **adhanpy** | 37,668 | 12.85% | 26.74% | 1.83% | 4.506 | 10.539 | 121 min | 27,597 |

*\*`pyIslam` crashed with `ValueError: math domain error` on 26 summer high-latitude days in northern Kazakhstan (Astana 51.1°N & Aktobe 50.3°N), leaving 156 times unevaluated.*

### Breakdown by Country

#### Indonesia (`ID` — Kemenag Bimas Islam, 5,904 times)
| Engine | Exact (0 min) | ≤ 1 min | Full Day ≤ 1 min | MAE (min) | Max Error | Errors > 1 min |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **mihrab-prayer** | **91.18%** | **100.00%** | **100.00%** | **0.088** | **1 min** | **0** |
| **AlAdhan API** | 0.00% | 2.71% | 0.00% | 2.882 | 4 min | 5,744 |
| **pyIslam** | 0.00% | 0.03% | 0.00% | 2.894 | 4 min | 5,902 |
| **adhanpy** | 0.00% | 0.00% | 0.00% | 2.754 | 4 min | 5,904 |
| **praytimes** | 0.00% | 0.00% | 0.00% | 2.904 | 4 min | 5,904 |

#### Turkey (`TR` — Diyanet, 960 times)
| Engine | Exact (0 min) | ≤ 1 min | Full Day ≤ 1 min | MAE (min) | Max Error | Errors > 1 min |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **mihrab-prayer** | **93.12%** | **100.00%** | **100.00%** | **0.069** | **1 min** | **0** |
| **AlAdhan API** | 81.56% | 100.00% | 100.00% | 0.184 | 1 min | 0 |
| **praytimes** | 33.02% | 46.67% | 0.00% | 2.703 | 7 min | 512 |
| **pyIslam** | 29.38% | 33.33% | 0.00% | 3.850 | 8 min | 640 |
| **adhanpy** | 26.77% | 33.33% | 0.00% | 3.603 | 8 min | 640 |

#### Iraq (`IQ` — Sunni Endowment Baghdad, 144 times)
| Engine | Exact (0 min) | ≤ 1 min | Full Day ≤ 1 min | MAE (min) | Max Error | Errors > 1 min |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **mihrab-prayer** | **81.25%** | **100.00%** | **100.00%** | **0.188** | **1 min** | **0** |
| **praytimes** | 38.19% | 52.08% | 0.00% | 1.736 | 5 min | 69 |
| **pyIslam** | 27.78% | 50.00% | 0.00% | 2.021 | 6 min | 72 |
| **adhanpy** | 25.69% | 47.22% | 0.00% | 1.938 | 5 min | 76 |
| **AlAdhan API** | 25.69% | 46.53% | 0.00% | 2.076 | 5 min | 77 |

#### Malaysia (`MY` — JAKIM e-Solat, 8,760 times)
| Engine | Exact (0 min) | ≤ 1 min | Full Day ≤ 1 min | MAE (min) | Max Error | Errors > 1 min |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **mihrab-prayer** | **60.02%** | **97.23%** | **86.16%** | **0.428** | **2 min** | **243** |
| **adhanpy** | 3.07% | 22.13% | 0.00% | 3.521 | 13 min | 6,821 |
| **praytimes** | 1.59% | 21.68% | 0.00% | 3.668 | 13 min | 6,861 |
| **AlAdhan API** | 3.52% | 20.40% | 0.00% | 3.669 | 13 min | 6,973 |
| **pyIslam** | 3.26% | 20.01% | 0.00% | 3.667 | 13 min | 7,007 |

#### Lebanon (`LB` — Dar al-Fatwa, 6,570 times)
| Engine | Exact (0 min) | ≤ 1 min | Full Day ≤ 1 min | MAE (min) | Max Error | Errors > 1 min |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **mihrab-prayer** | **55.77%** | **97.18%** | **84.47%** | **0.473** | **10 min** | **185** |
| **praytimes** | 20.20% | 45.77% | 0.00% | 2.933 | 15 min | 3,563 |
| **AlAdhan API** | 21.63% | 45.08% | 0.00% | 3.063 | 15 min | 3,608 |
| **pyIslam** | 19.39% | 43.84% | 0.00% | 3.089 | 16 min | 3,690 |
| **adhanpy** | 15.42% | 38.57% | 0.00% | 3.169 | 15 min | 4,036 |

#### Syria (`SY` — Ministry of Awqaf, 6,570 times)
| Engine | Exact (0 min) | ≤ 1 min | Full Day ≤ 1 min | MAE (min) | Max Error | Errors > 1 min |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **mihrab-prayer** | **59.74%** | **96.71%** | **85.21%** | **0.435** | **2 min** | **216** |
| **AlAdhan API** | 42.15% | 83.87% | 14.43% | 0.771 | 3 min | 1,060 |
| **pyIslam** | 35.63% | 79.79% | 13.15% | 0.877 | 3 min | 1,328 |
| **adhanpy** | 49.71% | 79.30% | 10.50% | 0.751 | 4 min | 1,360 |
| **praytimes** | 28.86% | 65.60% | 0.00% | 1.481 | 6 min | 2,260 |

#### Kazakhstan (`KZ` — QMDB / Muftyat.kz, 8,760 times, Hanafi Asr)
| Engine | Exact (0 min) | ≤ 1 min | Full Day ≤ 1 min | MAE (min) | Max Error | Errors > 1 min |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **mihrab-prayer** | **81.42%** | **87.74%** | **80.89%** | **0.312** | **3 min** | **1,074** |
| **praytimes** | 21.43% | 34.04% | 0.00% | 7.166 | 121 min | 5,778 |
| **pyIslam**\* | 13.25% | 15.27% | 0.00% | 4.631 | 105 min | 7,290 |
| **AlAdhan API** | 0.00% | 0.00% | 0.00% | 8.270 | 38 min | 8,760 |
| **adhanpy** | 0.00% | 0.00% | 0.00% | 10.631 | 121 min | 8,760 |

---

## Speed Benchmark (Single-Core Median, Makkah SA)

| Engine | 1 Day | 365 Days (1 Year) | 3,650 Days (10 Years) | Relative Speed (10 Years) |
| :--- | ---: | ---: | ---: | ---: |
| **mihrab-prayer** | 0.036 ms | **10.16 ms** | **96.09 ms** | **7.2× faster than adhanpy** |
| **pyIslam** | **0.035 ms** | 10.65 ms | 134.28 ms | 5.2× faster than adhanpy |
| **praytimes** | 0.138 ms | 66.13 ms | 461.01 ms | 1.5× faster than adhanpy |
| **adhanpy** | 0.281 ms | 75.70 ms | 694.97 ms | 1.0× (baseline) |

---

## Reproduce Locally

```bash
pip install -r requirements.txt
pip install --upgrade tzdata
python benchmark.py --year 2026
```

Raw machine-readable results (including per-prayer breakdowns and 1900/2050/2100 temporal independence checks) are written to `results/summary.json`.

---

## Honest Limitations

- Countries whose official ministries only publish PDFs, closed mobile apps, or session/cert-gated pages without open public JSON APIs are not auto-fetched by this script. See [MihrabHub's verification study](https://mihrabhub.com/prayer/verify-engine) and [prayer-calibration](https://github.com/mihrabhub/prayer-calibration) for the full 23-country calibration audit.
- General-purpose astronomical libraries (`adhanpy`, `praytimes`, `pyIslam`) intentionally output raw solar times without country-specific safety margins (*ihtiyat* / *temkin*) or national rounding policies, which explains most of their deviations against official national calendars.

---

## Related Links

- Website: [mihrabhub.com](https://mihrabhub.com)
- Library documentation: [mihrabhub.com/prayer/library](https://mihrabhub.com/prayer/library)
- Engine repository: [github.com/mihrabhub/mihrab-prayer](https://github.com/mihrabhub/mihrab-prayer)
- Calibration verification: [github.com/mihrabhub/prayer-calibration](https://github.com/mihrabhub/prayer-calibration)
