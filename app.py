# python -m streamlit run app.py

import streamlit as st

from utils import (
    load_css,
    call_predict_api,
    get_live_satellite_telemetry,
    compute_space_quantum_fusion,
    API_URL,
)
from components.sidebar import render_sidebar
from components.weather import render_weather_banner
from components.mobile_ui import close_sidebar_on_mobile
from components.prediction import render_prediction_result
from components.circuit_diagram import render_circuit_section
from components.bloch_sphere import render_bloch_section
from components.source_fingerprint import render_source_fingerprint

# ----------------------------------------------------------------------------
# PAGE CONFIG — must be the first Streamlit call
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Quantum-Space AQI Intelligence",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)

load_css("style.css")

# ----------------------------------------------------------------------------
# SESSION STATE
# ----------------------------------------------------------------------------
if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "last_error" not in st.session_state:
    st.session_state.last_error = None
if "voice_run_id" not in st.session_state:
    st.session_state.voice_run_id = 0

# ----------------------------------------------------------------------------
# SIDEBAR
# ----------------------------------------------------------------------------
sidebar = render_sidebar()

# Fetch live satellite orbital data for the selected coordinates
sat_telemetry = get_live_satellite_telemetry(sidebar["latitude"], sidebar["longitude"])

# ----------------------------------------------------------------------------
# MAIN HEADER
# ----------------------------------------------------------------------------
st.markdown('<p class="quantum-title">🛰️ Space-to-Street Quantum AQI Engine</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="quantum-subtitle">7-Qubit Hybrid Quantum Neural Network · '
    "Orbital Satellite Aerosol Inversion Platform</p>",
    unsafe_allow_html=True,
)
st.write("")

render_weather_banner(sidebar["live_weather"])


# ----------------------------------------------------------------------------
# TOP ROW — Columns pehle banayenge taaki Right Side ka Space Data kabhi hide na ho!
# ----------------------------------------------------------------------------
col_result, col_summary = st.columns([1.15, 1.35], gap="large")

# 1. PEHLE RIGHT COLUMN (ORBITAL TELEMETRY) RENDER KARO 
with col_summary:
    st.markdown('<p class="section-header">🛰️ Live Orbital Telemetry (Atmospheric Column)</p>', unsafe_allow_html=True)
    if sat_telemetry:
        s1, s2, s3 = st.columns(3)
        s1.metric("☀️ AOD (550nm)", f"{sat_telemetry['aod_550nm']:.2f}", help="Aerosol Optical Depth (Beer-Lambert extinction)")
        s2.metric("🧪 Tropospheric NO₂", f"{sat_telemetry['no2_tropospheric']:.1f} µg/m³")
        s3.metric("💨 CO Column", f"{sat_telemetry['co_column']:.0f} µg/m³")

        s4, s5, s6 = st.columns(3)
        s4.metric("🌪️ Dust Aerosol", f"{sat_telemetry['dust_column']:.1f} µg/m³")
        s5.metric("🏭 SO₂ Column", f"{sat_telemetry['so2_column']:.1f} µg/m³")
        s6.metric("🔆 UV Radiation", f"{sat_telemetry['uv_index']:.1f}")

        if sidebar["live_weather"]:
            fusion_meta = compute_space_quantum_fusion(100.0, sidebar["live_weather"], sat_telemetry)
            st.info(
                f"**Atmospheric Physics State:** {fusion_meta['pbl_regime']}  \n"
                f"**Hygroscopic Swelling Factor:** `{fusion_meta['hygroscopic_factor']}x` "
                f"(Humidity-driven particle growth)"
            )
            
        # 🔥 NEW FEATURE: ORBITAL POLLUTION SOURCE FINGERPRINTING
        st.write("")
        render_source_fingerprint(sat_telemetry, sidebar["crop_burning_season"])
    else:
        st.warning("Orbital telemetry feed temporarily unavailable.")

    st.write("")
    with st.expander("🧾 View Raw Quantum Circuit & Satellite JSON Payload", expanded=False):
        st.json({
            "latitude": round(sidebar["latitude"], 4),
            "longitude": round(sidebar["longitude"], 4),
            "is_weekend": sidebar["is_weekend"],
            "crop_burning_season": sidebar["crop_burning_season"],
            "season_name": sidebar["season_name"],
            "orbital_aod_550nm": sat_telemetry["aod_550nm"] if sat_telemetry else None,
            "tropospheric_no2": sat_telemetry["no2_tropospheric"] if sat_telemetry else None,
        })
        st.caption(f"Target Quantum Endpoint: `{API_URL}`")

# 2. QUANTUM INFERENCE Run
with col_result:
    if sidebar["predict_clicked"]:
        payload = {
            "latitude": sidebar["latitude"],
            "longitude": sidebar["longitude"],
            "is_weekend": sidebar["is_weekend"],
            "crop_burning_season": sidebar["crop_burning_season"],
            "season_name": sidebar["season_name"],
        }
        with st.spinner("Fusing Orbital Satellite Telemetry with 7-Qubit Quantum Circuit…"):
            close_sidebar_on_mobile()
            result, error = call_predict_api(payload)

        st.session_state.last_result = result
        st.session_state.last_error = error
        st.session_state.voice_run_id += 1

    render_prediction_result(
        {
            "result": st.session_state.last_result,
            "error": st.session_state.last_error,
            "latitude": sidebar["latitude"],
            "longitude": sidebar["longitude"],
            "live_weather": sidebar["live_weather"],
            "sat_telemetry": sat_telemetry,
            "crop_burning_season": sidebar["crop_burning_season"],
            "is_weekend": sidebar["is_weekend"],
            "voice_enabled": sidebar["voice_enabled"],
            "predict_clicked": sidebar["predict_clicked"],
        },
        st.session_state.voice_run_id,
    )



# ----------------------------------------------------------------------------
# BOTTOM ROW — Quantum Visualizations
# ----------------------------------------------------------------------------
col_circuit, col_bloch = st.columns([1.3, 1], gap="large")

with col_circuit:
    render_circuit_section(
        sidebar["latitude"], sidebar["longitude"], sidebar["is_weekend"], sidebar["crop_burning_season"]
    )

with col_bloch:
    render_bloch_section()

st.markdown(
    """
    <div class="footer-note">
    Space-to-Street Environmental Digital Twin · Hybrid 7-Qubit PennyLane + Orbital Telemetry Engine
    </div>
    """,
    unsafe_allow_html=True,
)