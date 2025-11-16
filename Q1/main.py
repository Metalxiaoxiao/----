import argparse
import itertools
import os
from typing import Dict, Any, List

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.stats.diagnostic import acorr_ljungbox, normal_ad
from common.io_utils import read_json, write_json, ensure_dir
from common.viz import save_timeseries_plot, save_corr_heatmap, save_corr_barplot


def to_df(series: Dict[str, List[Dict[str, Any]]]) -> pd.DataFrame:
    frames = []
    for name, arr in series.items():
        s = pd.DataFrame(arr)
        s = s.rename(columns={"value": name})
        frames.append(s[["year", name]])
    df = frames[0]
    for f in frames[1:]:
        df = pd.merge(df, f, on="year", how="outer")
    df = df.sort_values("year").reset_index(drop=True)
    return df


def select_exog(df: pd.DataFrame, target: str, candidates: List[str], k: int = 5) -> List[str]:
    candidates = [c for c in candidates if c != target]
    sub = df[[target] + candidates].dropna()
    if len(sub) < 8:
        return []
    corr = sub.corr(numeric_only=True)[target].drop(target)
    top = corr.abs().sort_values(ascending=False).head(k).index.tolist()
    # Remove highly collinear features among top
    selected: List[str] = []
    for c in top:
        ok = True
        for s in selected:
            if abs(sub[[c, s]].corr().iloc[0, 1]) > 0.95:
                ok = False
                break
        if ok:
            selected.append(c)
    return selected


def grid_search_arima(endog: pd.Series, exog: pd.DataFrame | None) -> tuple[tuple[int, int, int], float]:
    best_aic = np.inf
    best_order = (1, 1, 1)
    y = endog.astype(float)
    for p, d, q in itertools.product(range(0, 3), range(0, 3), range(0, 3)):
        if p == d == q == 0:
            continue
        try:
            model = SARIMAX(y, order=(p, d, q), exog=exog, enforce_stationarity=False, enforce_invertibility=False)
            res = model.fit(disp=False)
            if res.aic < best_aic:
                best_aic = res.aic
                best_order = (p, d, q)
        except Exception:
            continue
    return best_order, best_aic


def run(input_path: str, out_dir: str, fig_dir: str) -> None:
    ensure_dir(out_dir)
    ensure_dir(fig_dir)
    data = read_json(input_path)
    series = data["series"]
    target = data["model"]["target"]
    horizon = int(data["model"]["forecast_horizon"])  # years
    max_exogs = int(data["model"].get("max_exogs", 5))

    df = to_df(series)
    if target not in df:
        raise ValueError(f"Target '{target}' not found in series")

    # Prepare exogenous variables
    exog_candidates = [c for c in df.columns if c not in ("year", target)]
    selected_exogs = select_exog(df, target, exog_candidates, k=max_exogs)

    train = df.dropna(subset=[target]).copy()
    train_exog = None
    if selected_exogs:
        train_exog = train[selected_exogs].astype(float)

    order, aic = grid_search_arima(train[target].astype(float), train_exog)
    model = SARIMAX(train[target].astype(float), order=order, exog=train_exog,
                    enforce_stationarity=False, enforce_invertibility=False)
    res = model.fit(disp=False)

    # Forecast horizon years sequentially beyond last year
    last_year = int(train["year"].max())
    fut_years = [last_year + i for i in range(1, horizon + 1)]

    # Build future exog by simple carry-forward of last observed or align if provided
    future_exog = None
    if selected_exogs:
        future_rows = []
        last_vals = train[selected_exogs].iloc[-1]
        for y in fut_years:
            row = {"year": y}
            for c in selected_exogs:
                row[c] = float(last_vals[c])
            future_rows.append(row)
        future_exog = pd.DataFrame(future_rows)[selected_exogs]

    pred = res.get_forecast(steps=horizon, exog=future_exog)
    ci = pred.conf_int(alpha=0.2)  # 80% CI for planning
    forecast_vals = pred.predicted_mean

    # Assemble timeline DataFrame for plotting
    plot_df = train[["year", target]].copy()
    fut_df = pd.DataFrame({"year": fut_years, f"{target}_forecast": forecast_vals.values,
                           f"{target}_lower": ci.iloc[:, 0].values,
                           f"{target}_upper": ci.iloc[:, 1].values})
    plot_full = pd.merge(df[["year"]], plot_df, on="year", how="left")
    plot_full = pd.merge(plot_full, fut_df, on="year", how="outer").sort_values("year")

    # Save figures
    save_timeseries_plot(
        plot_full,
        x_col="year",
        y_cols=[target],
        title=f"{data['metadata'].get('country', 'China')} - {target} (historical & forecast)",
        path=os.path.join(fig_dir, f"{target}_forecast.png"),
        forecast_cols=[f"{target}_forecast"],
        ci_cols=(f"{target}_lower", f"{target}_upper")
    )

    # Correlation analysis visualizations (seaborn)
    corr_cols = [c for c in df.columns if c != "year"]
    if len(corr_cols) >= 2:
        save_corr_heatmap(df.dropna(subset=[target]), corr_cols, f"Correlation Heatmap ({data['metadata'].get('country','China')})", os.path.join(fig_dir, "correlation_heatmap.png"))
        if exog_candidates:
            save_corr_barplot(df, target, exog_candidates, f"Abs Corr with {target}", os.path.join(fig_dir, "correlation_with_target.png"))

    # Diagnostics
    resid = res.resid
    lb = acorr_ljungbox(resid, lags=min(10, max(2, len(resid)//5)), return_df=True)
    try:
        jb_stat, jb_p = normal_ad(resid)  # Anderson-Darling normality
    except Exception:
        jb_stat, jb_p = float('nan'), float('nan')

    diagnostics = {
        "model": {
            "order": {"p": order[0], "d": order[1], "q": order[2]},
            "aic": res.aic,
            "bic": res.bic,
            "selected_exogs": selected_exogs
        },
        "residual_tests": {
            "ljung_box_pvalue_last_lag": float(lb["lb_pvalue"].iloc[-1]) if not lb.empty else None,
            "anderson_darling_stat": float(jb_stat) if jb_stat == jb_stat else None,
            "anderson_darling_pvalue": float(jb_p) if jb_p == jb_p else None
        }
    }
    write_json(diagnostics, os.path.join(out_dir, "diagnostics.json"))

    forecast_json = {
        "target": target,
        "horizon_years": fut_years,
        "forecast": [float(v) for v in forecast_vals.values],
        "lower80": [float(v) for v in ci.iloc[:, 0].values],
        "upper80": [float(v) for v in ci.iloc[:, 1].values]
    }
    write_json(forecast_json, os.path.join(out_dir, "forecast.json"))

    print("Q1 completed. Outputs saved to:", out_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default=os.path.join(os.path.dirname(__file__), "example_input.json"))
    parser.add_argument("--out", type=str, default=os.path.join(os.path.dirname(__file__), "outputs"))
    parser.add_argument("--fig", type=str, default=os.path.join(os.path.dirname(__file__), "figures"))
    args = parser.parse_args()
    run(args.input, args.out, args.fig)
