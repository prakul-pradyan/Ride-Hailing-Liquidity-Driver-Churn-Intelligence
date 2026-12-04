# Power BI Desktop Step-by-Step Construction Guide

This step-by-step guide walks you through building the exact **Hyperlocal Ride-Hailing Liquidity Diagnostic, Conversion Funnel, & Driver Churn Engine** dashboard inside **Power BI Desktop**.

---

## Step 1: Data Ingestion & Power Query Transformation

1. **Launch Power BI Desktop** $\rightarrow$ Click **Get Data** $\rightarrow$ Select **Text/CSV**.
2. **Import CSV Datasets** from your project directory:
   - `dim_drivers.csv`
   - `dim_hexagons.csv`
   - `fct_ride_requests.csv`
   - `fct_driver_daily_logs.csv`
3. Click **Transform Data** to open Power Query Editor:
   - **`fct_ride_requests`**:
     - Ensure `request_timestamp` is set to **Date/Time**.
     - Add a custom column for Date: `Date = Date.From([request_timestamp])`.
     - Add a custom column for Hour: `Hour = Time.Hour([request_timestamp])`.
     - Ensure `estimated_fare`, `surge_multiplier`, and `tip_amount` are **Decimal Number**.
   - **`fct_driver_daily_logs`**:
     - Ensure `log_date` is set to **Date**.
     - Add Custom Column for `net_earnings`: `[gross_earnings] - [fuel_deadhead_cost] - [platform_fee_or_sub]`.
4. **Generate Calendar (Date) Dimension**:
   - Go to **Home** $\rightarrow$ **New Source** $\rightarrow$ **Blank Query**.
   - Rename to `dim_date` and paste the M Code:
     ```powerquery
     let
         StartDate = #date(2026, 8, 1),
         EndDate = #date(2026, 8, 30),
         DayCount = Duration.Days(EndDate - StartDate) + 1,
         Source = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
         #"Converted to Table" = Table.FromList(Source, Splitter.SplitByNothing(), {"Date"}, null, ExtraValues.Error),
         #"Changed Type" = Table.TransformColumnTypes(#"Converted to Table",{{"Date", type date}}),
         #"Added Year" = Table.AddColumn(#"Changed Type", "Year", each Date.Year([Date]), Int64.Type),
         #"Added Month" = Table.AddColumn(#"Added Year", "MonthName", each Date.MonthName([Date]), type text),
         #"Added Day" = Table.AddColumn(#"Added Month", "DayOfWeek", each Date.DayOfWeekName([Date]), type text)
     in
         #"Added Day"
     ```
5. Click **Close & Apply**.

---

## Step 2: Model View Setup (Star Schema Relationships)

Switch to **Model View** (left sidebar icon) and configure the relationships:

```
[dim_drivers] (1) -------> (*) [fct_ride_requests] (driver_id = driver_id) [Active]
[dim_drivers] (1) -------> (*) [fct_driver_daily_logs] (driver_id = driver_id) [Active]

[dim_hexagons] (1) ------> (*) [fct_ride_requests] (h3_hex_id = pickup_h3) [Active]
[dim_hexagons] (1) ------> (*) [fct_ride_requests] (h3_hex_id = drop_h3) [Inactive]

[dim_date] (1) ----------> (*) [fct_ride_requests] (Date = Date) [Active]
[dim_date] (1) ----------> (*) [fct_driver_daily_logs] (Date = log_date) [Active]
```

- **Rule**: All relationships MUST be **1-to-Many (`1:*`)** with **Single Cross Filter Direction** (`dim` filters `fct`).
- **Conceal Foreign Keys**: Right-click foreign key columns (`pickup_h3`, `driver_id` in fact tables) and select **Hide in Report View**.

---

## Step 3: DAX Measures Engine Creation

1. Go to **Report View** $\rightarrow$ Click **Enter Data** $\rightarrow$ Create an empty table named `_Measures`.
2. Right-click `_Measures` $\rightarrow$ Select **New Measure** and add the DAX formulas below:

### Core Count & Funnel Measures
```dax
Total Ride Searches = 
CALCULATE(COUNTROWS(fct_ride_requests), KEEPFILTERS(fct_ride_requests[event_status] <> BLANK()))

Completed Rides Count = 
CALCULATE(COUNTROWS(fct_ride_requests), fct_ride_requests[event_status] = "COMPLETED")
```

### Metric 1: Fulfillment Rate %
```dax
Fulfillment Rate % = 
VAR _Searches = [Total Ride Searches]
VAR _Completed = [Completed Rides Count]
RETURN DIVIDE(_Completed, _Searches, 0) * 100
```

### Metric 2: Rider Abandonment Rate %
```dax
Rider Abandonment Rate % = 
VAR _Searches = [Total Ride Searches]
VAR _Abandoned = CALCULATE(COUNTROWS(fct_ride_requests), fct_ride_requests[event_status] IN {"SEARCHED", "QUOTE_VIEWED", "BROADCASTED"})
RETURN DIVIDE(_Abandoned, _Searches, 0) * 100
```

### Metric 3: Gross Revenue Leakage (₹)
```dax
Gross Revenue Leakage (₹) = 
CALCULATE(
    SUM(fct_ride_requests[estimated_fare]),
    fct_ride_requests[event_status] IN {"SEARCHED", "QUOTE_VIEWED", "BROADCASTED", "CANCELLED_DRIVER", "CANCELLED_RIDER"}
)
```

