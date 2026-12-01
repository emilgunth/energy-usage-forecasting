# data.py
from flask import Blueprint, jsonify, request
import pandas as pd
from datetime import datetime, date, timedelta

# NEW: import regression2 (no Flask in regression2)
import regression2

# -------------------------
# Blueprint (instead of app)
# -------------------------
data_bp = Blueprint("data", __name__)

# Path mapping (unchanged)
file_dict = {
    "A": "DataA.csv",
    "B": "DataB.csv",
    "C": "DataC.csv",
    "D": "DataD.csv",
    "acc": "Accumulated.csv",
}

HIST_YEAR = regression2.HIST_YEAR


def extract_csv(csv_path: str) -> pd.DataFrame:
    hourly = regression2.extract_energy_kwh(csv_path)
    if csv_path != file_dict["acc"]:
        return hourly

    calendar = pd.date_range(f"{HIST_YEAR}-01-01", f"{HIST_YEAR}-12-31", freq="D")
    missing = calendar.difference(hourly["Date"])
    if missing.empty:
        return hourly

    # Fill dates omitted from the aggregate export using the company readings.
    company_rows = [
        regression2.extract_energy_kwh(file_dict[key]).set_index("Date").reindex(missing)
        for key in regression2.COMPANIES
    ]
    total = sum(company_rows).dropna(how="all").rename_axis("Date").reset_index()
    return pd.concat([hourly, total], ignore_index=True).sort_values("Date")


# -------------------------
# Wrapping helpers (range + index wrap)
# -------------------------

def wrap_to_hist_year(d: date | datetime | pd.Timestamp, hist_year: int = HIST_YEAR) -> pd.Timestamp:
    """
    Map a date/datetime/timestamp to the same month/day in hist_year.
    Handles Feb 29 by falling back to Feb 28 in non-leap years.
    """
    ts = pd.Timestamp(d)
    month, day = ts.month, ts.day
    try:
        return pd.Timestamp(year=hist_year, month=month, day=day)
    except ValueError:
        return pd.Timestamp(year=hist_year, month=month, day=28)


def filter_df_wrapped_year(df: pd.DataFrame, startday, endday, hist_year: int = HIST_YEAR) -> pd.DataFrame:
    """
    Filter df (with df['Date'] in hist_year) by a start/end that may cross Dec 31.
    If start<=end within hist_year -> normal filter.
    If start>end (wrap) -> concat [start..Dec31] + [Jan1..end].
    """
    start_ts = pd.to_datetime(startday)
    end_ts = pd.to_datetime(endday)

    start_wrapped = wrap_to_hist_year(start_ts, hist_year=hist_year)
    end_wrapped = wrap_to_hist_year(end_ts, hist_year=hist_year)

    if start_wrapped <= end_wrapped:
        return df[(df["Date"] >= start_wrapped) & (df["Date"] <= end_wrapped)]

    end_of_year = pd.Timestamp(year=hist_year, month=12, day=31)
    start_of_year = pd.Timestamp(year=hist_year, month=1, day=1)

    part1 = df[(df["Date"] >= start_wrapped) & (df["Date"] <= end_of_year)]
    part2 = df[(df["Date"] >= start_of_year) & (df["Date"] <= end_wrapped)]
    return pd.concat([part1, part2], ignore_index=True)


def get_available_hist_dates(calendar_key: str = "acc") -> list[pd.Timestamp]:
    """
    Return sorted unique dates present in the CSV (as pandas Timestamps).
    Uses one file to define the calendar; 'acc' is fine if it contains all days.
    """
    csv_path = file_dict.get(calendar_key, file_dict["acc"])
    df = extract_csv(csv_path)
    dates = (
        pd.to_datetime(df["Date"])
        .dropna()
        .drop_duplicates()
        .sort_values()
        .tolist()
    )
    if not dates:
        raise ValueError(f"No dates found in {csv_path}")
    return dates


def wrap_hist_date_by_index(anchor_date: date, i: int, dates: list[pd.Timestamp]) -> pd.Timestamp:
    """
    Given an anchor historical date and offset i, return dates[(idx+i) % N].
    If anchor_date isn't present (missing day), use the nearest previous available date.
    """
    anchor_ts = pd.Timestamp(anchor_date)

    # exact match
    try:
        start_idx = dates.index(anchor_ts)
        return dates[(start_idx + i) % len(dates)]
    except ValueError:
        pass

    # fallback: nearest previous available date
    prev_indices = [idx for idx, d in enumerate(dates) if d <= anchor_ts]
    start_idx = prev_indices[-1] if prev_indices else 0
    return dates[(start_idx + i) % len(dates)]


