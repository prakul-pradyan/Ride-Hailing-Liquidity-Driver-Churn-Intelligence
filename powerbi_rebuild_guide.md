# Power BI Rebuild Guide (From Scratch)
## Ride-Hailing Liquidity & Driver Churn Diagnostic

Canvas: **16:9, 1280 × 720 px**. Positions are given as **X, Y, Width, Height**
(set them in Format → General → Properties → Size & Position).

---

## STEP 0 — New file + theme
1. Open Power BI Desktop → **Blank report** → Save as `RideHailing_Liquidity_Diagnostic.pbix`.
2. **View** tab → **Themes** dropdown → **Browse for themes** → pick `ridehailing_theme.json` (in the project folder).
   Every page and visual now gets the dark navy background, card colour, borders and palette automatically.

---

## STEP 1 — Load & clean data (Power Query)
**Home → Get data → Text/CSV**, load all four: `dim_drivers`, `dim_hexagons`, `fct_ride_requests`, `fct_driver_daily_logs` → click **Transform Data**.

| Table | Action |
|---|---|
| fct_ride_requests | `request_timestamp` → **Date/Time**; `estimated_fare`, `surge_multiplier`, `tip_amount`, `trip_distance_km`, `trip_duration_min` → **Decimal Number** |
| fct_ride_requests | Add Column → Custom Column: `Date` = `Date.From([request_timestamp])` → type **Date** |
| fct_ride_requests | Add Column → Custom Column: `Hour` = `Time.Hour([request_timestamp])` → type **Whole Number** |
| fct_driver_daily_logs | `log_date` → **Date**; money/hours columns → **Decimal Number** |
| fct_driver_daily_logs | Custom Column: `net_earnings` = `[gross_earnings] - [fuel_deadhead_cost] - [platform_fee_or_sub]` → **Decimal Number** |
| dim_hexagons | `is_tech_hub`, `is_dry_zone` → **True/False** |
| dim_drivers | `onboard_date` → **Date** |

**Close & Apply**.

---

## STEP 2 — Date table + relationships
**Modeling → New Table**:
```dax
dim_date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2026, 8, 1 ), DATE ( 2026, 8, 30 ) ),
    "Day Name", FORMAT ( [Date], "ddd" ),
    "Is Weekend", WEEKDAY ( [Date], 2 ) > 5
)
```
Right-click `dim_date` → **Mark as date table** → column `Date`.

**Model view** — all **One to many (1:\*)**, **Single** direction:

| From (1) | To (*) | Active |
|---|---|---|
| dim_drivers[driver_id] | fct_ride_requests[driver_id] | Yes |
| dim_drivers[driver_id] | fct_driver_daily_logs[driver_id] | Yes |
| dim_hexagons[h3_hex_id] | fct_ride_requests[pickup_h3] | Yes |
| dim_hexagons[h3_hex_id] | fct_ride_requests[drop_h3] | **No** (dotted line) |
| dim_date[Date] | fct_ride_requests[Date] | Yes |
| dim_date[Date] | fct_driver_daily_logs[log_date] | Yes |

Hide in report view: the fact-table `driver_id`, `pickup_h3`, `drop_h3`, `Date`, `log_date`.

---

## STEP 3 — Calculated columns
**fct_ride_requests** (select table → Table tools → New column):
```dax
Distance Band =
SWITCH ( TRUE (),
    fct_ride_requests[trip_distance_km] < 1.5, "1) < 1.5 km",
    fct_ride_requests[trip_distance_km] < 5,   "2) 1.5–5 km",
    fct_ride_requests[trip_distance_km] < 10,  "3) 5–10 km",
    "4) 10+ km" )
```
```dax
Surge Band =
SWITCH ( TRUE (),
    fct_ride_requests[surge_multiplier] <= 1.0, "1) 1.0x (no surge)",
    fct_ride_requests[surge_multiplier] < 1.5,  "2) 1.0–1.5x",
    fct_ride_requests[surge_multiplier] < 2.0,  "3) 1.5–2.0x",
    fct_ride_requests[surge_multiplier] < 2.5,  "4) 2.0–2.5x",
    "5) 2.5x+" )
```
```dax
Is Peak = IF ( fct_ride_requests[Hour] >= 8 && fct_ride_requests[Hour] <= 11, "Morning Peak (8–11)", "Off-Peak" )
```

