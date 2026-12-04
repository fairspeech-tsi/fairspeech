"""Tests for the app gate (src/app/gate.py)."""
import pytest

from src.app.gate import THRESHOLD, apply_gate, flag_confidence


def flag(ftype, conf):
    return {"type": ftype, "asr_confidence": conf, "shown": True}


def record(*flags, confs=(0.9, 0.8)):
    words = [{"i": i, "word": "w", "start": 0.0, "end": 0.1, "confidence": c} for i, c in enumerate(confs)]
    return {"words": words, "feedback": list(flags)}


def test_low_confidence_flags_are_hidden():
    rec = record(flag("grammar", 0.30), flag("filler", 0.95), flag("grammar", THRESHOLD))

    assert apply_gate(rec) == 1
    assert [f["shown"] for f in rec["feedback"]] == [False, True, True]  # threshold itself is shown


def test_fluency_flags_are_never_gated():
    rec = record(flag("fluency", 0.10))

    assert apply_gate(rec) == 0
    assert rec["feedback"][0]["shown"] is True


def test_missing_flag_confidence_falls_back_to_answer_mean():
    rec = record(flag("grammar", None), confs=(0.2, 0.4))

    assert flag_confidence(rec["feedback"][0], rec) == pytest.approx(0.3)
    apply_gate(rec)
    assert rec["feedback"][0]["shown"] is False


def test_flag_without_any_confidence_stays_shown():
    rec = record(flag("grammar", None), confs=(None, None))

    apply_gate(rec)
    assert rec["feedback"][0]["shown"] is True