# -------------------------
# Transform helpers
# -------------------------

def _sort_hours(frame: pd.DataFrame, dates: pd.Series) -> pd.DataFrame:
    date_order = {day: index for index, day in enumerate(dates)}
    return frame.sort_values(
        ["Date", "Hour"], key=lambda column: column.map(date_order) if column.name == "Date" else column,
    ).reset_index(drop=True)


def to_span(df: pd.DataFrame, startday: str, endday: str) -> pd.DataFrame:
    startday = pd.to_datetime(startday)
    endday = pd.to_datetime(endday)

    df_span = filter_df_wrapped_year(df, startday, endday, hist_year=HIST_YEAR)

    hour_cols = [col for col in df_span.columns if "-" in col]

    result = df_span.melt(
        id_vars=["Date"],
        value_vars=hour_cols,
        var_name="HourRange",
        value_name="kW",
    )

    result.insert(1, "Hour", result["HourRange"].str[:2])
    result = result.drop(columns=["HourRange"])

    result = _sort_hours(result, df_span["Date"])
    result["Date"] = result["Date"].dt.strftime("%Y-%m-%d")

    return result


def accumulated(csv_files):
    dfs = [pd.read_csv(f) for f in csv_files]

    total = sum(
        df[
            [
                "00-01","01-02","02-03","03-04","04-05","05-06","06-07","07-08",
                "08-09","09-10","10-11","11-12","12-13","13-14","14-15","15-16",
                "16-17","17-18","18-19","19-20","20-21","21-22","22-23","23-24"
            ]
        ]
        for df in dfs
    )
    df_droped = total.drop(365)

    return df_droped.to_csv("Accumulated.csv", index=False)


def convert_quarter(df, startday, endday):
    """
    Convert hourly kW values into 15-minute quarters with multipliers:
    Quarter 0: 60%, Quarter 1: 20%, Quarter 2: 15%, Quarter 3: 5%.
    Returns a wide DataFrame with columns: Date, Hour, 00, 15, 30, 45.
    """
    multipliers = [0.6, 0.2, 0.15, 0.05]

    startday = pd.to_datetime(startday)
    endday = pd.to_datetime(endday)
    df_span = filter_df_wrapped_year(df, startday, endday, hist_year=HIST_YEAR)

    hour_cols = [col for col in df_span.columns if "-" in col]

    result = df_span.melt(
        id_vars=["Date"],
        value_vars=hour_cols,
        var_name="HourRange",
        value_name="kW",
    )
    result.insert(1, "Hour", result["HourRange"].str[:2])
    result = result.drop(columns=["HourRange"])
    result = result.sort_values(by=["Date", "Hour"]).reset_index(drop=True)

    repeated = result.loc[result.index.repeat(4)]
    repeated["Quarter"] = repeated.groupby(["Date", "Hour"]).cumcount()

    repeated["kW"] = repeated.apply(
        lambda row: row["kW"] * multipliers[row["Quarter"]], axis=1
    )

    quarter_names = ["00", "15", "30", "45"]
    repeated["Quartername"] = repeated["Quarter"].apply(lambda x: quarter_names[x])

    wide = (
        repeated.pivot_table(
            index=["Date", "Hour"],
            columns="Quartername",
            values="kW",
            aggfunc="first",
        )
        .reset_index()
        .rename_axis(None, axis=1)
    )

    return _sort_hours(wide, df_span["Date"])


def get_company_quarters_for_day(file_key: str, date_str: str) -> pd.DataFrame:
    CSV_PATH = file_dict[file_key]
    df = extract_csv(CSV_PATH)

    qdf = convert_quarter(df, date_str, date_str)

    quarter_cols = ["00", "15", "30", "45"]
    melted = (
        qdf.melt(
            id_vars=["Date", "Hour"],
            value_vars=quarter_cols,
            var_name="Quartername",
            value_name="kW",
        )
        .sort_values(by=["Hour", "Quartername"])
    )

    quarter_order = {"00": 0, "15": 1, "30": 2, "45": 3}
    melted["QuarterIndex"] = melted["Quartername"].map(quarter_order)

    melted["Hour"] = melted["Hour"].astype(int)
    melted["TimeIndex"] = melted["Hour"] * 4 + melted["QuarterIndex"]

    return melted[["TimeIndex", "Hour", "Quartername", "kW"]].reset_index(drop=True)


