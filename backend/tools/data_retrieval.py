# Data Retrieval Tool
#
# Deterministic pandas queries - NO LLM
# Pure data filtering and aggregation for financial ledger analysis

import logging
from typing import Optional, Dict, Any, List
import pandas as pd
from tools.data_loader import data_loader

logger = logging.getLogger(__name__)


def _apply_time_filters(
    df: pd.DataFrame,
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None
) -> pd.DataFrame:
    """Apply time filters to the dataframe.

    Expected formats (matching DB storage):
      year:    "2025"
      quarter: "2025-Q1"
      month:   "2025-M01"
    """
    if year:
        df = df[df["year"].astype(str) == str(year)]
    if quarter:
        df = df[df["quarter"].astype(str) == str(quarter)]
    if month:
        df = df[df["month"].astype(str) == str(month)]
    return df


def _safe_float(value) -> float:
    """Convert numeric values to float safely."""
    return float(value) if pd.notna(value) else 0.0


def get_portfolio_pnl(
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None
) -> Dict[str, Any]:
    df = data_loader.load_data()
    df = _apply_time_filters(df, year=year, quarter=quarter, month=month)

    revenue = df[df["ledger_type"] == "revenue"]["profit"].sum()
    expenses = df[df["ledger_type"] == "expenses"]["profit"].sum()
    net_profit = df["profit"].sum()

    return {
        "scope": "portfolio",
        "total_revenue": _safe_float(revenue),
        "total_expenses": _safe_float(expenses),
        "net_profit": _safe_float(net_profit),
        "record_count": int(len(df)),
        "year": year,
        "quarter": quarter,
        "month": month,
    }


def get_property_pnl(
    property_name: str,
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None
) -> Dict[str, Any]:
    df = data_loader.load_data()
    df = df[df["property_name"] == property_name]
    df = _apply_time_filters(df, year=year, quarter=quarter, month=month)

    if df.empty:
        return {
            "scope": "property",
            "property_name": property_name,
            "total_revenue": 0.0,
            "total_expenses": 0.0,
            "net_profit": 0.0,
            "breakdown": {},
            "record_count": 0,
            "year": year,
            "quarter": quarter,
            "month": month,
        }

    revenue = df[df["ledger_type"] == "revenue"]["profit"].sum()
    expenses = df[df["ledger_type"] == "expenses"]["profit"].sum()
    net_profit = df["profit"].sum()

    breakdown = (
        df.groupby(["ledger_type", "ledger_category"])["profit"]
        .sum()
        .to_dict()
    )

    return {
        "scope": "property",
        "property_name": property_name,
        "total_revenue": _safe_float(revenue),
        "total_expenses": _safe_float(expenses),
        "net_profit": _safe_float(net_profit),
        "breakdown": {str(k): _safe_float(v) for k, v in breakdown.items()},
        "record_count": int(len(df)),
        "year": year,
        "quarter": quarter,
        "month": month,
    }


def compare_properties(
    property_a: str,
    property_b: str,
    metric: str = "pnl",
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None
) -> Dict[str, Any]:
    df = data_loader.load_data()
    df = _apply_time_filters(df, year=year, quarter=quarter, month=month)

    df_a = df[df["property_name"] == property_a]
    df_b = df[df["property_name"] == property_b]

    if metric == "pnl":
        value_a = df_a["profit"].sum()
        value_b = df_b["profit"].sum()
    elif metric == "revenue":
        value_a = df_a[df_a["ledger_type"] == "revenue"]["profit"].sum()
        value_b = df_b[df_b["ledger_type"] == "revenue"]["profit"].sum()
    elif metric == "expenses":
        value_a = df_a[df_a["ledger_type"] == "expenses"]["profit"].sum()
        value_b = df_b[df_b["ledger_type"] == "expenses"]["profit"].sum()
    else:
        raise ValueError(f"Unsupported metric: {metric}")

    difference = value_a - value_b
    percentage_difference = None if value_b == 0 else (difference / abs(value_b)) * 100

    return {
        "property_a": property_a,
        "property_b": property_b,
        "metric": metric,
        "value_a": _safe_float(value_a),
        "value_b": _safe_float(value_b),
        "difference": _safe_float(difference),
        "percentage_difference": None if percentage_difference is None else _safe_float(percentage_difference),
        "year": year,
        "quarter": quarter,
        "month": month,
        "record_count_a": int(len(df_a)),
        "record_count_b": int(len(df_b)),
    }


def get_top_expense_categories(
    property_name: Optional[str] = None,
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None,
    top_n: int = 5
) -> List[Dict[str, Any]]:
    df = data_loader.load_data()
    df = df[df["ledger_type"] == "expenses"]

    if property_name:
        df = df[df["property_name"] == property_name]

    df = _apply_time_filters(df, year=year, quarter=quarter, month=month)

    if df.empty:
        return []

    top_expenses = (
        df.groupby("ledger_category")["profit"]
        .sum()
        .sort_values()
        .head(top_n)
    )

    return [
        {
            "category": category,
            "total_expense": _safe_float(value),
            "absolute_expense": _safe_float(abs(value)),
        }
        for category, value in top_expenses.items()
    ]


def get_tenant_analysis(
    tenant_name: Optional[str] = None,
    property_name: Optional[str] = None,
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None
) -> Dict[str, Any]:
    df = data_loader.load_data()

    if tenant_name:
        df = df[df["tenant_name"] == tenant_name]
    if property_name:
        df = df[df["property_name"] == property_name]

    df = _apply_time_filters(df, year=year, quarter=quarter, month=month)

    total_profit = df["profit"].sum()

    if tenant_name is None:
        by_tenant = (
            df.groupby("tenant_name")["profit"]
            .sum()
            .dropna()
            .to_dict()
        )
        by_tenant = {str(k): _safe_float(v) for k, v in by_tenant.items()}
    else:
        by_tenant = {tenant_name: _safe_float(total_profit)}

    return {
        "tenant_name": tenant_name,
        "property_name": property_name,
        "year": year,
        "quarter": quarter,
        "month": month,
        "total_profit": _safe_float(total_profit),
        "by_tenant": by_tenant,
        "record_count": int(len(df)),
    }


def get_all_properties_summary(
    year: Optional[str] = None,
    quarter: Optional[str] = None,
    month: Optional[str] = None
) -> List[Dict[str, Any]]:
    df = data_loader.load_data()
    df = df[df["property_name"].notna()]
    df = _apply_time_filters(df, year=year, quarter=quarter, month=month)

    if df.empty:
        return []

    summary = (
        df.groupby("property_name", as_index=False)["profit"]
        .sum()
        .rename(columns={"profit": "total_profit"})
        .sort_values("total_profit", ascending=False)
    )

    return [
        {
            "property_name": row["property_name"],
            "total_profit": _safe_float(row["total_profit"]),
        }
        for _, row in summary.iterrows()
    ]
