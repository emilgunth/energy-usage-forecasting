from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from datetime import datetime, timedelta
from data import data_bp


app = Flask(__name__)
# CORS policy allows the frontend to call this API from localhost:3000
CORS(app, resources={r"/*": {"origins": ["http://localhost:3000", "http://127.0.0.1:3000"]}})
app.register_blueprint(data_bp)

# Test for frontend to see if connection with flask API is working.
@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "ok", "message": "Flask API working."}), 200


# Route for looking at the weather forecast for 1-16 days ahead.
@app.route("/weather/gothenburg", methods=["GET"])
def weather_gbg():
    days_str = request.args.get("days", "2")

    try:
        days = int(days_str)
        if days < 1 or days > 366:
            raise ValueError
    except ValueError:
        return jsonify({"error": "Invalid 'days'. Use integer 1–16."}), 400

    lat = 57.7089
    lon = 11.9746

    url = (
        "https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}"
        "&hourly=temperature_2m,precipitation,windspeed_10m"
        f"&forecast_days={days}"
        "&timezone=auto"
    )

    r = requests.get(url)
    if r.status_code != 200:
        return jsonify({"error": "Forecast API failed", "details": r.text}), 500

    return jsonify({
        "location": "Gothenburg",
        "days_forward": days,
        "data": r.json()
    }), 200


# Route function for finding the historical average temperature over the past 7 years for a certain date.
# Also shows the individual temperatures for the dates included.
@app.route("/weather/historical-average", methods=["GET"])
def historical_average_temp():
    date_str = request.args.get("date")
    if not date_str:
        return jsonify({"error": "Supply ?date=YYYY-MM-DD"}), 400

    try:
        target_date = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "Invalid format, use YYYY-MM-DD"}), 400

    lat = 57.7089
    lon = 11.9746

    temps = []
    for i in range(1, 8):
        past = target_date.replace(year=target_date.year - i)
        past_str = past.strftime("%Y-%m-%d")

        url = (
            "https://archive-api.open-meteo.com/v1/archive?"
            f"latitude={lat}&longitude={lon}"
            f"&start_date={past_str}&end_date={past_str}"
            "&daily=temperature_2m_mean"
            "&timezone=auto"
        )

        r = requests.get(url)
        if r.status_code != 200:
            continue

        data = r.json()

        try:
            temp_mean = data["daily"]["temperature_2m_mean"][0]
            temps.append(temp_mean)
        except (KeyError, IndexError):
            continue

    if not temps:
        return jsonify({"error": "No historical data found"}), 500

    avg_temp = sum(temps) / len(temps)

    return jsonify({
        "input_date": date_str,
        "years_included": len(temps),
        "historical_temperatures": temps,
        "7_year_average_temperature": round(avg_temp, 1)
    }), 200

# Helper function that gets a range of hours, their temperatures, windspeed and precipitation.
# Used by comparison function.
def get_historical_range(start_date: datetime, days: int, lat=57.7089, lon=11.9746):
    """
    Get a historical range of hourly data starting from `start_date`
    for `days` days, without shifting the year.
    """
    end_date = start_date + timedelta(days=days - 1)

    start_str = start_date.strftime("%Y-%m-%d")
    end_str = end_date.strftime("%Y-%m-%d")

    url = (
        "https://archive-api.open-meteo.com/v1/archive?"
        f"latitude={lat}&longitude={lon}"
        f"&start_date={start_str}&end_date={end_str}"
        "&hourly=temperature_2m,windspeed_10m,precipitation"
        "&timezone=auto"
    )

    response = requests.get(url)
    if response.status_code != 200:
        return None, f"Historical API failed: {response.text}"

    return response.json(), None



# Route function that uses the helper function defined above to get the weather range of n days forward
# from a provided date.
@app.route("/weather/historical-range", methods=["GET"])
def historical_range():
    date_str = request.args.get("date")
    days_str = request.args.get("days", "1")

    if not date_str:
        return jsonify({"error": "Provide ?date=YYYY-MM-DD"}), 400

    try:
        start_date = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "Invalid format, use YYYY-MM-DD"}), 400

    try:
        days = int(days_str)
        if days < 1:
            raise ValueError
    except ValueError:
        return jsonify({"error": "days must be positive integer"}), 400

    data, err = get_historical_range(start_date, days)

    if err:
        return jsonify({"error": err}), 500

    return jsonify({
        "requested_start_date": start_date.strftime("%Y-%m-%d"),
        "requested_end_date": (start_date + timedelta(days=days - 1)).strftime("%Y-%m-%d"),
        "days_forward": days,
        "location": "Gothenburg",
        "data": data
    }), 200

