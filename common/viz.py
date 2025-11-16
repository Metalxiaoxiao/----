from typing import Optional, List
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

sns.set_context("talk")
sns.set_style("whitegrid")


def save_timeseries_plot(df: pd.DataFrame, x_col: str, y_cols: List[str], title: str, path: str,
                         forecast_cols: Optional[List[str]] = None,
                         ci_cols: Optional[tuple[str, str]] = None) -> None:
    plt.figure(figsize=(11, 6))
    for c in y_cols:
        if c in df:
            sns.lineplot(data=df, x=x_col, y=c, label=c)
    if forecast_cols:
        for c in forecast_cols:
            if c in df:
                sns.lineplot(data=df, x=x_col, y=c, label=c, linestyle='--')
    if ci_cols and ci_cols[0] in df and ci_cols[1] in df:
        plt.fill_between(df[x_col], df[ci_cols[0]], df[ci_cols[1]], color='gray', alpha=0.2, label='Forecast CI')
    plt.title(title)
    plt.xlabel(x_col.capitalize())
    plt.ylabel("Value")
    plt.legend()
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def save_corr_heatmap(df: pd.DataFrame, cols: List[str], title: str, path: str) -> None:
    data = df[cols].dropna()
    if data.empty:
        return
    corr = data.corr(numeric_only=True)
    plt.figure(figsize=(10, 8))
    sns.heatmap(corr, annot=True, fmt='.2f', cmap='crest', square=True, cbar_kws={'shrink': 0.8})
    plt.title(title)
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def save_corr_barplot(df: pd.DataFrame, target: str, candidates: List[str], title: str, path: str) -> None:
    cols = [target] + [c for c in candidates if c in df.columns]
    data = df[cols].dropna()
    if data.empty or target not in data.columns:
        return
    corr = data.corr(numeric_only=True)[target].drop(target)
    bar_df = corr.abs().sort_values(ascending=False).rename('abs_corr').reset_index().rename(columns={'index': 'variable'})
    plt.figure(figsize=(10, 6))
    sns.barplot(data=bar_df, x='abs_corr', y='variable', palette='viridis')
    plt.xlabel('Absolute Correlation with ' + target)
    plt.ylabel('Variables')
    plt.title(title)
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
