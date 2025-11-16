import argparse
import os
from typing import Dict, Any, List, Tuple

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.api import VAR
from common.io_utils import read_json, write_json, ensure_dir
from common.viz import save_timeseries_plot


def to_df(series: Dict[str, List[Dict[str, Any]]]) -> pd.DataFrame:
    frames = []
    for name, arr in series.items():
        s = pd.DataFrame(arr)
        s = s.rename(columns={"value": name})
        frames.append(s[["year", name]])
    if not frames:
        return pd.DataFrame(columns=["year"])
    df = frames[0]
    for f in frames[1:]:
        df = pd.merge(df, f, on="year", how="outer")
    return df.sort_values("year").reset_index(drop=True)


def ols_fit(endog: pd.Series, exog_cols: List[str], df: pd.DataFrame):
    X = sm.add_constant(df[exog_cols].astype(float))
    y = endog.astype(float)
    model = sm.OLS(y, X, missing='drop').fit()
    return model


def carry_forward(series: pd.Series, horizon: int) -> List[float]:
    vals = [float(series.dropna().iloc[-1]) if not series.dropna().empty else 0.0]
    for _ in range(horizon):
        vals.append(vals[-1])
    return vals[1:]


def run(input_path: str, out_dir: str, fig_dir: str) -> None:
    ensure_dir(out_dir)
    ensure_dir(fig_dir)
    data = read_json(input_path)
    series = data["series"]
    horizon = int(data["model"]["forecast_horizon"])  # years

    df = to_df(series)

    required = ["production", "exports", "china_pet_total", "global_demand", "manufacturing_capacity_index", "exchange_rate", "raw_materials_price"]
    miss = [k for k in required if k not in df]
    if miss:
        raise ValueError(f"Missing required historical series: {miss}")

    # Fit system equations (OLS)
    prod_model = ols_fit(df["production"], ["china_pet_total", "manufacturing_capacity_index", "raw_materials_price"], df)
    exp_model = ols_fit(df["exports"], ["global_demand", "exchange_rate", "production"], df)

    # Fit VAR as alternative on core variables
    var_cols = ["production", "exports", "global_demand", "china_pet_total"]
    var_df = df[var_cols].dropna()
    var_forecast = None
    var_order = None
    if len(var_df) >= 8:
        try:
            model_var = VAR(var_df)
            sel = model_var.select_order(maxlags=2)
            lag = sel.aic or 1
            if isinstance(lag, dict):
                lag = lag.get('aic', 1)
            lag = int(lag) if lag else 1
            res_var = model_var.fit(maxlags=2, ic='aic')
            var_order = int(res_var.k_ar)
            var_pred = res_var.forecast(var_df.values[-var_order:], steps=horizon)
            var_forecast = {"production": var_pred[:, 0].tolist(), "exports": var_pred[:, 1].tolist()}
        except Exception:
            var_forecast = None
            var_order = None

    last_year = int(df["year"].max())
    fut_years = [last_year + i for i in range(1, horizon + 1)]

    # Prepare future exog via carry-forward
    china_pet_f = carry_forward(df["china_pet_total"], horizon)
    cap_f = carry_forward(df["manufacturing_capacity_index"], horizon)
    raw_f = carry_forward(df["raw_materials_price"], horizon)
    global_dem_f = carry_forward(df["global_demand"], horizon)
    fx_f = carry_forward(df["exchange_rate"], horizon)

    # Forecast with system equations iteratively
    prod_f = []
    exp_f = []
    prod_last = float(df["production"].dropna().iloc[-1])
    for i in range(horizon):
        Xp = sm.add_constant(pd.DataFrame({
            "china_pet_total": [china_pet_f[i]],
            "manufacturing_capacity_index": [cap_f[i]],
            "raw_materials_price": [raw_f[i]]
        }))
        p_hat = float(prod_model.predict(Xp)[0])
        prod_f.append(p_hat)
        Xe = sm.add_constant(pd.DataFrame({
            "global_demand": [global_dem_f[i]],
            "exchange_rate": [fx_f[i]],
            "production": [p_hat]
        }))
        e_hat = float(exp_model.predict(Xe)[0])
        exp_f.append(e_hat)
        prod_last = p_hat

    # Ensemble
    if var_forecast is not None:
        ens_prod = [float((prod_f[i] + var_forecast["production"][i]) / 2.0) for i in range(horizon)]
        ens_exp = [float((exp_f[i] + var_forecast["exports"][i]) / 2.0) for i in range(horizon)]
    else:
        ens_prod, ens_exp = prod_f, exp_f

    # Plots
    plot_df = df[["year", "production", "exports"]].copy()
    fut_df = pd.DataFrame({"year": fut_years, "production_forecast": ens_prod, "exports_forecast": ens_exp})
    plot_full = pd.merge(plot_df, fut_df, on="year", how="outer").sort_values("year")
    save_timeseries_plot(plot_full, "year", ["production"], "China Pet Food Production (historical & forecast)", os.path.join(fig_dir, "production.png"), forecast_cols=["production_forecast"])
    save_timeseries_plot(plot_full, "year", ["exports"], "China Pet Food Exports (historical & forecast)", os.path.join(fig_dir, "exports.png"), forecast_cols=["exports_forecast"])

    diagnostics = {
        "ols": {
            "production": {"r2": float(prod_model.rsquared), "coefficients": {k: float(v) for k, v in prod_model.params.to_dict().items()}},
            "exports": {"r2": float(exp_model.rsquared), "coefficients": {k: float(v) for k, v in exp_model.params.to_dict().items()}}
        },
        "var": {"order": var_order}
    }
    write_json(diagnostics, os.path.join(out_dir, "diagnostics.json"))

    outputs = {
        "years": fut_years,
        "system": {"production": [float(x) for x in prod_f], "exports": [float(x) for x in exp_f]},
        "var": var_forecast,
        "ensemble": {"production": [float(x) for x in ens_prod], "exports": [float(x) for x in ens_exp]}
    }
    write_json(outputs, os.path.join(out_dir, "forecast.json"))

    print("Q3 completed. Outputs saved to:", out_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default=os.path.join(os.path.dirname(__file__), "example_input.json"))
    parser.add_argument("--out", type=str, default=os.path.join(os.path.dirname(__file__), "outputs"))
    parser.add_argument("--fig", type=str, default=os.path.join(os.path.dirname(__file__), "figures"))
    args = parser.parse_args()
    run(args.input, args.out, args.fig)
