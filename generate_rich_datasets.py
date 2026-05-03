import pandas as pd
import numpy as np
from pathlib import Path

np.random.seed(42)

def generate_rich_dataset(city_name, zones, models, start_date="2023-05-01", is_tourist=False, base_temp=25):
    # 1 year of data to keep file size reasonable (~50k rows)
    dates = pd.date_range(start_date, pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"), freq="h")
    records = []
    
    weather_conditions = ["Clear", "Cloudy", "Light Rain", "Heavy Rain", "Foggy"]
    if city_name == "Mumbai":
        weather_probs = [0.3, 0.3, 0.2, 0.2, 0.0]
    elif city_name == "Delhi":
        weather_probs = [0.4, 0.2, 0.05, 0.05, 0.3]
    else: # Goa
        weather_probs = [0.7, 0.2, 0.1, 0.0, 0.0]

    print(f"Generating data for {city_name}...")
    
    # Pre-generate weather and temperature to be consistent across zones for the same hour
    weather_arr = np.random.choice(weather_conditions, size=len(dates), p=weather_probs)
    
    for i, dt in enumerate(dates):
        hr = dt.hour
        weather = weather_arr[i]
        wf = {"Clear": 1.0, "Cloudy": 0.95, "Light Rain": 0.6, "Heavy Rain": 0.3, "Foggy": 0.7}[weather]
        
        # Temp
        temp = round(base_temp + 5 * np.sin(2 * np.pi * (dt.month - 1) / 12) + np.random.randn() * 2, 1)
        if weather == "Heavy Rain": temp -= 4
        
        # Base hourly demand curve
        if is_tourist:
            hour_factor = 1 + 0.5 * np.exp(-0.5 * ((hr - 14) / 4)**2) + 0.8 * np.exp(-0.5 * ((hr - 20) / 3)**2)
            seasonal = 1 + 0.4 * np.sin(2 * np.pi * (dt.month - 10) / 12)
            is_weekend = 1 if dt.weekday() >= 4 else 0
            wknd_boost = 1.6 if is_weekend else 1.0
        else:
            hour_factor = 1 + 0.9 * np.exp(-0.5 * ((hr - 9) / 1.5)**2) + 0.8 * np.exp(-0.5 * ((hr - 18) / 2)**2)
            seasonal = 1 + 0.1 * np.sin(2 * np.pi * (dt.month - 3) / 12)
            is_weekend = 1 if dt.weekday() >= 5 else 0
            wknd_boost = 0.8 if is_weekend else 1.0

        for zone, z_weight in zones.items():
            for model, m_weight in models.items():
                b = 8 * hour_factor * seasonal * wknd_boost * wf * z_weight * m_weight
                total = max(2, int(np.random.poisson(max(1, b))))
                
                records.append({
                    "dteday": dt.date(), "hr": hr, "datetime": dt, "cnt": total,
                    "temp": temp, "hum": round(65 + 15 * np.random.randn(), 1),
                    "windspeed": round(abs(np.random.randn() * 5), 1),
                    "traffic_factor": round(0.5 + 0.5 * min(hour_factor / 2, 1), 2),
                    "weather_condition": weather, "holiday_flag": 0,
                    "weekend_flag": is_weekend, "area_name": zone, "zone": zone, 
                    "bike_model": model, "event_name": "None", "base_price": 65.0, 
                    "surge_multiplier": 1.0, "final_price": 65.0
                })

    df = pd.DataFrame(records)
    
    # Calculate surge
    p33 = df.cnt.quantile(0.33)
    p66 = df.cnt.quantile(0.66)
    p90 = df.cnt.quantile(0.90)
    df["surge_multiplier"] = np.where(df.cnt < p33, 1.00, np.where(df.cnt < p66, 1.08, np.where(df.cnt < p90, 1.17, 1.25)))
    df["final_price"] = (65.0 * df.surge_multiplier).round(2)
    
    out_path = Path("/Users/sriramthiruveedhula/Downloads") / f"{city_name.lower()}_rich_data.csv"
    df.to_csv(out_path, index=False)
    print(f"✅ Saved {out_path} ({len(df)} rows)")

# 1. MUMBAI
mumbai_zones = {"Bandra": 1.4, "Andheri": 1.2, "Colaba": 1.1, "Powai": 1.0}
mumbai_models = {"Ola S1 Pro": 1.2, "Bajaj Chetak": 1.0, "TVS iQube": 0.8}
generate_rich_dataset("Mumbai", mumbai_zones, mumbai_models, base_temp=28)

# 2. DELHI
delhi_zones = {"Connaught Place": 1.5, "Hauz Khas": 1.3, "Karol Bagh": 1.1, "Saket": 0.9}
delhi_models = {"Hero Optima": 1.1, "Okinawa Praise": 1.0, "Revolt RV400": 1.3}
generate_rich_dataset("Delhi", delhi_zones, delhi_models, base_temp=22)

# 3. GOA
goa_zones = {"Baga Beach": 1.5, "Anjuna": 1.4, "Panjim": 1.0, "Vagator": 1.2}
goa_models = {"Vespa LX": 1.3, "Royal Enfield Classic": 1.5, "Honda Dio": 1.0}
generate_rich_dataset("Goa", goa_zones, goa_models, is_tourist=True, base_temp=30)
