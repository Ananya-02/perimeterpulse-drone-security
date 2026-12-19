"""Explainable event extraction and cross-frame security rules."""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, time
from typing import Any


OBJECT_PATTERNS = [
    ("person", re.compile(r"\b(person|man|woman|delivery person|individual)\b", re.I)),
    ("truck", re.compile(r"\b(truck|ford f150|pickup)\b", re.I)),
    ("van", re.compile(r"\bvan\b", re.I)),
    ("car", re.compile(r"\b(car|sedan|suv)\b", re.I)),
    ("cart", re.compile(r"\b(cart|trolley)\b", re.I)),
    ("vehicle", re.compile(r"\b(vehicle)\b", re.I)),
]

ACTION_PATTERNS = [
    ("entry", re.compile(r"\b(enter|enters|entered|arrive|arrives|arrived)\b", re.I)),
    ("exit", re.compile(r"\b(exit|exits|exited|leave|leaves|left)\b", re.I)),
    ("loitering", re.compile(r"\b(loiter|loitering|lingering|remains|still at)\b", re.I)),
    ("movement", re.compile(r"\b(walk|walks|walking|cross|crosses|heads|drives)\b", re.I)),
]

RESTRICTED_TERMS = ("restricted", "service lane", "no-entry")

# Synthetic bounding box for the demonstration property. All sample GPS points
# fall within these bounds. Replace with the surveyed property polygon in a
# real deployment; this rectangular check is a prototype simplification.
PROPERTY_GEOFENCE = {
    "min_lat": 26.7308,
    "max_lat": 26.7324,
    "min_lon": 94.2017,
    "max_lon": 94.2034,
}


