# Energy Usage Forecasting

A school project that forecasts hourly industrial electricity usage in Gothenburg for up to 14 days. The dashboard compares the forecast with a schedule that shifts load away from peaks. Select one company or view the combined load.

## How the forecast works

[The regression model](backend/regression2.py) fits a scikit-learn ordinary least squares model for each company. The target is 15% of each historical hourly reading. The model uses four inputs: day of year, weekday, hour of day, and temperature.

For each forecast hour, the app adds the model's estimate to 85% of the historical reading for the same calendar date and hour. The forecast chart displays this combined result before load shifting. The optimized chart shows the same forecast after the [scheduling algorithm](backend/data.py) redistributes some load within the day. Both charts divide the hourly estimates into 15-minute intervals using fixed proportions of 60%, 20%, 15%, and 5%.

Historical temperatures are aligned to the energy data in Gothenburg local time. For upcoming dates, the model uses hourly forecasts from [Open-Meteo](https://open-meteo.com/). It fills unavailable hours with the historical mean for the same month, day, and hour. The dashboard and API identify the temperature source.

## Run locally

Requires Python 3.11+ and Node.js 22+.

Start Flask from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python backend/main.py
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open [the forecast dashboard](http://localhost:3000/forecast). The Flask API runs on port 5000. To run using historical temperature averages only, start the backend with `FORECAST_WEATHER=climatology python backend/main.py`. The app uses no API keys.

To see the fitted regression component by itself, request `component=regression`. Use `component=full` for the combined forecast. The hourly endpoint supports 1–14 days and company keys `A`, `B`, `C`, `D`, or `acc` for the total.

```bash
curl 'http://127.0.0.1:5000/forecast?company=A&days=14&component=regression'
```

## Data

- The project includes the original hourly load profiles for companies A–D and their aggregate. The app maps month and day in these CSVs to its 2024 reference calendar. It computes the December 31 aggregate from the four company files because that date is absent from the aggregate CSV.
- Historical hourly temperatures come from SMHI's Göteborg A station, number 71420. The repository includes the original export. The app converts UTC timestamps to Gothenburg local time and uses the observations for training and calculating historical averages. [SMHI open data terms (CC BY 4.0)](https://www.smhi.se/data/om-smhis-data/villkor-for-anvandning)