# Weather forecast for n days forward compared to m years ago plus n days.
# Will be used for the rating score.
@app.route("/weather/gothenburg-compare", methods=["GET"])
def weather_compare():
    days_str = request.args.get("days", "1")
    year_str = request.args.get("years", 1)

    try:
        days = int(days_str)
        if days < 1 or days > 32:
            raise ValueError
    except ValueError:
        return jsonify({"error": "days must be integer between 1 and 16"}), 400

    try:
        years = int(year_str)
        if years < 1 or years > 10:
            raise ValueError
    except ValueError:
        return jsonify({"error": "days must be integer between 1 and 16"}), 400

    lat = 57.7089
    lon = 11.9746

    # Fetch the forecast.
    forecast_url = (
        "https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}"
        "&hourly=temperature_2m,windspeed_10m,precipitation"
        f"&forecast_days={days}"
        "&timezone=auto"
    )

    forecast_res = requests.get(forecast_url)
    if forecast_res.status_code != 200:
        return jsonify({"error": "Forecast API failed", "details": forecast_res.text}), 500

    forecast_json = forecast_res.json()
    forecast_times = forecast_json["hourly"]["time"]
    forecast_temps = [round(t, 1) for t in forecast_json["hourly"]["temperature_2m"]]

    # Historical timestamps, and fetching of old weather data.
    first_ts = datetime.fromisoformat(forecast_times[0])
    hist_start = first_ts.replace(year=first_ts.year - years)

    hist_data, err = get_historical_range(hist_start, days)
    if err:
        return jsonify({"error": err}), 500

    hist_times = hist_data["hourly"]["time"]
    hist_temps = hist_data["hourly"]["temperature_2m"]

    hist_map = {t: temp for t, temp in zip(hist_times, hist_temps)}

    aligned_hist = []
    temp_diff = []

    # Match up hours.
    for f_time, f_temp in zip(forecast_times, forecast_temps):
        dt = datetime.fromisoformat(f_time)
        hist_dt = dt.replace(year=dt.year - years)
        hist_key = hist_dt.strftime("%Y-%m-%dT%H:%M")

        if hist_key in hist_map:
            h_temp = round(hist_map[hist_key], 1)
        else:
            h_temp = None

        aligned_hist.append(h_temp)

        if h_temp is not None:
            temp_diff.append(round(f_temp - h_temp, 1))
        else:
            temp_diff.append(None)

    return jsonify({
        "location": "Gothenburg",
        "days_forward": days,
        "timestamps": forecast_times,
        "forecast_temperature": forecast_temps,
        "historical_temperature": aligned_hist,
        "temperature_difference": temp_diff
    }), 200

# ============================
# Heating & Cooling Degree Days
# ============================

def hdd(temp, base=18):
    """Heating Degree Days: HDD = max(0, base - temp)."""
    return max(0, base - temp)

def cdd(temp, base=18):
    """Cooling Degree Days: CDD = max(0, temp - base)."""
    return max(0, temp - base)


# ============================
# Energy Units
# heating = HDD * 3
# cooling = CDD * 1
# ============================

def energy_units_hdd(hdd_value, heating_factor=3):
    return hdd_value * heating_factor

def energy_units_cdd(cdd_value, cooling_factor=1):
    return cdd_value * cooling_factor


# ==================================================
# Compare DD + Energy Units (Works for ALL temps)
# ==================================================

def compare_degree_days(last_year, this_year, base=18, heating_factor=3, cooling_factor=1):
    """
    Compare HDD, CDD and total energy units.
    Works even if temps are all above or all below base.
    """

    # Normalize input to lists
    if not isinstance(last_year, (list, tuple)):
        last_year = [last_year]
    if not isinstance(this_year, (list, tuple)):
        this_year = [this_year]

    if len(last_year) != len(this_year):
        raise ValueError("Temperature lists must have the same length.")

    # HDD/CDD totals
    last_HDD = sum(hdd(t, base) for t in last_year)
    this_HDD = sum(hdd(t, base) for t in this_year)

    last_CDD = sum(cdd(t, base) for t in last_year)
    this_CDD = sum(cdd(t, base) for t in this_year)

    # Energy totals
    last_heat_units = energy_units_hdd(last_HDD, heating_factor)
    this_heat_units = energy_units_hdd(this_HDD, heating_factor)

    last_cool_units = energy_units_cdd(last_CDD, cooling_factor)
    this_cool_units = energy_units_cdd(this_CDD, cooling_factor)

    # TOTAL energy (heating + cooling)
    last_total_units = last_heat_units + last_cool_units
    this_total_units = this_heat_units + this_cool_units

    # Robust multiplier
    if last_total_units == 0 and this_total_units == 0:
        multiplier = 1.0   # no change, both zero
    elif last_total_units == 0:
        multiplier = float('inf')  # infinite increase
    else:
        multiplier = this_total_units / last_total_units

    return {
        # HDD/CDD
        "last_year_HDD": last_HDD,
        "this_year_HDD": this_HDD,
        "last_year_CDD": last_CDD,
        "this_year_CDD": this_CDD,

        # Energy units
        "last_year_energy_units": last_total_units,
        "this_year_energy_units": this_total_units,
        "difference_energy_units": this_total_units - last_total_units,

        # Multiplier
        "energy_multiplier": multiplier
    }