def _parse_datetime(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid ISO timestamp: {value!r}") from exc


def _is_night(timestamp: str) -> bool:
    clock = _parse_datetime(timestamp).time()
    return clock >= time(22, 0) or clock < time(5, 0)


def _object_type(description: str) -> str:
    for name, pattern in OBJECT_PATTERNS:
        if pattern.search(description):
            return name
    return "unknown"


def _object_label(description: str, object_type: str) -> str:
    text = description.lower()
    if "blue ford f150" in text or "ford f150" in text:
        return "Blue Ford F150"
    if "white delivery van" in text or "white van" in text:
        return "White delivery van"
    if object_type == "person":
        if "delivery person" in text:
            return "Delivery person"
        return "Person"
    return object_type.title() if object_type != "unknown" else "Unclassified activity"


def _action(description: str) -> str:
    for action, pattern in ACTION_PATTERNS:
        if pattern.search(description):
            return action
    return "observed"


def extract_observations(frames: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert simulated captions + telemetry into structured observations.

    The track_id is the synthetic identity supplied by the simulated tracker.
    Real deployment would replace this with detector/tracker output.
    """
    observations: list[dict[str, Any]] = []
    for frame in sorted(frames, key=lambda row: row["timestamp"]):
        description = str(frame.get("description", ""))
        kind = _object_type(description)
        label = _object_label(description, kind)
        observations.append(
            {
                **frame,
                "object_type": kind,
                "object_label": label,
                "action": _action(description),
                "is_night": _is_night(frame["timestamp"]),
                "confidence": 0.91 if kind != "unknown" else 0.42,
            }
        )
    return observations


def _alert(
    *, alert_type: str, severity: str, title: str, message: str,
    evidence: list[dict[str, Any]], recommendation: str, confidence: float = 0.9,
) -> dict[str, Any]:
    evidence = sorted(evidence, key=lambda row: row["timestamp"])
    return {
        "alert_id": f"ALT-{alert_type.upper().replace('_', '-')}-{evidence[0]['frame_id']}",
        "alert_type": alert_type,
        "severity": severity,
        "title": title,
        "message": message,
        "first_seen": evidence[0]["timestamp"],
        "last_seen": evidence[-1]["timestamp"],
        "evidence_frame_ids": [row["frame_id"] for row in evidence],
        "evidence_count": len(evidence),
        "confidence": confidence,
        "recommendation": recommendation,
    }


def analyze_frames(
    frames: list[dict[str, Any]],
    *,
    loiter_minutes: int = 5,
    loiter_observations: int = 3,
    low_altitude_m: float = 5.0,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return frame-level observations and explainable, multi-frame alerts."""
    observations = extract_observations(frames)
    alerts: list[dict[str, Any]] = []

    # Rule 1: a person remains at the main gate for longer than the configured
    # dwell time during the night. Multiple frames are required as evidence.
    people_by_track: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in observations:
        if row["object_type"] == "person" and row.get("track_id"):
            people_by_track[row["track_id"]].append(row)

    for track_id, sightings in people_by_track.items():
        gate_sightings = [
            row for row in sightings
            if "gate" in str(row.get("zone", "")).lower() and row["is_night"]
        ]
        if len(gate_sightings) < loiter_observations:
            continue
        start = _parse_datetime(gate_sightings[0]["timestamp"])
        end = _parse_datetime(gate_sightings[-1]["timestamp"])
        dwell = (end - start).total_seconds() / 60
        if dwell >= loiter_minutes:
            alerts.append(
                _alert(
                    alert_type="night_loitering",
                    severity="critical",
                    title="Person loitering at the main gate",
                    message=(
                        f"A tracked person was observed near the main gate across "
                        f"{len(gate_sightings)} frames for {dwell:.1f} minutes "
                        f"during night hours. Track: {track_id}."
                    ),
                    evidence=gate_sightings,
                    recommendation=(
                        "Ask the on-site guard to verify the gate area. Keep the "
                        "linked frames available for review before escalating."
                    ),
                    confidence=0.94,
                )
            )

    # Rule 2: a tracked vehicle enters more than once in the monitoring window.
    vehicles_by_track: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in observations:
        if row["object_type"] in {"truck", "van", "car", "cart", "vehicle"}:
            vehicles_by_track[row.get("track_id") or row["object_label"]].append(row)

    for track_id, sightings in vehicles_by_track.items():
        entries = [row for row in sightings if row["action"] == "entry"]
        if len(entries) >= 2:
            label = entries[0]["object_label"]
            alerts.append(
                _alert(
                    alert_type="repeat_vehicle_entry",
                    severity="medium",
                    title=f"Repeated entry: {label}",
                    message=(
                        f"{label} was recorded entering the property "
                        f"{len(entries)} times in this monitoring window. "
                        f"The same simulated tracker ID ({track_id}) links the sightings."
                    ),
                    evidence=entries,
                    recommendation=(
                        "Review the visitor schedule or vehicle authorisation list "
                        "to confirm whether the repeat visits were expected."
                    ),
                    confidence=0.88,
                )
            )

    # Rule 3: any detected object in a named restricted zone.
    for row in observations:
        zone = str(row.get("zone", "")).lower()
        if row["object_type"] != "unknown" and any(term in zone for term in RESTRICTED_TERMS):
            alerts.append(
                _alert(
                    alert_type="restricted_zone",
                    severity="high",
                    title=f"Activity in {row['zone']}",
                    message=(
                        f"{row['object_label']} was observed in the restricted "
                        f"area at {row['timestamp'][11:16]}."
                    ),
                    evidence=[row],
                    recommendation="Check the access log and verify whether the movement was authorised.",
                    confidence=0.86,
                )
            )

    # Rule 4: telemetry safety guardrail for unusually low drone altitude.
    for row in observations:
        try:
            altitude = float(row.get("altitude_m", 999))
        except (TypeError, ValueError):
            continue
        if altitude < low_altitude_m:
            alerts.append(
                _alert(
                    alert_type="low_altitude",
                    severity="high",
                    title="Drone altitude below safety threshold",
                    message=(
                        f"Telemetry reports {altitude:.1f} m altitude at "
                        f"{row['timestamp'][11:16]}, below the configured "
                        f"{low_altitude_m:.1f} m threshold."
                    ),
                    evidence=[row],
                    recommendation="Check the flight controller and confirm the drone is clear of obstacles.",
                    confidence=0.99,
                )
            )

    # Rule 5: GPS geofence guardrail. Missing/invalid coordinates are skipped;
    # they are not silently interpreted as a breach.
    for row in observations:
        try:
            latitude = float(row.get("lat"))
            longitude = float(row.get("lon"))
        except (TypeError, ValueError):
            continue

        inside_geofence = (
            PROPERTY_GEOFENCE["min_lat"] <= latitude <= PROPERTY_GEOFENCE["max_lat"]
            and PROPERTY_GEOFENCE["min_lon"] <= longitude <= PROPERTY_GEOFENCE["max_lon"]
        )
        if not inside_geofence:
            alerts.append(
                _alert(
                    alert_type="geofence_breach",
                    severity="high",
                    title="Drone outside property boundary",
                    message=(
                        f"GPS telemetry reports latitude {latitude:.5f}, longitude "
                        f"{longitude:.5f} at {row['timestamp'][11:16]}, outside "
                        "the configured demonstration property bounds."
                    ),
                    evidence=[row],
                    recommendation=(
                        "Review the drone's reported position and flight path. "
                        "Confirm whether the boundary or telemetry reading is correct."
                    ),
                    confidence=0.99,
                )
            )

    alerts.sort(
        key=lambda item: (
            {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(item["severity"], 4),
            item["first_seen"],
        )
    )
    return observations, alerts