**dim_drivers**:
```dax
Driver Hourly Net (₹) =
DIVIDE (
    CALCULATE ( SUM ( fct_driver_daily_logs[net_earnings] ) ),
    CALCULATE ( SUM ( fct_driver_daily_logs[hours_online] ) )
)
```
```dax
Hours Last 7D = CALCULATE ( SUM ( fct_driver_daily_logs[hours_online] ), fct_driver_daily_logs[log_date] >= DATE ( 2026, 8, 24 ) )
```
```dax
Hours Prior 7D =
CALCULATE ( SUM ( fct_driver_daily_logs[hours_online] ),
    fct_driver_daily_logs[log_date] >= DATE ( 2026, 8, 17 ),
    fct_driver_daily_logs[log_date] <= DATE ( 2026, 8, 23 ) )
```
```dax
Hours Change 7D % = DIVIDE ( dim_drivers[Hours Last 7D] - dim_drivers[Hours Prior 7D], dim_drivers[Hours Prior 7D] )
```
```dax
Churn Risk =
SWITCH ( TRUE (),
    ISBLANK ( dim_drivers[Hours Prior 7D] ), "No History",
    dim_drivers[Hours Change 7D %] <= -0.5, "High",
    dim_drivers[Hours Change 7D %] <= -0.2, "Medium",
    "Low" )
```
```dax
Fee Model =
IF (
    CALCULATE ( COUNTROWS ( fct_driver_daily_logs ),
        fct_driver_daily_logs[platform_fee_or_sub] <> 30,
        fct_driver_daily_logs[platform_fee_or_sub] <> 0 ) = 0,
    "SaaS Subscription (₹30/day)",
    "Commission (18%)" )
```
```dax
Earnings Band =
VAR e = dim_drivers[Driver Hourly Net (₹)]
RETURN SWITCH ( TRUE (),
    e < 0,  "1) Loss-making",
    e < 25, "2) ₹0–25/hr",
    e < 50, "3) ₹25–50/hr",
    e < 75, "4) ₹50–75/hr",
    "5) ₹75+/hr" )
```
> Check the min/max of `Driver Hourly Net (₹)` in a table first and adjust band edges so drivers spread across bands.

---