@app.route("/weather/gothenburg-compare2", methods=["GET"])
def weather_compare2():
    days_str = request.args.get("days", "1")
    year_str = request.args.get("years", 1)

    try:
        days = int(days_str)
        if days < 1 or days > 32:
            raise ValueError
    except ValueError:
        return jsonify({"error": "days must be integer between 1 and 16"}), 400

    try:
        years = int(year_str)
        if years < 1 or years > 10:
            raise ValueError
    except ValueError:
        return jsonify({"error": "years must be integer between 1 and 10"}), 400

    lat = 57.7089
    lon = 11.9746

    # Fetch the forecast.
    forecast_url = (
        "https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}"
        "&hourly=temperature_2m,windspeed_10m,precipitation"
        f"&forecast_days={days}"
        "&timezone=auto"
    )

    forecast_res = requests.get(forecast_url)
    if forecast_res.status_code != 200:
        return jsonify({"error": "Forecast API failed", "details": forecast_res.text}), 500

    forecast_json = forecast_res.json()
    forecast_times = forecast_json["hourly"]["time"]
    forecast_temps = [round(t, 1) for t in forecast_json["hourly"]["temperature_2m"]]

    first_ts = datetime.fromisoformat(forecast_times[0])
    hist_start = first_ts.replace(year=first_ts.year - years)

    hist_data, err = get_historical_range(hist_start, days)
    if err:
        return jsonify({"error": err}), 500

    hist_times = hist_data["hourly"]["time"]
    hist_temps = hist_data["hourly"]["temperature_2m"]

    hist_map = {t: temp for t, temp in zip(hist_times, hist_temps)}

    aligned_hist = []
    temp_diff = []

    forecast_energy_units = []
    historical_energy_units = []
    energy_diff = []
    energy_multiplier = []

    # ---- Energy model ----
    def hdd(temp, base=18): return max(0, base - temp)
    def cdd(temp, base=18): return max(0, temp - base)
    def energy_units(temp, base=18, heat_factor=3, cool_factor=1):
        return hdd(temp, base) * heat_factor + cdd(temp, base) * cool_factor

    # Match hours
    for f_time, f_temp in zip(forecast_times, forecast_temps):
        dt = datetime.fromisoformat(f_time)
        hist_dt = dt.replace(year=dt.year - years)
        hist_key = hist_dt.strftime("%Y-%m-%dT%H:%M")

        if hist_key in hist_map:
            h_temp = round(hist_map[hist_key], 1)
        else:
            h_temp = None

        aligned_hist.append(h_temp)

        if h_temp is not None:
            temp_diff.append(round(f_temp - h_temp, 1))
        else:
            temp_diff.append(None)

        # Forecast energy units
        fe = energy_units(f_temp)
        forecast_energy_units.append(fe)

        if h_temp is not None:
            he = energy_units(h_temp)
            historical_energy_units.append(he)

            diff = fe - he
            energy_diff.append(diff)

            if he == 0 and fe == 0:
                mult = 1.0
            elif he == 0:
                mult = float('inf')
            else:
                mult = fe / he

            # ROUND multiplier
            if mult not in (None, float('inf')):
                mult = round(mult, 2)

            energy_multiplier.append(mult)

        else:
            historical_energy_units.append(None)
            energy_diff.append(None)
            energy_multiplier.append(None)

    return jsonify({
        "location": "Gothenburg",
        "days_forward": days,
        "timestamps": forecast_times,
        "forecast_temperature": forecast_temps,
        "historical_temperature": aligned_hist,
        "temperature_difference": temp_diff,

        # NEW ENERGY PART
        "energy_forecast_units": forecast_energy_units,
        "energy_historical_units": historical_energy_units,
        "energy_difference_units": energy_diff,
        "energy_multiplier": energy_multiplier
    }), 200





# Run only if explicitly ran, not when imported.
if __name__ == "__main__":
    app.run(port=5000)
