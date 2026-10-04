"""
components/source_fingerprint.py
--------------------------------
Automated Orbital Chemical Forensics & Pollution Source Apportionment.
Uses a Donut Ring Chart + Chemical Signature Matrix so it looks completely
distinct from the local feature sensitivity bar chart.
"""

import plotly.graph_objects as go
import streamlit as st


def compute_source_fingerprint(sat_data: dict, crop_burning_season: int = 0) -> dict:
    """
    Calculate percentage contribution of 4 major emission sectors using
    orbital trace-gas and aerosol column signatures.
    """
    aod = sat_data.get("aod_550nm", 0.35)
    no2 = sat_data.get("no2_tropospheric", 15.0)
    co = sat_data.get("co_column", 400.0)
    so2 = sat_data.get("so2_column", 10.0)
    dust = sat_data.get("dust_column", 50.0)

    # 1. Fossil Fuel & Transport (Driven by Tropospheric NO2 + CO)
    traffic_score = (no2 * 1.6) + (max(0.0, co - 250.0) * 0.04)

    # 2. Incomplete Biomass Combustion (Driven by High CO + Fine Mode AOD)
    biomass_boost = 1.45 if crop_burning_season else 1.0
    biomass_score = ((max(0.0, co - 300.0) * 0.09) + (aod * 35.0)) * biomass_boost
    if co > 700.0 and aod > 0.5:
        biomass_score *= 1.35

    # 3. Coal / Thermal & Flue-Gas (Driven by SO2 Column + NO2)
    industrial_score = (so2 * 2.4) + (no2 * 0.35)

    # 4. Coarse Mineral & Construction Aerosol (Driven by Dust Column)
    dust_score = (dust * 0.14) + (aod * 12.0)

    raw_scores = {
        "🚗 Fossil Fuel & Exhaust (NO₂ Plume)": max(traffic_score, 5.0),
        "🏭 Coal & Industrial Flue-Gas (SO₂)": max(industrial_score, 5.0),
        "🔥 Biomass / Pyro-Carbon (CO+AOD)": max(biomass_score, 5.0),
        "🏗️ Mineral & Construction Dust": max(dust_score, 5.0),
    }

    total = sum(raw_scores.values())
    percentages = {k: round((v / total) * 100, 1) for k, v in raw_scores.items()}
    dominant_source = max(percentages, key=percentages.get)

    directives = {
        "🚗 Fossil Fuel & Exhaust (NO₂ Plume)": (
            "High Tropospheric NO₂ signature detected. Recommend dynamic traffic signal "
            "optimization, heavy commercial vehicle diversion, and EV-zone enforcement."
        ),
        "🔥 Biomass / Pyro-Carbon (CO+AOD)": (
            "Elevated Carbon Monoxide & fine-aerosol plume detected (Incomplete Combustion). "
            "Alert regional agricultural flying squads and municipal waste-burning patrols."
        ),
        "🏭 Coal & Industrial Flue-Gas (SO₂)": (
            "Elevated SO₂ column indicates coal/industrial flue-gas emission. Trigger automated "
            "ESG compliance audit for nearby thermal plants, brick kilns, and factories."
        ),
        "🏗️ Mineral & Construction Dust": (
            "Coarse mineral dust dominates the orbital column. Deploy mechanical road sweepers, "
            "anti-smog water sprinklers, and enforce construction-site dust net mandates."
        ),
    }

    return {
        "percentages": percentages,
        "dominant_source": dominant_source,
        "dominant_pct": percentages[dominant_source],
        "policy_directive": directives[dominant_source],
        "co_no2_ratio": round(co / max(no2, 1.0), 1),
        "so2_no2_ratio": round(so2 / max(no2, 1.0), 2),
    }


def render_source_fingerprint(sat_data: dict, crop_burning_season: int = 0):
    """Render an Orbital Chemical Apportionment Donut Ring + Diagnostic Ratios."""
    st.markdown(
        '<p class="section-header">🔬 Orbital Chemical Forensics (Emission Apportionment)</p>',
        unsafe_allow_html=True,
    )

    if not sat_data:
        st.info("Awaiting satellite trace-gas telemetry for chemical forensics.")
        return

    fp = compute_source_fingerprint(sat_data, crop_burning_season)
    pcts = fp["percentages"]

    labels = list(pcts.keys())
    values = list(pcts.values())
    colors = ["#29b6f6", "#ab47bc", "#ff7043", "#ffca28"]

    # Create a sleek Space-Tech Donut Ring Chart + Chemical Ratios side by side
    col_chart, col_ratios = st.columns([1.35, 1])

    with col_chart:
        fig = go.Figure(
            data=[
                go.Pie(
                    labels=labels,
                    values=values,
                    hole=0.62,
                    marker=dict(colors=colors, line=dict(color="#0e1117", width=2)),
                    textinfo="percent",
                    textfont=dict(size=12, color="white"),
                    hoverinfo="label+percent",
                )
            ]
        )
        fig.update_layout(
            annotations=[
                dict(
                    text=f"<b>{fp['dominant_pct']}%</b><br><span style='font-size:10px'>Dominant</span>",
                    x=0.5,
                    y=0.5,
                    font_size=15,
                    font_color="#FFD700",
                    showarrow=False,
                )
            ],
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=-0.42,
                xanchor="center",
                x=0.5,
                font=dict(color="white", size=10),
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=5, r=5, t=5, b=55),
            height=240,
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_ratios:
        st.markdown("**🧪 Satellite Gas Ratios**")
        st.metric(
            "CO / NO₂ Ratio",
            f"{fp['co_no2_ratio']}",
            "Biomass Signature" if fp["co_no2_ratio"] > 25 else "Urban Exhaust",
            delta_color="off",
        )
        st.metric(
            "SO₂ / NO₂ Ratio",
            f"{fp['so2_no2_ratio']}",
            "Coal/Thermal" if fp["so2_no2_ratio"] > 0.6 else "Vehicular Dominant",
            delta_color="off",
        )

    # Dominant Culprit & B2G Actionable Policy Card
    st.warning(
        f"🎯 **Primary Emission Sector:** {fp['dominant_source']} (**{fp['dominant_pct']}%** share)\n\n"
        f"🏛️ **Automated B2G Policy Action:** {fp['policy_directive']}"
    )