# Storm Outage Risk: live forecast (beta)

Every hour, the chance that each Missouri and Illinois county has a **new power outage** (5% or more of its
customers, after a day with none) in the 6 hours starting 2 hours later.

> **Experimental research forecast.** Not from any utility or the National Weather Service. Don't use it for
> safety decisions.

This repo holds the forecasts and the job that makes them. The model, its tests and the write-up are in
[storm-outage-risk](https://github.com/UgoBruzadin/storm-outage-risk); the story page shows the latest map:
https://ugobruzadin.github.io/storm-outage-risk/

## What's here

| Path | What |
|---|---|
| `latest.json` | The newest hour: decision time, the 6-hour window, the forecast runs used, and per county `[fips, chance, low, high, alert]` |
| `hours/YYYY/MM/DD/HH.json`, `hours/index.json` | A copy of `latest.json` for every hour, and the list of hours saved: the story page's time slider (`tools/hours.py`) |
| `predictions/YYYY/MM/DD/HH.parquet` | Every hour's forecast, one row per county |
| `inputs/YYYY/MM/DD/HH.csv.gz` | The inputs behind it (shakedown period only; rebuildable from the public archives) |

Each forecast is committed when it is made, so the commit history shows it existed before the weather it
forecasts. The job runs the code at tag
[`live-v1.1`](https://github.com/UgoBruzadin/storm-outage-risk/tree/live-v1.1/live) of storm-outage-risk: the model
can't change while it is being tested.

GitHub delivers the workflow's every-5-minutes schedule only every few hours, so `.github/workflows/ticker.yml`
starts it at :25 and :45 of every hour, handing over to a fresh run of itself every 5.5 hours.

## The blind test

The forecasts will be graded against DOE's EAGLE-I outage records for 2026, once they are published, against NWS
warnings + SPC outlooks alone. On 2025, a year it never trained on, this model ranked new outages 2.2× better than
those official forecasts.

## The whole country (`usa/`)

A second job in the same workflow (`.github/workflows/hourly.yml`, job `usa`) forecasts every county of the lower 48
with the USA live model (storm-outage-risk `live/usa.py` at tag `live-usa-v1`, trained on 2020–2025). The two jobs run
side by side on every trigger. It never touches the Missouri + Illinois files above: everything it writes is in `usa/`.
The 17 counties whose outage record is unreliable (`outlook/outlook_shapes.json`, `unreliable`) get a forecast but
no alerts, as in the 2025 replay the alert levels were chosen on.

| Path | What |
|---|---|
| `usa/latest.json` | As `latest.json`, for 3,089 counties, plus `drivers`: for each county at 3% or more, what raises its chance (the model's own per-input contributions, summed into groups such as strong gusts, soaked ground, trees) |
| `usa/predictions/YYYY/MM/DD/HH.parquet` | Every hour's forecast, one row per county |
| `usa/hours/YYYY/MM/DD/HH.json`, `usa/hours/index.json` | Every hour's forecast for the counties at 0.5% or more, and the list of hours saved: the app's time slider (`tools/hours.py`) |
| `usa/feeds/<county>.xml`, `usa/alerts_state.json` | County alert feeds and the alerts running (`alerts/`) |
| `usa/alerts_log.csv` | Every alert sent, one row each: the record the scorecard grades once outage reports are in |
| `usa/outlook.svg` | One image of the counties on alert this hour (`outlook/make.py`), also at https://ugobruzadin.github.io/storm-outage-live/usa/outlook.svg |

The past hours of weather it needs (rain 72 hours back) are carried between runs in the Actions cache, and refilled
from the HRRR archive when the cache is lost (a slower first hour).