def build_company_matrix(date_str: str, company_keys=None):
    if company_keys is None:
        company_keys = ["A", "B", "C", "D"]

    dfs = []
    for key in company_keys:
        df_c = get_company_quarters_for_day(key, date_str)
        df_c = df_c.rename(columns={"kW": f"kW_{key}"})
        dfs.append(df_c)

    from functools import reduce

    merged = reduce(
        lambda left, right: pd.merge(left, right, on=["TimeIndex", "Hour", "Quartername"]),
        dfs,
    )

    company_cols = [c for c in merged.columns if c.startswith("kW_")]
    merged["kW_acc"] = merged[company_cols].sum(axis=1)

    return merged, company_cols


def allowed_mask(df: pd.DataFrame) -> pd.Series:
    start_idx = 7 * 4   # 28
    end_idx = 18 * 4   # 72
    return (df["TimeIndex"] >= start_idx) & (df["TimeIndex"] <= end_idx)


# -------------------------
# NEW helpers for regression2 JSON -> quarters (no routes added)
# -------------------------

def _hour_cols():
    return [f"{h:02d}-{h+1:02d}" for h in range(23)] + ["23-24"]


def _forecast_json_to_one_row_hourly_df(forecast_json: list[dict], date_str: str) -> pd.DataFrame:
    """
    forecast_json: list of dicts from regression2.predict_future(...)
    date_str: "YYYY-MM-DD" to select one row

    If the exact YYYY-MM-DD is missing (common around year wrap / timezones),
    fall back to matching on month/day (ignore year), i.e. "as if it was January instead".
    """
    df = pd.DataFrame(forecast_json)
    if df.empty:
        raise ValueError("Regression forecast JSON returned no rows.")

    if "Date" not in df.columns:
        raise ValueError("Regression forecast JSON must contain 'Date'.")

    # Normalize forecast dates
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df[df["Date"].notna()].copy()
    df["DateStr"] = df["Date"].dt.strftime("%Y-%m-%d")

    # 1) Exact match (preferred)
    row = df[df["DateStr"] == date_str].copy()

    # 2) Fallback: match month/day only (wrap-around behavior)
    if row.empty:
        try:
            target = pd.to_datetime(date_str)
        except Exception:
            raise ValueError(f"Invalid date_str='{date_str}', expected YYYY-MM-DD")

        df["month"] = df["Date"].dt.month
        df["day"] = df["Date"].dt.day

        row = df[(df["month"] == target.month) & (df["day"] == target.day)].copy()

        if row.empty:
            # As a last fallback, pick the nearest date (by absolute difference)
            df["absdiff"] = (df["Date"] - target).abs()
            row = df.sort_values("absdiff").head(1).copy()

    # Take exactly one row
    row = row.head(1)

    # Ensure hourly columns
    for c in _hour_cols():
        if c not in row.columns:
            row[c] = 0.0

    out = row[["DateStr"] + _hour_cols()].copy()
    out = out.rename(columns={"DateStr": "Date"}).reset_index(drop=True)
    return out



def _map_row_date_to_hist_year(hourly_row_df: pd.DataFrame, hist_day_ts: pd.Timestamp) -> pd.DataFrame:
    """
    convert_quarter() expects df['Date'] to be in HIST_YEAR (because it filters using wrapped year).
    We rewrite the single row Date into HIST_YEAR month/day.
    """
    out = hourly_row_df.copy()
    out["Date"] = pd.to_datetime(hist_day_ts)
    return out