## STEP 4 — Measures
**Home → Enter Data** → name `_Measures` → Load. Add each with **New measure**, then delete `Column1`.
Rates return a **ratio** — set Format = **Percentage**, 1 decimal (don't multiply by 100).

### Funnel / liquidity
```dax
Searches = COUNTROWS ( fct_ride_requests )
Quotes Viewed = CALCULATE ( [Searches], fct_ride_requests[event_status] <> "SEARCHED" )
Broadcasted = CALCULATE ( [Searches], fct_ride_requests[event_status] IN { "BROADCASTED", "ACCEPTED", "CANCELLED_RIDER", "CANCELLED_DRIVER", "COMPLETED" } )
Accepted = CALCULATE ( [Searches], fct_ride_requests[event_status] IN { "ACCEPTED", "CANCELLED_RIDER", "CANCELLED_DRIVER", "COMPLETED" } )
Completed = CALCULATE ( [Searches], fct_ride_requests[event_status] = "COMPLETED" )

Fulfillment Rate = DIVIDE ( [Completed], [Searches] )
Peak Tech-Hub Fulfillment =
CALCULATE ( [Fulfillment Rate], fct_ride_requests[Hour] >= 8, fct_ride_requests[Hour] <= 11, dim_hexagons[is_tech_hub] = TRUE () )
Rider Abandonment Rate = DIVIDE ( CALCULATE ( [Searches], fct_ride_requests[event_status] IN { "SEARCHED", "QUOTE_VIEWED" } ), [Searches] )
Broadcast Timeout Rate = DIVIDE ( CALCULATE ( [Searches], fct_ride_requests[event_status] = "BROADCASTED" ), [Broadcasted] )
Driver Cancellation Rate = DIVIDE ( CALCULATE ( [Searches], fct_ride_requests[event_status] = "CANCELLED_DRIVER" ), [Accepted] )
Demand Supply Ratio = DIVIDE ( [Searches], [Accepted] )
Avg Surge = AVERAGE ( fct_ride_requests[surge_multiplier] )
Revenue Leakage (₹) = CALCULATE ( SUM ( fct_ride_requests[estimated_fare] ), fct_ride_requests[event_status] <> "COMPLETED" )
```
Formats: `Demand Supply Ratio` → Decimal, 2 dp. `Avg Surge` → Decimal, 2 dp. `Revenue Leakage (₹)` → Currency ₹, 0 dp.

### Dry-zone driver cancellations (uses the inactive drop relationship)
```dax
Driver Cancel Rate – Dry Drop =
CALCULATE ( [Driver Cancellation Rate],
    USERELATIONSHIP ( dim_hexagons[h3_hex_id], fct_ride_requests[drop_h3] ),
    dim_hexagons[is_dry_zone] = TRUE () )
```

### Surge elasticity
```dax
Quote Conversion = DIVIDE ( [Broadcasted], [Searches] )
Surge Elasticity Index =
VAR ConvBase  = CALCULATE ( [Quote Conversion], fct_ride_requests[surge_multiplier] <= 1.2 )
VAR ConvSurge = CALCULATE ( [Quote Conversion], fct_ride_requests[surge_multiplier] > 1.2 )
VAR PriceBase  = CALCULATE ( [Avg Surge], fct_ride_requests[surge_multiplier] <= 1.2 )
VAR PriceSurge = CALCULATE ( [Avg Surge], fct_ride_requests[surge_multiplier] > 1.2 )
RETURN DIVIDE ( DIVIDE ( ConvSurge - ConvBase, ConvBase ), DIVIDE ( PriceSurge - PriceBase, PriceBase ) )
```
(Negative value = riders convert less as price rises; below −1 = highly price-sensitive.)

### Supply / drivers
```dax
Net Earnings (₹) = SUM ( fct_driver_daily_logs[net_earnings] )
Online Hours = SUM ( fct_driver_daily_logs[hours_online] )
Hourly Productivity (₹/hr) = DIVIDE ( [Net Earnings (₹)], [Online Hours] )
Avg Daily Net (₹) = DIVIDE ( [Net Earnings (₹)], COUNTROWS ( fct_driver_daily_logs ) )
Active Drivers = CALCULATE ( DISTINCTCOUNT ( fct_driver_daily_logs[driver_id] ), fct_driver_daily_logs[hours_online] > 0 )
Drivers = COUNTROWS ( dim_drivers )
Churned Drivers = CALCULATE ( [Drivers], dim_drivers[status] = "Churned" )
Churn Rate = DIVIDE ( [Churned Drivers], [Drivers] )
High Risk Drivers = CALCULATE ( [Drivers], dim_drivers[Churn Risk] = "High" )

Rolling 7D Retention =
VAR EndDate = MAX ( dim_date[Date] )
VAR Prior = CALCULATETABLE ( VALUES ( fct_driver_daily_logs[driver_id] ),
                DATESBETWEEN ( dim_date[Date], EndDate - 13, EndDate - 7 ) )
VAR Curr  = CALCULATETABLE ( VALUES ( fct_driver_daily_logs[driver_id] ),
                DATESBETWEEN ( dim_date[Date], EndDate - 6, EndDate ) )
RETURN DIVIDE ( COUNTROWS ( INTERSECT ( Curr, Prior ) ), COUNTROWS ( Prior ) )
```

---

## PAGE 1 — "1. Executive Liquidity Overview"

| # | Visual | Title | Fields | X, Y, W, H |
|---|---|---|---|---|
| 1 | Text box | **BENGALURU RIDE-HAILING LIQUIDITY DIAGNOSTIC** + subtitle *Peak-hour supply starvation & revenue leakage* | – | 24, 12, 700, 50 |
| 2 | Slicer (Dropdown) | Zone Type | dim_hexagons[zone_type] | 860, 14, 190, 46 |
| 3 | Slicer (Between) | Date | dim_date[Date] | 1066, 14, 190, 46 |
| 4 | Card | Fulfillment Rate | [Fulfillment Rate] | 24, 76, 232, 96 |
| 5 | Card | Peak Tech-Hub Fulfillment | [Peak Tech-Hub Fulfillment] | 272, 76, 232, 96 |
| 6 | Card | Revenue Leakage | [Revenue Leakage (₹)] | 520, 76, 232, 96 |
| 7 | Card | Rider Abandonment | [Rider Abandonment Rate] | 768, 76, 232, 96 |
| 8 | Card | Driver ₹ / Online Hour | [Hourly Productivity (₹/hr)] | 1016, 76, 240, 96 |
| 9 | Line & clustered column | 24-Hour Demand vs Fulfillment | X: fct_ride_requests[Hour] · Column: [Searches] · Line: [Fulfillment Rate] · turn **Secondary Y-axis ON** | 24, 188, 760, 300 |
| 10 | Table | Top Supply-Starved Hexes (Morning Peak) | locality_name, [Searches], [Demand Supply Ratio], [Fulfillment Rate], [Avg Surge], [Revenue Leakage (₹)] · Visual filter: `Is Peak = Morning Peak` · Top N 10 by Demand Supply Ratio · sort by ratio desc | 800, 188, 456, 300 |
| 11 | Clustered bar | Revenue Leakage by Zone Type | Y: zone_type · X: [Revenue Leakage (₹)] | 24, 504, 616, 196 |
| 12 | Clustered column | Peak vs Off-Peak Fulfillment by Zone | X: zone_type · Y: [Fulfillment Rate] · Legend: Is Peak | 656, 504, 600, 196 |

Conditional formatting on #10: Fulfillment Rate column → Background color → Rules: `< 0.45` red `#EF4444`, `0.45–0.6` amber `#F59E0B`, `≥ 0.6` green `#10B981`.

Optional swap for #11: **Map/Azure Map** visual with Latitude/Longitude from dim_hexagons, bubble size = Revenue Leakage, colour = Fulfillment Rate (enable map visuals in File → Options → Security first).

---

## PAGE 2 — "2. Funnel & Drop-off Diagnostic"

| # | Visual | Title | Fields | X, Y, W, H |
|---|---|---|---|---|
| 1 | Text box | **CONVERSION FUNNEL & DROP-OFF DIAGNOSTIC** | – | 24, 12, 600, 50 |
| 2 | Slicer (Tile) | Time Window | fct_ride_requests[Is Peak] | 760, 14, 240, 46 |
| 3 | Slicer (Dropdown) | Locality | dim_hexagons[locality_name] | 1016, 14, 240, 46 |
| 4 | Funnel | Search → Complete Funnel | Values (no category): [Searches], [Quotes Viewed], [Broadcasted], [Accepted], [Completed] | 24, 76, 400, 320 |
| 5 | Donut | Cancellation Reasons | Legend: cancel_reason · Values: [Searches] · filter cancel_reason is not blank | 440, 76, 400, 320 |
| 6 | Clustered column | Driver Cancellation Rate by Trip Distance | X: Distance Band · Y: [Driver Cancellation Rate] | 856, 76, 400, 200 |
| 7 | Card | Driver Cancel Rate – Dry-Zone Drops | [Driver Cancel Rate – Dry Drop] | 856, 292, 196, 104 |
| 8 | Card | Surge Elasticity Index | [Surge Elasticity Index] (2 dp) | 1060, 292, 196, 104 |
| 9 | Matrix | Unfulfilled Demand Heatmap | Rows: locality_name · Columns: Hour · Values: [Revenue Leakage (₹)] · Cell elements → Background color gradient (dark → `#EF4444`) | 24, 412, 816, 288 |
| 10 | Line chart | Surge Price Wall | X: Surge Band · Y: [Rider Abandonment Rate] | 856, 412, 400, 288 |

> Don't add a vehicle_type slicer here: requests that never got a driver have no vehicle, so filtering by vehicle would wipe out the unfulfilled demand and make the funnel look much healthier than it is.

---

## PAGE 3 — "3. Driver Economics & Retention"

| # | Visual | Title | Fields | X, Y, W, H |
|---|---|---|---|---|
| 1 | Text box | **SUPPLY-SIDE UNIT ECONOMICS & CHURN** | – | 24, 12, 600, 50 |
| 2 | Slicer (Tile) | Vehicle | dim_drivers[vehicle_type] | 760, 14, 240, 46 |
| 3 | Slicer (Dropdown) | Tier | dim_drivers[platform_tier] | 1016, 14, 240, 46 |
| 4 | Card | Active Drivers | [Active Drivers] | 24, 76, 296, 96 |
| 5 | Card | Rolling 7D Retention | [Rolling 7D Retention] | 336, 76, 296, 96 |
| 6 | Card | Driver ₹ / Online Hour | [Hourly Productivity (₹/hr)] | 648, 76, 296, 96 |
| 7 | Card | High-Risk Drivers | [High Risk Drivers] | 960, 76, 296, 96 |
| 8 | Stacked column | Driver Hourly Earnings Distribution | X: Earnings Band · Y: [Drivers] · Legend: status | 24, 188, 616, 256 |
| 9 | Clustered bar | Commission vs Subscription | Y: Fee Model · X: [Avg Daily Net (₹)], [Hourly Productivity (₹/hr)] | 656, 188, 600, 124 |
| 10 | Clustered bar | Churn Rate by Fee Model | Y: Fee Model · X: [Churn Rate] | 656, 320, 600, 124 |
| 11 | Scatter | Churn Risk Clusters | Values: driver_id · X: Hours Change 7D % (Don't summarize) · Y: Driver Hourly Net (₹) · Legend: Churn Risk | 24, 460, 500, 240 |
| 12 | Table | High-Risk Driver Roster | driver_id, name, vehicle_type, platform_tier, Fee Model, Hours Prior 7D, Hours Last 7D, Hours Change 7D % · filter Churn Risk = High · sort Hours Change asc | 540, 460, 716, 240 |

Scatter colours (Format → Markers → colours): High `#EF4444`, Medium `#F59E0B`, Low `#10B981`.

---

## STEP 5 — Navigation & finish
1. Rename pages (right-click tab): `1. Executive Liquidity Overview`, `2. Funnel & Drop-off Diagnostic`, `3. Driver Economics & Retention`.
2. On each page: **Insert → Buttons → Navigator → Page navigator**, place at 24, 690… or replace the header row; style selected state `#06B6D4`.
3. **View → Sync slicers**: sync the Date slicer across all 3 pages.
4. Ctrl+click buttons to test, then **File → Export → PDF** for screenshots / **Publish** to Power BI Service.
