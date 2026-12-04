"""
Hyperlocal Ride-Hailing Liquidity & Driver Churn Synthetic Data Generator
==========================================================================
Generates 30 days of high-fidelity, event-stream data (~100,000+ ride requests)
in Bengaluru tech corridors (Koramangala, Bellandur, Whitefield, HSR Layout, etc.).

Models non-random operational dynamics:
  1. Morning peak-hour surges (08:00 AM - 11:30 AM) with 4x demand & supply starvation.
  2. Rain shock events with supply contraction and high rider abandonment.
  3. Short-trip (< 1.5 km) and dry-zone drop-off driver cancellation penalties.
  4. Driver daily operational logs with fuel deadhead cost & churn signals.

Outputs:
  - dim_drivers.csv
  - dim_hexagons.csv
  - fct_ride_requests.csv
  - fct_driver_daily_logs.csv
"""

import sys
import os
import random
import math
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

# Try importing h3, fallback to deterministic synthetic hex generator if not present
try:
    import h3
    H3_AVAILABLE = True
    def get_h3_res8(lat, lng):
        try:
            # h3-py v4 syntax
            return h3.latlng_to_cell(lat, lng, 8)
        except AttributeError:
            # h3-py v3 syntax
            return h3.geo_to_h3(lat, lng, 8)
except ImportError:
    H3_AVAILABLE = False
    def get_h3_res8(lat, lng):
        # Deterministic synthetic hex ID generator mimicking H3 resolution 8
        lat_int = int((lat - 12.0) * 1000)
        lng_int = int((lng - 77.0) * 1000)
        return f"8861892{lat_int:03x}{lng_int:03x}"

# Seed for reproducible synthetic data generation
RANDOM_SEED = 42
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

print("Starting Hyperlocal Ride-Hailing Synthetic Data Generation...")

# ==============================================================================
# 1. GEOSPATIAL & HEXAGON SETUP (BENGALURU CORRIDORS)
# ==============================================================================
LOCALITIES = [
    {"locality_name": "Koramangala 5th Block", "zone_type": "Tech Park & Commercial", "lat": 12.9352, "lng": 77.6245, "is_tech_hub": True, "is_dry_zone": False},
    {"locality_name": "Bellandur ORR", "zone_type": "Tech Park", "lat": 12.9279, "lng": 77.6811, "is_tech_hub": True, "is_dry_zone": False},
    {"locality_name": "Kadubeesanahalli / Embassy TechVillage", "zone_type": "Tech Park", "lat": 12.9365, "lng": 77.6963, "is_tech_hub": True, "is_dry_zone": False},
    {"locality_name": "Whitefield ITPL", "zone_type": "Tech Park", "lat": 12.9698, "lng": 77.7499, "is_tech_hub": True, "is_dry_zone": False},
    {"locality_name": "HSR Layout Sector 1", "zone_type": "Residential & Startups", "lat": 12.9121, "lng": 77.6446, "is_tech_hub": False, "is_dry_zone": False},
    {"locality_name": "Electronic City Phase 1", "zone_type": "Tech Park", "lat": 12.8452, "lng": 77.6602, "is_tech_hub": True, "is_dry_zone": False},
    {"locality_name": "Indiranagar 100ft Road", "zone_type": "Commercial & Nightlife", "lat": 12.9784, "lng": 77.6408, "is_tech_hub": False, "is_dry_zone": False},
    {"locality_name": "Marathahalli Multiplex", "zone_type": "Transit Hub", "lat": 12.9592, "lng": 77.6974, "is_tech_hub": False, "is_dry_zone": False},
    {"locality_name": "Sarjapur Road Wipro Gate", "zone_type": "Tech Park & Residential", "lat": 12.9103, "lng": 77.6850, "is_tech_hub": True, "is_dry_zone": False},
    {"locality_name": "Varthur outskirts", "zone_type": "Low Demand Suburban", "lat": 12.9406, "lng": 77.7470, "is_tech_hub": False, "is_dry_zone": True},
    {"locality_name": "Attibele Industrial Zone", "zone_type": "Low Demand Suburban", "lat": 12.7781, "lng": 77.7712, "is_tech_hub": False, "is_dry_zone": True},
    {"locality_name": "Hebbal Outer Ring", "zone_type": "Transit Corridor", "lat": 13.0358, "lng": 77.5970, "is_tech_hub": False, "is_dry_zone": False},
]

