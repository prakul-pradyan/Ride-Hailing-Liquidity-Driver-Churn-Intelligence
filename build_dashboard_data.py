"""
PowerBI Web Dashboard Data Aggregator
=======================================
Reads generated CSVs and produces a structured JSON dataset `dashboard_data.json`
for the interactive 3-Page PowerBI Web Application.
"""

import pandas as pd
import numpy as np
import json
import os

dir_path = os.path.dirname(os.path.abspath(__file__))

print("Loading CSV datasets for PowerBI Web Dashboard...")
df_drivers = pd.read_csv(os.path.join(dir_path, "dim_drivers.csv"))
df_hexagons = pd.read_csv(os.path.join(dir_path, "dim_hexagons.csv"))
df_requests = pd.read_csv(os.path.join(dir_path, "fct_ride_requests.csv"))
df_logs = pd.read_csv(os.path.join(dir_path, "fct_driver_daily_logs.csv"))

# Calculate net_earnings
df_logs['net_earnings'] = df_logs['gross_earnings'] - df_logs['fuel_deadhead_cost'] - df_logs['platform_fee_or_sub']

# Parse timestamp
df_requests['request_timestamp'] = pd.to_datetime(df_requests['request_timestamp'])
df_requests['hour'] = df_requests['request_timestamp'].dt.hour
df_requests['date'] = df_requests['request_timestamp'].dt.strftime('%Y-%m-%d')

# 1. Macro KPIs
total_searches = len(df_requests)
completed_rides = len(df_requests[df_requests['event_status'] == 'COMPLETED'])
fulfillment_rate = round((completed_rides / total_searches) * 100, 2)

unfulfilled_requests = df_requests[df_requests['event_status'].isin(['SEARCHED', 'QUOTE_VIEWED', 'BROADCASTED', 'CANCELLED_DRIVER', 'CANCELLED_RIDER'])]
abandonment_rate = round((len(unfulfilled_requests) / total_searches) * 100, 2)
gross_revenue_leakage = round(unfulfilled_requests['estimated_fare'].sum(), 2)

total_hours = df_logs['hours_online'].sum()
total_net_earnings = df_logs['net_earnings'].sum()
hourly_productivity = round(total_net_earnings / total_hours, 2) if total_hours > 0 else 0.0

active_drivers = len(df_drivers[df_drivers['status'] == 'Active'])
churned_drivers = len(df_drivers[df_drivers['status'] == 'Churned'])

# 2. Hourly Demand & Fulfillment Trend (24 Hours)
hourly_trend = []
for h in range(24):
    sub = df_requests[df_requests['hour'] == h]
    searches_h = len(sub)
    completed_h = len(sub[sub['event_status'] == 'COMPLETED'])
    rate_h = round((completed_h / searches_h * 100), 2) if searches_h > 0 else 0
    avg_surge_h = round(sub['surge_multiplier'].mean(), 2) if searches_h > 0 else 1.0
    hourly_trend.append({
        "hour": f"{h:02d}:00",
        "searches": searches_h,
        "completed": completed_h,
        "fulfillment_rate": rate_h,
        "avg_surge": avg_surge_h
    })

# 3. Hexagon Spatial Performance & Matrix
hex_summary = []
for idx, h_row in df_hexagons.iterrows():
    h_id = h_row['h3_hex_id']
    sub = df_requests[df_requests['pickup_h3'] == h_id]
    tot = len(sub)
    comp = len(sub[sub['event_status'] == 'COMPLETED'])
    match_rate = round((comp / tot * 100), 2) if tot > 0 else 0
    leakage = round(sub[sub['event_status'].isin(['SEARCHED', 'QUOTE_VIEWED', 'BROADCASTED', 'CANCELLED_DRIVER', 'CANCELLED_RIDER'])]['estimated_fare'].sum(), 2)
    avg_surge = round(sub['surge_multiplier'].mean(), 2) if tot > 0 else 1.0
    
    # Calculate demand/supply ratio
    fulfilled_matches = len(sub[sub['event_status'].isin(['ACCEPTED', 'CANCELLED_RIDER', 'CANCELLED_DRIVER', 'COMPLETED'])])
    ratio = round(tot / fulfilled_matches, 2) if fulfilled_matches > 0 else 3.5
    
    hex_summary.append({
        "h3_hex_id": h_id,
        "locality_name": h_row['locality_name'],
        "zone_type": h_row['zone_type'],
        "latitude": h_row['latitude'],
        "longitude": h_row['longitude'],
        "is_tech_hub": bool(h_row['is_tech_hub']),
        "is_dry_zone": bool(h_row['is_dry_zone']),
        "total_demand": tot,
        "completed_rides": comp,
        "match_rate": match_rate,
        "demand_supply_ratio": ratio,
        "avg_surge": avg_surge,
        "revenue_leakage": leakage
    })

