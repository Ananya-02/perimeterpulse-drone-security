from core.engine import analyze_frames
from core.sample_data import get_sample_frames
from core.storage import replace_dataset, search_frames


def test_sqlite_index_can_filter_by_object_zone_and_caption(tmp_path):
    observations, alerts = analyze_frames(get_sample_frames())
    db_path = tmp_path / "test.db"
    replace_dataset(get_sample_frames(), observations, alerts, db_path)

    trucks = search_frames(object_query="truck", db_path=db_path)
    gate = search_frames(zone_query="Main gate", db_path=db_path)
    ford = search_frames(text_query="Ford F150", db_path=db_path)

    assert len(trucks) == 6
    assert all(row["object_type"] == "truck" for row in trucks)
    assert len(gate) >= 5
    assert len(ford) == 6


def test_sqlite_index_filters_by_timestamp(tmp_path):
    observations, alerts = analyze_frames(get_sample_frames())
    db_path = tmp_path / "time-filter.db"
    replace_dataset(get_sample_frames(), observations, alerts, db_path)

    results = search_frames(
        start="2026-12-19T08:10:00",
        end="2026-12-19T08:20:00",
        db_path=db_path,
    )

    assert [row["frame_id"] for row in results] == ["PP-0005", "PP-0006"]