# Generate multiple H3 Resolution 8 hexes around each locality center
hexagons_data = []
hex_id_map = {} # maps hex_id to metadata dict

for loc in LOCALITIES:
    base_lat, base_lng = loc["lat"], loc["lng"]
    # Generate 3-4 sub-hexes per locality by small jitter
    for offset_i in range(3):
        jitter_lat = base_lat + random.uniform(-0.008, 0.008)
        jitter_lng = base_lng + random.uniform(-0.008, 0.008)
        hex_id = get_h3_res8(jitter_lat, jitter_lng)
        
        if hex_id not in hex_id_map:
            meta = {
                "h3_hex_id": hex_id,
                "locality_name": f"{loc['locality_name']} - Hex {offset_i+1}",
                "zone_type": loc["zone_type"],
                "latitude": round(jitter_lat, 5),
                "longitude": round(jitter_lng, 5),
                "is_tech_hub": loc["is_tech_hub"],
                "is_dry_zone": loc["is_dry_zone"]
            }
            hexagons_data.append(meta)
            hex_id_map[hex_id] = meta

df_dim_hexagons = pd.DataFrame(hexagons_data)
hex_ids = list(hex_id_map.keys())
tech_hub_hexes = [h for h, m in hex_id_map.items() if m["is_tech_hub"]]
dry_zone_hexes = [h for h, m in hex_id_map.items() if m["is_dry_zone"]]
normal_hexes = [h for h in hex_ids if h not in tech_hub_hexes and h not in dry_zone_hexes]

print(f"Generated {len(df_dim_hexagons)} H3 Resolution 8 Hexagons.")

# ==============================================================================
# 2. DRIVER DIMENSION GENERATION (`dim_drivers`)
# ==============================================================================
NUM_DRIVERS = 2500
VEHICLE_TYPES = ["Auto", "Bike", "Cab"]
VEHICLE_PROBS = [0.45, 0.35, 0.20]
PLATFORM_TIERS = ["Gold", "Silver", "Bronze"]
TIER_PROBS = [0.25, 0.50, 0.25]

FIRST_NAMES = ["Ramesh", "Suresh", "Manjunath", "Venkatesh", "Syed", "Praveen", "Anil", "Kumar", "Vijay", "Ganesh",
               "Shiva", "Kiran", "Naveen", "Santosh", "Rajesh", "Basavaraj", "Pradeep", "Raghu", "Imran", "Sunil"]
LAST_NAMES = ["Gowda", "Kumar", "Reddy", "Nair", "Rao", "Prakash", "Murthy", "Khan", "Shetty", "Patil",
              "Sharma", "Singh", "Swamy", "Hegde", "Naidu", "Roy", "Joshi", "Babu", "Sastry", "Vukey"]

drivers_data = []
start_date = datetime(2026, 8, 1) # 30-day simulation window starting Aug 2026

for i in range(1, NUM_DRIVERS + 1):
    d_id = f"DRV_{i:05d}"
    name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
    onboard_days_ago = random.randint(30, 730)
    onboard_date = (start_date - timedelta(days=onboard_days_ago)).strftime("%Y-%m-%d")
    v_type = np.random.choice(VEHICLE_TYPES, p=VEHICLE_PROBS)
    p_tier = np.random.choice(PLATFORM_TIERS, p=TIER_PROBS)
    
    # ~12% churn rate over 30 days
    is_churned = random.random() < 0.12
    status = "Churned" if is_churned else "Active"
    
    drivers_data.append({
        "driver_id": d_id,
        "name": name,
        "onboard_date": onboard_date,
        "vehicle_type": v_type,
        "platform_tier": p_tier,
        "status": status
    })

df_dim_drivers = pd.DataFrame(drivers_data)
active_driver_ids = df_dim_drivers[df_dim_drivers["status"] == "Active"]["driver_id"].tolist()
churned_driver_ids = df_dim_drivers[df_dim_drivers["status"] == "Churned"]["driver_id"].tolist()

