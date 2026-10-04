"""
components/prediction.py
---------------------------
Renders the "Prediction Result" column: the Space-Quantum fused AQI readout,
24-hour Pre-Spike Early Warning Radar, gauge chart, comparative ranking,
voice alert trigger, map, health advisory banners, and feature-impact chart.
"""

import plotly.graph_objects as go
import streamlit as st

from utils import get_aqi_category, compute_space_quantum_fusion
from components.voice_alert import speak_announcement, build_voice_text
from components.map_view import render_map
from components.feature_impact import render_feature_impact


def render_aqi_display(aqi: float, subtitle: str = "Space-Quantum Fused AQI"):
    """Render a large, color-coded AQI readout as custom HTML."""
    label, color, glow = get_aqi_category(aqi)
    st.markdown(
        f"""
        <div class="aqi-display" style="background: {glow};">
            <div class="aqi-label" style="color:{color};">{subtitle}</div>
            <p class="aqi-number" style="color:{color};">{aqi:.2f}</p>
            <div class="aqi-category" style="color:{color};">{label}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_gauge(aqi_value: float):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=aqi_value,
        title={"text": "Virtual Sensor AQI Status", "font": {"size": 18, "color": "#FFD700"}},
        gauge={
            "axis": {"range": [0, 500], "tickwidth": 1, "tickcolor": "white"},
            "bar": {"color": "rgba(255,255,255,0.9)"},
            "bgcolor": "rgba(0,0,0,0)",
            "borderwidth": 1,
            "bordercolor": "#FFD700",
            "steps": [
                {"range": [0, 50], "color": "#00ff00"},      # Good
                {"range": [50, 100], "color": "#ffff00"},     # Moderate
                {"range": [100, 150], "color": "#ffa500"},    # Unhealthy (Sensitive)
                {"range": [150, 200], "color": "#ff0000"},    # Unhealthy
                {"range": [200, 300], "color": "#800080"},    # Very Unhealthy
                {"range": [300, 500], "color": "#800000"},    # Hazardous
            ],
        },
    ))
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font={"color": "white"}, height=250)
    st.plotly_chart(fig, use_container_width=True)


def render_prediction_result(inputs: dict, voice_run_id: int):
    """
    inputs: dict with keys result, error, latitude, longitude, live_weather,
    sat_telemetry, crop_burning_season, is_weekend, voice_enabled, predict_clicked.
    """
    st.markdown('<p class="section-header">🛰️ Space-to-Street Prediction Result</p>', unsafe_allow_html=True)

    if inputs["error"]:
        st.error(inputs["error"])
        return

    result = inputs["result"]
    if not (result and result.get("status") == "success"):
        st.markdown(
            """
            <div class="glass-card" style="text-align:center; opacity:0.85;">
                Configure your coordinates in the sidebar, then hit
                <b>“Run Quantum Inference”</b> to initialize Orbital + Quantum Fusion.
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    raw_quantum_aqi = result["predicted_aqi"]
    fusion = compute_space_quantum_fusion(
        raw_quantum_aqi, inputs.get("live_weather"), inputs.get("sat_telemetry")
    )
    aqi_value = fusion["final_space_aqi"]

    # 1. Main Readout
    render_aqi_display(aqi_value)

    # 2. Model Breakdown Metrics (7-Qubit Base vs Orbital Inversion vs 24h Forecast)
    m1, m2, m3 = st.columns(3)
    m1.metric("⚛️ 7-Qubit Base", f"{fusion['raw_quantum_aqi']:.1f}")
    m2.metric("🛰️ Orbital Inversion", f"{fusion['orbital_aqi_estimate']:.1f}")
    delta_24h = round(fusion["projected_24h_aqi"] - aqi_value, 1)
    m3.metric("⏳ 24h Projected", f"{fusion['projected_24h_aqi']:.1f}", f"{delta_24h:+.1f} AQI", delta_color="inverse")

    # 3. Pre-Spike Early Warning Radar (Teammate Feature Idea #1)
    if fusion["early_warning_spike"]:
        st.error(
            f"🚨 **PRE-SPIKE EARLY WARNING RADAR:** Orbital aerosol column trajectory indicates "
            f"an upcoming pollution surge to **{fusion['projected_24h_aqi']:.1f} AQI** within 24 hours. "
            f"Regime: *{fusion['pbl_regime']}*."
        )
    else:
        st.info(f"🛡️ **24-Hour Atmospheric Radar:** Stable dispersion ahead ({fusion['pbl_regime']}).")

    _render_gauge(aqi_value)
    st.caption(f"📡 {result.get('message', '')} · Calibrated with INSAT-3DS / CAMS Orbital Swath")

    # 🔊 Voice feedback
    if inputs["voice_enabled"] and inputs["predict_clicked"]:
        speak_announcement(build_voice_text(aqi_value), voice_run_id)

    render_map(inputs["latitude"], inputs["longitude"], aqi_value)

    # 4. Comparative Ranking & Health Advisory Engine (Teammate Feature Idea #2)
    national_baseline = 115.0  # Pan-India Urban Baseline AQI
    diff_pct = ((aqi_value - national_baseline) / national_baseline) * 100
    comp_text = (
        f"**{abs(diff_pct):.1f}% higher** than National Urban Baseline ({national_baseline:.0f})"
        if diff_pct > 0
        else f"**{abs(diff_pct):.1f}% cleaner** than National Urban Baseline ({national_baseline:.0f})"
    )

    if aqi_value > 150:
        st.error(
            f"🚨 **CRITICAL HEALTH ALERT:** High pollution levels detected ({comp_text}). "
            "Local authorities should trigger GRAP / emergency smog mitigation protocols."
        )
    elif aqi_value > 100:
        st.warning(
            f"⚠️ **HEALTH ADVISORY:** Sensitive groups (children, elderly, asthma patients) "
            f"must reduce prolonged outdoor exertion ({comp_text})."
        )
    else:
        st.success(f"🟢 **AIR QUALITY NORMAL:** Safe for all outdoor operations ({comp_text}).")

    if inputs["live_weather"]:
        render_feature_impact(
            inputs["live_weather"], inputs["crop_burning_season"], inputs["is_weekend"], aqi_value
        )