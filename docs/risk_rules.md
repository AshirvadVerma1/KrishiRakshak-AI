# Risk rules
Levels: high, watch, ok, unknown. No percentages. Code: `backend/app/services/risk.py`.

**These thresholds are starting placeholders and have not been validated by an agriculture expert.** Admins can change them.

| Setting | Default |
|---|---|
| rain_watch_mm | 20 |
| rain_high_mm | 60 |
| heat_watch_c | 35 |
| heat_high_c | 40 |
| cold_watch_c | 8 |
| cold_high_c | 4 |
| wind_watch_kmh | 30 |
| wind_high_kmh | 50 |
| humidity_watch_pct | 80 |
| soil_dry_m3 | 0.18 |
| soil_wet_m3 | 0.4 |
| irrigation_gap_days | 21 |
| soil_report_max_months | 24 |

| Category | Rule (next 3 days) |
|---|---|
| Weather | rain, max temp, min temp, wind against watch/high limits |
| Water | modelled 3-9 cm moisture below dry limit: watch, or high in a water-sensitive stage with under 5 mm rain; above wet limit or heavy rain: watch |
| Plant health | medium/high-confidence screening, or humidity at or above limit: watch; otherwise unknown |
| Soil | any value outside the reference band: watch; no report: unknown |
| Irrigation | rain at watch level: watch; long gap with little rain: watch |
| Data reliability | missing or old inputs: watch; 3 or more missing: high |

Soil bands (kg/ha unless noted): pH 6.5-7.5, EC up to 1 dS/m, organic carbon 0.5-0.75 %, N 280-560, P 10-25, K 110-280.
Crop stage by days after sowing is approximate: `backend/app/services/crops.py`.