### Metric 4: Driver Hourly Productivity
```dax
Driver Net Earnings (₹) = SUM(fct_driver_daily_logs[net_earnings])
Driver Online Hours = SUM(fct_driver_daily_logs[hours_online])

Driver Hourly Productivity (₹ per Online Hour) = 
DIVIDE([Driver Net Earnings (₹)], [Driver Online Hours], 0)
```

---

## Step 4: Building Page 1 (Executive Liquidity & Fulfillment Overview)

1. **Canvas Setup**:
   - Canvas Settings $\rightarrow$ Format $\rightarrow$ Background Color: `#0F172A` (Dark Obsidian Slate), Transparency: 0%.
2. **Header & Slicers**:
   - Add a Text Box: "BENGALURU URBAN MOBILITY LIQUIDITY DASHBOARD" (Font: Inter SemiBold, Size: 18pt, Color: White).
   - Add a Slicer visual for `dim_hexagons[locality_name]` (Dropdown style).
   - Add a Slicer visual for `dim_date[Date]` (Between date range slider).
3. **KPI Cards Row (Top 5 Cards)**:
   - Insert **New Card Visual** (or 5 individual Card visuals):
     - Card 1: `Fulfillment Rate %` (Format: `0.0%`, Callout Color: `#FFFFFF`, Accent Bar: `#EF4444`).
     - Card 2: `Rider Abandonment Rate %` (Format: `0.0%`, Callout Color: `#FFFFFF`, Accent Bar: `#F59E0B`).
     - Card 3: `Gross Revenue Leakage (₹)` (Format: `₹#,##0`, Callout Color: `#FFFFFF`, Accent Bar: `#EF4444`).
     - Card 4: `Driver Hourly Productivity (₹ per Online Hour)` (Format: `₹#,##0.00`, Callout Color: `#FFFFFF`).
     - Card 5: `Active Drivers Count` (Format: `#,##0`).
4. **Hourly Trend Line & Column Chart**:
   - Add **Line and Clustered Column Chart**:
     - Shared Axis: `fct_ride_requests[Hour]`.
     - Column Values: `Total Ride Searches`.
     - Line Values: `Fulfillment Rate %`.
     - Column Color: `#06B6D4` (Cyan). Line Color: `#EF4444` (Rose).
5. **Spatial Hexagon Grid**:
   - Add a **Matrix Visual**:
     - Rows: `dim_hexagons[locality_name]`.
     - Values: `Fulfillment Rate %`, `Average Surge`, `Gross Revenue Leakage (₹)`.
     - Conditional Formatting: Background color on `Fulfillment Rate %` (Red < 55%, Amber 55-75%, Green > 75%).
6. **Top 10 Supply-Starved Hexes Table**:
   - Add a **Table Visual**:
     - Columns: `pickup_h3`, `locality_name`, `total_demand`, `fulfillment_rate`, `revenue_leakage`.
     - Filter Pane: Add Top N Filter on `locality_name` by `Gross Revenue Leakage (₹)` = Top 10.

---

## Step 5: Building Page 2 (Hyperlocal Funnel & Drop-off Diagnostic)

1. **Vehicle Class Slicer**:
   - Add a **Tile Slicer** visual for `dim_drivers[vehicle_type]` (Options: All, Auto, Bike, Cab).
2. **Multi-Stage Funnel Visual**:
   - Add a **Funnel Visual**:
     - Category: `fct_ride_requests[event_status]`.
     - Values: `Count of request_id`.
     - Format: Data colors gradient from `#06B6D4` to `#8B5CF6`.
3. **Driver Cancellation Reasons Donut Chart**:
   - Add a **Donut Chart**:
     - Legend: `fct_ride_requests[cancel_reason]`.
     - Values: `Count of request_id`.
     - Filter Pane: `cancel_reason` is NOT Blank.
4. **Dynamic Surge Elasticity Scatter Chart**:
   - Add a **Line Chart**:
     - X-Axis: `fct_ride_requests[surge_multiplier]`.
     - Y-Axis: `Rider Abandonment Rate %`.

---

## Step 6: Building Page 3 (Supply-Side Unit Economics & Driver Retention)

1. **Driver Hourly Earnings Histogram**:
   - Add a **Clustered Column Chart**:
     - Axis: Earnings Buckets (`< ₹100/hr`, `₹100-150/hr`, `₹150-200/hr`, `> ₹200/hr`).
     - Legend: `dim_drivers[status]` (Active vs Churned).
     - Values: `Count of driver_id`.
2. **Rapido vs Namma Yatri Unit Economics Cards**:
   - Create 2 Card container shapes:
     - Container 1 (Rapido 18% Take-Rate): Display Net Driver Earning = `₹1,274.00`.
     - Container 2 (Namma Yatri Flat ₹30 SaaS): Display Net Driver Earning = `₹1,568.00` (+23.1% Net Uplift).
3. **High-Risk Churn Driver Roster Table**:
   - Add a **Table Visual**:
     - Columns: `driver_id`, `name`, `vehicle_type`, `platform_tier`, `status`.
     - Filter Pane: `status` = "Churned".

---

## Step 7: Final Polishing & Publishing

1. **Page Navigation**:
   - Go to **Insert** $\rightarrow$ **Buttons** $\rightarrow$ **Navigator** $\rightarrow$ **Page Navigator**.
   - Position at top navigation bar.
2. **Publish to Power BI Service**:
   - Click **Publish** (Top Home Ribbon) $\rightarrow$ Select your Workspace.
   - Schedule daily dataset refresh.
