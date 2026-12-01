"""Hourly electricity forecasts using a historical baseline and linear regression."""

import os
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests
from sklearn.linear_model import LinearRegression

DATA_DIR = Path(__file__).resolve().parent
HIST_YEAR = 2024
COMPANIES = ("A", "B", "C", "D")
HOURLY_COLS = [f"{hour:02d}-{hour + 1:02d}" for hour in range(24)]
FEATURES = ["day_of_year", "weekday", "hour_num", "temperature"]
BASELINE_WEIGHT = 0.85
REGRESSION_WEIGHT = 0.15
LOCAL_TIMEZONE = ZoneInfo("Europe/Stockholm")
MAX_FORECAST_DAYS = 14


def extract_energy_kwh(csv_path: str | Path) -> pd.DataFrame:
    raw = pd.read_csv(DATA_DIR / csv_path)
    dates = pd.to_datetime(
        raw["Månad"] + "-" + raw["Dag"].astype(str) + f"-{HIST_YEAR}",
        format="%B-%d-%Y",
    )
    hourly = raw.reindex(columns=HOURLY_COLS).apply(pd.to_numeric, errors="coerce")
    return hourly.assign(Date=dates)[["Date", *HOURLY_COLS]].sort_values("Date")


@lru_cache(maxsize=1)
def _weather_observations() -> pd.Series:
    raw = pd.read_csv(
        DATA_DIR / "temperaturdataGBG2020-2025.csv",
        sep=";",
        skiprows=14,
        usecols=["Datum", "Tid (UTC)", "Lufttemperatur"],
    )
    timestamps = pd.to_datetime(raw["Datum"] + " " + raw["Tid (UTC)"], utc=True)
    local_hours = timestamps.dt.tz_convert(LOCAL_TIMEZONE).dt.tz_localize(None)
    # The repeated autumn hour shares a single entry in the load profile.
    return pd.Series(raw["Lufttemperatur"].to_numpy(), index=local_hours).groupby(level=0).mean()


def _calendar_features(timestamps: pd.DatetimeIndex, temperatures) -> pd.DataFrame:
    return pd.DataFrame({
        "timestamp": timestamps,
        "day_of_year": timestamps.dayofyear,
        "weekday": timestamps.weekday,
        "hour_num": timestamps.hour,
        "temperature": temperatures,
    })


def _training_data(hourly: pd.DataFrame) -> pd.DataFrame:
    observed = hourly.melt(id_vars="Date", value_vars=HOURLY_COLS, value_name="energy_kwh")
    observed["timestamp"] = observed["Date"] + pd.to_timedelta(
        observed["variable"].str[:2].astype(int), unit="h",
    )
    observed = observed.sort_values("timestamp")
    timestamps = pd.DatetimeIndex(observed["timestamp"])
    # Fill the skipped spring hour and any missing observations from nearby hours.
    temperatures = _weather_observations().reindex(timestamps).interpolate(
        method="time", limit_direction="both",
    )
    training = _calendar_features(timestamps, temperatures.to_numpy())
    return training.assign(energy_kwh=observed["energy_kwh"].to_numpy()).dropna()


def create_regression_object(training: pd.DataFrame) -> LinearRegression:
    target = training["energy_kwh"] * REGRESSION_WEIGHT
    return LinearRegression().fit(training[FEATURES], target)


@lru_cache(maxsize=1)
def _temperature_climatology() -> pd.Series:
    observed = _weather_observations().dropna()
    hours = observed.index
    return observed.groupby([hours.month, hours.day, hours.hour]).mean()


def _live_temperatures(start: date, end: date) -> pd.Series:
    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": 57.7089,
            "longitude": 11.9746,
            "hourly": "temperature_2m",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "timezone": LOCAL_TIMEZONE.key,
        },
        timeout=8,
    )
    response.raise_for_status()
    hourly = response.json()["hourly"]
    temperatures = pd.Series(
        hourly["temperature_2m"], index=pd.to_datetime(hourly["time"]), dtype=float,
    )
    return temperatures.groupby(level=0).mean()


