# Pandas activities

This folder contains offline data-preparation work for the food-ordering agent. The source of truth is the synthetic JSON file at data/food_users.json; generated CSV files are written under the ignored pandas_activities/output/ directory.

## Build the first dataset

From the project root, activate the project virtual environment and install dependencies:

    uv pip install -r requirements.txt

Build the enriched order CSV:

    python -m pandas_activities.build_order_dataset

The builder joins orders to users, selects each order's latest delivery event, and calculates delay minutes using the fixed data_as_of timestamp. Cancelled orders are not treated as delayed. It checks join cardinality and rejects events or orders that refer to unknown IDs.

To use another source file or output location:

    python -m pandas_activities.build_order_dataset --source path/to/source.json --output path/to/orders.csv

## What to learn from this activity

- Join related records on stable keys such as user_id and order_id.
- Check that joins have the expected one-to-one or many-to-one shape.
- Sort a delivery-event timeline and select the latest event per order.
- Parse timestamps consistently and derive a delay field reproducibly.
- Keep the source data separate from generated analysis output.

The next step is to add pytest coverage for the dataframe builder and its edge cases. This module is for development and evaluation; the live agent should continue to get customer-specific data through narrowly scoped MCP tools or service APIs.
