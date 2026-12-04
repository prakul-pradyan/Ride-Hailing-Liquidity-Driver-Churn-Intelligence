# PowerBI 3-Page Executive Dashboard Blueprint & Wireframe Specification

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
|  54.2%  (-12.4% vs Target)| 31.8%  (+8.2% YoY)      | ₹18.4M (Peak Leakage)   | ₹214 / Online Hour      | 2,206 Active   |
|  [ Trendline Sparkline ] |  [ Trendline Sparkline ]| [ Trendline Sparkline ] | [ Trendline Sparkline ] | [ KPI Badge ]  |
+---------------------------------------------------+-------------------------------------------------------------------+
|  VISUAL 1: Geospatial H3 Hexagon Heatmap          |  VISUAL 2: Peak-Hour Hourly Demand vs Fulfillment Trendline        |
|  (Mapbox / Icon Map Custom Visual - Resolution 8) |  (Dual Axis Clustered Column & Line Chart)                        |
|                                                   |                                                                   |
|  * Red Hexes: Supply Starvation (Match < 55%)     |  Column: Total Ride Searches                                      |
|  * Amber Hexes: Balanced Liquidity (55% - 75%)    |  Line: Fulfillment Rate % (Spikes down at 08:30 - 10:30 AM)       |
|  * Green Hexes: High Liquidity (> 75%)            |                                                                   |
|                                                   |  [ 00:00 ] [ 04:00 ] [ 08:00 Peak ] [ 12:00 ] [ 16:00 ] [ 20:00 ] |
+---------------------------------------------------+-------------------------------------------------------------------+
|  VISUAL 3: Top 10 Supply-Starved Hexagon Matrix   |  VISUAL 4: Demand-to-Supply Ratio vs Surge Elasticity Scatter Plot|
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
Enable Operations Leads and Data Analysts to diagnose exact drop-off stages in the rider journey (App Open -> Search -> Broadcast -> Accept -> Complete) and isolate driver cancellation triggers.

```
+-----------------------------------------------------------------------------------------------------------------------+
|  PAGE 2: HYPERLOCAL CONVERSION FUNNEL & DROP-OFF DIAGNOSTIC             [ Slicer: Vehicle Type ] [ Slicer: Zone ]   |
+-----------------------------------------------------------------------------------------------------------------------+
|  VISUAL 1: Multi-Stage Event Conversion Funnel    |  VISUAL 2: Driver Cancellation Reasons Breakdown                  |
|  (Horizontal Funnel Chart Segmented by Vehicle)   |  (Donut / Horizontal Bar Chart)                                   |
|                                                   |                                                                   |
|  1. SEARCHED           [ 183,812 ] (100.0%)       |  * SHORT_TRIP_PAYOFF (<1.5km)   : 48.2%  [Red Bar]                 |
|  2. QUOTE_VIEWED       [ 165,430 ] ( 90.0%)       |  * DRY_ZONE_DROP                : 28.6%  [Amber Bar]               |
|  3. BROADCASTED        [ 134,180 ] ( 73.0%)       |  * LONG_WAIT_TIME               : 14.8%  [Gray Bar]                |
|  4. ACCEPTED           [  79,160 ] ( 43.1%) <---!!|  * DRIVER_NO_SHOW               :  8.4%  [Gray Bar]                |
|  5. COMPLETED          [  72,830 ] ( 39.6%)       |                                                                   |
+---------------------------------------------------+-------------------------------------------------------------------+
|  VISUAL 3: Unfulfilled Demand Matrix              |  VISUAL 4: Dynamic Surge Elasticity Index Scatter                 |
|  (Heatmap Grid: Pickup Hex vs Hour of Day)        |  (Scatter Plot: Surge Multiplier vs Rider Abandonment Rate %)     |
|                                                   |                                                                   |
|  Rows: Locality Name / H3 Hex                     |  X-Axis: Surge Multiplier (1.0x to 3.5x)                          |
|  Cols: 08:00 | 08:30 | 09:00 | 09:30 | 10:00        |  Y-Axis: Rider Abandonment Rate %                                 |
|  Cells: Heat Intensity (Dark Red = 70%+ Drop-off) |  Interpretation: Sharp curve upward past 2.2x surge (Price wall)  |
+-----------------------------------------------------------------------------------------------------------------------+
```

### Visual Specifications & Interaction Flow
1. **Vehicle Slicer Toggle**: Toggle between **Auto**, **Bike**, and **Cab** to observe that Auto driver cancellations spike on short trips (< 1.5 km), whereas Cab cancellations spike on traffic-heavy corridors.

---

# Page 3: Supply-Side Unit Economics & Driver Retention

### Objective
Provide Fleet Operations & Business Strategists with deep visibility into driver hourly earnings, platform commission vs SaaS subscription net impact, and predictive churn risk clusters.

```
+-----------------------------------------------------------------------------------------------------------------------+
|  PAGE 3: SUPPLY-SIDE UNIT ECONOMICS & DRIVER CHURN ENGINE              [ Slicer: Tier ] [ Slicer: Churn Status ]    |
+-----------------------------------------------------------------------------------------------------------------------+
|  KPI CARD 1             |  KPI CARD 2             |  KPI CARD 3             |  KPI CARD 4                             |
|  7D Rolling Retention % |  Net Hourly Productivity| Avg Idle Deadhead Min   | High-Risk Churn Drivers                 |
|  86.4%  (-4.1% MoM)     |  ₹214.50 / Hour         | 18.2 Mins / Trip        | 294 Drivers                             |
+---------------------------------------------------+-------------------------------------------------------------------+
|  VISUAL 1: Driver Net Hourly Earnings Distribution|  VISUAL 2: Business Model Unit Economics Comparison               |
|  (Histogram / Bar Chart: ₹/Hour Buckets)          |  (Side-by-Side Clustered Bar: Rapido vs Namma Yatri)              |
|                                                   |                                                                   |
|  Buckets: <₹100 | ₹100-150 | ₹150-200 | ₹200-250 |   * Gross Earnings: Equal (₹1,800/day)                             |
|  * Churned drivers concentrated in <₹120/hr zone  |   * Rapido Take-Rate (18%): Net ₹1,274 / day                      |
|                                                   |   * Namma Yatri SaaS (₹30 flat): Net ₹1,570 / day (+23% Driver Net)|
+---------------------------------------------------+-------------------------------------------------------------------+
|  VISUAL 3: Churn Risk Cluster Matrix              |  VISUAL 4: Actionable High-Risk Churn Driver Roster               |
|  (Scatter: 7D Rolling Hours vs Earnings Drop %)   |  (Interactive Roster Table with Retention Campaign Flags)         |
|                                                   |                                                                   |
|  * Quadrant 1 (Top Left) : HIGH RISK (Low Hours)  |  Driver ID | Name | Tier | Vehicle | 7D Earnings Drop | Rec. Action |
|  * Quadrant 2 (Bottom Right): HEALTHY ACTIVE      |  DRV_00412 | Shiva| Silver| Auto  |  -42.5%          | ₹150 Reloc. |
+-----------------------------------------------------------------------------------------------------------------------+
```

### Visual Specifications & Interaction Flow
1. **Retention Campaign Trigger**: Clicking a driver row in **Visual 4** expands historical trip logs and generates a dynamic repositioning bonus recommendation.
