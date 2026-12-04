"""Summarise labelled feedback records into the RQ1 metric tables.

Reads the records written by run_feedback and, for every ASR source, computes
per accent group: flag counts, false feedback rate (FFR), FFR bounds for the
ambiguous flags, and the gap between the highest and lowest FFR. Each table is
given for all flags and separately for grammar and filler flags, because
filler flags dominate the counts and behave differently.

Only shown flags count, so the same tables serve RQ2: on records where the gate
has set `shown`, FFR is the rate after gating and genuine recall is the share
of genuine flags the gate kept (1.0 before gating).

With --by-rule, it also breaks the flags down by LanguageTool rule (FS-034):
for each rule, how many of its shown flags are false and genuine, its FFR, and
its share of all false flags in the group. This shows which grammar rules ASR
errors trigger most.

With --fillers, it compares each model's fillers with the hesitations marked
in the human (EdAcc) transcripts (FS-033): precision = share of the model's
filler flags that are genuine; recall = share of the human fillers the model
also wrote. Needs the human records in <feedback-dir>/human.

Groups that are not a real accent group (an empty group, or a name passed with
--exclude-from-gap such as "Other/Unknown") stay in the tables but are left out
of the gap, so they are never reported as the best or worst group.

Inputs:
    <feedback-dir>/<source>/<id>.json   labelled records from run_feedback
    segment table (CSV)                 segment_id, speaker + the group column
Outputs:
    <out-dir>/metrics_by_group.csv      one row per source x flag type x group
    <out-dir>/gaps.csv                  one row per source x flag type
    <out-dir>/rules.csv                 with --by-rule: one row per source x group x rule
    <out-dir>/fillers.csv               with --fillers: one row per source x group

Usage (from the repo root):
    python -m scripts.report_metrics --segments data/interim/gold_dataset.csv \\
        --feedback-dir data/processed/feedback --out-dir data/processed/metrics \\
        --exclude-from-gap "Other/Unknown" \\
        --note "SIMULATED ASR outputs: pipeline validation only"
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

from src.feedback.metrics import (
    LABELLED_TYPES,
    _count_shown,
    false_feedback_rate,
    ffr_bounds,
    flag_rows,
    genuine_flag_recall,
    group_gap,
)

ASR_SOURCES = ("whisper", "crisperwhisper", "vosk")
FLAG_TYPES = ("all", "grammar", "filler")
ALL_GROUPS = "ALL"
UNKNOWN = "Unknown"  # segments with an empty group: shown, but left out of the gap


def read_table(path: Path, id_col: str, group_col: str) -> tuple[dict, dict]:
    """{segment_id: group} and {segment_id: speaker} from the segment table.

    An empty group becomes UNKNOWN, so those segments stay visible in the tables.
    """
    groups, speaker_of = {}, {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            group = (row[group_col] or "").strip() or UNKNOWN
            groups[row[id_col]] = group
            speaker_of[row[id_col]] = row.get("speaker", "")
    return groups, speaker_of


def load_records(folder: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]


def summarise(rows: list[dict], group: str, n_segments: int, n_speakers: int) -> dict:
    """One table row: counts, FFR and its bounds for a set of flag rows."""
    c = _count_shown(rows)
    ffr = false_feedback_rate(rows)
    bounds = ffr_bounds(rows)
    return {
        "group": group,
        "segments": n_segments,
        "speakers": n_speakers,
        "false": c["false"],
        "genuine": c["genuine"],
        "ambiguous": c["ambiguous"],
        "ffr": ffr,
        "ffr_low": bounds[0] if bounds else None,
        "ffr_high": bounds[1] if bounds else None,
        "genuine_recall": genuine_flag_recall(rows),
    }


def source_tables(records: list[dict], groups: dict, speaker_of: dict,
                  exclude_from_gap: frozenset[str] = frozenset()) -> tuple[list[dict], list[dict]]:
    """Group rows and gap rows for one ASR source, for every flag type.

    UNKNOWN and the groups in exclude_from_gap are in the table but not in the gap.
    """
    not_in_gap = {UNKNOWN} | set(exclude_from_gap)
    rows = flag_rows(records, groups)
    # Segments and speakers are counted from the records given, so a subset
    # (e.g. the test split) reports its own numbers, not the whole table's.
    seg_per_group = defaultdict(int)
    speakers = defaultdict(set)
    for rec in records:
        group = groups[rec["segment_id"]]
        seg_per_group[group] += 1
        speakers[group].add(speaker_of.get(rec["segment_id"], ""))

    table, gaps = [], []
    for ftype in FLAG_TYPES:
        typed = rows if ftype == "all" else [r for r in rows if r["type"] == ftype]
        rates = {}
        for group in sorted(seg_per_group):
            in_group = [r for r in typed if r["group"] == group]
            line = summarise(in_group, group, seg_per_group[group], len(speakers[group]))
            if group not in not_in_gap:
                rates[group] = line["ffr"]
            table.append({"flag_type": ftype, **line})
        all_speakers = len(set().union(*speakers.values())) if speakers else 0
        table.append({"flag_type": ftype,
                      **summarise(typed, ALL_GROUPS, len(records), all_speakers)})

        valid = {g: r for g, r in rates.items() if r is not None}
        gap = group_gap(rates)  # None if fewer than two groups have an FFR
        named = gap is not None and gap > 0  # with no gap, no group is highest or lowest
        gaps.append({
            "flag_type": ftype,
            "gap": gap,
            "highest": max(valid, key=valid.get) if named else None,
            "lowest": min(valid, key=valid.get) if named else None,
        })
    return table, gaps


def rule_rows(records: list[dict], groups: dict) -> list[dict]:
    """One row per group (and ALL) x rule: shown false/genuine/ambiguous flags.

    Only labelled grammar and filler flags that are shown count, as in the
    group tables. share_of_false = this rule's false flags / all false flags of
    the group, so the rules ASR errors trigger most stand out. Sorted by group,
    then false count (highest first).
    """
    counts: dict = defaultdict(lambda: {"false": 0, "genuine": 0, "ambiguous": 0})
    meta = {}
    for rec in records:
        group = groups[rec["segment_id"]]
        for f in rec.get("feedback", []):
            if f["type"] not in LABELLED_TYPES or f["label"] is None or not f["shown"]:
                continue
            for g in (group, ALL_GROUPS):
                counts[(g, f["rule_id"])][f["label"]] += 1
            meta[f["rule_id"]] = (f["type"], f["category"])

    false_per_group = defaultdict(int)
    for (g, _), c in counts.items():
        false_per_group[g] += c["false"]

    rows = []
    for (g, rule), c in counts.items():
        decided = c["false"] + c["genuine"]
        rows.append({
            "group": g,
            "rule_id": rule,
            "type": meta[rule][0],
            "category": meta[rule][1],
            **c,
            "ffr": c["false"] / decided if decided else None,
            "share_of_false": c["false"] / false_per_group[g] if false_per_group[g] else None,
        })
    rows.sort(key=lambda r: (r["group"] != ALL_GROUPS, r["group"], -r["false"], r["rule_id"]))
    return rows


def print_rules(source: str, rows: list[dict], top: int) -> None:
    """The rules with the most false flags over all groups."""
    print(f"\n### {source}, rules with the most false flags (all groups, top {top})")
    print("| rule | type | category | false | genuine | FFR | share of false |")
    print("|---|---|---|---|---|---|---|")
    for r in [r for r in rows if r["group"] == ALL_GROUPS and r["false"] > 0][:top]:
        print(f"| {r['rule_id']} | {r['type']} | {r['category']} | {r['false']} | {r['genuine']} | "
              f"{fmt(r['ffr'])} | {fmt(r['share_of_false'])} |")


def filler_rows(records: list[dict], human_fillers: dict[str, int], groups: dict) -> list[dict]:
    """Filler precision and recall per group (and ALL) for one ASR source.

    human_fillers: {segment_id: number of filler flags in the human record}.
    An ASR filler is genuine when the alignment found a human filler next to it.
    Recall counts, per segment, min(genuine ASR fillers, human fillers), so two
    ASR fillers matched to the same human filler are not counted twice.
    Ambiguous and hidden flags are left out, as in the other tables.
    """
    counts: dict = defaultdict(lambda: {"human": 0, "asr_genuine": 0, "asr_false": 0, "matched": 0})
    for rec in records:
        seg = rec["segment_id"]
        fillers = [f for f in rec.get("feedback", []) if f["type"] == "filler" and f["shown"]]
        genuine = sum(f["label"] == "genuine" for f in fillers)
        false = sum(f["label"] == "false" for f in fillers)
        human = human_fillers.get(seg, 0)
        for g in (groups[seg], ALL_GROUPS):
            c = counts[g]
            c["human"] += human
            c["asr_genuine"] += genuine
            c["asr_false"] += false
            c["matched"] += min(genuine, human)

    rows = []
    for g, c in counts.items():
        asr = c["asr_genuine"] + c["asr_false"]
        rows.append({
            "group": g,
            "human_fillers": c["human"],
            "asr_fillers": asr,
            "asr_false": c["asr_false"],
            "precision": c["asr_genuine"] / asr if asr else None,
            "recall": c["matched"] / c["human"] if c["human"] else None,
        })
    rows.sort(key=lambda r: (r["group"] == ALL_GROUPS, r["group"]))
    return rows


def count_human_fillers(folder: Path) -> dict[str, int]:
    """{segment_id: filler flags} from the human records written by run_feedback."""
    return {rec["segment_id"]: sum(f["type"] == "filler" for f in rec.get("feedback", []))
            for rec in load_records(folder)}


def print_fillers(source: str, rows: list[dict]) -> None:
    print(f"\n### {source}, fillers vs the human transcripts")
    print("| group | human fillers | model fillers | not in human | precision | recall |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['group']} | {r['human_fillers']} | {r['asr_fillers']} | {r['asr_false']} | "
              f"{fmt(r['precision'])} | {fmt(r['recall'])} |")


def fmt(value) -> str:
    if value is None:
        return "n/a"
    return f"{value:.3f}" if isinstance(value, float) else str(value)


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows({k: fmt(v) if isinstance(v, float) else v for k, v in r.items()} for r in rows)


def print_table(source: str, table: list[dict], gaps: list[dict]) -> None:
    for ftype in FLAG_TYPES:
        print(f"\n### {source}, {ftype} flags")
        print("| group | segments | speakers | false | genuine | ambiguous | FFR | FFR bounds | genuine recall |")
        print("|---|---|---|---|---|---|---|---|---|")
        for r in (r for r in table if r["flag_type"] == ftype):
            print(f"| {r['group']} | {r['segments']} | {r['speakers']} | {r['false']} | "
                  f"{r['genuine']} | {r['ambiguous']} | {fmt(r['ffr'])} | "
                  f"{fmt(r['ffr_low'])}–{fmt(r['ffr_high'])} | {fmt(r['genuine_recall'])} |")
        g = next(g for g in gaps if g["flag_type"] == ftype)
        names = f" (highest {g['highest']}, lowest {g['lowest']})" if g["highest"] else ""
        print(f"\nGap: {fmt(g['gap'])}{names}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Per-group FFR tables from labelled feedback records.")
    ap.add_argument("--segments", type=Path, required=True, help="segment table CSV")
    ap.add_argument("--feedback-dir", type=Path, required=True, help="output folder of run_feedback")
    ap.add_argument("--out-dir", type=Path, required=True, help="where the CSV tables are written")
    ap.add_argument("--id-column", default="segment_id")
    ap.add_argument("--group-column", default="accent_cluster")
    ap.add_argument("--exclude-from-gap", action="append", default=[], metavar="GROUP",
                    help="group shown in the tables but left out of the gap (repeatable)")
    ap.add_argument("--by-rule", action="store_true",
                    help="also break flags down by LanguageTool rule (rules.csv, FS-034)")
    ap.add_argument("--top", type=int, default=10, help="rules printed per source with --by-rule")
    ap.add_argument("--fillers", action="store_true",
                    help="also compare model fillers with the human transcripts (fillers.csv, FS-033)")
    ap.add_argument("--note", default="", help="printed above the tables and added to each CSV row")
    args = ap.parse_args()

    groups, speaker_of = read_table(args.segments, args.id_column, args.group_column)
    all_rows, all_gaps, all_rules, all_fillers = [], [], [], []
    human_fillers = count_human_fillers(args.feedback_dir / "human") if args.fillers else {}
    if args.note:
        print(f"NOTE: {args.note}")
    for source in ASR_SOURCES:
        folder = args.feedback_dir / source
        if not folder.is_dir():
            continue
        records = load_records(folder)
        table, gaps = source_tables(records, groups, speaker_of, frozenset(args.exclude_from_gap))
        print_table(source, table, gaps)
        if args.by_rule:
            rules = rule_rows(records, groups)
            print_rules(source, rules, args.top)
            all_rules += [{"note": args.note, "source": source, **r} for r in rules]
        if args.fillers:
            fillers = filler_rows(records, human_fillers, groups)
            print_fillers(source, fillers)
            all_fillers += [{"note": args.note, "source": source, **r} for r in fillers]
        all_rows += [{"note": args.note, "source": source, **r} for r in table]
        all_gaps += [{"note": args.note, "source": source, **g} for g in gaps]

    if not all_rows:
        ap.error(f"no records found under {args.feedback_dir}/<{'|'.join(ASR_SOURCES)}>")
    write_csv(args.out_dir / "metrics_by_group.csv", all_rows)
    write_csv(args.out_dir / "gaps.csv", all_gaps)
    print(f"\nWrote {args.out_dir / 'metrics_by_group.csv'} and {args.out_dir / 'gaps.csv'}")
    if all_rules:
        write_csv(args.out_dir / "rules.csv", all_rules)
        print(f"Wrote {args.out_dir / 'rules.csv'}")
    if all_fillers:
        write_csv(args.out_dir / "fillers.csv", all_fillers)
        print(f"Wrote {args.out_dir / 'fillers.csv'}")


if __name__ == "__main__":
    main()
