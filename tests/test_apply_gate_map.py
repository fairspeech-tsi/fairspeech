"""Tests for scripts/apply_gate_map.py."""
import pytest

from scripts.apply_gate_map import gate_record, read_map

HEADER = "flag_id,segment_id,source,true_label,shown,threshold_baseline_shown,logistic_shown,lightgbm_shown,split\n"


def write_map(tmp_path):
    path = tmp_path / "map.csv"
    path.write_text(HEADER
                    + "S1:whisper:0,S1,whisper,false,False,True,False,False,test\n"
                    + "S1:whisper:1,S1,whisper,genuine,True,True,True,True,test\n"
                    + "S2:whisper:0,S2,whisper,false,False,False,False,False,train\n")
    return path


def record():
    return {"segment_id": "S1", "feedback": [
        {"flag_id": "S1:whisper:0", "label": "false", "shown": True},
        {"flag_id": "S1:whisper:1", "label": "genuine", "shown": True},
        {"flag_id": "S1:whisper:2", "label": None, "shown": True},  # fluency: not gated
    ]}


def test_read_map_keeps_only_the_split(tmp_path):
    shown, segments = read_map(write_map(tmp_path), "test")
    assert segments == {"S1"}
    assert shown["S1:whisper:0"] == {"threshold_baseline_shown": True, "logistic_shown": False,
                                     "lightgbm_shown": False}


@pytest.mark.parametrize("column, expected, hidden", [
    (None, [True, True, True], 0),
    ("threshold_baseline_shown", [True, True, True], 0),
    ("lightgbm_shown", [False, True, True], 1),
])
def test_gate_record_sets_shown_from_one_gate(tmp_path, column, expected, hidden):
    shown, _ = read_map(write_map(tmp_path), "test")
    rec = record()
    assert gate_record(rec, shown, column) == hidden
    assert [f["shown"] for f in rec["feedback"]] == expected


def test_labelled_flag_missing_from_the_map_raises(tmp_path):
    shown, _ = read_map(write_map(tmp_path), "test")
    rec = {"segment_id": "S9", "feedback": [{"flag_id": "S9:whisper:0", "label": "false", "shown": True}]}
    with pytest.raises(KeyError):
        gate_record(rec, shown, "lightgbm_shown")
