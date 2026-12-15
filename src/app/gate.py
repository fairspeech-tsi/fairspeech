"""Gate for the app: hide flags that are likely speech-recognition errors.

Uses B's threshold baseline (src/gate/baseline.py, proposal Appendix B): a
grammar or filler flag is shown if the ASR confidence of its words is at least
THRESHOLD, and hidden otherwise. The app uses the baseline, not the trained
LightGBM gate, because there is no saved model file and the trained gate needs
agreement between three ASR systems, while the app only runs Whisper.

The rule is copied here instead of importing src.gate, because importing that
package loads LightGBM, which fails on machines without OpenMP (see README).
"""
from __future__ import annotations

# Chosen by B's threshold sweep on the validation split (feedback_v2): the
# highest threshold that keeps at least 90% of genuine flags (confirmed against
# gate_predictions_v2.csv: threshold = 0.50, val genuine recall = 0.9997).
THRESHOLD = 0.50

GATED_TYPES = {"grammar", "filler"}


def flag_confidence(flag: dict, record: dict) -> float | None:
    """Confidence used by the gate, as in B's features (src/gate/features.py).

    The flag's own asr_confidence (lowest confidence of its words); if missing,
    the mean confidence of the answer; None if the ASR gave no confidences.
    """
    if flag.get("asr_confidence") is not None:
        return flag["asr_confidence"]
    confs = [w["confidence"] for w in record["words"] if w.get("confidence") is not None]
    return sum(confs) / len(confs) if confs else None


def apply_gate(record: dict, threshold: float = THRESHOLD) -> int:
    """Set `shown` on the record's grammar and filler flags, in place.

    A flag without any confidence stays shown: the gate only hides what it has
    evidence against. Fluency flags are never gated. Returns the number hidden.
    """
    hidden = 0
    for flag in record["feedback"]:
        if flag["type"] not in GATED_TYPES:
            continue
        conf = flag_confidence(flag, record)
        flag["shown"] = conf is None or conf >= threshold
        hidden += not flag["shown"]
    return hidden