def _get_company_quarters_for_day_from_regression(
    company: str,
    forecast_json: list[dict],
    future_day_str: str,
    hist_day_str: str,
) -> pd.DataFrame:
    """
    Uses convert_quarter() to do the hourly -> quarter transform, then returns the same long format
    as get_company_quarters_for_day(): TimeIndex, Hour, Quartername, kW
    """
    # 1) pick the forecast row for the given future day
    hourly_row = _forecast_json_to_one_row_hourly_df(forecast_json, future_day_str)

    # 2) rewrite Date into HIST_YEAR day so convert_quarter() can filter correctly
    hist_day_ts = pd.to_datetime(hist_day_str)
    hourly_hist = _map_row_date_to_hist_year(hourly_row, hist_day_ts)

    # 3) quarters (wide): Date, Hour, 00,15,30,45
    qdf = convert_quarter(hourly_hist, hist_day_str, hist_day_str)

    # 4) melt to long w/ TimeIndex
    quarter_cols = ["00", "15", "30", "45"]
    melted = (
        qdf.melt(
            id_vars=["Date", "Hour"],
            value_vars=quarter_cols,
            var_name="Quartername",
            value_name="kW",
        )
        .sort_values(by=["Hour", "Quartername"])
        .reset_index(drop=True)
    )

    quarter_order = {"00": 0, "15": 1, "30": 2, "45": 3}
    melted["QuarterIndex"] = melted["Quartername"].map(quarter_order)

    melted["Hour"] = melted["Hour"].astype(int)
    melted["TimeIndex"] = melted["Hour"] * 4 + melted["QuarterIndex"]

    return melted[["TimeIndex", "Hour", "Quartername", "kW"]].reset_index(drop=True)


def _build_company_matrix_from_regression_for_day(
    future_day_str: str,
    hist_day_str: str,
    company_keys: list[str],
    forecasts_by_company: dict[str, list[dict]],
):
    dfs = []
    for key in company_keys:
        df_c = _get_company_quarters_for_day_from_regression(
            company=key,
            forecast_json=forecasts_by_company[key],
            future_day_str=future_day_str,
            hist_day_str=hist_day_str,
        )
        df_c = df_c.rename(columns={"kW": f"kW_{key}"})
        dfs.append(df_c)

    from functools import reduce
    merged = reduce(
        lambda left, right: pd.merge(left, right, on=["TimeIndex", "Hour", "Quartername"]),
        dfs,
    )

    company_cols = [c for c in merged.columns if c.startswith("kW_")]
    merged["kW_acc"] = merged[company_cols].sum(axis=1)  # accumulated = sum of companies

    return merged, company_cols


# -------------------------
# Routes
# -------------------------

@data_bp.route("/optimised-schedule-auto", methods=["GET"])
def get_optimised_schedule_auto():
    date_str = request.args.get("date")
    max_iter_str = request.args.get("maxIterations", "500")
    only_metrics_str = request.args.get("onlyMetrics", "false")
    production_str = request.args.get("production", "false")

    if not date_str:
        return jsonify({"error": "Missing 'date' parameter"}), 400

    try:
        max_iterations = int(max_iter_str)
    except ValueError:
        return jsonify({"error": "maxIterations must be an integer"}), 400

    if max_iterations <= 0:
        return jsonify({"error": "maxIterations must be > 0"}), 400

    only_metrics = only_metrics_str.lower() in ("true", "1", "yes")
    production = production_str.lower() in ("true", "1", "yes")

    try:
        df, company_cols = build_company_matrix(date_str)
        df_original = df.copy()

        df_optimised, iterations_used, outside_peak = optimise_until_threshold(
            df, company_cols, max_iterations=max_iterations
        )

        if production:
            df_q = df_optimised[["Hour", "Quartername", "kW_acc"]].copy()

            quarter_wide = (
                df_q.pivot_table(
                    index="Hour",
                    columns="Quartername",
                    values="kW_acc",
                    aggfunc="first",
                )
                .reset_index()
                .rename_axis(None, axis=1)
            )

            quarter_wide["Date"] = pd.to_datetime(date_str)
            quarter_wide["Hour"] = quarter_wide["Hour"].apply(lambda h: f"{int(h):02d}")

            quarter_cols = ["00", "15", "30", "45"]
            for qc in quarter_cols:
                if qc not in quarter_wide.columns:
                    quarter_wide[qc] = 0.0

            quarter_wide = quarter_wide[["Date", "Hour"] + quarter_cols]
            quarter_wide[quarter_cols] = quarter_wide[quarter_cols].round(1)

            import json
            return jsonify(json.loads(quarter_wide.to_json(orient="records")))

        kW_cols = company_cols + ["kW_acc"]
        df_original[kW_cols] = df_original[kW_cols].round(1)
        df_optimised[kW_cols] = df_optimised[kW_cols].round(1)

        def compute_metrics(x: pd.DataFrame):
            all_max = float(x["kW_acc"].max())
            all_min = float(x["kW_acc"].min())
            all_std = float(x["kW_acc"].std())
            all_sum = float(x["kW_acc"].sum())

            mask = allowed_mask(x)
            xw = x[mask]

            if xw.empty:
                win_max = win_min = win_std = win_sum = None
            else:
                win_max = float(xw["kW_acc"].max())
                win_min = float(xw["kW_acc"].min())
                win_std = float(xw["kW_acc"].std())
                win_sum = float(xw["kW_acc"].sum())

            return {
                "max_kW_acc": all_max,
                "min_kW_acc": all_min,
                "std_kW_acc": all_std,
                "sum_kW_acc": all_sum,
                "max_kW_acc_07_18": win_max,
                "min_kW_acc_07_18": win_min,
                "std_kW_acc_07_18": win_std,
                "sum_kW_acc_07_18": win_sum,
            }

        metrics_original = compute_metrics(df_original)
        metrics_optimised = compute_metrics(df_optimised)

        if only_metrics:
            return jsonify({
                "date": date_str,
                "iterations_used": iterations_used,
                "outside_peak_kW_acc": outside_peak,
                "metrics": {"original": metrics_original, "optimised": metrics_optimised},
            })

        return jsonify({
            "date": date_str,
            "iterations_used": iterations_used,
            "outside_peak_kW_acc": outside_peak,
            "metrics": {"original": metrics_original, "optimised": metrics_optimised},
            "original": df_original.to_dict(orient="records"),
            "optimised": df_optimised.to_dict(orient="records"),
        })

    except Exception as e:
        return jsonify({"error": "Failed to compute auto-optimised schedule", "details": str(e)}), 500