hex_summary = sorted(hex_summary, key=lambda x: x['demand_supply_ratio'], reverse=True)

# 4. Multi-Stage Funnel Data (Overall & By Vehicle Type)
def get_funnel(df_subset):
    tot = len(df_subset)
    s1 = tot
    s2 = len(df_subset[df_subset['event_status'].isin(['QUOTE_VIEWED', 'BROADCASTED', 'ACCEPTED', 'CANCELLED_RIDER', 'CANCELLED_DRIVER', 'COMPLETED'])])
    s3 = len(df_subset[df_subset['event_status'].isin(['BROADCASTED', 'ACCEPTED', 'CANCELLED_RIDER', 'CANCELLED_DRIVER', 'COMPLETED'])])
    s4 = len(df_subset[df_subset['event_status'].isin(['ACCEPTED', 'CANCELLED_RIDER', 'CANCELLED_DRIVER', 'COMPLETED'])])
    s5 = len(df_subset[df_subset['event_status'] == 'COMPLETED'])
    return [
        {"stage": "1. SEARCHED", "count": s1, "pct": 100.0},
        {"stage": "2. QUOTE_VIEWED", "count": s2, "pct": round(s2/s1*100, 1) if s1>0 else 0},
        {"stage": "3. BROADCASTED", "count": s3, "pct": round(s3/s1*100, 1) if s1>0 else 0},
        {"stage": "4. ACCEPTED", "count": s4, "pct": round(s4/s1*100, 1) if s1>0 else 0},
        {"stage": "5. COMPLETED", "count": s5, "pct": round(s5/s1*100, 1) if s1>0 else 0}
    ]

funnel_overall = get_funnel(df_requests)

# Join requests with driver vehicle_type for vehicle-specific funnel
df_req_vehicle = df_requests.merge(df_drivers[['driver_id', 'vehicle_type']], on='driver_id', how='left')

funnel_by_vehicle = {
    "All": funnel_overall,
    "Auto": get_funnel(df_req_vehicle[df_req_vehicle['vehicle_type'] == 'Auto']),
    "Bike": get_funnel(df_req_vehicle[df_req_vehicle['vehicle_type'] == 'Bike']),
    "Cab": get_funnel(df_req_vehicle[df_req_vehicle['vehicle_type'] == 'Cab'])
}

# 4b. Unfulfilled Demand Heatmap (Pickup Hexagon x Hour, Overall & By Vehicle Type)
def get_heatmap(df_subset):
    unfulfilled = df_subset[df_subset['event_status'].isin(['SEARCHED', 'QUOTE_VIEWED', 'BROADCASTED', 'CANCELLED_DRIVER', 'CANCELLED_RIDER'])]
    counts = unfulfilled.groupby(['pickup_h3', 'hour']).size()
    rows = []
    for _, h_row in df_hexagons.iterrows():
        values = [int(counts.get((h_row['h3_hex_id'], h), 0)) for h in range(24)]
        rows.append({"locality_name": h_row['locality_name'], "values": values})
    return rows

heatmap_by_vehicle = {
    "All": get_heatmap(df_requests),
    "Auto": get_heatmap(df_req_vehicle[df_req_vehicle['vehicle_type'] == 'Auto']),
    "Bike": get_heatmap(df_req_vehicle[df_req_vehicle['vehicle_type'] == 'Bike']),
    "Cab": get_heatmap(df_req_vehicle[df_req_vehicle['vehicle_type'] == 'Cab'])
}

# 5. Cancellation Reasons Breakdown
cancel_df = df_requests[df_requests['cancel_reason'].notnull()]
cancel_counts = cancel_df['cancel_reason'].value_counts().to_dict()
cancel_reasons_list = [{"reason": k, "count": int(v), "pct": round(v/len(cancel_df)*100, 1)} for k, v in cancel_counts.items()]

