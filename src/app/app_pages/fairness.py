"""Fairness results page (A, FS-009): the RQ1 and RQ2 figures agreed by A and C.

The EdAcc data and the metric tables are not in the repository, so the figures
are fixed values here. Each block says which file and scope they come from.
"""
import streamlit as st

# RQ1: all feedback flags (grammar + filler), full dataset, four main groups
# (Other/Unknown left out). Source: data/processed/metrics_v2/gaps.csv and
# metrics_by_group.csv. Gap = highest minus lowest false feedback rate (FFR).
DATASET = {"Segments": "5,871", "Speakers": "62", "Words": "141,503"}

RQ1_GAPS = [
    {"Model": "Whisper", "Highest FFR": "African/Caribbean English", "Lowest FFR": "Native reference", "Gap": 0.111},
    {"Model": "CrisperWhisper", "Highest FFR": "Native reference", "Lowest FFR": "South/SE Asian L2", "Gap": 0.040},
    {"Model": "Vosk", "Highest FFR": "European L2", "Lowest FFR": "South/SE Asian L2", "Gap": 0.033},
]
RQ1_WHISPER = {"Native reference": 0.215, "African/Caribbean English": 0.325}

# RQ2: Whisper, grammar flags, test split, four main groups, gate decisions from
# B's gate_shown_map_v2.csv. Source: data/processed/rq2_metrics/. Confirmed by A.
RQ2 = {
    "ffr": (0.683, 0.422),        # no gate -> baseline gate (0.50)
    "gap": (0.238, 0.192),
    "genuine_recall": 0.986,
}


def pct(x: float) -> str:
    """0.683 -> '68.3%'."""
    return f"{x * 100:.1f}%"


def pp(x: float) -> str:
    """A gap of 0.111 -> '11.1 pp' (percentage points)."""
    return f"{x * 100:.1f} pp"


st.title("Fairness results")

st.subheader("Dataset")
for col, (label, value) in zip(st.columns(len(DATASET)), DATASET.items()):
    col.metric(label, value)
st.caption("Gold dataset v2: four main accent groups, plus Other/Unknown (reported, not in the gap).")

st.divider()
st.subheader("RQ1: false feedback across accent groups")
st.caption(
    "All feedback flags (grammar and fillers), full dataset. False feedback rate (FFR) = "
    "false / (false + genuine). Gap = highest minus lowest FFR across the four main groups."
)
st.dataframe(
    [{**row, "Gap": pp(row["Gap"])} for row in RQ1_GAPS],
    hide_index=True,
    width="stretch",
)

st.markdown("**Whisper in detail**")
low, high, gap = st.columns(3)
low.metric("Native reference FFR", pct(RQ1_WHISPER["Native reference"]))
high.metric("African/Caribbean English FFR", pct(RQ1_WHISPER["African/Caribbean English"]))
gap.metric("Gap", pp(RQ1_GAPS[0]["Gap"]))

st.divider()
st.subheader("RQ2: confidence gate")
st.caption(
    "Whisper, grammar flags, test split. Baseline gate: flags with confidence below 0.50 are "
    "hidden, as in the Practice page. The trained gates are not used in the app."
)
(ffr_before, ffr_after), (gap_before, gap_after) = RQ2["ffr"], RQ2["gap"]
ffr_col, gap_col, recall_col = st.columns(3)
ffr_col.metric("False feedback rate", pct(ffr_after), f"{(ffr_after - ffr_before) * 100:.1f} pp from {pct(ffr_before)}",
               delta_color="inverse")
gap_col.metric("Fairness gap", pp(gap_after), f"{(gap_after - gap_before) * 100:.1f} pp from {pp(gap_before)}",
               delta_color="inverse")
recall_col.metric("Genuine flags still shown", pct(RQ2["genuine_recall"]), "target ≥ 90%", delta_color="off")

st.divider()
st.subheader("World Englishes")
st.write(
    "Different English varieties showed different false-feedback patterns. This suggests that "
    "fairness evaluation should look beyond overall transcription accuracy (see notebook 09)."
)

st.subheader("Summary")
st.info(
    "In this pipeline, ASR errors produced more false feedback for some accent groups than for "
    "others. The 0.50 confidence gate lowered both the false feedback rate and the gap while "
    "keeping almost all genuine feedback. The test set is small, so the results should be confirmed on more speakers."
)