@data_bp.route("/data", methods=["GET"])
def get_data():
    startday = request.args.get("start")
    endday = request.args.get("end")
    file = request.args.get("file", "acc")

    if not startday or not endday:
        return jsonify({
            "error": "Missing 'start' or 'end'. Use /data?start=YYYY-MM-DD&end=YYYY-MM-DD"
        }), 400

    try:
        start_dt = datetime.strptime(startday, "%Y-%m-%d")
        end_dt = datetime.strptime(endday, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "Invalid date format, use YYYY-MM-DD"}), 400

    CSV_PATH = file_dict.get(file)
    if CSV_PATH is None:
        return jsonify({"error": f"Unknown file key '{file}'"}), 400
    df = extract_csv(CSV_PATH)
    span_df = to_span(df, start_dt, end_dt)

    return jsonify(span_df.to_dict(orient="records"))


@data_bp.route("/data-quarter", methods=["GET"])
def get_data_quarter():
    startday = request.args.get("start")
    endday = request.args.get("end")
    file = request.args.get("file")

    if not startday or not endday:
        return jsonify({"error": "Missing 'start' or 'end' query parameters."}), 400

    CSV_PATH = file_dict.get(file)
    if CSV_PATH is None:
        return jsonify({"error": f"Unknown file key '{file}'"}), 400

    try:
        start_dt = datetime.strptime(startday, "%Y-%m-%d")
        end_dt = datetime.strptime(endday, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "Invalid date format, use YYYY-MM-DD"}), 400

    try:
        df = extract_csv(CSV_PATH)
        quarter_df = convert_quarter(df, start_dt, end_dt)
        import json
        return jsonify(json.loads(quarter_df.to_json(orient="records")))
    except Exception as e:
        return jsonify({"error": "Failed to convert to quarter data", "details": str(e)}), 500


def optimise_until_threshold(
    df: pd.DataFrame,
    company_cols,
    max_iterations: int = 500,
    tolerance: float = 1e-6,
):
    df = df.copy()

    mask_window = allowed_mask(df)
    mask_outside = ~mask_window

    if df[mask_outside].empty:
        outside_peak = float(df["kW_acc"].max())
    else:
        outside_peak = float(df.loc[mask_outside, "kW_acc"].max())

    iterations_used = 0

    for _ in range(max_iterations):
        df_window = df[mask_window]
        if df_window.empty:
            break

        window_max = float(df_window["kW_acc"].max())
        if window_max < outside_peak - tolerance:
            break

        idx_max = df_window["kW_acc"].idxmax()
        idx_min = df_window["kW_acc"].idxmin()

        if idx_max == idx_min:
            break

        changed_this_iter = False

        for col in company_cols:
            current = df.at[idx_max, col]
            move_amount = 0.15 * current
            if abs(move_amount) < tolerance:
                continue

            df.at[idx_max, col] -= move_amount
            df.at[idx_min, col] += move_amount
            changed_this_iter = True

        if not changed_this_iter:
            break

        df["kW_acc"] = df[company_cols].sum(axis=1)
        iterations_used += 1

    return df, iterations_used, outside_peak


