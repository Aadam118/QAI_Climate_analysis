"""
utils.py
--------
Shared constants, backend API calls, orbital satellite telemetry, and physical
inversion functions used across the Quantum-Space AQI Predictor app.
"""

import json
import requests
import streamlit as st

# ----------------------------------------------------------------------------
# CONSTANTS
# ----------------------------------------------------------------------------
# API_URL = "http://127.0.0.1:8000/predict_aqi"   # local FastAPI backend
API_URL = "https://qai-climate-analysis.onrender.com/predict_aqi"
N_QUBITS = 7
DISTRICT_JSON_PATH = "District.json"


# ----------------------------------------------------------------------------
# STYLING
# ----------------------------------------------------------------------------
def load_css(path: str = "style.css"):
    """Inject the external stylesheet into the Streamlit app."""
    with open(path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# WEATHER (Surface Meteorology)
# ----------------------------------------------------------------------------
def get_live_weather(lat: float, lon: float):
    """Fetch live weather (temp, humidity, wind speed) from OpenWeather.
    Returns a dict, or None on failure (and shows a sidebar error)."""
    api_key = st.secrets["OPENWEATHER_API_KEY"]
    url = (
        f"https://api.openweathermap.org/data/2.5/weather"
        f"?lat={lat}&lon={lon}&appid={api_key}&units=metric"
    )
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        if response.status_code == 200:
            return {
                "temperature": data["main"]["temp"],
                "humidity": data["main"]["humidity"],
                "wind_speed": data["wind"]["speed"],
            }
        st.sidebar.error(f"Weather API Error: {data.get('message', 'Unknown Error')}")
        return None
    except Exception as e:
        st.sidebar.error(f"Failed to fetch weather: {e}")
        return None


# ----------------------------------------------------------------------------
# SATELLITE ORBITAL TELEMETRY (ISRO INSAT-3DS / Sentinel-5P CAMS Proxy)
# ----------------------------------------------------------------------------
@st.cache_data(ttl=600, show_spinner=False)
def get_live_satellite_telemetry(lat: float, lon: float):
    """
    Fetch real-time satellite atmospheric column data (Aerosol Optical Depth,
    Tropospheric NO2, CO, SO2, Dust, UV Index) and 24-hr forecast for Early Warning.
    100% Free API — No API key required.
    """
    url = (
        f"https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={lat}&longitude={lon}"
        f"&current=aerosol_optical_depth,dust,uv_index,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,pm2_5,pm10"
        f"&hourly=pm2_5,aerosol_optical_depth"
        f"&forecast_days=2"
    )
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            curr = data.get("current", {})
            hourly = data.get("hourly", {})

            # Next 24 hours max PM2.5 & AOD for Pre-Spike Early Warning Radar
            hourly_pm25 = [v for v in hourly.get("pm2_5", [])[:24] if v is not None]
            hourly_aod = [v for v in hourly.get("aerosol_optical_depth", [])[:24] if v is not None]

            return {
                "aod_550nm": curr.get("aerosol_optical_depth", 0.35),
                "dust_column": curr.get("dust", 15.0),
                "uv_index": curr.get("uv_index", 5.0),
                "no2_tropospheric": curr.get("nitrogen_dioxide", 12.0),
                "co_column": curr.get("carbon_monoxide", 300.0),
                "so2_column": curr.get("sulphur_dioxide", 5.0),
                "orbital_pm25": curr.get("pm2_5", 45.0),
                "orbital_pm10": curr.get("pm10", 80.0),
                "max_pm25_next_24h": max(hourly_pm25) if hourly_pm25 else curr.get("pm2_5", 45.0),
                "max_aod_next_24h": max(hourly_aod) if hourly_aod else curr.get("aerosol_optical_depth", 0.35),
                "satellite_source": "INSAT-3DS / Sentinel-5P (Orbital Column Swath)",
            }
        return None
    except Exception:
        return None


# ----------------------------------------------------------------------------
# SPACE-TO-STREET QUANTUM INVERSION LAYER (Option A - Zero Retraining)
# ----------------------------------------------------------------------------
def compute_space_quantum_fusion(quantum_aqi: float, weather: dict, sat_data: dict):
    """
    Fuses the 7-Qubit Hybrid Quantum AQI prediction with Satellite Atmospheric
    Physics (AOD, Thermal Inversion PBL Lid, Hygroscopic Growth, Wind Ventilation).
    """
    if not sat_data or not weather:
        return {
            "final_space_aqi": round(quantum_aqi, 2),
            "orbital_aqi_estimate": round(quantum_aqi, 2),
            "pbl_regime": "Normal Boundary Layer",
            "hygroscopic_factor": 1.0,
            "early_warning_spike": False,
            "projected_24h_aqi": round(quantum_aqi, 2),
        }

    temp = weather.get("temperature", 25.0)
    humidity = weather.get("humidity", 50.0)
    wind = max(weather.get("wind_speed", 2.0), 0.5)
    aod = sat_data.get("aod_550nm", 0.35)
    no2 = sat_data.get("no2_tropospheric", 12.0)

    # 1. Thermal Inversion (Planetary Boundary Layer Height proxy)
    # Thand aur shant hawa mein pollution zameen ke paas dab jata hai
    if temp < 18.0 and wind < 2.5:
        pbl_compression = 1.30
        pbl_regime = "⚠️ Shallow Inversion Lid (Trapped Surface Pollutants)"
    elif temp > 32.0 and wind > 4.0:
        pbl_compression = 0.85
        pbl_regime = "✅ High Convective Mixing (Strong Vertical Dispersion)"
    else:
        pbl_compression = 1.05
        pbl_regime = "⚖️ Moderate Planetary Boundary Layer"

    # 2. Hygroscopic Growth (Humidity > 70% swells aerosol particles)
    hygroscopic_factor = 1.0 + max(0.0, (humidity - 65.0) / 100.0) * 0.35

    # 3. Satellite Column-to-Surface Physical Inversion
    # Convert AOD (0.1 to 2.0+) + Tropospheric NO2 into Surface Equivalent AQI
    raw_orbital_aqi = (aod * 165.0) + (no2 * 1.15)
    inverted_orbital_aqi = raw_orbital_aqi * pbl_compression * hygroscopic_factor

    # 4. Hybrid Fusion: 65% 7-Qubit Quantum Engine + 35% Orbital Physics Calibration
    fused_aqi = (0.65 * quantum_aqi) + (0.35 * inverted_orbital_aqi)

    # 5. Pre-Spike 24-Hour Early Warning Calculation (Teammate Feature + Space Radar)
    max_future_aod = sat_data.get("max_aod_next_24h", aod)
    aod_surge_ratio = max(1.0, max_future_aod / max(aod, 0.1))
    projected_24h_aqi = min(500.0, fused_aqi * min(aod_surge_ratio, 1.45))

    return {
        "final_space_aqi": round(fused_aqi, 2),
        "raw_quantum_aqi": round(quantum_aqi, 2),
        "orbital_aqi_estimate": round(inverted_orbital_aqi, 2),
        "pbl_regime": pbl_regime,
        "hygroscopic_factor": round(hygroscopic_factor, 2),
        "projected_24h_aqi": round(projected_24h_aqi, 2),
        "early_warning_spike": projected_24h_aqi > 200 or (projected_24h_aqi - fused_aqi) > 35,
    }


# ----------------------------------------------------------------------------
# DISTRICT / STATE DATA  (cascading dropdown source — logic unchanged)
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_district_data(path: str = DISTRICT_JSON_PATH) -> dict:
    """Load the State -> District -> (lat, lon) lookup table."""
    try:
        with open(path, "r") as f:
            return json.load(f)
    except Exception:
        st.error("District.json file not found!")
        return {}


# ----------------------------------------------------------------------------
# AQI CATEGORY
# ----------------------------------------------------------------------------
def get_aqi_category(aqi: float):
    """Map a numeric AQI value to (label, color, glow-color) per standard bands."""
    if aqi <= 50:
        return "Good", "#00e676", "rgba(0, 230, 118, 0.35)"
    elif aqi <= 100:
        return "Moderate", "#ffee58", "rgba(255, 238, 88, 0.35)"
    elif aqi <= 150:
        return "Unhealthy (Sensitive)", "#ffa726", "rgba(255, 167, 38, 0.35)"
    elif aqi <= 200:
        return "Unhealthy", "#ef5350", "rgba(239, 83, 80, 0.4)"
    elif aqi <= 300:
        return "Very Unhealthy", "#ab47bc", "rgba(171, 71, 188, 0.4)"
    else:
        return "Hazardous", "#8d0000", "rgba(141, 0, 0, 0.45)"


# ----------------------------------------------------------------------------
# BACKEND PREDICTION CALL
# ----------------------------------------------------------------------------
def call_predict_api(payload: dict, timeout: float = 120.0):
    """
    Call the FastAPI backend. Returns (result_dict_or_None, error_message_or_None).
    Handles connection failure, timeouts, and bad HTTP status codes gracefully.
    """
    try:
        response = requests.post(API_URL, json=payload, timeout=timeout)
        response.raise_for_status()
        return response.json(), None
    except requests.exceptions.ConnectionError:
        return None, (
            "🔌 **Can't reach the backend.** The FastAPI server doesn't seem to be "
            f"running at `{API_URL}`. Start it locally (e.g. `uvicorn main:app --reload`) "
            "and try again."
        )
    except requests.exceptions.Timeout:
        return None, "⏱️ The backend took too long to respond. Please try again."
    except requests.exceptions.HTTPError as e:
        return None, f"⚠️ Backend returned an error: `{e}`"
    except requests.exceptions.RequestException as e:
        return None, f"⚠️ Unexpected request error: `{e}`"
    except ValueError:
        return None, "⚠️ Backend returned a response that wasn't valid JSON."