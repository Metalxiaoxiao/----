import argparse
import os
from typing import Dict, Any, List

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX
from common.io_utils import read_json, write_json, ensure_dir
from common.viz import save_timeseries_plot


def to_df(arr: List[Dict[str, Any]], name: str) -> pd.DataFrame:
    df = pd.DataFrame(arr)
    df = df.rename(columns={"value": name})
    return df[["year", name]]


def merge_series(series: Dict[str, List[Dict[str, Any]]], keys: List[str]) -> pd.DataFrame:
    frames = []
    for k in keys:
        if k in series:
            frames.append(to_df(series[k], k))
    if not frames:
        return pd.DataFrame(columns=["year"] + keys)
    df = frames[0]
    for f in frames[1:]:
        df = df.merge(f, on="year", how="outer")
    return df.sort_values("year").reset_index(drop=True)


def last_cagr(s: pd.Series, years: int = 3) -> float:
    s = s.dropna()
    if len(s) < 2:
        return 0.0
    tail = s.iloc[-min(years, len(s)) :]
    start, end = float(tail.iloc[0]), float(tail.iloc[-1])
    n = len(tail) - 1
    if n <= 0 or start <= 0:
        return 0.0
    return (end / start) ** (1.0 / n) - 1.0


def forecast_series(base: pd.Series, horizon: int) -> List[float]:
    growth = last_cagr(base, years=3)
    vals = [float(base.iloc[-1])]
    for _ in range(horizon):
        vals.append(vals[-1] * (1 + growth))
    return vals[1:]


def estimate_consumption_cross_section(countries: List[Dict[str, Any]]) -> Dict[str, float]:
    # Estimate alpha, beta in consumption ~ alpha * GDPpc^beta using latest available year across countries
    rows = []
    for c in countries:
        s = c["series"]
        if "per_pet_consumption" in s and "gdp_per_capita" in s:
            cons = pd.DataFrame(s["per_pet_consumption"]).dropna()
            gdp = pd.DataFrame(s["gdp_per_capita"]).dropna()
            m = cons.merge(gdp, on="year", how="inner", suffixes=("_c", "_g"))
            if not m.empty:
                rows.append(m.iloc[[-1]][["value_c", "value_g"]].rename(columns={"value_c": "cons", "value_g": "gdp"}))
    if not rows:
        return {"alpha": 1.0, "beta": 0.0}
    X = np.log(pd.concat(rows)["gdp"].values)
    y = np.log(pd.concat(rows)["cons"].values)
    X = np.vstack([np.ones_like(X), X]).T
    # OLS
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    alpha = float(np.exp(coef[0])); beta = float(coef[1])
    return {"alpha": alpha, "beta": beta}


