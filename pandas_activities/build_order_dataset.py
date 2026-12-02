"""Build a flat, analysis-ready order dataset from the synthetic JSON source."""

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = PROJECT_ROOT / "data" / "food_users.json"
DEFAULT_OUTPUT = PROJECT_ROOT / "pandas_activities" / "output" / "orders_enriched.csv"


def build_orders_dataframe(source_data: dict[str, Any]) -> pd.DataFrame:
    """Join order, customer, and latest delivery-event data into one row per order."""
    orders = pd.DataFrame(source_data["orders"])
    users = pd.DataFrame(source_data["users"])[["user_id", "city"]]
    events = pd.DataFrame(source_data["delivery_events"])

    orders["ordered_at"] = pd.to_datetime(orders["ordered_at"], utc=True)
    orders["estimated_delivery_at"] = pd.to_datetime(
        orders["estimated_delivery_at"], utc=True
    )
    orders["delivered_at"] = pd.to_datetime(orders["delivered_at"], utc=True)
    events["event_time"] = pd.to_datetime(events["event_time"], utc=True)

    unknown_order_ids = set(events["order_id"]) - set(orders["order_id"])
    if unknown_order_ids:
        raise ValueError(f"Delivery events reference unknown orders: {sorted(unknown_order_ids)}")

    latest_events = (
        events.sort_values(["event_time", "event_id"])
        .drop_duplicates(subset="order_id", keep="last")
        .rename(
            columns={
                "event_type": "latest_event_type",
                "event_time": "latest_event_at",
                "location": "latest_event_location",
            }
        )[
            [
                "order_id",
                "latest_event_type",
                "latest_event_at",
                "latest_event_location",
            ]
        ]
    )

    dataset = orders.merge(users, on="user_id", how="left", validate="many_to_one")
    dataset = dataset.merge(
        latest_events, on="order_id", how="left", validate="one_to_one"
    )

    if dataset["city"].isna().any():
        missing_users = sorted(dataset.loc[dataset["city"].isna(), "user_id"].unique())
        raise ValueError(f"Orders reference unknown users: {missing_users}")

    as_of = pd.to_datetime(source_data["data_as_of"], utc=True)
    elapsed_minutes = (
        dataset["delivered_at"].fillna(as_of) - dataset["estimated_delivery_at"]
    ).dt.total_seconds().div(60)
    dataset["delay_minutes"] = (
        elapsed_minutes.where(dataset["order_status"] != "cancelled", 0)
        .clip(lower=0)
        .round()
        .astype("int64")
    )
    dataset["is_delayed"] = dataset["delay_minutes"] > 0

    columns = [
        "order_id",
        "user_id",
        "city",
        "restaurant_name",
        "order_status",
        "ordered_at",
        "estimated_delivery_at",
        "delivered_at",
        "total_gbp",
        "latest_event_type",
        "latest_event_at",
        "latest_event_location",
        "delay_minutes",
        "is_delayed",
    ]
    return dataset[columns].sort_values("order_id").reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    with args.source.open(encoding="utf-8") as source_file:
        source_data = json.load(source_file)

    dataset = build_orders_dataframe(source_data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(args.output, index=False)
    print(f"Wrote {len(dataset)} orders to {args.output}")


if __name__ == "__main__":
    main()