print(f"Generated {len(df_dim_drivers)} Drivers ({len(active_driver_ids)} Active, {len(churned_driver_ids)} Churned).")

# ==============================================================================
# 3. RIDE REQUEST FACT GENERATION (`fct_ride_requests`)
# ==============================================================================
NUM_DAYS = 30
# Define rain days (random 4 days out of 30)
RAIN_DAYS = {5, 12, 19, 27}

ride_requests_list = []
daily_driver_stats = {d_id: {date: {"online": 0, "accepted": 0, "completed": 0, "earnings": 0.0, "deadhead_km": 0.0}
                             for date in range(1, NUM_DAYS + 1)}
                      for d_id in df_dim_drivers["driver_id"]}

EVENT_STATUSES = ['SEARCHED', 'QUOTE_VIEWED', 'BROADCASTED', 'ACCEPTED', 'CANCELLED_RIDER', 'CANCELLED_DRIVER', 'COMPLETED']

req_counter = 100000

for day_idx in range(NUM_DAYS):
    current_date = start_date + timedelta(days=day_idx)
    date_str = current_date.strftime("%Y-%m-%d")
    day_of_month = day_idx + 1
    is_weekend = current_date.weekday() >= 5
    is_rain = day_of_month in RAIN_DAYS
    
    # Hourly demand distribution
    for hour in range(24):
        # Base multiplier
        if 8 <= hour <= 11:
            # Morning Peak Tech Corridor Surge
            hour_multiplier = 4.2 if not is_weekend else 1.8
        elif 17 <= hour <= 20:
            # Evening Return Peak
            hour_multiplier = 3.5 if not is_weekend else 2.2
        elif 12 <= hour <= 16:
            hour_multiplier = 1.5
        elif 21 <= hour <= 23:
            hour_multiplier = 1.2
        else:
            hour_multiplier = 0.4
            
        if is_rain:
            hour_multiplier *= 1.6
            
        # Target requests for this hour block across all hexes
        base_hourly_requests = int(140 * hour_multiplier)
        
        for _ in range(base_hourly_requests):
            req_counter += 1
            req_id = f"REQ_{req_counter}"
            rider_id = f"RDR_{random.randint(1000, 99999):05d}"
            
            minute = random.randint(0, 59)
            second = random.randint(0, 59)
            req_timestamp = current_date.replace(hour=hour, minute=minute, second=second)
            
            # Pickup H3 selection (Tech hubs dominate during morning peak)
            if 8 <= hour <= 11 and not is_weekend and random.random() < 0.70:
                pickup_h3 = random.choice(tech_hub_hexes)
            else:
                pickup_h3 = random.choice(hex_ids)
                
            # Drop H3 selection
            if 8 <= hour <= 11 and not is_weekend:
                # Morning peak drops are often tech parks if pickup is residential
                drop_h3 = random.choice(tech_hub_hexes if random.random() < 0.6 else hex_ids)
            else:
                drop_h3 = random.choice(hex_ids)
                
            # Distance calculation (simulated between 0.8 km and 28.0 km)
            is_short_trip = random.random() < 0.25
            if is_short_trip:
                trip_distance_km = round(random.uniform(0.7, 1.4), 2)
            else:
                trip_distance_km = round(random.uniform(2.5, 22.0), 2)
                
            # Duration min (rough Bengaluru traffic logic: 15-25 km/h avg)
            avg_speed_kmh = random.uniform(12.0, 22.0) if (8 <= hour <= 11 or 17 <= hour <= 20) else random.uniform(22.0, 35.0)
            trip_duration_min = round(max(5.0, (trip_distance_km / avg_speed_kmh) * 60), 1)
            
            # Base fare + surge multiplier calculation
            base_rate_per_km = 18.0 # ₹18/km
            estimated_fare_base = round(max(50.0, trip_distance_km * base_rate_per_km + 30.0), 2)
            
            # Surge multiplier logic
            is_peak_tech = (8 <= hour <= 11) and (pickup_h3 in tech_hub_hexes)
            if is_peak_tech:
                surge_multiplier = round(random.uniform(1.8, 3.2), 2)
            elif is_rain:
                surge_multiplier = round(random.uniform(1.5, 2.5), 2)
            elif 17 <= hour <= 20:
                surge_multiplier = round(random.uniform(1.3, 2.0), 2)
            else:
                surge_multiplier = 1.0
                
            estimated_fare = round(estimated_fare_base * surge_multiplier, 2)
            
            # ------------------------------------------------------------------
            # FUNNEL STATE TRANSITION & SIMULATION CORRELATIONS
            # ------------------------------------------------------------------
            # Stage 1: SEARCHED -> QUOTE_VIEWED
            if random.random() > 0.95: # 5% drop off at search (app lag/high fare quote preview)
                status_reached = 'SEARCHED'
            else:
                # Stage 2: QUOTE_VIEWED -> BROADCASTED
                # High surge (>2.2x) causes higher rider price abandonment
                quote_abandon_prob = 0.35 if surge_multiplier >= 2.2 else 0.10
                if random.random() < quote_abandon_prob:
                    status_reached = 'QUOTE_VIEWED'
                else:
                    # Stage 3: BROADCASTED -> ACCEPTED
                    # Morning Peak in Tech Hubs has severe driver supply starvation (Match Rate < 60%)
                    if is_peak_tech:
                        accept_prob = 0.52 # Severe supply bottleneck!
                    elif is_rain:
                        accept_prob = 0.45 # Drivers offline / raining
                    else:
                        accept_prob = 0.88 # Normal supply
                        
                    if random.random() > accept_prob:
                        # Broadcast timed out, no driver accepted
                        status_reached = 'BROADCASTED'
                    else:
                        # Driver accepted!
                        status_reached = 'ACCEPTED'
                        
            # Determine assigned driver, cancel reason, tip, and final status
            assigned_driver_id = None
            cancel_reason = None
            tip_amount = 0.0
            
            if status_reached == 'ACCEPTED':
                assigned_driver_id = random.choice(active_driver_ids)
                
                # Check for post-acceptance cancellations
                # Driver Cancellation Drivers:
                # 1. Short trip (<1.5km) -> Driver low payoff rejection (high friction)
                # 2. Drop H3 is a known dry zone (low chance of return ride)
                is_dry_drop = drop_h3 in dry_zone_hexes
                
                drv_cancel_prob = 0.05 # baseline
                if trip_distance_km < 1.5:
                    drv_cancel_prob += 0.35 # Spike for short trips!
                if is_dry_drop:
                    drv_cancel_prob += 0.25 # Spike for dry drop zones!
                    
                rdr_cancel_prob = 0.06 # rider post-accept cancel (wait time)
                
                rand_val = random.random()
                if rand_val < drv_cancel_prob:
                    status_reached = 'CANCELLED_DRIVER'
                    cancel_reason = 'SHORT_TRIP_PAYOFF' if trip_distance_km < 1.5 else ('DRY_ZONE_DROP' if is_dry_drop else 'DRIVER_LONG_ETA')
                elif rand_val < (drv_cancel_prob + rdr_cancel_prob):
                    status_reached = 'CANCELLED_RIDER'
                    cancel_reason = 'LONG_WAIT_TIME'
                else:
                    status_reached = 'COMPLETED'
                    cancel_reason = None
                    if random.random() < 0.20:
                        tip_amount = round(random.choice([10.0, 20.0, 30.0, 50.0]), 2)
                        
                # Update driver daily log stats
                daily_driver_stats[assigned_driver_id][day_of_month]["accepted"] += 1
                if status_reached == 'COMPLETED':
                    daily_driver_stats[assigned_driver_id][day_of_month]["completed"] += 1
                    daily_driver_stats[assigned_driver_id][day_of_month]["earnings"] += estimated_fare + tip_amount
                    # Accumulate deadhead / travel km
                    daily_driver_stats[assigned_driver_id][day_of_month]["deadhead_km"] += round(trip_distance_km * random.uniform(0.15, 0.40), 2)
            
            ride_requests_list.append({
                "request_id": req_id,
                "rider_id": rider_id,
                "driver_id": assigned_driver_id,
                "request_timestamp": req_timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "pickup_h3": pickup_h3,
                "drop_h3": drop_h3,
                "event_status": status_reached,
                "estimated_fare": estimated_fare,
                "surge_multiplier": surge_multiplier,
                "tip_amount": tip_amount,
                "cancel_reason": cancel_reason,
                "trip_distance_km": trip_distance_km,
                "trip_duration_min": trip_duration_min
            })

