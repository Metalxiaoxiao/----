import argparse
import os
from typing import Dict, Any, List

import numpy as np
import pandas as pd
import statsmodels.api as sm
from common.io_utils import read_json, write_json, ensure_dir
from common.viz import save_timeseries_plot


def series_to_df(series: Dict[str, List[Dict[str, Any]]], keys: List[str]) -> pd.DataFrame:
    frames = []
    for k in keys:
        if k in series:
            s = pd.DataFrame(series[k]).rename(columns={"value": k})
            frames.append(s[["year", k]])
    if not frames:
        return pd.DataFrame(columns=["year"])
    df = frames[0]
    for f in frames[1:]:
        df = df.merge(f, on="year", how="outer")
    return df.sort_values("year").reset_index(drop=True)


def fit_break_reg(df: pd.DataFrame, y_col: str, x_cols: List[str], break_years: List[int] | None):
    X = df[x_cols].copy()
    if break_years:
        for by in break_years:
            X[f"break_{by}"] = (df["year"] >= by).astype(int)
            for c in x_cols:
                X[f"{c}_post_{by}"] = X[c] * X[f"break_{by}"]
    X = sm.add_constant(X)
    y = df[y_col].astype(float)
    model = sm.OLS(y, X, missing='drop').fit()
    return model


def apply_scenario(baseline: List[float], years: List[int], base_vars: pd.DataFrame, x_cols: List[str],
                   model: sm.regression.linear_model.RegressionResultsWrapper, scenario: Dict[str, Any]):
    deltas = {
        "tariff_rate": scenario.get("tariff_rate_delta_pp", 0.0),
        "nontariff_index": scenario.get("nontariff_index_delta", 0.0),
        "profit_margin": scenario.get("profit_margin_delta_pp", 0.0),
        "rnd_ratio": scenario.get("rnd_ratio_delta_pp", 0.0),
        "env_compliance_cost": scenario.get("env_compliance_cost_delta", 0.0)
    }
    start_year = int(scenario["start_year"])
    df_fut = base_vars.copy()
    for i, y in enumerate(years):
        for k, dv in deltas.items():
            if y >= start_year and k in df_fut.columns:
                df_fut.loc[df_fut["year"] == y, k] = df_fut.loc[df_fut["year"] == y, k].astype(float) + float(dv)
    # Construct design matrix like training
    X = df_fut[x_cols].copy()
    for by in [c for c in model.params.index if str(c).startswith('break_')]:
        byear = int(str(by).split('_')[-1])
        X[by] = (df_fut["year"] >= byear).astype(int)
    for c in x_cols:
        for by in [p for p in model.params.index if p.startswith(f"{c}_post_")]:
            byear = int(by.split('_')[-1])
            X[by] = X[c] * (df_fut["year"] >= byear).astype(int)
    X = sm.add_constant(X, has_constant='add')
    impact = model.predict(X) - model.predict(sm.add_constant(base_vars[x_cols], has_constant='add'))
    return [float(baseline[i] + impact.iloc[i]) for i in range(len(years))]


def run(input_path: str, out_dir: str, fig_dir: str) -> None:
    ensure_dir(out_dir)
    ensure_dir(fig_dir)
    data = read_json(input_path)

    target = data["series"].get("target", "exports")
    hist_keys = [target, "tariff_rate", "nontariff_index", "profit_margin", "rnd_ratio", "market_concentration", "env_compliance_cost"]
    hist = series_to_df(data["series"], hist_keys)
    break_years = data["series"].get("policy_change_points", [])

    # Fit regression with structural breaks (through interaction terms)
    x_cols = ["tariff_rate", "nontariff_index", "profit_margin", "rnd_ratio", "env_compliance_cost"]
    model = fit_break_reg(hist.dropna(subset=[target]), target, x_cols, break_years)

    baseline = data.get("baseline", {})
    years = baseline.get("years")
    if not years:
        last_year = int(hist["year"].max())
        years = [last_year + 1, last_year + 2, last_year + 3]
    baseline_vals = baseline.get(target)
    if not baseline_vals:
        # flat baseline = last observed
        baseline_vals = [float(hist[target].dropna().iloc[-1])] * len(years)

    # Build future x vars by carry-forward of last observed
    last_row = hist.dropna().iloc[-1]
    fut_vars = pd.DataFrame({
        "year": years,
        "tariff_rate": [float(last_row.get("tariff_rate", 0.0))] * len(years),
        "nontariff_index": [float(last_row.get("nontariff_index", 0.0))] * len(years),
        "profit_margin": [float(last_row.get("profit_margin", 0.0))] * len(years),
        "rnd_ratio": [float(last_row.get("rnd_ratio", 0.0))] * len(years),
        "market_concentration": [float(last_row.get("market_concentration", 0.0))] * len(years),
        "env_compliance_cost": [float(last_row.get("env_compliance_cost", 0.0))] * len(years)
    })

    # Apply scenarios
    scen_results = []
    for scen in data["scenarios"]:
        vals = apply_scenario(baseline_vals, years, fut_vars.copy(), x_cols, model, scen)
        scen_results.append({"name": scen["name"], "years": years, target: vals})

    # Plot first scenario as example
    if scen_results:
        plot_df = pd.DataFrame({"year": years, "Baseline": baseline_vals, scen_results[0]["name"]: scen_results[0][target]})
        save_timeseries_plot(plot_df, "year", ["Baseline"], f"Policy Scenario vs Baseline ({target})", os.path.join(fig_dir, "scenario.png"), forecast_cols=[scen_results[0]["name"]])

    diagnostics = {
        "regression": {
            "r2": float(model.rsquared),
            "coefficients": {k: float(v) for k, v in model.params.to_dict().items()},
            "break_years": break_years
        }
    }
    write_json(diagnostics, os.path.join(out_dir, "diagnostics.json"))

    outputs = {
        "target": target,
        "baseline": {"years": years, target: baseline_vals},
        "scenarios": scen_results
    }
    write_json(outputs, os.path.join(out_dir, "scenario_results.json"))

    print("Q4 completed. Outputs saved to:", out_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default=os.path.join(os.path.dirname(__file__), "example_input.json"))
    parser.add_argument("--out", type=str, default=os.path.join(os.path.dirname(__file__), "outputs"))
    parser.add_argument("--fig", type=str, default=os.path.join(os.path.dirname(__file__), "figures"))
    args = parser.parse_args()
    run(args.input, args.out, args.fig)