# 6. Dynamic Surge Elasticity Data Points
surge_bins = [1.0, 1.2, 1.5, 1.8, 2.2, 2.6, 3.0, 3.5]
surge_elasticity = []
for i in range(len(surge_bins)-1):
    low, high = surge_bins[i], surge_bins[i+1]
    sub = df_requests[(df_requests['surge_multiplier'] >= low) & (df_requests['surge_multiplier'] < high)]
    if len(sub) > 0:
        abandon = len(sub[sub['event_status'].isin(['SEARCHED', 'QUOTE_VIEWED', 'BROADCASTED', 'CANCELLED_DRIVER', 'CANCELLED_RIDER'])])
        aband_pct = round(abandon / len(sub) * 100, 1)
        surge_elasticity.append({
            "surge_range": f"{low:.1f}x - {high:.1f}x",
            "mid_surge": round((low+high)/2, 2),
            "abandonment_rate": aband_pct,
            "sample_size": len(sub)
        })

# 7. Driver Net Hourly Earnings Distribution Histogram
driver_hourly = df_logs.groupby('driver_id').agg(
    tot_hours=('hours_online', 'sum'),
    tot_net=('net_earnings', 'sum')
).reset_index()
driver_hourly['hourly_net'] = driver_hourly.apply(lambda r: r['tot_net']/r['tot_hours'] if r['tot_hours'] > 0 else 0, axis=1)
driver_hourly = driver_hourly.merge(df_drivers[['driver_id', 'status', 'name', 'vehicle_type', 'platform_tier']], on='driver_id')

bins = [-1000, 0, 20, 30, 40, 10000]
labels = ["< ₹0/hr (net loss)", "₹0 - ₹20/hr", "₹20 - ₹30/hr", "₹30 - ₹40/hr", "> ₹40/hr"]
driver_hourly['bucket'] = pd.cut(driver_hourly['hourly_net'], bins=bins, labels=labels)

dist_hist = []
for b in labels:
    sub = driver_hourly[driver_hourly['bucket'] == b]
    active_cnt = len(sub[sub['status'] == 'Active'])
    churn_cnt = len(sub[sub['status'] == 'Churned'])
    dist_hist.append({
        "bucket": b,
        "active_drivers": active_cnt,
        "churned_drivers": churn_cnt,
        "total": active_cnt + churn_cnt
    })

# 8. High Risk Churn Driver Roster
high_risk_roster = []
churned_sample = df_drivers[df_drivers['status'] == 'Churned'].head(15)
for idx, d_row in churned_sample.iterrows():
    d_id = d_row['driver_id']
    d_logs = df_logs[df_logs['driver_id'] == d_id]
    if len(d_logs) > 0:
        avg_hr = round(d_logs['hours_online'].mean(), 1)
        rides_30d = int(d_logs['rides_completed'].sum())
        high_risk_roster.append({
            "driver_id": d_id,
            "name": d_row['name'],
            "vehicle_type": d_row['vehicle_type'],
            "platform_tier": d_row['platform_tier'],
            "avg_daily_hours": avg_hr,
            "rides_completed_30d": rides_30d,
            "risk_bucket": "HIGH_CHURN_RISK",
            "recommended_action": "₹150 H3 Relocation Bounty" if d_row['vehicle_type'] == "Auto" else "₹200 Dry Zone Subsidy"
        })

output_json = {
    "kpis": {
        "fulfillment_rate": fulfillment_rate,
        "abandonment_rate": abandonment_rate,
        "gross_revenue_leakage": gross_revenue_leakage,
        "hourly_productivity": hourly_productivity,
        "active_drivers": active_drivers,
        "churned_drivers": churned_drivers,
        "total_searches": total_searches,
        "completed_rides": completed_rides
    },
    "hourly_trend": hourly_trend,
    "hexagons": hex_summary,
    "funnel": funnel_by_vehicle,
    "unfulfilled_heatmap": heatmap_by_vehicle,
    "cancel_reasons": cancel_reasons_list,
    "surge_elasticity": surge_elasticity,
    "earnings_distribution": dist_hist,
    "high_risk_roster": high_risk_roster
}

with open(os.path.join(dir_path, "dashboard_data.json"), "w") as f:
    json.dump(output_json, f, indent=2)

print(f"PowerBI Web Dashboard data generated successfully in dashboard_data.json!")
