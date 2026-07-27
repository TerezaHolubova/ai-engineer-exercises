"""Spouštěcí vrstva — umožní `python -m ai_engineer_exercises.analytics`.

Poskládá funkce z revenue.py a vypíše report. Sem patří nastavení loggingu
a `print`/`logger` výstupy — logika sama je v revenue.py.
"""

import logging
from pathlib import Path

from ai_engineer_exercises.analytics.revenue import (
    OrdersDataError,
    avg_order_value_by_region,
    filter_completed_since,
    load_orders,
    revenue_by_region,
)

logger = logging.getLogger(__name__)


def main() -> None:
    """Main function to load orders, filter them, and print revenue reports."""

    logging.basicConfig(level=logging.INFO)
    orders_path = Path("data/orders.csv")
    try:
        df = load_orders(orders_path)
        df = filter_completed_since(df, "2024-01-01")
        revenue = revenue_by_region(df)
        avg_order_value = avg_order_value_by_region(df)

        logger.info("Revenue by Region:")
        logger.info(revenue)
        logger.info("Average Order Value by Region:")
        logger.info(avg_order_value)

    except OrdersDataError:
        logger.exception("Failed to process orders")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
