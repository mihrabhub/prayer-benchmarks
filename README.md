# prayer-benchmarks

Reproducible accuracy and speed benchmarks comparing Islamic prayer-time libraries and public APIs against live official national calendars, configured with each library's closest official method and Asr madhab per country.

---

## Engines Tested

| Engine | Version | Type | Configuration per Country |
| :--- | :--- | :--- | :--- |
| **[mihrab-prayer](https://github.com/mihrabhub/mihrab-prayer)** | `3.0.0` | Rust-backed native Python extension (offline) | Auto-calibrated by `country_code` (`ID`, `IQ`, `KZ`, `LB`, `MY`, `SY`, `TR`) |
| **adhanpy** | `1.0.5` | Pure Python port of BatoulApps Adhan (offline) | `SINGAPORE` (`MY`/`ID`), `MUSLIM_WORLD_LEAGUE` (`TR`/`KZ`/`LB`/`SY`/`IQ`) + `Madhab.HANAFI` for `KZ` |
| **praytimes** | `2.3.2` | Pure Python PrayTimes (offline) | `MWL` adjusted to `20°/18°` (`MY`/`ID`), `18°/15°` Hanafi (`KZ`), `18°/17°` (`TR`/`LB`/`SY`/`IQ`), `maghrib: 0 min` |
| **pyIslam (`islam`)** | `2.2.0` | Pure Python (offline) | Method `7` JAKIM/Kemenag (`MY`/`ID`), Method `8` Hanafi (`KZ`), Method `2` (`TR`/`LB`/`SY`/`IQ`), nearest-minute rounded |
| **AlAdhan API** | Live HTTP | Public REST API (`api.aladhan.com`) | Method `17` JAKIM (`MY`), `20` Kemenag (`ID`), `13` Diyanet (`TR`), `3` MWL (`KZ`/`LB`/`SY`/`IQ`) + `school=1` for `KZ` |

---

## Live Official Sources (7 Countries, 28 Cities, 37,667 Official Prayer Times)

| Country | Official Authority | Sample Scope | Times |
| :--- | :--- | :--- | ---: |
| **Indonesia (`ID`)** | Kemenag Bimas Islam (`api.myquran.com`) | 8 cities across WIB / WITA / WIT × 4 seasons (Jan, Apr, Jul, Oct 2026) | 5,904 |
| **Malaysia (`MY`)** | JAKIM e-Solat (`e-solat.gov.my`, annual) | 4 cities × full year 2026 (365 days) | 8,760 |
| **Kazakhstan (`KZ`)** | QMDB / Muftyat.kz (`api.muftyat.kz`, annual, Hanafi) | 4 cities (Astana, Almaty, Shymkent, Aktobe) × full year 2026 | 8,760 |
| **Lebanon (`LB`)** | Dar al-Fatwa (`tv.masjidi.app`, annual) | 3 cities (Beirut, Tripoli, Saida) × full year 2026 | 6,569 |
| **Syria (`SY`)** | Ministry of Awqaf (`tv.masjidak.mow.gov.sy`, annual) | 3 cities (Damascus, Aleppo, Homs) × full year 2026 | 6,570 |
| **Turkey (`TR`)** | Diyanet (`ezanvakti.emushaf.net`, live) | 5 cities × 32 live rolling days | 960 |
| **Iraq (`IQ`)** | Sunni Endowment (`eldwanapp.jeeteak.com`, live) | Baghdad × 24 seasonal days (2 days/month across 2026) | 144 |
| **Total** | **7 national authorities** | **28 cities** | **37,667** |

---

## Accuracy Results (Run on 2026-12-26, Python 3.11.1)

### Overall Combined (7 Countries — 28 Cities, 37,667 Live Official Times)

| Engine | Times Evaluated | Exact (0 min) | ≤ 1 min | Full Day ≤ 1 min | MAE (min) | RMSE (min) | Max Error | Errors > 1 min |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **mihrab-prayer** | **37,667** | **76.94%** | **96.09%** | **90.28%** | **0.271** | **0.594** | **3 min** | **1,474** |
| **praytimes** | 37,667 | 14.90% | 33.77% | 0.00% | 3.820 | 8.831 | 121 min | 24,946 |
| **pyIslam**\* | 37,511 | 14.30% | 30.88% | 2.30% | 3.175 | 5.448 | 105 min | 25,928 |
| **AlAdhan API** | 37,667 | 14.12% | 30.39% | 5.07% | 3.909 | 6.232 | 38 min | 26,221 |
| **adhanpy** | 37,667 | 12.85% | 26.74% | 1.83% | 4.506 | 10.539 | 121 min | 27,596 |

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
| **mihrab-prayer** | **89.81%** | **100.00%** | **100.00%** | **0.102** | **1 min** | **0** |
| **adhanpy** | 3.07% | 22.13% | 0.00% | 3.521 | 13 min | 6,821 |
| **praytimes** | 1.59% | 21.68% | 0.00% | 3.668 | 13 min | 6,861 |
| **AlAdhan API** | 3.52% | 20.40% | 0.00% | 3.669 | 13 min | 6,973 |
| **pyIslam** | 3.26% | 20.01% | 0.00% | 3.667 | 13 min | 7,007 |

#### Lebanon (`LB` — Dar al-Fatwa, 6,569 times\*\*)
| Engine | Exact (0 min) | ≤ 1 min | Full Day ≤ 1 min | MAE (min) | Max Error | Errors > 1 min |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **mihrab-prayer** | **55.78%** | **97.20%** | **84.55%** | **0.471** | **3 min** | **184** |
| **praytimes** | 20.20% | 45.78% | 0.00% | 2.932 | 15 min | 3,562 |
| **AlAdhan API** | 21.63% | 45.09% | 0.00% | 3.062 | 15 min | 3,607 |
| **pyIslam** | 19.39% | 43.84% | 0.00% | 3.088 | 16 min | 3,689 |
| **adhanpy** | 15.42% | 38.58% | 0.00% | 3.168 | 15 min | 4,035 |

*\*\*Data-hygiene exclusion: Tripoli (`id=7508`) Sunrise on Oct 23 (`06:59` instead of `06:49`, a verified single-digit typo in Dar al-Fatwa's raw JSON) is excluded fairly across all 5 engines.*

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
| **mihrab-prayer** | 0.016 ms | **5.15 ms** | **54.36 ms** | **6.6× faster than adhanpy** |
| **pyIslam** | **0.019 ms** | 5.74 ms | 62.94 ms | 5.7× faster than adhanpy |
| **praytimes** | 0.064 ms | 23.88 ms | 267.41 ms | 1.3× faster than adhanpy |
| **adhanpy** | 0.087 ms | 32.97 ms | 359.45 ms | 1.0× (baseline) |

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

- This benchmark script auto-fetches live endpoints for the 7 countries listed above. For the full 23-country calibration study and its archived official reference data, see the [MihrabHub Calibration Archive](https://github.com/mihrabhub/mihrab-calibration-archive), [MihrabHub's verification study](https://mihrabhub.com/prayer/verify-engine), and [prayer-calibration](https://github.com/mihrabhub/prayer-calibration).
- General-purpose astronomical libraries (`adhanpy`, `praytimes`, `pyIslam`) intentionally output raw solar times without country-specific safety margins (*ihtiyat* / *temkin*) or national rounding policies, which explains most of their deviations against official national calendars.

---

## Related Links

- Website: [mihrabhub.com](https://mihrabhub.com)
- Library documentation: [mihrabhub.com/prayer/library](https://mihrabhub.com/prayer/library)
- Engine repository: [github.com/mihrabhub/mihrab-prayer](https://github.com/mihrabhub/mihrab-prayer)
- Calibration verification: [github.com/mihrabhub/prayer-calibration](https://github.com/mihrabhub/prayer-calibration)
- Study archive: [github.com/mihrabhub/mihrab-calibration-archive](https://github.com/mihrabhub/mihrab-calibration-archive)

---

## License

The benchmark scripts and documentation in this repository are licensed under the **MIT License** (see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE)).

**Important:** The MIT License applies **only** to the scripts in this repository. It does **not** grant any license or waiver for external packages installed via `pip` or referenced APIs. In particular, **`mihrab-prayer`** is licensed separately under the **[Mozilla Public License 2.0](https://github.com/mihrabhub/mihrab-prayer/blob/main/LICENSE)**, and all third-party libraries remain governed by their own respective licenses.
