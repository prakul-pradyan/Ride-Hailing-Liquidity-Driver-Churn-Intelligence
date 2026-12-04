# PowerBI Semantic Model Blueprint: Hyperlocal Ride-Hailing BI

This document details the enterprise PowerBI semantic model design for the **Hyperlocal Ride-Hailing Liquidity Diagnostic, Funnel, & Driver Churn Engine**.

---

## 1. Architectural Architecture & Schema Design

The model strictly adheres to a **Star Schema** architecture with bidirectionality avoided to prevent ambiguous filter contexts and performance degradation on high-cardinality event streams.

```
       +-----------------------+              +-----------------------+
       |      dim_drivers      |              |     dim_hexagons      |
       +-----------------------+              +-----------------------+
       | PK: driver_id         |              | PK: h3_hex_id         |
       |     name              |              |     locality_name     |
       |     vehicle_type      |              |     zone_type         |
       |     platform_tier     |              |     is_tech_hub       |
       |     status            |              |     is_dry_zone       |
       +-----------+-----------+              +-----------+-----------+
                   | (1)                                  | (1)
                   |                                      |
                   | (N) Pickup/Drop                      | (N) Pickup H3
       +-----------v-----------+                          |
       |   fct_ride_requests   <--------------------------+
       +-----------------------+
       | PK: request_id        |
       | FK: rider_id          |
       | FK: driver_id         |
       | FK: pickup_h3         |
       | FK: drop_h3           |
       | FK: request_date_key  |
       | FK: request_time_key  |
       |     event_status      |
       |     estimated_fare    |
       |     surge_multiplier  |
       +-----------------------+
                   ^ (N)
                   |
                   | (1)
       +-----------+-----------+
       | fct_driver_daily_logs |
       +-----------------------+
       | PK: driver_id, log_dt |
       | FK: driver_id         |
       | FK: log_date_key      |
       |     hours_online      |
       |     gross_earnings    |
       |     net_earnings      |
       +-----------------------+
```

---

## 2. Table Catalog & Relationship Matrix

| Primary Dimension / Table | Target Fact Table | Foreign Key Field | Cardinality | Cross Filter Direction | Active Status | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `dim_drivers` | `fct_ride_requests` | `driver_id` | 1 to Many (`1:*`) | Single (`dim_drivers` filters `fct_ride_requests`) | Active | Driver profile filtering across ride requests. |
| `dim_drivers` | `fct_driver_daily_logs` | `driver_id` | 1 to Many (`1:*`) | Single (`dim_drivers` filters `fct_driver_daily_logs`) | Active | Driver daily operational log aggregation. |
| `dim_hexagons` | `fct_ride_requests` | `pickup_h3` | 1 to Many (`1:*`) | Single (`dim_hexagons` filters `fct_ride_requests`) | Active | Pickup location spatial slice & dice. |
| `dim_hexagons` | `fct_ride_requests` | `drop_h3` | 1 to Many (`1:*`) | Single (`dim_hexagons` filters `fct_ride_requests`) | Inactive | Used via `USERELATIONSHIP(fct_ride_requests[drop_h3], dim_hexagons[h3_hex_id])` for destination analysis. |
| `dim_date` | `fct_ride_requests` | `request_date_key` | 1 to Many (`1:*`) | Single (`dim_date` filters `fct_ride_requests`) | Active | Time-intelligence context. |
| `dim_date` | `fct_driver_daily_logs` | `log_date_key` | 1 to Many (`1:*`) | Single (`dim_date` filters `fct_driver_daily_logs`) | Active | Operational log date context. |
| `dim_time` | `fct_ride_requests` | `request_time_key` | 1 to Many (`1:*`) | Single (`dim_time` filters `fct_ride_requests`) | Active | Hourly peak analysis (08:00 - 11:30 AM). |

---

## 3. Data Governance & Model Optimization

1. **Foreign Key Concealment**:
   - Hide all `FK_*` foreign key columns in fact tables (`fct_ride_requests[driver_id]`, `fct_ride_requests[pickup_h3]`, `fct_driver_daily_logs[driver_id]`) from report end-users to prevent direct non-additive aggregation errors.
2. **Display Folders Layout**:
   - `_Measures`:
     - `01_Liquidity & Fulfillment`: Fulfillment Rate %, Rider Abandonment Rate %, Unfulfilled Demand Count.
     - `02_Financial & Surge`: Gross Revenue Leakage (₹), Total Fare, Avg Surge Multiplier, Dynamic Surge Elasticity Index.
     - `03_Supply & Driver Productivity`: Driver Hourly Productivity (₹/hr), Avg Idle Deadhead Min, Net Earnings.
     - `04_Retention & Churn`: Active Driver Count, Rolling 7-day Retention %, High Risk Churn Count.
3. **Row-Level Security (RLS) Rules**:
   - **Zone Manager Role**: `[locality_name] = USERPRINCIPALNAME()` or filtered by assigned zone list.
   - **Driver Fleet Ops Role**: Filtered by `vehicle_type` ('Auto', 'Bike', 'Cab').
