# Executive Dashboard Blueprint & Wireframe Specification

All figures below are from the generated dataset (1–30 August 2026, 183,812 ride searches, 61,598 driver-day logs, 2,500 drivers). They match the web dashboard and the Power BI measures in `dax_measures.dax`.

## Executive UI/UX Design System & Aesthetic Standard

- **Theme & Palette**: Dark Mode Executive Glassmorphism Theme.
  - Background: Deep Obsidian Slate (`#0F172A`)
  - Primary Visual Container Card: Charcoal Navy (`#1E293B`) with 1px border (`#334155`)
  - Accent / Primary CTA: Cyan Blue (`#06B6D4`)
  - Warning / Supply Starvation: Vibrant Amber (`#F59E0B`)
  - Alert / Churn / Leakage: Rose Red (`#EF4444`)
  - Success / Conversion: Emerald Green (`#10B981`)
- **Typography**: Inter / Segoe UI SemiBold headers with tabular lining numbers.
- **Canvas Size**: 16:9 Standard Widescreen (1920 x 1080 px).

---

# Page 1: Executive Liquidity & Fulfillment Overview

### Objective
Provide C-Suite executives (VP of Operations, Chief Commercial Officer) with real-time macro visibility into peak-hour supply/demand bottlenecks, revenue leakage, and geospatial liquidity health across Bengaluru tech corridors.

```
+-----------------------------------------------------------------------------------------------------------------------+
|  LOGO | BENGALURU URBAN MOBILITY LIQUIDITY DASHBOARD                 [ Slicer: Date Range ] [ Slicer: Corridor ]    |
+-----------------------------------------------------------------------------------------------------------------------+
|  KPI CARD 1             |  KPI CARD 2             |  KPI CARD 3             |  KPI CARD 4             | KPI CARD 5     |
|  Fulfillment Rate %     |  Rider Abandonment Rate %| Gross Revenue Leakage   | Driver Hourly Earnings  | Active Drivers |
|  44.77%  (Peak 08:00-11:59: 33.0%) | 55.23%           | ₹35.69M (30-day lost value) | ₹26.90 / Online Hour | 2,206 Active |
|  [ Trendline Sparkline ] |  [ Trendline Sparkline ]| [ Trendline Sparkline ] | [ Trendline Sparkline ] | [ KPI Badge ]  |
+---------------------------------------------------+-------------------------------------------------------------------+
|  VISUAL 1: Geospatial H3 Hexagon Heatmap          |  VISUAL 2: Peak-Hour Hourly Demand vs Fulfillment Trendline        |
|  (Mapbox / Icon Map Custom Visual - Resolution 8) |  (Dual Axis Clustered Column & Line Chart)                        |
|                                                   |                                                                   |
|  * Red Hexes: Supply Starvation (Match < 55%)     |  Column: Total Ride Searches                                      |
|  * Amber Hexes: Balanced Liquidity (55% - 75%)    |  Line: Fulfillment Rate % (lowest 08:00 - 11:59 AM)               |
|  * Green Hexes: High Liquidity (> 75%)            |                                                                   |
|                                                   |  [ 00:00 ] [ 04:00 ] [ 08:00 Peak ] [ 12:00 ] [ 16:00 ] [ 20:00 ] |
+---------------------------------------------------+-------------------------------------------------------------------+
|  VISUAL 3: Top Supply-Starved Hexagon Matrix      |  VISUAL 4: Demand-to-Supply Ratio vs Surge Elasticity Scatter Plot|
|  (Interactive Data Table with In-Cell Bars)       |  (Scatter Plot with Reference Quadrants)                          |
|  Hex ID | Locality | Demand | Ratio | Leakage (₹)  |  X-Axis: Demand/Supply Ratio | Y-Axis: Surge Multiplier           |
+-----------------------------------------------------------------------------------------------------------------------+
```

### Visual Specifications & Interaction Flow
1. **Cross-Filtering**: Clicking an H3 hex on the **Geospatial Map (Visual 1)** filters the entire dashboard to show that specific locality's hourly drop-off curve and revenue leakage.
2. **Top KPI Drill-Through**: Right-clicking **Gross Revenue Leakage (KPI Card 3)** opens Page 2 pre-filtered for lost revenue attribution.

---

# Page 2: Hyperlocal Funnel & Drop-off Diagnostic

### Objective
Enable Operations Leads and Data Analysts to diagnose exact drop-off stages in the rider journey (Search -> Quote Viewed -> Broadcast -> Accept -> Complete) and isolate driver cancellation triggers.

