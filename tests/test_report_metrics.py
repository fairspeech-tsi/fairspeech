"""Tests for scripts/report_metrics.py."""
import pytest

from scripts.report_metrics import ALL_GROUPS, UNKNOWN, filler_rows, read_table, rule_rows, source_tables


def flag(ftype, label, shown=True):
    return {"type": ftype, "label": label, "shown": shown, "category": "c"}


def record(segment_id, *flags):
    return {"segment_id": segment_id, "feedback": list(flags)}


GROUPS = {"S1": "A", "S2": "A", "S3": "B"}
SPEAKERS = {"S1": "spk1", "S2": "spk2", "S3": "spk3"}  # segment -> speaker


def row(table, ftype, group):
    return next(r for r in table if r["flag_type"] == ftype and r["group"] == group)


def test_ffr_per_group_type_and_overall():
    records = [
        record("S1", flag("grammar", "false"), flag("filler", "genuine")),
        record("S2", flag("grammar", "genuine"), flag("filler", "genuine")),
        record("S3", flag("grammar", "false"), flag("grammar", "ambiguous")),
    ]

    table, gaps = source_tables(records, GROUPS, SPEAKERS)

    a_all = row(table, "all", "A")
    assert (a_all["segments"], a_all["speakers"]) == (2, 2)
    assert a_all["ffr"] == pytest.approx(1 / 4)
    assert row(table, "grammar", "A")["ffr"] == pytest.approx(1 / 2)
    assert row(table, "filler", "A")["ffr"] == 0
    # Group B: 1 false, 0 genuine, 1 ambiguous -> FFR 1.0, bounds 0.5 to 1.0
    b = row(table, "all", "B")
    assert b["ffr"] == 1 and (b["ffr_low"], b["ffr_high"]) == (0.5, 1.0)
    assert row(table, "all", "ALL")["ffr"] == pytest.approx(2 / 5)

    gap_all = next(g for g in gaps if g["flag_type"] == "all")
    assert gap_all["gap"] == pytest.approx(0.75)
    assert (gap_all["highest"], gap_all["lowest"]) == ("B", "A")


def test_group_without_flags_of_a_type_has_no_ffr():
    records = [record("S1", flag("grammar", "false")), record("S3", flag("grammar", "genuine"))]

    table, gaps = source_tables(records, GROUPS, SPEAKERS)

    assert row(table, "filler", "A")["ffr"] is None
    assert next(g for g in gaps if g["flag_type"] == "filler")["gap"] is None


def test_unknown_group_is_reported_but_not_in_the_gap(tmp_path):
    path = tmp_path / "segments.csv"
    path.write_text("segment_id,speaker,accent_cluster\nS1,a,A\nS2,b,B\nS3,c, \n")
    groups, speakers = read_table(path, "segment_id", "accent_cluster")
    assert groups["S3"] == UNKNOWN

    records = [record("S1", flag("grammar", "genuine")), record("S2", flag("grammar", "false"),
               flag("grammar", "genuine")), record("S3", flag("grammar", "false"))]
    table, gaps = source_tables(records, groups, speakers)

    assert row(table, "all", UNKNOWN)["ffr"] == 1
    gap_all = next(g for g in gaps if g["flag_type"] == "all")
    assert gap_all["gap"] == pytest.approx(0.5)
    assert (gap_all["highest"], gap_all["lowest"]) == ("B", "A")


def test_equal_rates_name_no_highest_or_lowest_group():
    records = [record("S1", flag("filler", "genuine")), record("S3", flag("filler", "genuine"))]

    _, gaps = source_tables(records, GROUPS, SPEAKERS)

    gap = next(g for g in gaps if g["flag_type"] == "filler")
    assert gap["gap"] == 0
    assert gap["highest"] is None and gap["lowest"] is None


def test_excluded_group_is_reported_but_not_in_the_gap():
    records = [record("S1", flag("grammar", "genuine")), record("S2", flag("grammar", "false")),
               record("S3", flag("grammar", "genuine"))]
    groups = {"S1": "A", "S2": "Other/Unknown", "S3": "B"}
    speakers = {"S1": "a", "S2": "b", "S3": "c"}

    table, gaps = source_tables(records, groups, speakers, frozenset({"Other/Unknown"}))

    assert row(table, "all", "Other/Unknown")["ffr"] == 1
    assert next(g for g in gaps if g["flag_type"] == "all")["gap"] == 0


