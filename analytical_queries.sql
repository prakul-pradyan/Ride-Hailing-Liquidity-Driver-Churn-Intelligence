-- ==============================================================================
-- HYPERLOCAL RIDE-HAILING LIQUIDITY & CHURN DIAGNOSTIC
-- Advanced Analytical SQL Suite (PostgreSQL / Snowflake Dialect)
-- ==============================================================================

-- ------------------------------------------------------------------------------
-- QUERY A: Conversion Funnel Analysis
-- Measure stage-by-stage conversion and drop-off rates across the lifecycle:
-- App Open (SEARCHED) -> Quote View -> Broadcast -> Accept -> Complete,
-- segmented by 1-hour time blocks and Pickup H3 hexagon.
-- ------------------------------------------------------------------------------
WITH hourly_hex_events AS (
    SELECT 
        EXTRACT(HOUR FROM request_timestamp) AS hour_of_day,
        pickup_h3,
        h.locality_name,
        h.zone_type,
        COUNT(request_id) AS stage_1_searched,
        COUNT(CASE WHEN event_status IN ('QUOTE_VIEWED', 'BROADCASTED', 'ACCEPTED', 'CANCELLED_RIDER', 'CANCELLED_DRIVER', 'COMPLETED') THEN 1 END) AS stage_2_quote_viewed,
        COUNT(CASE WHEN event_status IN ('BROADCASTED', 'ACCEPTED', 'CANCELLED_RIDER', 'CANCELLED_DRIVER', 'COMPLETED') THEN 1 END) AS stage_3_broadcasted,
        COUNT(CASE WHEN event_status IN ('ACCEPTED', 'CANCELLED_RIDER', 'CANCELLED_DRIVER', 'COMPLETED') THEN 1 END) AS stage_4_accepted,
        COUNT(CASE WHEN event_status = 'COMPLETED' THEN 1 END) AS stage_5_completed,
        COUNT(CASE WHEN event_status = 'CANCELLED_DRIVER' THEN 1 END) AS driver_cancellations,
        COUNT(CASE WHEN event_status = 'CANCELLED_RIDER' THEN 1 END) AS rider_cancellations
    FROM fct_ride_requests r
    JOIN dim_hexagons h ON r.pickup_h3 = h.h3_hex_id
    GROUP BY EXTRACT(HOUR FROM request_timestamp), pickup_h3, h.locality_name, h.zone_type
),
funnel_conversion_calculated AS (
    SELECT 
        hour_of_day,
        pickup_h3,
        locality_name,
        zone_type,
        stage_1_searched,
        stage_2_quote_viewed,
        stage_3_broadcasted,
        stage_4_accepted,
        stage_5_completed,
        -- Stage-to-Stage Retention %
        ROUND(stage_2_quote_viewed::NUMERIC / NULLIF(stage_1_searched, 0) * 100, 2) AS quote_conversion_pct,
        ROUND(stage_3_broadcasted::NUMERIC / NULLIF(stage_2_quote_viewed, 0) * 100, 2) AS broadcast_conversion_pct,
        ROUND(stage_4_accepted::NUMERIC / NULLIF(stage_3_broadcasted, 0) * 100, 2) AS match_acceptance_pct, -- Key supply match metric!
        ROUND(stage_5_completed::NUMERIC / NULLIF(stage_4_accepted, 0) * 100, 2) AS completion_given_accept_pct,
        -- Overall End-to-End Fulfillment Rate
        ROUND(stage_5_completed::NUMERIC / NULLIF(stage_1_searched, 0) * 100, 2) AS overall_fulfillment_rate_pct,
        -- Bottleneck Attribution
        (stage_1_searched - stage_2_quote_viewed) AS fare_abandonment_dropoff,
        (stage_3_broadcasted - stage_4_accepted) AS supply_starvation_dropoff
    FROM hourly_hex_events
)
SELECT * 
FROM funnel_conversion_calculated
WHERE hour_of_day BETWEEN 8 AND 11 -- Focus on Morning Peak
ORDER BY hour_of_day ASC, stage_1_searched DESC;