def optimise_single_day_to_quarters(
    hist_date_str: str,
    future_date_str: str,
    company_keys=None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, int]:
    if company_keys is None:
        company_keys = ["A", "B", "C", "D"]

    df, company_cols = build_company_matrix(hist_date_str, company_keys=company_keys)
    df_original = df.copy()

    df_opt, iterations_used, _outside_peak = optimise_until_threshold(
        df,
        company_cols,
        max_iterations=500,
    )

    df_q = df_opt[["Hour", "Quartername", "kW_acc"]].copy()

    quarter_wide = (
        df_q.pivot_table(
            index="Hour",
            columns="Quartername",
            values="kW_acc",
            aggfunc="first",
        )
        .reset_index()
        .rename_axis(None, axis=1)
    )

    quarter_cols = ["00", "15", "30", "45"]
    for qc in quarter_cols:
        if qc not in quarter_wide.columns:
            quarter_wide[qc] = 0.0

    quarter_wide["Date"] = future_date_str
    quarter_wide["Hour"] = quarter_wide["Hour"].apply(lambda h: f"{int(h):02d}")
    quarter_wide[quarter_cols] = quarter_wide[quarter_cols].round(1)
    quarter_wide = quarter_wide[["Date", "Hour"] + quarter_cols]

    return quarter_wide, df_original, df_opt, iterations_used


@data_bp.route("/forecast", methods=["GET"])
def get_forecast():
    """Return hourly forecasts, including an option to isolate the fitted component."""
    company = request.args.get("company", "acc")
    component = request.args.get("component", "full")
    default_start = datetime.now(regression2.LOCAL_TIMEZONE).date().isoformat()
    try:
        start = datetime.strptime(request.args.get("start", default_start), "%Y-%m-%d").date()
        days = int(request.args.get("days", "2"))
        if not 1 <= days <= regression2.MAX_FORECAST_DAYS:
            raise ValueError
    except ValueError:
        return jsonify({"error": "Use start=YYYY-MM-DD and days between 1 and 14."}), 400
    if company not in file_dict or component not in ("full", "regression"):
        return jsonify({"error": "Use company=A, B, C, D or acc and component=full or regression."}), 400

    companies = regression2.COMPANIES if company == "acc" else [company]
    forecasts, source = regression2.predict_companies(
        companies, days, start, return_full=component == "full",
    )
    hourly = pd.concat(pd.DataFrame(rows) for rows in forecasts.values())
    rows = hourly.groupby("Date", as_index=False)[regression2.HOURLY_COLS].sum()
    return jsonify({
        "temperature_source": source,
        "component": component,
        "data": rows.to_dict(orient="records"),
    })


def _forecast_quarter_rows(frame: pd.DataFrame) -> list[dict]:
    quarter_cols = ["00", "15", "30", "45"]
    wide = frame.pivot(index=["Date", "Hour"], columns="Quartername", values="kW_acc")
    wide = wide.reindex(columns=quarter_cols, fill_value=0).round(1).reset_index()
    wide["Hour"] = wide["Hour"].map(lambda hour: f"{hour:02d}")
    return wide.to_dict(orient="records")


