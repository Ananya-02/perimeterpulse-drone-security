from core.engine import analyze_frames, extract_observations
from core.sample_data import get_sample_frames


def test_blue_f150_is_classified_and_indexed():
    observations, _ = analyze_frames(get_sample_frames())
    truck_frames = [row for row in observations if row["object_label"] == "Blue Ford F150"]
    assert len(truck_frames) == 6
    assert sum(row["action"] == "entry" for row in truck_frames) == 2


def test_midnight_loitering_alert_uses_multiple_evidence_frames():
    _, alerts = analyze_frames(get_sample_frames())
    loitering = next(alert for alert in alerts if alert["alert_type"] == "night_loitering")
    assert loitering["severity"] == "critical"
    assert loitering["evidence_frame_ids"] == ["PP-0001", "PP-0002", "PP-0003", "PP-0004"]


def test_repeated_vehicle_entry_alert_is_created():
    _, alerts = analyze_frames(get_sample_frames())
    repeat = next(alert for alert in alerts if alert["alert_type"] == "repeat_vehicle_entry")
    assert "Blue Ford F150" in repeat["title"]
    assert repeat["evidence_count"] == 2


def test_restricted_zone_activity_is_flagged():
    _, alerts = analyze_frames(get_sample_frames())
    restricted = [alert for alert in alerts if alert["alert_type"] == "restricted_zone"]
    assert len(restricted) == 1
    assert "Restricted service lane" in restricted[0]["title"]


def test_low_altitude_rule_is_not_triggered_by_normal_sample():
    _, alerts = analyze_frames(get_sample_frames())
    assert all(alert["alert_type"] != "low_altitude" for alert in alerts)


def test_unknown_caption_is_not_mislabeled_as_a_person():
    observations = extract_observations([{
        "frame_id": "X-1", "timestamp": "2026-12-19T10:00:00",
        "description": "A shadow moves across the courtyard.", "track_id": "unknown-1",
        "zone": "Courtyard", "altitude_m": 20, "speed_mps": 1,
    }])
    assert observations[0]["object_type"] == "unknown"


def test_single_vehicle_entry_does_not_raise_repeat_alert():
    frames = [frame for frame in get_sample_frames() if frame["frame_id"] != "PP-0010"]
    _, alerts = analyze_frames(frames)
    assert all(alert["alert_type"] != "repeat_vehicle_entry" for alert in alerts)


def test_low_altitude_telemetry_raises_safety_alert():
    frames = get_sample_frames()
    frames.append({
        "frame_id": "PP-TEST-LOW",
        "timestamp": "2026-12-19T20:00:00",
        "description": "A maintenance cart is moving in the driveway.",
        "track_id": "cart-low-01",
        "zone": "Driveway",
        "lat": 26.73150,
        "lon": 94.20250,
        "altitude_m": 3.2,
        "speed_mps": 1.0,
        "heading": 180,
    })
    _, alerts = analyze_frames(frames)
    low_alerts = [alert for alert in alerts if alert["alert_type"] == "low_altitude"]
    assert len(low_alerts) == 1
    assert "3.2 m" in low_alerts[0]["message"]


def test_gps_geofence_alert_is_generated_for_outside_coordinates():
    frames = get_sample_frames()
    frames.append({
        "frame_id": "PP-TEST-GPS",
        "timestamp": "2026-12-19T20:00:00",
        "description": "A person is walking near the outer fence.",
        "track_id": "person-gps-01",
        "zone": "Outer fence",
        "lat": 26.74000,
        "lon": 94.21000,
        "altitude_m": 18.0,
        "speed_mps": 1.0,
        "heading": 90,
    })

    _, alerts = analyze_frames(frames)
    gps_alerts = [alert for alert in alerts if alert["alert_type"] == "geofence_breach"]

    assert len(gps_alerts) == 1
    assert gps_alerts[0]["evidence_frame_ids"] == ["PP-TEST-GPS"]
    assert "outside" in gps_alerts[0]["message"].lower()


def test_sample_gps_coordinates_are_inside_geofence():
    _, alerts = analyze_frames(get_sample_frames())
    assert all(alert["alert_type"] != "geofence_breach" for alert in alerts)