def run(input_path: str, out_dir: str, fig_dir: str) -> None:
    ensure_dir(out_dir)
    ensure_dir(fig_dir)
    data = read_json(input_path)
    countries = data["countries"]
    horizon = int(data["model"]["forecast_horizon"])  # years
    weight_method = data["model"].get("weight_method", "gdp_per_capita")

    cons_model = estimate_consumption_cross_section(countries)

    country_outputs = []
    global_hist = []

    for c in countries:
        name = c["country"]
        s = c["series"]
        df = merge_series(s, ["cats", "dogs", "per_pet_consumption", "demand", "gdp_per_capita"])
        if "demand" not in df or df["demand"].isna().all():
            # Build demand from population and consumption
            if "per_pet_consumption" not in df or df["per_pet_consumption"].isna().all():
                # infer consumption from GDP per capita
                if "gdp_per_capita" in df:
                    df["per_pet_consumption"] = cons_model["alpha"] * (df["gdp_per_capita"].astype(float) ** cons_model["beta"])
                else:
                    df["per_pet_consumption"] = 200.0  # fallback
            total_pets = df[["cats", "dogs"]].fillna(0).sum(axis=1)
            df["demand"] = total_pets * df["per_pet_consumption"].fillna(method="ffill").fillna(method="bfill")
        df = df.sort_values("year")

        # Global history accumulation
        global_hist.append(df[["year", "demand"]].rename(columns={"demand": name}))

        # Forecast components if needed
        last_year = int(df["year"].max())
        fut_years = [last_year + i for i in range(1, horizon + 1)]

        # Forecast cats/dogs and consumption to build demand forecast
        cats_f = forecast_series(df["cats"].dropna()) if "cats" in df and not df["cats"].dropna().empty else [0]*horizon
        dogs_f = forecast_series(df["dogs"].dropna()) if "dogs" in df and not df["dogs"].dropna().empty else [0]*horizon

        if "per_pet_consumption" in df and not df["per_pet_consumption"].dropna().empty:
            cons_f = forecast_series(df["per_pet_consumption"].dropna())
        elif "gdp_per_capita" in df and not df["gdp_per_capita"].dropna().empty:
            gdp_f = forecast_series(df["gdp_per_capita"].dropna())
            last_cons = float(df["per_pet_consumption"].dropna().iloc[-1]) if "per_pet_consumption" in df and not df["per_pet_consumption"].dropna().empty else None
            # Use inferred model for future consumption from GDP
            cons_f = [cons_model["alpha"] * (g ** cons_model["beta"]) for g in gdp_f]
            if last_cons is not None and cons_f and cons_f[0] < 0.5 * last_cons:
                cons_f = [max(cf, 0.5 * last_cons) for cf in cons_f]
        else:
            cons_f = [200.0] * horizon

        demand_f = [(cats_f[i] + dogs_f[i]) * cons_f[i] for i in range(horizon)]

        country_outputs.append({
            "country": name,
            "history": {"year": df["year"].tolist(), "demand": [float(x) for x in df["demand"].tolist()]},
            "forecast": {"year": fut_years, "demand": [float(x) for x in demand_f]}
        })

    # Build global history total
    if global_hist:
        ref = global_hist[0][["year"]].copy()
        for gh in global_hist:
            ref = ref.merge(gh, on="year", how="outer")
        ref = ref.sort_values("year")
        ref["global_demand"] = ref.drop(columns=["year"]).sum(axis=1, skipna=True)
    else:
        ref = pd.DataFrame(columns=["year", "global_demand"])

    # Global ARIMA as validation
    global_forecast = None
    if not ref.dropna(subset=["global_demand"]).empty:
        y = ref.dropna(subset=["global_demand"]).copy()
        # Exog: weighted GDPpc index
        weights = []
        for c in countries:
            s = c["series"]
            if "gdp_per_capita" in s:
                g = pd.DataFrame(s["gdp_per_capita"]).rename(columns={"value": c["country"]})
                weights.append(g)
        exog = None
        if weights:
            ex = weights[0]
            for w in weights[1:]:
                ex = ex.merge(w, on="year", how="outer")
            ex = ex.sort_values("year").fillna(method="ffill")
            if weight_method == "gdp_per_capita":
                wts = ex.drop(columns=["year"]).iloc[-1]
                wts = wts / wts.sum()
            else:
                wts = pd.Series(1.0, index=ex.drop(columns=["year"]).columns)
                wts = wts / wts.sum()
            ex["gdp_weighted_index"] = (ex.drop(columns=["year"]) * wts).sum(axis=1)
            ex = ex.merge(y[["year"]], on="year", how="right")
            exog = ex[["gdp_weighted_index"]]
        try:
            model = SARIMAX(y["global_demand"].astype(float), order=(1,1,1), exog=exog, enforce_stationarity=False, enforce_invertibility=False)
            res = model.fit(disp=False)
            pred = res.get_forecast(steps=horizon, exog=pd.DataFrame({"gdp_weighted_index": [exog.iloc[-1,0]]*horizon}) if exog is not None else None)
            global_forecast = [float(v) for v in pred.predicted_mean.values]
        except Exception:
            global_forecast = None

    # Aggregate per-country forecasts as main global forecast
    years_set = set()
    for co in country_outputs:
        years_set.update(co["forecast"]["year"])
    fut_years = sorted(list(years_set))
    agg = {y: 0.0 for y in fut_years}
    for co in country_outputs:
        for y, v in zip(co["forecast"]["year"], co["forecast"]["demand"]):
            agg[y] += float(v)

    # Visualization
    hist_plot = ref[["year", "global_demand"]].rename(columns={"global_demand": "GlobalDemand"}) if not ref.empty else pd.DataFrame({"year": [], "GlobalDemand": []})
    plot_df = hist_plot.copy()
    plot_df[f"GlobalDemand_forecast_sum"] = [np.nan]*len(plot_df)
    if fut_years:
        fut_plot = pd.DataFrame({"year": fut_years, "GlobalDemand_forecast_sum": [agg[y] for y in fut_years]})
        plot_df = pd.concat([plot_df, fut_plot], axis=0, ignore_index=True)
    save_timeseries_plot(plot_df, "year", ["GlobalDemand"], "Global Pet Food Demand (sum of countries)", os.path.join(fig_dir, "global_demand.png"), forecast_cols=["GlobalDemand_forecast_sum"]) 

    outputs = {
        "countries": country_outputs,
        "global": {
            "history": {"year": ref["year"].tolist() if not ref.empty else [], "demand": ref["global_demand"].fillna(0).astype(float).tolist() if not ref.empty else []},
            "forecast_sum": {"year": fut_years, "demand": [agg[y] for y in fut_years]},
            "forecast_arimax": {"year": fut_years, "demand": global_forecast} if global_forecast is not None else None
        },
        "notes": {
            "consumption_model": cons_model,
            "weight_method": weight_method,
            "main_forecast": "forecast_sum"
        }
    }

    write_json(outputs, os.path.join(out_dir, "forecast_global.json"))
    print("Q2 completed. Outputs saved to:", out_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default=os.path.join(os.path.dirname(__file__), "example_input.json"))
    parser.add_argument("--out", type=str, default=os.path.join(os.path.dirname(__file__), "outputs"))
    parser.add_argument("--fig", type=str, default=os.path.join(os.path.dirname(__file__), "figures"))
    args = parser.parse_args()
    run(args.input, args.out, args.fig)
