"""
SQL Analytical Query Suite Verification Script
=================================================
Loads generated CSV datasets into SQLite in-memory database and tests
PostgreSQL/Snowflake analytical queries (adapted for SQLite syntax where applicable).
"""

import sqlite3
import pandas as pd
import os

print("Starting SQL Verification...")

conn = sqlite3.connect(":memory:")

# Load CSVs
dir_path = os.path.dirname(os.path.abspath(__file__))
df_drivers = pd.read_csv(os.path.join(dir_path, "dim_drivers.csv"))
df_hexagons = pd.read_csv(os.path.join(dir_path, "dim_hexagons.csv"))
df_requests = pd.read_csv(os.path.join(dir_path, "fct_ride_requests.csv"))
df_logs = pd.read_csv(os.path.join(dir_path, "fct_driver_daily_logs.csv"))

df_drivers.to_sql("dim_drivers", conn, index=False, if_exists="replace")
df_hexagons.to_sql("dim_hexagons", conn, index=False, if_exists="replace")
df_requests.to_sql("fct_ride_requests", conn, index=False, if_exists="replace")
df_logs.to_sql("fct_driver_daily_logs", conn, index=False, if_exists="replace")

print("Tables loaded into SQLite memory.")

# Test Query B: Top 10 Supply-Starved Hexes
query_b = """
WITH peak_hour_hex_liquidity AS (
    SELECT 
        r.pickup_h3,
        h.locality_name,
        h.zone_type,
        COUNT(r.request_id) AS total_demand_searches,
        COUNT(CASE WHEN r.event_status IN ('ACCEPTED', 'CANCELLED_RIDER', 'CANCELLED_DRIVER', 'COMPLETED') THEN 1 END) AS fulfilled_supply_matches,
        COUNT(CASE WHEN r.event_status IN ('SEARCHED', 'QUOTE_VIEWED', 'BROADCASTED') THEN 1 END) AS unfulfilled_demand,
        AVG(r.surge_multiplier) AS avg_surge_multiplier,
        AVG(r.estimated_fare) AS avg_estimated_fare,
        SUM(CASE WHEN r.event_status IN ('SEARCHED', 'QUOTE_VIEWED', 'BROADCASTED', 'CANCELLED_DRIVER') THEN r.estimated_fare ELSE 0 END) AS gross_revenue_leakage_inr
    FROM fct_ride_requests r
    JOIN dim_hexagons h ON r.pickup_h3 = h.h3_hex_id
    WHERE strftime('%H', r.request_timestamp) BETWEEN '08' AND '11'
    GROUP BY r.pickup_h3, h.locality_name, h.zone_type
),
demand_supply_ratio_calc AS (
    SELECT 
        pickup_h3,
        locality_name,
        zone_type,
        total_demand_searches,
        fulfilled_supply_matches,
        unfulfilled_demand,
        ROUND(CAST(total_demand_searches AS FLOAT) / NULLIF(fulfilled_supply_matches, 0), 2) AS demand_to_supply_ratio,
        ROUND(avg_surge_multiplier, 2) AS avg_surge_multiplier,
        ROUND(avg_estimated_fare, 2) AS avg_estimated_fare,
        ROUND(gross_revenue_leakage_inr, 2) AS gross_revenue_leakage_inr,
        ROUND(CAST(unfulfilled_demand AS FLOAT) / NULLIF(total_demand_searches, 0) * 100, 2) AS unfulfilled_demand_pct
    FROM peak_hour_hex_liquidity
)
SELECT 
    pickup_h3,
    locality_name,
    zone_type,
    total_demand_searches,
    fulfilled_supply_matches,
    demand_to_supply_ratio,
    unfulfilled_demand_pct,
    avg_surge_multiplier,
    gross_revenue_leakage_inr
FROM demand_supply_ratio_calc
WHERE demand_to_supply_ratio > 2.5
ORDER BY demand_to_supply_ratio DESC
LIMIT 10;
"""

res_b = pd.read_sql_query(query_b, conn)
print("\n--- QUERY B RESULTS: TOP SUPPLY-STARVED HEXES ---")
print(res_b.head(5).to_string())

print("\nSQL Query Verification Successful!")