```
+-----------------------------------------------------------------------------------------------------------------------+
|  PAGE 2: HYPERLOCAL CONVERSION FUNNEL & DROP-OFF DIAGNOSTIC             [ Slicer: Vehicle Type ] [ Slicer: Zone ]   |
+-----------------------------------------------------------------------------------------------------------------------+
|  VISUAL 1: Multi-Stage Event Conversion Funnel    |  VISUAL 2: Driver Cancellation Reasons Breakdown                  |
|  (Horizontal Funnel Chart Segmented by Vehicle)   |  (Donut / Horizontal Bar Chart)                                   |
|                                                   |                                                                   |
|  1. SEARCHED           [ 183,812 ] (100.0%)       |  * SHORT_TRIP_PAYOFF            : 46.5%  [Red Bar]                 |
|  2. QUOTE_VIEWED       [ 174,782 ] ( 95.1%)       |  * LONG_WAIT_TIME               : 25.4%  [Amber Bar]               |
|  3. BROADCASTED        [ 146,587 ] ( 79.7%)       |  * DRY_ZONE_DROP                : 14.4%  [Gray Bar]                |
|  4. ACCEPTED           [ 107,537 ] ( 58.5%)       |  * DRIVER_LONG_ETA              : 13.6%  [Gray Bar]                |
|  5. COMPLETED          [  82,294 ] ( 44.8%) <---!!|                                                                   |
+---------------------------------------------------+-------------------------------------------------------------------+
|  VISUAL 3: Unfulfilled Demand Matrix              |  VISUAL 4: Dynamic Surge Elasticity Index Scatter                 |
|  (Heatmap Grid: Pickup Hex vs Hour of Day)        |  (Scatter Plot: Surge Multiplier vs Rider Abandonment Rate %)     |
|                                                   |                                                                   |
|  Rows: Locality Name / H3 Hex (35 hexes)          |  X-Axis: Surge Multiplier (1.0x to 3.5x)                          |
|  Cols: 00:00 to 23:00                             |  Y-Axis: Rider Abandonment Rate %                                 |
|  Cells: Dark Red = more unfulfilled searches      |  Interpretation: Abandonment rises sharply past 2.2x surge        |
+-----------------------------------------------------------------------------------------------------------------------+
```

### Visual Specifications & Interaction Flow
1. **Vehicle Slicer Toggle**: Toggle between **All**, **Auto**, **Bike**, and **Cab** to compare funnel drop-offs and unfulfilled demand by vehicle type. Only requests with a matched driver have a vehicle type, so the vehicle views sum to less than **All**.

---

# Page 3: Supply-Side Unit Economics & Driver Retention

### Objective
Provide Fleet Operations & Business Strategists with deep visibility into driver hourly earnings, platform commission vs SaaS subscription net impact, and driver churn.

```
+-----------------------------------------------------------------------------------------------------------------------+
|  PAGE 3: SUPPLY-SIDE UNIT ECONOMICS & DRIVER CHURN ENGINE              [ Slicer: Tier ] [ Slicer: Churn Status ]    |
+-----------------------------------------------------------------------------------------------------------------------+
|  KPI CARD 1             |  KPI CARD 2             |  KPI CARD 3             |  KPI CARD 4                             |
|  Active Drivers         |  Net Hourly Productivity|  Churned Drivers        |  Avg Hours Online / Day                 |
|  2,206  (88.2%)         |  ₹26.90 / Hour          |  294  (11.8%)           |  7.7 hrs                                |
+---------------------------------------------------+-------------------------------------------------------------------+
|  VISUAL 1: Driver Net Hourly Earnings Distribution|  VISUAL 2: Business Model Unit Economics Comparison               |
|  (Histogram / Bar Chart: ₹/Hour Buckets)          |  (Side-by-Side Comparison: Commission vs Subscription)            |
|                                                   |                                                                   |
|  Buckets: < ₹0 (net loss) | ₹0-20 | ₹20-30 | ₹30-40 | > ₹40 |   * Gross Earnings: ₹420.29 per active driver-day               |
|  * All 294 churned drivers sit in the net-loss bucket;            |   * Rapido take-rate (18%): net ₹212.96 / day                   |
|    63% of active drivers earn ₹20-40 / hr                         |   * Namma Yatri SaaS (₹30 flat): net ₹258.61 / day (+21.4%)     |
+---------------------------------------------------+-------------------------------------------------------------------+
|  VISUAL 3: Driver Hours vs Earnings Cluster       |  VISUAL 4: High-Risk Churn Driver Roster                          |
|  (Scatter: Avg Daily Hours vs Net Hourly Earnings)|  (Interactive Roster Table with Retention Campaign Flags)         |
|                                                   |                                                                   |
|  * Churned drivers: 7.8 hrs online, zero earnings |  Driver ID | Name | Tier | Vehicle | Rides (30D) | Rec. Action    |
|  * Active drivers: 7.7 hrs online, ₹31 / hr avg   |  DRV_00005 | Syed Joshi | Silver | Bike | 0 | ₹200 Dry Zone  |
+-----------------------------------------------------------------------------------------------------------------------+
```

### Visual Specifications & Interaction Flow
1. **Retention Flag**: Clicking **Flag for Review** on a driver row in **Visual 4** shows the recommended action. It does not send anything to the driver; a notification workflow would need to be built separately.
