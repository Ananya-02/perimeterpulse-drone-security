from __future__ import annotations

import html
import os
import tempfile
import uuid
from datetime import date, datetime, time
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from core.assistant import answer_question, generate_ai_summary
from core.engine import analyze_frames
from core.sample_data import get_sample_frames
from core.storage import replace_dataset, search_frames


APP_ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="PerimeterPulse | Drone Security Analyst",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
      html, body, [class*="css"] { font-family: 'Manrope', sans-serif; }
      .stApp { background: radial-gradient(circle at 80% 0%, #17243b 0, #0b1220 36%, #0b1220 100%); }
      .block-container { padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1450px; }
      [data-testid="stHeader"] { background: rgba(11,18,32,0.75); }
      [data-testid="stMetric"] { background: #111c2f; border: 1px solid #263650; padding: 16px 18px; border-radius: 14px; }
      [data-testid="stMetricLabel"] { color: #9aabc3; }
      [data-testid="stMetricValue"] { color: #f4f7fc; }
      div[data-testid="stTabs"] button { font-weight: 700; }
      div[data-testid="stTabs"] button[aria-selected="true"] { color: #f2b84b; }
      .hero { background: linear-gradient(115deg, #17263d 0%, #111c2f 56%, #17243b 100%); border: 1px solid #2a3c58; border-radius: 18px; padding: 23px 26px; margin: 4px 0 20px 0; }
      .eyebrow { color: #f2b84b; font-family: 'DM Mono', monospace; font-size: 0.72rem; letter-spacing: .13em; text-transform: uppercase; }
      .hero-title { color: #f5f7fb; font-size: 2.0rem; line-height: 1.14; font-weight: 800; margin: 5px 0 8px; }
      .hero-sub { color: #a9b8cc; font-size: .95rem; max-width: 850px; }
      .status-pill { display: inline-block; background: #173b35; color: #75dfb4; border: 1px solid #286451; border-radius: 999px; padding: 5px 10px; font-size: .72rem; font-weight: 800; letter-spacing: .05em; }
      .subtle { color: #8ea0b9; font-size: .82rem; }
      .section-kicker { color: #f2b84b; font-family: 'DM Mono', monospace; font-size: .72rem; letter-spacing: .1em; text-transform: uppercase; margin-bottom: 5px; }
      .alert-card { background: #111c2f; border: 1px solid #35445d; border-left: 4px solid #f2b84b; border-radius: 13px; padding: 14px 16px; margin: 9px 0; }
      .alert-card.critical { border-left-color: #f06b71; }
      .alert-card.high { border-left-color: #f29f4b; }
      .alert-card.medium { border-left-color: #f2c45b; }
      .alert-heading { color: #f5f7fb; font-weight: 800; font-size: .98rem; }
      .alert-copy { color: #b7c4d7; font-size: .86rem; margin-top: 5px; }
      .tag { display: inline-block; border: 1px solid #34445e; color: #9fb0c7; border-radius: 999px; padding: 3px 8px; font-family: 'DM Mono', monospace; font-size: .68rem; margin: 7px 5px 0 0; }
      .evidence-box { background: #0d1727; border: 1px solid #293a53; padding: 13px 15px; border-radius: 11px; }
      .mono { font-family: 'DM Mono', monospace; }
      .stButton > button[kind="primary"] { background: #f2b84b; color: #101827; border: 0; font-weight: 800; }
      .stButton > button { border-radius: 9px; }
      .stDownloadButton > button { border-radius: 9px; }
      .small-note { color: #91a2ba; font-size: .78rem; }
      hr { border-color: #263650; }
    </style>
    """,
    unsafe_allow_html=True,
)


def initialise_state() -> None:
    if "frames" not in st.session_state:
        st.session_state.frames = get_sample_frames()
    if "question" not in st.session_state:
        st.session_state.question = ""
    if "db_path" not in st.session_state:
        session_db = Path(tempfile.gettempdir()) / f"perimeterpulse_{uuid.uuid4().hex}.db"
        st.session_state.db_path = str(session_db)
    observations, alerts = analyze_frames(st.session_state.frames)
    st.session_state.observations = observations
    st.session_state.alerts = alerts
    replace_dataset(st.session_state.frames, observations, alerts, st.session_state.db_path)


def set_llm_secrets() -> None:
    try:
        if "OPENAI_API_KEY" in st.secrets:
            os.environ["OPENAI_API_KEY"] = str(st.secrets["OPENAI_API_KEY"])
        if "OPENAI_MODEL" in st.secrets:
            os.environ["OPENAI_MODEL"] = str(st.secrets["OPENAI_MODEL"])
        if "OPENAI_BASE_URL" in st.secrets:
            os.environ["OPENAI_BASE_URL"] = str(st.secrets["OPENAI_BASE_URL"])
    except Exception:
        pass


def severity_color(level: str) -> str:
    return {"critical": "#f06b71", "high": "#f29f4b", "medium": "#f2c45b", "low": "#75dfb4"}.get(level, "#9fb0c7")


def render_alert(alert: dict) -> None:
    severity = html.escape(str(alert.get("severity", "medium")).lower())
    title = html.escape(str(alert.get("title", "Alert")))
    message = html.escape(str(alert.get("message", "")))
    evidence = ", ".join(alert.get("evidence_frame_ids", []))
    recommendation = html.escape(str(alert.get("recommendation", "")))
    st.markdown(
        f"""<div class="alert-card {severity}">
          <div class="section-kicker">{severity.upper()} PRIORITY · {html.escape(str(alert.get('alert_type','event')))}</div>
          <div class="alert-heading">{title}</div>
          <div class="alert-copy">{message}</div>
          <span class="tag">{int(alert.get('evidence_count', 0))} evidence frame(s)</span>
          <span class="tag">{float(alert.get('confidence', 0)):.0%} rule confidence</span>
          <div class="alert-copy"><b>Evidence:</b> {html.escape(evidence)}</div>
          <div class="alert-copy"><b>Suggested response:</b> {recommendation}</div>
        </div>""",
        unsafe_allow_html=True,
    )


def frame_dataframe(rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame(columns=["Time", "Frame", "Object", "Activity", "Zone", "Altitude", "Description"])
    return pd.DataFrame(
        [
            {
                "Time": row["timestamp"].replace("T", " "),
                "Frame": row["frame_id"],
                "Object": row["object_label"],
                "Activity": row["action"],
                "Zone": row["zone"],
                "Altitude (m)": row.get("altitude_m"),
                "Description": row["description"],
            }
            for row in rows
        ]
    )


set_llm_secrets()
initialise_state()
frames = st.session_state.observations
alerts = st.session_state.alerts

st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">FLYTBASE-STYLE PROTOTYPE / PROPERTY INTELLIGENCE</div>
      <div class="hero-title">PerimeterPulse <span style="color:#f2b84b">/</span> Drone Security Analyst</div>
      <div class="hero-sub">A context-aware monitoring console that turns simulated drone frames and telemetry into searchable evidence, connected events, and explainable security alerts.</div>
      <div style="margin-top:14px"><span class="status-pill">● SYSTEM ONLINE</span> <span class="subtle" style="margin-left:9px">SIMULATED FEED · SQLITE FRAME INDEX · RULE ENGINE</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# A small control row makes it easy to restore the exact demo scenario.
left, right = st.columns([5, 1])
with left:
    st.caption("Monitoring window: 19 Dec 2026 · fixed property perimeter · synthetic data for demonstration")
with right:
    if st.button("↺ Reset demo", use_container_width=True):
        st.session_state.frames = get_sample_frames()
        st.rerun()

# Compact operational KPIs.
unique_tracks = len({row.get("track_id") for row in frames if row.get("track_id")})
critical_count = sum(alert["severity"] == "critical" for alert in alerts)
vehicle_entries = sum(row["object_type"] in {"truck", "van", "car", "cart", "vehicle"} and row["action"] == "entry" for row in frames)
metric_cols = st.columns(4)
metric_cols[0].metric("Indexed frames", len(frames), help="Every observation is stored as a timestamped row in SQLite.")
metric_cols[1].metric("Tracked entities", unique_tracks)
metric_cols[2].metric("Active alerts", len(alerts), delta=f"{critical_count} critical", delta_color="inverse")
metric_cols[3].metric("Vehicle entries", vehicle_entries)

overview_tab, evidence_tab, analyst_tab, simulation_tab = st.tabs(
    ["◈  Operations", "⌕  Evidence index", "✳  Ask the analyst", "+  Simulation lab"]
)

with overview_tab:
    st.markdown("<div class='section-kicker'>01 / Situation overview</div>", unsafe_allow_html=True)
    summary, used_llm = generate_ai_summary(frames, alerts)
    summary_label = "LLM-assisted summary" if used_llm else "Evidence-based local summary"
    st.markdown(
        f"<div class='evidence-box'><div class='section-kicker'>{summary_label}</div><div style='font-size:1.03rem;color:#e9eff8;line-height:1.6'>{html.escape(summary)}</div></div>",
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([1.15, 1])
    with c1:
        st.markdown("### Alert queue")
        if alerts:
            for alert in alerts:
                render_alert(alert)
        else:
            st.success("No activity crossed the configured alert thresholds.")
    with c2:
        st.markdown("### Activity by zone")
        zone_counts = pd.DataFrame(frames).groupby("zone", dropna=False).size().reset_index(name="Frames")
        if not zone_counts.empty:
            fig = px.bar(
                zone_counts.sort_values("Frames", ascending=True), x="Frames", y="zone", orientation="h",
                text="Frames", color="Frames", color_continuous_scale=["#28405f", "#f2b84b"],
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#cbd6e5", margin=dict(l=4, r=4, t=10, b=4), height=310,
                coloraxis_showscale=False, xaxis_title="Indexed frame count", yaxis_title="",
            )
            fig.update_traces(textposition="outside", cliponaxis=False)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        st.markdown("### Object mix")
        object_counts = pd.DataFrame(frames).groupby("object_type").size().reset_index(name="Frames")
        fig2 = px.pie(
            object_counts, names="object_type", values="Frames", hole=0.68,
            color_discrete_sequence=["#f2b84b", "#5d9cec", "#63c7a6", "#b18be2", "#df7d91", "#6e829e"],
        )
        fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#cbd6e5", margin=dict(l=0, r=0, t=0, b=0), height=255, legend_title_text="")
        st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})

    st.markdown("### Latest observations")
    st.dataframe(frame_dataframe(frames).tail(7).iloc[::-1], use_container_width=True, hide_index=True)

with evidence_tab:
    st.markdown("<div class='section-kicker'>02 / Searchable frame index</div>", unsafe_allow_html=True)
    st.write(
        "Each simulated frame is stored with its timestamp, caption, track ID, zone, and telemetry. "
        "Filter by object, location, date, time, or free-text evidence."
    )

    object_options = ["All"] + sorted({row["object_type"] for row in frames})
    zone_options = ["All"] + sorted({row["zone"] for row in frames})
    parsed_timestamps = [datetime.fromisoformat(row["timestamp"]) for row in frames]
    earliest_date = min(parsed_timestamps).date() if parsed_timestamps else date.today()
    latest_date = max(parsed_timestamps).date() if parsed_timestamps else date.today()

    filters = st.columns([1, 1, 1.35, 1.35])
    with filters[0]:
        object_filter = st.selectbox("Object type", object_options, key="evidence_object_filter")
    with filters[1]:
        zone_filter = st.selectbox("Zone", zone_options, key="evidence_zone_filter")
    with filters[2]:
        start_date = st.date_input(
            "From date", value=earliest_date, key="evidence_start_date"
        )
        start_time = st.time_input(
            "From time", value=time(0, 0), key="evidence_start_time"
        )
    with filters[3]:
        end_date = st.date_input(
            "To date", value=latest_date, key="evidence_end_date"
        )
        end_time = st.time_input(
            "To time", value=time(23, 59), key="evidence_end_time"
        )

    text_filter = st.text_input(
        "Search caption / tracker ID",
        placeholder="e.g. blue Ford, gate, person-gate-01",
        key="evidence_text_filter",
    )

    start_timestamp = datetime.combine(start_date, start_time).isoformat(timespec="seconds")
    # Include the entire selected end minute (the time picker is minute-granular).
    end_timestamp = datetime.combine(end_date, end_time).replace(second=59).isoformat(timespec="seconds")

    if start_timestamp > end_timestamp:
        st.error("The start date/time must be earlier than the end date/time.")
        matches = []
    else:
        matches = search_frames(
            object_query=object_filter,
            zone_query=zone_filter,
            text_query=text_filter,
            start=start_timestamp,
            end=end_timestamp,
            db_path=st.session_state.db_path,
        )

    st.caption(
        f"{len(matches)} matching frame(s) · {start_timestamp.replace('T', ' ')} "
        f"to {end_timestamp.replace('T', ' ')} · ordered chronologically"
    )
    st.dataframe(frame_dataframe(matches), use_container_width=True, hide_index=True, height=390)

    if matches:
        selected_id = st.selectbox("Inspect evidence frame", [row["frame_id"] for row in matches])
        selected = next(row for row in matches if row["frame_id"] == selected_id)
        st.markdown(
            f"""<div class='evidence-box'>
            <div class='section-kicker'>FRAME RECORD · {html.escape(selected['frame_id'])}</div>
            <div style='font-size:1rem;color:#f4f7fb;font-weight:700'>{html.escape(selected['description'])}</div>
            <div class='alert-copy'>Timestamp: {html.escape(selected['timestamp'])} · Zone: {html.escape(selected['zone'])} · Track: {html.escape(str(selected.get('track_id')))}</div>
            <span class='tag'>Altitude {float(selected.get('altitude_m',0)):.1f} m</span>
            <span class='tag'>Speed {float(selected.get('speed_mps',0)):.1f} m/s</span>
            <span class='tag'>Heading {float(selected.get('heading',0)):.0f}°</span>
            <span class='tag'>Rule confidence {float(selected.get('confidence',0)):.0%}</span>
            </div>""",
            unsafe_allow_html=True,
        )

    csv = frame_dataframe(matches).to_csv(index=False).encode("utf-8")
    st.download_button("Download filtered evidence (CSV)", csv, file_name="perimeterpulse_evidence.csv", mime="text/csv")

with analyst_tab:
    st.markdown("<div class='section-kicker'>03 / Natural-language investigation</div>", unsafe_allow_html=True)
    st.write("Ask questions against the indexed observations and generated alerts. Answers include the frame IDs so you can verify the evidence.")
    examples = ["Show all truck events", "What happened near the main gate?", "What alerts were raised?", "What objects were in the video?"]
    example_cols = st.columns(4)
    for idx, example in enumerate(examples):
        with example_cols[idx]:
            if st.button(example, key=f"example_{idx}", use_container_width=True):
                st.session_state.question = example
    with st.form("ask_form"):
        question = st.text_input("Investigation question", value=st.session_state.question, placeholder="e.g. How many times did the blue Ford enter?")
        ask = st.form_submit_button("Search the evidence", type="primary")
    if ask:
        st.session_state.question = question
        response = answer_question(question, frames, alerts)
        st.markdown("#### Analyst response")
        st.markdown(f"<div class='evidence-box' style='white-space:pre-wrap;line-height:1.7'>{html.escape(response)}</div>", unsafe_allow_html=True)
        st.caption("Response generated from the local frame index and rule-engine output. It does not invent unobserved details.")

    with st.expander("How the analyst reasons"):
        st.write(
            "The prototype uses a small intent router for common investigation questions, then retrieves matching frame records. "
            "It does not claim to understand arbitrary video. A production version could replace this router with a tool-calling language model "
            "while keeping SQLite retrieval and the evidence IDs as grounding constraints."
        )

with simulation_tab:
    st.markdown("<div class='section-kicker'>04 / Live simulation input</div>", unsafe_allow_html=True)
    st.write("Add a new caption and telemetry reading to simulate an incoming frame. The frame is indexed immediately and the full dataset is re-analysed for cross-frame patterns.")
    with st.form("new_frame_form", clear_on_submit=True):
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            frame_date = st.date_input("Capture date", value=date(2026, 12, 19), key="new_date")
            frame_time = st.time_input("Capture time", value=time(23, 55), key="new_time")
            zone = st.selectbox("Property zone", ["Main gate", "Garage", "Driveway", "Outer fence", "Restricted service lane", "Courtyard"])
        with col_b:
            track_id = st.text_input("Tracker ID", value="person-new-01", help="In a real system this would come from a multi-object tracker.")
            altitude = st.number_input("Drone altitude (m)", min_value=0.0, max_value=120.0, value=18.0, step=0.5)
            speed = st.number_input("Ground speed (m/s)", min_value=0.0, max_value=30.0, value=0.5, step=0.1)
        with col_c:
            lat = st.number_input("Latitude", value=26.73120, format="%.5f")
            lon = st.number_input("Longitude", value=94.20210, format="%.5f")
            heading = st.number_input("Heading (degrees)", min_value=0, max_value=359, value=90)
        description = st.text_area(
            "Frame description",
            placeholder="Example: A person in a dark jacket is lingering beside the main gate.",
            height=90,
        )
        submitted = st.form_submit_button("＋ Ingest frame and evaluate rules", type="primary", use_container_width=True)

    if submitted:
        if not description.strip():
            st.error("Add a frame description before ingesting the observation.")
        elif not track_id.strip():
            st.error("Provide a tracker ID so observations can be associated across frames.")
        else:
            next_number = len(st.session_state.frames) + 1
            frame = {
                "frame_id": f"PP-{next_number:04d}",
                "timestamp": datetime.combine(frame_date, frame_time).isoformat(timespec="seconds"),
                "description": description.strip(),
                "track_id": track_id.strip(),
                "zone": zone,
                "lat": float(lat),
                "lon": float(lon),
                "altitude_m": float(altitude),
                "speed_mps": float(speed),
                "heading": int(heading),
                "source": "user-simulated video + telemetry",
            }
            st.session_state.frames.append(frame)
            st.success(f"Frame {frame['frame_id']} ingested. Re-running cross-frame analysis…")
            st.rerun()

    st.markdown("### Rule configuration used in this prototype")
    st.code(
        "Night window: 22:00–05:00\n"
        "Loitering: person + main gate + at least 3 observations spanning 5 minutes\n"
        "Repeated vehicle: same tracker ID + at least 2 entry observations\n"
        "Restricted zone: any classified object in a restricted/service-lane zone\n"
        "Telemetry safety: drone altitude below 5 metres\n"
        "GPS geofence: drone latitude/longitude must remain inside the configured property bounds",
        language="text",
    )

st.markdown("---")
footer_left, footer_right = st.columns([3, 1])
with footer_left:
    st.markdown("<span class='small-note'>PERIMETERPULSE · PROTOTYPE BUILD · SYNTHETIC DATA · FOR REVIEW, NOT LIVE SECURITY USE</span>", unsafe_allow_html=True)
with footer_right:
    st.markdown("<span class='small-note'>FRAME STORE: session-scoped SQLite index</span>", unsafe_allow_html=True)
