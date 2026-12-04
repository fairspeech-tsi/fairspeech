"""Apply B's gate decisions to the feedback records, for the RQ2 tables.

B's gate_shown_map (one row per ASR flag) says, for each gate, whether the flag
is shown: threshold_baseline_shown, logistic_shown, lightgbm_shown. This script
writes, for each gate, a copy of the feedback records of ONE split (default:
test, the flags the gates were not trained or calibrated on) with `shown` set
from that gate, plus an ungated copy of the same split for "before gating".
report_metrics then gives FFR, gap and genuine recall before and after gating.

The original feedback records are not changed.

Usage (from the repo root):
    python -m scripts.apply_gate_map --feedback-dir data/processed/feedback \\
        --gate-map data/processed/gate_release/gate_shown_map_v2.csv \\
        --out-dir data/processed/rq2
    # then, per gate folder:
    python -m scripts.report_metrics --segments data/interim/gold_dataset_v2.csv \\
        --feedback-dir data/processed/rq2/lightgbm --out-dir data/processed/rq2_metrics/lightgbm \\
        --exclude-from-gap "Other/Unknown"
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ASR_SOURCES = ("whisper", "crisperwhisper", "vosk")
GATES = {
    "none": None,
    "threshold_baseline": "threshold_baseline_shown",
    "logistic": "logistic_shown",
    "lightgbm": "lightgbm_shown",
}


def read_map(path: Path, split: str) -> tuple[dict[str, dict[str, bool]], set[str]]:
    """{flag_id: {gate column: shown}} and the segment ids of the chosen split."""
    shown, segments = {}, set()
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["split"] != split:
                continue
            segments.add(row["segment_id"])
            shown[row["flag_id"]] = {col: row[col] == "True" for col in GATES.values() if col}
    return shown, segments


def gate_record(record: dict, shown: dict[str, dict[str, bool]], column: str | None) -> int:
    """Set `shown` on the record's flags from one gate column, in place.

    column None = no gate (every flag shown). A labelled flag missing from the
    map raises KeyError, so a mismatch between map and records is not silent.
    Returns the number of flags hidden.
    """
    hidden = 0
    for f in record["feedback"]:
        if column is None or f["label"] is None:
            f["shown"] = True
            continue
        f["shown"] = shown[f["flag_id"]][column]
        hidden += not f["shown"]
    return hidden


def main() -> None:
    ap = argparse.ArgumentParser(description="Write gated copies of feedback records for RQ2.")
    ap.add_argument("--feedback-dir", type=Path, required=True)
    ap.add_argument("--gate-map", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--split", default="test")
    args = ap.parse_args()

    shown, segments = read_map(args.gate_map, args.split)
    print(f"{args.split} split: {len(segments)} segments, {len(shown)} flags in the map")
    for gate, column in GATES.items():
        n_hidden = 0
        for source in ASR_SOURCES:
            for seg in sorted(segments):
                path = args.feedback_dir / source / f"{seg}.json"
                if not path.exists():
                    continue
                record = json.loads(path.read_text(encoding="utf-8"))
                n_hidden += gate_record(record, shown, column)
                out = args.out_dir / gate / source / path.name
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        print(f"  {gate}: {n_hidden} flags hidden")


if __name__ == "__main__":
    main()
