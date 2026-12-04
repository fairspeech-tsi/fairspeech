"""Tests for the fluency display in src/app/components.py."""
from streamlit.testing.v1 import AppTest

from src.app.components import speech_seconds


def word(i, start, end):
    return {"i": i, "word": "w", "start": start, "end": end, "confidence": 0.9}


def test_speech_seconds_uses_first_and_last_timed_word():
    words = [word(0, 0.4, 0.8), {**word(1, None, None)}, word(2, 1.0, 2.6)]
    assert speech_seconds(words) == 2.2
    assert speech_seconds([word(0, None, None)]) is None


def short_answer_page():
    from src.app.components import render_fluency
    words = [{"i": i, "word": "w", "start": i * 0.3, "end": i * 0.3 + 0.2, "confidence": 0.9}
             for i in range(7)]  # about 2 seconds of speech
    render_fluency({"wpm": 339.0, "n_pauses": 0, "mean_pause_s": 0.0, "filler_count": 0}, words)


def long_answer_page():
    from src.app.components import render_fluency
    words = [{"i": i, "word": "w", "start": i * 0.5, "end": i * 0.5 + 0.3, "confidence": 0.9}
             for i in range(20)]  # about 10 seconds of speech
    render_fluency({"wpm": 120.0, "n_pauses": 2, "mean_pause_s": 0.8, "filler_count": 1}, words)


def test_short_answer_hides_rate_and_says_none_for_pauses():
    at = AppTest.from_function(short_answer_page).run()
    assert [m.value for m in at.metric] == ["too short", "0", "none", "0"]


def test_long_answer_shows_rate_and_average_pause():
    at = AppTest.from_function(long_answer_page).run()
    assert [m.value for m in at.metric] == ["120 wpm", "2", "0.80 s", "1"]


def warning_page(seconds):
    from src.app.components import render_short_answer_warning
    words = [{"i": 0, "word": "hi", "start": 0.0, "end": seconds / 2, "confidence": 0.9},
             {"i": 1, "word": "there", "start": seconds / 2, "end": seconds, "confidence": 0.9}]
    render_short_answer_warning(words)


def test_short_answer_shows_a_warning():
    at = AppTest.from_function(warning_page, kwargs={"seconds": 2.0}).run()
    assert len(at.warning) == 1
    assert "less than 5 seconds of speech" in at.warning[0].value


def test_long_answer_shows_no_warning():
    at = AppTest.from_function(warning_page, kwargs={"seconds": 8.0}).run()
    assert len(at.warning) == 0