df_fct_ride_requests = pd.DataFrame(ride_requests_list)
print(f"Generated {len(df_fct_ride_requests)} Ride Request Funnel Events.")

# ==============================================================================
# 4. DRIVER DAILY LOGS FACT GENERATION (`fct_driver_daily_logs`)
# ==============================================================================
driver_logs_list = []

for d_id, day_dict in daily_driver_stats.items():
    # Retrieve driver details to introduce churn behavior degradation
    d_row = df_dim_drivers[df_dim_drivers["driver_id"] == d_id].iloc[0]
    is_churned = d_row["status"] == "Churned"
    v_type = d_row["vehicle_type"]
    
    # Platform fee model: Rapido style 20% commission vs Namma Yatri style flat SaaS subscription
    for day_of_month, stats in day_dict.items():
        date_str = (start_date + timedelta(days=day_of_month-1)).strftime("%Y-%m-%d")
        
        # Churned drivers work fewer hours towards the end of the month
        if is_churned and day_of_month > 18:
            work_prob = 0.25
        else:
            work_prob = 0.85
            
        if random.random() < work_prob:
            online_hours = round(random.uniform(4.0, 11.5), 1)
            rides_accepted = stats["accepted"]
            rides_completed = stats["completed"]
            gross_earnings = round(stats["earnings"], 2)
            
            # Fuel / Deadhead cost: ~₹4.5/km for Auto, ₹2.5/km for Bike, ₹7.0/km for Cab
            cost_per_km = 4.5 if v_type == "Auto" else (2.5 if v_type == "Bike" else 7.5)
            deadhead_cost = round(stats["deadhead_km"] * cost_per_km + (online_hours * 15.0), 2) # fuel + idle wear
            
            # Platform fee model (simulated mixed platform: 50% commission @ 18%, 50% SaaS sub @ ₹30/day)
            is_subscription = (hash(d_id) % 2 == 0)
            if is_subscription:
                platform_fee_or_sub = 30.0 if rides_completed > 0 else 0.0 # Flat SaaS fee
            else:
                platform_fee_or_sub = round(gross_earnings * 0.18, 2) # 18% take rate
                
            driver_logs_list.append({
                "driver_id": d_id,
                "log_date": date_str,
                "hours_online": online_hours,
                "rides_accepted": rides_accepted,
                "rides_completed": rides_completed,
                "gross_earnings": gross_earnings,
                "fuel_deadhead_cost": deadhead_cost,
                "platform_fee_or_sub": platform_fee_or_sub
            })