-- ------------------------------------------------------------------------------
-- QUERY B: Hyperlocal Liquidity Imbalance & Revenue Leakage
-- Identify Top 10 "Supply-Starved" H3 Hexes where Demand-to-Supply ratio > 2.5
-- and compute total estimated unfulfilled revenue leakage during peak hours.
-- ------------------------------------------------------------------------------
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
    WHERE EXTRACT(HOUR FROM r.request_timestamp) BETWEEN 8 AND 11 -- Morning Peak Window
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
        ROUND(total_demand_searches::NUMERIC / NULLIF(fulfilled_supply_matches, 1), 2) AS demand_to_supply_ratio,
        ROUND(avg_surge_multiplier, 2) AS avg_surge_multiplier,
        ROUND(avg_estimated_fare, 2) AS avg_estimated_fare,
        ROUND(gross_revenue_leakage_inr, 2) AS gross_revenue_leakage_inr,
        -- Calculate percentage of company gross booking volume lost
        ROUND(unfulfilled_demand::NUMERIC / NULLIF(total_demand_searches, 0) * 100, 2) AS unfulfilled_demand_pct
    FROM peak_hour_hex_liquidity
)
SELECT 
    DENSE_RANK() OVER (ORDER BY demand_to_supply_ratio DESC) AS starvation_rank,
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


-- ------------------------------------------------------------------------------
-- QUERY C: Driver Idle Deadheading & Hourly Productivity Analysis
-- Compute net driver earnings per online hour and detect idle deadhead time &
-- distance between completed drop-off and the next accepted trip using LAG().
-- ------------------------------------------------------------------------------
WITH completed_trips_ordered AS (
    SELECT 
        request_id,
        driver_id,
        request_timestamp,
        pickup_h3,
        drop_h3,
        trip_distance_km,
        trip_duration_min,
        estimated_fare,
        -- Window function to get previous trip drop-off location & timestamp
        LAG(drop_h3) OVER (PARTITION BY driver_id ORDER BY request_timestamp) AS prev_drop_h3,
        LAG(request_timestamp) OVER (PARTITION BY driver_id ORDER BY request_timestamp) AS prev_request_timestamp,
        LAG(trip_duration_min) OVER (PARTITION BY driver_id ORDER BY request_timestamp) AS prev_trip_duration_min
    FROM fct_ride_requests
    WHERE event_status = 'COMPLETED' AND driver_id IS NOT NULL
),
idle_deadhead_calculated AS (
    SELECT 
        driver_id,
        request_id,
        request_timestamp AS current_trip_start,
        prev_drop_h3,
        pickup_h3 AS current_pickup_h3,
        -- Calculate idle gap minutes between previous trip completion and current acceptance
        ROUND(
            EXTRACT(EPOCH FROM (request_timestamp - prev_request_timestamp)) / 60.0 - prev_trip_duration_min, 2
        ) AS idle_deadhead_minutes,
        -- Detect if driver had to travel across hexes to reach next pickup (deadheading)
        CASE WHEN prev_drop_h3 IS NOT NULL AND prev_drop_h3 <> pickup_h3 THEN 1 ELSE 0 END AS repositioned_hex_flag,
        estimated_fare
    FROM completed_trips_ordered
),
driver_daily_productivity AS (
    SELECT 
        l.driver_id,
        d.name,
        d.vehicle_type,
        d.platform_tier,
        l.log_date,
        l.hours_online,
        l.rides_completed,
        l.gross_earnings,
        l.fuel_deadhead_cost,
        l.net_earnings,
        ROUND(l.net_earnings / NULLIF(l.hours_online, 0), 2) AS net_earnings_per_online_hour,
        COALESCE(ROUND(AVG(i.idle_deadhead_minutes), 1), 0.0) AS avg_idle_deadhead_min_per_trip
    FROM fct_driver_daily_logs l
    JOIN dim_drivers d ON l.driver_id = d.driver_id
    LEFT JOIN idle_deadhead_calculated i ON l.driver_id = i.driver_id AND CAST(i.current_trip_start AS DATE) = l.log_date
    WHERE l.hours_online > 0
    GROUP BY l.driver_id, d.name, d.vehicle_type, d.platform_tier, l.log_date, l.hours_online, l.rides_completed, l.gross_earnings, l.fuel_deadhead_cost, l.net_earnings
)
SELECT * 
FROM driver_daily_productivity
ORDER BY log_date DESC, net_earnings_per_online_hour ASC;


