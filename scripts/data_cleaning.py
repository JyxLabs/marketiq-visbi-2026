"""
MARKETIQ (VISBI 2026) - Data Cleaning & Enrichment Pipeline

Processes raw D2C e-commerce marketing CSVs into a clean, Power BI-ready layer.
Design principles:
  1. Never drop valid business anomalies (flag negative revenue instead of removing).
  2. Preserve structural NULLs (kol_id is NULL by design for non-KOL channels).
  3. Enforce numeric and datetime types prior to KPI calculation.
  4. Build a dedicated dim_month bridge table to connect daily dates and monthly budgets.

Usage:
  python scripts/data_cleaning.py --input-dir ./data/raw --output-dir ./data/clean
"""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import pandas as pd


def clean_dim_date(raw_dir: Path, clean_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(raw_dir / "dim_date.csv")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["month_key"] = df["date"].dt.strftime("%Y-%m")

    assert df["date"].isna().sum() == 0, "NaT detected in dim_date.date"
    assert df["date_id"].duplicated().sum() == 0, "Duplicate date_id in dim_date"

    df.to_csv(clean_dir / "dim_date_clean.csv", index=False)
    return df


def clean_dim_channel(raw_dir: Path, clean_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(raw_dir / "dim_channel.csv")
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

    assert df["channel_id"].duplicated().sum() == 0, "Duplicate channel_id in dim_channel"

    df.to_csv(clean_dir / "dim_channel_clean.csv", index=False)
    return df


def clean_dim_campaign(raw_dir: Path, clean_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(raw_dir / "dim_campaign.csv")
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

    df["start_date"] = pd.to_datetime(df["start_date"], errors="coerce")
    df["end_date"] = pd.to_datetime(df["end_date"], errors="coerce")

    # Detect and correct swapped start/end dates while preserving an audit flag
    swapped_mask = df["end_date"] < df["start_date"]
    df["date_swapped_flag"] = swapped_mask
    if swapped_mask.any():
        start_orig = df.loc[swapped_mask, "start_date"].copy()
        df.loc[swapped_mask, "start_date"] = df.loc[swapped_mask, "end_date"]
        df.loc[swapped_mask, "end_date"] = start_orig

    df["duration_days"] = (df["end_date"] - df["start_date"]).dt.days

    assert df["start_date"].isna().sum() == 0, "NaT detected in dim_campaign.start_date"
    assert df["end_date"].isna().sum() == 0, "NaT detected in dim_campaign.end_date"
    assert df["campaign_id"].duplicated().sum() == 0, "Duplicate campaign_id"

    df.to_csv(clean_dir / "dim_campaign_clean.csv", index=False)
    return df


def clean_dim_ad_content(raw_dir: Path, clean_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(raw_dir / "dim_ad_content.csv")
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()

    # Standardize casing for consistent heatmap matrix grouping
    df["creative_type"] = df["creative_type"].str.title()
    df["content_angle"] = df["content_angle"].str.title()

    assert df["ad_id"].duplicated().sum() == 0, "Duplicate ad_id in dim_ad_content"

    df.to_csv(clean_dir / "dim_ad_content_clean.csv", index=False)
    return df


def clean_fact_marketing(raw_dir: Path, clean_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(raw_dir / "fact_marketing_daily.csv")

    # Flag negative revenue (days where refunds exceed sales) instead of dropping rows
    df["is_revenue_negative"] = df["revenue"] < 0

    # Flag and normalize negative spend input errors while retaining auditability
    df["is_spend_negative"] = df["spend"] < 0
    if df["is_spend_negative"].any():
        df["spend"] = np.abs(df["spend"])

    # kol_id has ~89.5% NULLs by design (non-KOL campaigns); intentionally kept NULL
    df.to_csv(clean_dir / "fact_marketing_clean.csv", index=False)
    return df


def parse_idr_amount(series: pd.Series) -> pd.Series:
    """Parse mixed currency formats (e.g. '158333333.33', '4,484,500', 'Rp 140.180.494')."""
    def _clean_val(val: object) -> str:
        s = str(val).strip()
        if s.lower().startswith("rp"):
            s = s[2:].strip().replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
        return s

    return pd.to_numeric(series.map(_clean_val), errors="coerce")


def clean_fact_budget(raw_dir: Path, clean_dir: Path) -> pd.DataFrame:
    df = pd.read_csv(raw_dir / "fact_budget.csv")

    # Priority fix: planned_budget and actual_spend contain mixed string/currency formats
    df["planned_budget"] = parse_idr_amount(df["planned_budget"])
    df["actual_spend"] = parse_idr_amount(df["actual_spend"])

    assert df["planned_budget"].isna().sum() == 0, "Non-numeric values in planned_budget"
    assert df["actual_spend"].isna().sum() == 0, "Non-numeric values in actual_spend"

    df["month_key"] = df["month"].astype(str).str.strip()
    df["budget_utilization_pct"] = (df["actual_spend"] / df["planned_budget"] * 100).round(2)
    df["budget_variance"] = df["actual_spend"] - df["planned_budget"]

    df.to_csv(clean_dir / "fact_budget_clean.csv", index=False)
    return df


def build_dim_month(dim_date: pd.DataFrame, clean_dir: Path) -> pd.DataFrame:
    """Create a 12-row bridge table linking daily dim_date and monthly fact_budget."""
    dim_month = (
        dim_date.groupby("month_key")
        .agg(
            month_name=("month_name", "first"),
            quarter=("quarter", "first"),
            year=("year", "first"),
            month_num=("month", "first"),
        )
        .reset_index()
        .sort_values("month_key")
        .reset_index(drop=True)
    )

    assert len(dim_month) == 12, f"Expected 12 months, got {len(dim_month)}"
    dim_month.to_csv(clean_dir / "dim_month_clean.csv", index=False)
    return dim_month


def run_pipeline(raw_dir: Path, clean_dir: Path) -> None:
    clean_dir.mkdir(parents=True, exist_ok=True)

    dim_date = clean_dim_date(raw_dir, clean_dir)
    dim_channel = clean_dim_channel(raw_dir, clean_dir)
    dim_campaign = clean_dim_campaign(raw_dir, clean_dir)
    dim_ad_content = clean_dim_ad_content(raw_dir, clean_dir)
    fact_marketing = clean_fact_marketing(raw_dir, clean_dir)
    fact_budget = clean_fact_budget(raw_dir, clean_dir)
    dim_month = build_dim_month(dim_date, clean_dir)

    summary = [
        ("dim_date_clean.csv", dim_date),
        ("dim_channel_clean.csv", dim_channel),
        ("dim_campaign_clean.csv", dim_campaign),
        ("dim_ad_content_clean.csv", dim_ad_content),
        ("fact_marketing_clean.csv", fact_marketing),
        ("fact_budget_clean.csv", fact_budget),
        ("dim_month_clean.csv", dim_month),
    ]

    print(f"{'File':<28} {'Rows':>8} {'Cols':>6}")
    print("-" * 46)
    for fname, df in summary:
        print(f"{fname:<28} {len(df):>8,} {len(df.columns):>6}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean MARKETIQ VISBI 2026 datasets.")
    parser.add_argument("--input-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/clean"))
    args = parser.parse_args()

    run_pipeline(args.input_dir, args.output_dir)
