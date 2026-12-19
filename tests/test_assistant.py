from core.assistant import answer_question
from core.engine import analyze_frames
from core.sample_data import get_sample_frames


def _indexed_data():
    return analyze_frames(get_sample_frames())


def test_assistant_counts_blue_ford_entries_not_all_sightings():
    observations, alerts = _indexed_data()
    answer = answer_question("How many times did the blue Ford enter?", observations, alerts)
    assert "2 entries" in answer
    assert "PP-0005" in answer
    assert "PP-0010" in answer


def test_assistant_returns_truck_frames():
    observations, alerts = _indexed_data()
    answer = answer_question("Show all truck events", observations, alerts)
    assert "6 matching indexed frame(s)" in answer
    assert "PP-0005" in answer


def test_assistant_answers_time_range_question():
    observations, alerts = _indexed_data()
    answer = answer_question(
        "Show frames between 08:00 and 09:00", observations, alerts
    )
    assert "3 frame(s)" in answer
    assert "PP-0005" in answer
    assert "PP-0007" in answer


def test_assistant_lists_distinct_objects():
    observations, alerts = _indexed_data()
    answer = answer_question("What objects were in the video?", observations, alerts)
    assert "Blue Ford F150" in answer
    assert "Person" in answer
    assert "White delivery van" in answer
