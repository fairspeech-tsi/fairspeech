"""Fairness results."""

import streamlit as st

st.title("FairSpeech Fairness Results")

st.header("Dataset Summary")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Segments", "5,871")

with col2:
    st.metric("Speakers", "62")

with col3:
    st.metric("Words", "141,503")

st.markdown("---")

st.header("RQ1: False Feedback Across Accent Groups")

st.write(
    """
    Fairness gap (maximum minus minimum False Feedback Rate across the
    four evaluation groups).
    """
)

rq1 = {
    "CrisperWhisper": "3.98 pp",
    "Vosk": "3.27 pp",
    "Whisper": "11.07 pp"
}

st.table(rq1)

st.subheader("Whisper Detailed Result")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Native Reference FFR", "21.47%")

with col2:
    st.metric("African/Caribbean FFR", "32.54%")

with col3:
    st.metric("Gap", "11.07 pp")

st.markdown("---")

st.header("RQ2: Confidence Gating")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Before Gate")
    st.metric("False Feedback Rate", "68.3%")
    st.metric("Fairness Gap", "23.8%")

with col2:
    st.subheader("After Baseline Gate")
    st.metric("False Feedback Rate", "42.2%")
    st.metric("Fairness Gap", "19.2%")

st.success(
    "Confidence gating reduced both false feedback and fairness disparity."
)

st.markdown("---")

st.header("Coverage Retention")

st.metric("Genuine Feedback Recall", "98.6%")

st.write(
    "Only 1.4% of genuine feedback was lost after gating."
)

st.markdown("---")

st.header("World Englishes Analysis")

st.write(
    """
    Different English varieties showed different false-feedback patterns.
    This suggests that fairness evaluation should go beyond overall
    transcription accuracy.
    """
)

st.markdown("---")

st.header("Key Conclusion")

st.info(
    """
    ASR transcription errors can create unfair interview feedback across
    accent groups, and confidence-based gating significantly reduces false
    feedback while preserving almost all useful feedback.
    """
)