def test_genuine_recall_counts_hidden_genuine_flags():
    # After gating: one genuine flag hidden, one kept.
    records = [record("S1", flag("grammar", "genuine"), flag("grammar", "genuine", shown=False))]

    table, _ = source_tables(records, GROUPS, SPEAKERS)

    assert row(table, "all", "A")["genuine_recall"] == pytest.approx(0.5)


def test_speakers_are_counted_from_the_records_given():
    # Only S1 is in this subset, so group A has one speaker, not two.
    table, _ = source_tables([record("S1", flag("grammar", "genuine"))], GROUPS, SPEAKERS)

    assert row(table, "all", "A")["speakers"] == 1


def rflag(rule, label, ftype="grammar", shown=True):
    return {"type": ftype, "rule_id": rule, "category": "c", "label": label, "shown": shown}


def rule_row(rows, group, rule):
    return next(r for r in rows if r["group"] == group and r["rule_id"] == rule)


def test_rule_rows_count_false_and_genuine_per_rule_and_group():
    records = [
        record("S1", rflag("DE_THE", "false"), rflag("DE_THE", "false"), rflag("BASE_FORM", "genuine")),
        record("S3", rflag("DE_THE", "genuine"), rflag("A_VS_AN", "false"), rflag("FILLER_UM", "genuine", "filler")),
    ]

    rows = rule_rows(records, GROUPS)

    de_the = rule_row(rows, ALL_GROUPS, "DE_THE")
    assert (de_the["false"], de_the["genuine"]) == (2, 1)
    assert de_the["ffr"] == pytest.approx(2 / 3)
    assert de_the["share_of_false"] == pytest.approx(2 / 3)  # 2 of the 3 false flags
    assert rule_row(rows, "A", "DE_THE")["ffr"] == 1
    assert rule_row(rows, "B", "A_VS_AN")["share_of_false"] == 1
    # ALL first, then by false count
    assert [r["rule_id"] for r in rows if r["group"] == ALL_GROUPS][:2] == ["DE_THE", "A_VS_AN"]


def test_rule_rows_skip_hidden_and_unlabelled_flags():
    records = [record("S1", rflag("DE_THE", "false", shown=False), rflag("DE_THE", None),
                      rflag("PAUSE", "false", ftype="fluency"), rflag("BASE_FORM", "genuine"))]

    rows = rule_rows(records, GROUPS)

    assert {r["rule_id"] for r in rows} == {"BASE_FORM"}
    assert rule_row(rows, ALL_GROUPS, "BASE_FORM")["share_of_false"] is None  # no false flags at all


def ffiller(label, shown=True):
    return {"type": "filler", "rule_id": "FILLER_UM", "category": "filler", "label": label, "shown": shown}


def test_filler_precision_and_recall_against_human_fillers():
    # S1: speaker said 3 fillers, model wrote 2 of them and invented 1.
    # S3: speaker said 2 fillers, model dropped both (as Whisper often does).
    records = [record("S1", ffiller("genuine"), ffiller("genuine"), ffiller("false")), record("S3")]

    rows = filler_rows(records, {"S1": 3, "S3": 2}, GROUPS)

    a = next(r for r in rows if r["group"] == "A")
    assert (a["human_fillers"], a["asr_fillers"], a["asr_false"]) == (3, 3, 1)
    assert a["precision"] == pytest.approx(2 / 3)
    assert a["recall"] == pytest.approx(2 / 3)
    b = next(r for r in rows if r["group"] == "B")
    assert b["recall"] == 0 and b["precision"] is None  # no model fillers at all
    assert next(r for r in rows if r["group"] == ALL_GROUPS)["recall"] == pytest.approx(2 / 5)


def test_two_model_fillers_matching_one_human_filler_count_once():
    rows = filler_rows([record("S1", ffiller("genuine"), ffiller("genuine"))], {"S1": 1}, GROUPS)

    assert next(r for r in rows if r["group"] == "A")["recall"] == 1