def create_future_df(
    days_forward: int, start_date: str | date | None,
) -> tuple[pd.DataFrame, str]:
    if not 1 <= days_forward <= MAX_FORECAST_DAYS:
        raise ValueError(f"days_forward must be between 1 and {MAX_FORECAST_DAYS}")

    now = datetime.now(LOCAL_TIMEZONE).replace(tzinfo=None)
    today = now.date()
    if start_date is None:
        start = (now + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
    else:
        start = datetime.fromisoformat(start_date).date() if isinstance(start_date, str) else start_date

    hours = pd.date_range(start=start, periods=days_forward * 24, freq="h")
    start_day, end_day = hours[0].date(), hours[-1].date()
    live = pd.Series(index=hours, dtype=float)
    last_live_day = today + timedelta(days=15)
    if os.getenv("FORECAST_WEATHER") != "climatology" and today <= end_day and start_day <= last_live_day:
        try:
            live = _live_temperatures(
                max(start_day, today), min(end_day, last_live_day),
            ).reindex(hours)
        except (requests.RequestException, ValueError, KeyError):
            pass

    if live.notna().all():
        return _calendar_features(hours, live.to_numpy()), "open-meteo"

    climate = _temperature_climatology().reindex(
        pd.MultiIndex.from_arrays([hours.month, hours.day, hours.hour]),
    )
    temperatures = live.fillna(pd.Series(climate.to_numpy(), index=hours))
    source = "mixed" if live.notna().any() else "climatology"
    return _calendar_features(hours, temperatures.to_numpy()), source


def _predict_company(company: str, future: pd.DataFrame, return_full: bool) -> list[dict]:
    baseline = extract_energy_kwh(f"Data{company}.csv")
    regression = create_regression_object(_training_data(baseline))
    predicted = regression.predict(future[FEATURES])

    dates = pd.DatetimeIndex(future["timestamp"])
    hours = future["hour_num"].map(dict(enumerate(HOURLY_COLS)))
    if return_full:
        history = baseline.melt(id_vars="Date", var_name="hour", value_name="energy")
        seasonal = history.set_index([history["Date"].dt.month, history["Date"].dt.day, "hour"])
        matched = seasonal["energy"].reindex(pd.MultiIndex.from_arrays([dates.month, dates.day, hours]))
        predicted += BASELINE_WEIGHT * matched.fillna(0).to_numpy()

    rows = pd.DataFrame({"Date": dates.strftime("%Y-%m-%d"), "hour": hours, "energy": predicted})
    wide = rows.pivot(index="Date", columns="hour", values="energy").reindex(columns=HOURLY_COLS)
    return wide.fillna(0).reset_index().to_dict(orient="records")


def predict_companies(
    companies: list[str] | tuple[str, ...],
    days_forward: int,
    start_date: str | date | None = None,
    return_full: bool = True,
) -> tuple[dict[str, list[dict]], str]:
    """Fit one regression per company and share the future weather features."""
    if not companies or any(company not in COMPANIES for company in companies):
        raise ValueError("companies must contain one or more of A, B, C and D")

    future, source = create_future_df(days_forward, start_date)
    return {company: _predict_company(company, future, return_full) for company in companies}, source


def predict_future(
    company: str,
    days_forward: int,
    start_date: str | date | None = None,
    return_full: bool = True,
) -> list[dict]:
    """Return one row per date with 24 hourly values for a single company.

    Set return_full=False to return only the fitted 15% component. With no
    start date, the forecast begins at the next full hour in Gothenburg.
    """
    forecasts, _ = predict_companies([company], days_forward, start_date, return_full)
    return forecasts[company]


if __name__ == "__main__":
    import json

    today = datetime.now(LOCAL_TIMEZONE).date()
    print(json.dumps(predict_future("A", days_forward=2, start_date=today), indent=2))