df_fct_driver_daily_logs = pd.DataFrame(driver_logs_list)
print(f"Generated {len(df_fct_driver_daily_logs)} Driver Daily Operational Logs.")

# ==============================================================================
# 5. SAVE CSV OUTPUTS
# ==============================================================================
output_dir = os.path.dirname(os.path.abspath(__file__))

df_dim_drivers.to_csv(os.path.join(output_dir, "dim_drivers.csv"), index=False)
df_dim_hexagons.to_csv(os.path.join(output_dir, "dim_hexagons.csv"), index=False)
df_fct_ride_requests.to_csv(os.path.join(output_dir, "fct_ride_requests.csv"), index=False)
df_fct_driver_daily_logs.to_csv(os.path.join(output_dir, "fct_driver_daily_logs.csv"), index=False)

print("\n--- SYNTHETIC DATASET SUMMARY ---")
print(f"1. dim_drivers:           {len(df_dim_drivers):>7,d} rows -> dim_drivers.csv")
print(f"2. dim_hexagons:          {len(df_dim_hexagons):>7,d} rows -> dim_hexagons.csv")
print(f"3. fct_ride_requests:     {len(df_fct_ride_requests):>7,d} rows -> fct_ride_requests.csv")
print(f"4. fct_driver_daily_logs: {len(df_fct_driver_daily_logs):>7,d} rows -> fct_driver_daily_logs.csv")
print("Data generation complete successfully!")
