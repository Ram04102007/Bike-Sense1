import pandas as pd
import numpy as np
import os
from pathlib import Path

np.random.seed(42)

def generate_dataset(city_name, start_date="2024-05-01", is_tourist=False, base_temp=25, rain_prob=0.1):
    dates = pd.date_range(start_date, pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"), freq="h")
    records = []
    
    # Custom events per city
    if city_name == "Mumbai":
        events_map = {"09-07": ("Ganesh Chaturthi", 2.5), "10-24": ("Diwali", 2.0)}
        weather_probs = [0.3, 0.3, 0.2, 0.2, 0.0] # Heavy rain
    elif city_name == "Delhi":
        events_map = {"01-26": ("Republic Day", 1.8), "11-12": ("Diwali", 2.2)}
        weather_probs = [0.4, 0.2, 0.05, 0.05, 0.3] # Foggy
    else: # Goa
        events_map = {"12-25": ("Christmas", 3.0), "12-31": ("Sunburn / New Year", 3.5)}
        weather_probs = [0.7, 0.2, 0.1, 0.0, 0.0] # Mostly clear

    weather_conditions = ["Clear", "Cloudy", "Light Rain", "Heavy Rain", "Foggy"]

    for dt in dates:
        hr = dt.hour
        
        # Demand curve
        if is_tourist:
            # Goa: flat daytime, huge night/weekend spikes
            hour_factor = 1 + 0.5 * np.exp(-0.5 * ((hr - 14) / 4)**2) + 0.8 * np.exp(-0.5 * ((hr - 20) / 3)**2)
            seasonal = 1 + 0.4 * np.sin(2 * np.pi * (dt.month - 10) / 12) # Peaks in winter
            is_weekend = 1 if dt.weekday() >= 4 else 0 # Thu-Sun is high
            weekend_boost = 1.6 if is_weekend else 1.0
        else:
            # Mumbai/Delhi: standard commuter spikes
            hour_factor = 1 + 0.9 * np.exp(-0.5 * ((hr - 9) / 1.5)**2) + 0.8 * np.exp(-0.5 * ((hr - 18) / 2)**2)
            seasonal = 1 + 0.1 * np.sin(2 * np.pi * (dt.month - 3) / 12)
            is_weekend = 1 if dt.weekday() >= 5 else 0
            weekend_boost = 0.8 if is_weekend else 1.0 # Commuter cities drop on weekends

        mm_dd = dt.strftime("%m-%d")
        event_name = "None"
        event_mult = 1.0
        if mm_dd in events_map:
            event_name, event_mult = events_map[mm_dd]

        weather = np.random.choice(weather_conditions, p=weather_probs)
        wf = {"Clear": 1.0, "Cloudy": 0.95, "Light Rain": 0.6, "Heavy Rain": 0.3, "Foggy": 0.7}[weather]
        
        total = 0
        # 8 zones * 6 models loop simulation to get proper scale
        b = 12 * hour_factor * seasonal * weekend_boost * wf * event_mult * 8 * 6
        total = max(10, int(np.random.poisson(max(5, b))))
        
        temp = round(base_temp + 5 * np.sin(2 * np.pi * (dt.month - 1) / 12) + np.random.randn() * 2, 1)
        if weather == "Heavy Rain": temp -= 4
        
        city_inventory = 1500 + np.random.randint(-50, 50)
        available = max(50, city_inventory - total)

        records.append({
            "dteday": dt.date(), "hr": hr, "datetime": dt, "cnt": total,
            "available_bikes": available, "temp": temp, 
            "hum": round(65 + 15 * np.random.randn(), 1),
            "windspeed": round(abs(np.random.randn() * 5), 1),
            "traffic_factor": round(0.5 + 0.5 * min(hour_factor / 2, 1), 2),
            "weather_condition": weather, "holiday_flag": 1 if event_name != "None" else 0,
            "weekend_flag": is_weekend, "area_name": city_name, "bike_model": "All",
            "event_name": event_name, "base_price": 65.0, 
            "surge_multiplier": 1.0, "final_price": 65.0, "zone": "City"
        })

    df = pd.DataFrame(records)
    p33 = df.cnt.quantile(0.33); p66 = df.cnt.quantile(0.66); p90 = df.cnt.quantile(0.90)
    df["surge_multiplier"] = np.where(df.cnt < p33, 1.00, np.where(df.cnt < p66, 1.08, np.where(df.cnt < p90, 1.17, 1.25)))
    df["final_price"] = (65.0 * df.surge_multiplier).round(2)
    
    out_path = Path("/Users/sriramthiruveedhula/Downloads") / f"{city_name.lower()}_bikedata.csv"
    df.to_csv(out_path, index=False)
    print(f"Generated {out_path} ({len(df)} rows)")

print("Generating 3 distinct datasets...")
generate_dataset("Mumbai", base_temp=28)
generate_dataset("Delhi", base_temp=22)
generate_dataset("Goa", is_tourist=True, base_temp=30)
print("Done!")