@data_bp.route("/optimised-range-production", methods=["GET"])
def get_optimised_range_production():
    start_str = request.args.get("start")
    days_str = request.args.get("days", "2")
    metrics_str = request.args.get("metrics", "false")
    companies_param = request.args.get("companies")

    if not start_str:
        return jsonify({"error": "Missing 'start' parameter (YYYY-MM-DD)."}), 400

    try:
        days = int(days_str)
    except ValueError:
        return jsonify({"error": "days must be an integer (e.g. 2 or 14)."}), 400

    if days not in (2, 14):
        return jsonify({"error": "days must be either 2 or 14."}), 400

    metrics_flag = metrics_str.lower() in ("true", "1", "yes")
    include_forecast = request.args.get("include_forecast") == "true"

    def parse_company_keys(param: str | None):
        default_keys = ["A", "B", "C", "D"]
        if not param:
            return default_keys

        raw = [p.strip().lower() for p in param.split(",") if p.strip()]
        if "acc" in raw:
            return default_keys

        mapping = {"a": "A", "b": "B", "c": "C", "d": "D"}
        keys: list[str] = []
        for r in raw:
            if r in mapping and mapping[r] not in keys:
                keys.append(mapping[r])
        return keys or default_keys

    company_keys = parse_company_keys(companies_param)

    try:
        future_start = datetime.strptime(start_str, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"error": "Invalid 'start' format, use YYYY-MM-DD."}), 400

    # Build calendar once (2024 date list). This is what enables true wrap-around.
    try:
        available_dates = get_available_hist_dates("acc")
    except Exception as e:
        return jsonify({"error": "Failed to load historical calendar", "details": str(e)}), 500

    # Anchor historical date: same month/day in 2024 (with Feb-29 safety)
    try:
        hist_anchor = future_start.replace(year=HIST_YEAR)
    except ValueError:
        # e.g. Feb 29 -> fallback
        hist_anchor = (future_start - timedelta(days=1)).replace(year=HIST_YEAR)

    try:
        forecasts_by_company, source = regression2.predict_companies(company_keys, days, future_start)
    except Exception as e:
        return jsonify({"error": "Failed to generate regression forecasts", "details": str(e)}), 500

    originals_list = []
    optimised_list = []
    iterations_by_day: dict[str, int] = {}

    try:
        for i in range(days):
            future_day = future_start + timedelta(days=i)
            future_day_str = future_day.strftime("%Y-%m-%d")

            # TRUE WRAP: advance through the 2024 calendar by index, modulo length
            hist_day_ts = wrap_hist_date_by_index(hist_anchor, i, available_dates)
            hist_day_str = hist_day_ts.strftime("%Y-%m-%d")

            # -----------------------------
            # NEW: build matrix FROM REGRESSION (not CSV) for this day, then optimise
            # -----------------------------
            df_day, company_cols = _build_company_matrix_from_regression_for_day(
                future_day_str=future_day_str,
                hist_day_str=hist_day_str,
                company_keys=company_keys,
                forecasts_by_company=forecasts_by_company,
            )
            df_orig = df_day.copy()

            df_opt, iters, _outside_peak = optimise_until_threshold(
                df_day,
                company_cols,
                max_iterations=500,
            )

            originals_list.append(df_orig.assign(Date=future_day_str))
            optimised_list.append(df_opt.assign(Date=future_day_str))
            iterations_by_day[future_day_str] = int(iters)

        df_optimised_all = pd.concat(optimised_list, ignore_index=True)
        data_list = _forecast_quarter_rows(df_optimised_all)
        if not metrics_flag and not include_forecast:
            return jsonify(data_list)

        df_original_all = pd.concat(originals_list, ignore_index=True)
        payload = {"data": data_list}
        if include_forecast:
            payload["forecast"] = _forecast_quarter_rows(df_original_all)
            payload["temperature_source"] = source
        if not metrics_flag:
            return jsonify(payload)

        def compute_metrics(x: pd.DataFrame):
            all_max = float(x["kW_acc"].max())
            all_min = float(x["kW_acc"].min())
            all_std = float(x["kW_acc"].std())
            all_sum = float(x["kW_acc"].sum())

            mask = allowed_mask(x)
            xw = x[mask]

            if xw.empty:
                win_max = win_min = win_std = win_sum = None
            else:
                win_max = float(xw["kW_acc"].max())
                win_min = float(xw["kW_acc"].min())
                win_std = float(xw["kW_acc"].std())
                win_sum = float(xw["kW_acc"].sum())

            return {
                "max_kW_acc": all_max,
                "min_kW_acc": all_min,
                "std_kW_acc": all_std,
                "sum_kW_acc": all_sum,
                "max_kW_acc_07_18": win_max,
                "min_kW_acc_07_18": win_min,
                "std_kW_acc_07_18": win_std,
                "sum_kW_acc_07_18": win_sum,
            }

        metrics_original = compute_metrics(df_original_all)
        metrics_optimised = compute_metrics(df_optimised_all)

        iterations_total = int(sum(iterations_by_day.values()))

        return jsonify({
            "start": start_str,
            "days": days,
            "companies": company_keys,
            "iterations_total": iterations_total,
            "iterations_by_day": iterations_by_day,
            "metrics": {"original": metrics_original, "optimised": metrics_optimised},
            **payload,
        })

    except Exception as e:
        return jsonify({"error": "Failed to generate optimised range", "details": str(e)}), 500
