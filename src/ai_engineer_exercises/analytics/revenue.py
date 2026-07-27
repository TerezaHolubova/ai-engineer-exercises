"""Analýza revenue objednávek — zrefaktorovaný typovaný modul (úkol 1.1).

Obsahuje čistou logiku (načtení, validace, filtrování, agregace).
Spouštění a report jsou v __main__.py — tenhle modul se dá importovat a testovat.
"""

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


class OrdersDataError(Exception):
    """Input order data is invalid or missing required columns."""


def load_orders(path: Path) -> pd.DataFrame:
    """Load orders from a CSV file and validate required columns."""
    if not path.exists():
        raise OrdersDataError(f"File not found: {path}")

    try:
        orders = pd.read_csv(path)
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as e:
        raise OrdersDataError(f"Could not parse {path}: {e}") from e

    required_columns = ["status", "region", "amount", "order_date"]
    if not all(column in orders.columns for column in required_columns):
        raise OrdersDataError(f"Missing required columns in {path}")
    if not pd.api.types.is_numeric_dtype(orders["amount"]):
        raise OrdersDataError(
            f"Column 'amount' must be numeric, got {orders['amount'].dtype}"
        )
    return orders


def filter_completed_since(df: pd.DataFrame, since: str) -> pd.DataFrame:
    """Filter orders that are completed and have an order_date >= since."""
    dates = pd.to_datetime(df["order_date"], errors="coerce")
    n_invalid_dates = dates.isna().sum()
    if n_invalid_dates == len(df):
        raise ValueError("All order_date values are invalid or missing.")
    if n_invalid_dates > 2:
        raise ValueError(
            f"{n_invalid_dates} invalid order_date values found; Too many to be ignored."
        )
    if 1 <= n_invalid_dates <= 2:
        logger.warning(
            f"{n_invalid_dates} invalid order_date values found; Ignoring them and proceeding with filtering."
        )
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    since_date = pd.to_datetime(since, errors="coerce")
    if since_date is pd.NaT:
        raise ValueError(f"Invalid date format for 'since': {since}")
    mask = df["status"] == "completed"
    completed = df[mask]
    if completed.empty:
        logger.warning("None of the orders are completed.")
    filtered_df = df[(df["status"] == "completed") & (df["order_date"] >= since_date)]
    return filtered_df


def revenue_by_region(df: pd.DataFrame) -> "pd.Series[float]":
    """Calculate total revenue (sum of amount) by region."""

    revenue = df.groupby("region")["amount"].sum()
    return revenue


def avg_order_value_by_region(df: pd.DataFrame) -> "pd.Series[float]":
    """Calculate average order value (mean of amount) by region."""
    avg_order_value = df.groupby("region")["amount"].mean()
    return avg_order_value