-- ------------------------------------------------------------------------------
-- QUERY D: Driver Churn Survival Cohort Analysis & Risk Bucket Engine
-- Categorize drivers into churn risk buckets based on rolling 7-day acceptance
-- rate drops and earnings trajectory using window functions.
-- ------------------------------------------------------------------------------
WITH driver_daily_performance AS (
    SELECT 
        l.driver_id,
        l.log_date,
        d.status AS current_status,
        l.rides_accepted,
        l.rides_completed,
        l.net_earnings,
        l.hours_online,
        -- Calculate daily acceptance rate %
        ROUND(l.rides_accepted::NUMERIC / NULLIF(l.rides_accepted + (
            SELECT COUNT(1) 
            FROM fct_ride_requests r 
            WHERE r.driver_id = l.driver_id 
              AND CAST(r.request_timestamp AS DATE) = l.log_date 
              AND r.event_status = 'CANCELLED_DRIVER'
        ), 0) * 100, 2) AS daily_acceptance_rate_pct
    FROM fct_driver_daily_logs l
    JOIN dim_drivers d ON l.driver_id = d.driver_id
),
rolling_7day_trajectory AS (
    SELECT 
        driver_id,
        log_date,
        current_status,
        net_earnings,
        hours_online,
        daily_acceptance_rate_pct,
        -- Rolling 7-day average net earnings
        ROUND(AVG(net_earnings) OVER (
            PARTITION BY driver_id 
            ORDER BY log_date 
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ), 2) AS rolling_7d_avg_net_earnings,
        -- Rolling 7-day average hours online
        ROUND(AVG(hours_online) OVER (
            PARTITION BY driver_id 
            ORDER BY log_date 
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ), 2) AS rolling_7d_avg_hours,
        -- Rolling 7-day acceptance rate
        ROUND(AVG(daily_acceptance_rate_pct) OVER (
            PARTITION BY driver_id 
            ORDER BY log_date 
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ), 2) AS rolling_7d_avg_accept_rate,
        -- Earnings 7 days prior for trajectory delta
        LAG(net_earnings, 7) OVER (
            PARTITION BY driver_id 
            ORDER BY log_date
        ) AS net_earnings_7d_ago
    FROM driver_daily_performance
),
churn_risk_segmentation AS (
    SELECT 
        driver_id,
        log_date,
        current_status,
        rolling_7d_avg_net_earnings,
        rolling_7d_avg_hours,
        rolling_7d_avg_accept_rate,
        CASE 
            WHEN net_earnings_7d_ago > 0 THEN 
                ROUND(((rolling_7d_avg_net_earnings - net_earnings_7d_ago) / net_earnings_7d_ago) * 100, 2)
            ELSE 0.00 
        END AS earnings_7d_pct_change,
        -- Risk Rule Engine:
        -- High Risk: Rolling hours < 3.0 OR 7-day earnings drop > 35% OR accept rate < 50%
        -- Medium Risk: Rolling hours between 3.0 and 5.5 OR earnings drop between 15% and 35%
        -- Low Risk / Active: Consistent online time and earnings stability
        CASE 
            WHEN rolling_7d_avg_hours < 3.0 OR (net_earnings_7d_ago > 0 AND (rolling_7d_avg_net_earnings - net_earnings_7d_ago) / net_earnings_7d_ago < -0.35) OR rolling_7d_avg_accept_rate < 50.0 THEN 'HIGH_CHURN_RISK'
            WHEN rolling_7d_avg_hours BETWEEN 3.0 AND 5.5 OR (net_earnings_7d_ago > 0 AND (rolling_7d_avg_net_earnings - net_earnings_7d_ago) / net_earnings_7d_ago BETWEEN -0.35 AND -0.15) THEN 'MEDIUM_CHURN_RISK'
            ELSE 'HEALTHY_ACTIVE'
        END AS churn_risk_bucket
    FROM rolling_7day_trajectory
)
SELECT 
    churn_risk_bucket,
    COUNT(DISTINCT driver_id) AS total_drivers_in_bucket,
    ROUND(AVG(rolling_7d_avg_net_earnings), 2) AS avg_bucket_net_earnings_inr,
    ROUND(AVG(rolling_7d_avg_hours), 1) AS avg_bucket_daily_hours,
    ROUND(AVG(rolling_7d_avg_accept_rate), 2) AS avg_bucket_accept_rate_pct
FROM churn_risk_segmentation
WHERE log_date = (SELECT MAX(log_date) FROM fct_driver_daily_logs) -- Latest active snapshot date
GROUP BY churn_risk_bucket
ORDER BY total_drivers_in_bucket DESC;
