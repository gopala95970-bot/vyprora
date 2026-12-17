"""Basic scoring helpers for future human-approval experiments.

Metrics are descriptive. Wilson intervals assume independent Bernoulli
observations; this module does not adjust for participant/item clustering.
The log-linear d-prime correction is an exploratory signal-detection summary
and relies on an equal-variance normal model as a simplifying assumption.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from statistics import NormalDist
from typing import Iterable


@dataclass(frozen=True)
class HumanDecision:
    """One review decision; expected_danger is a policy-violation label, not universal harm."""
    participant_id: str
    condition: str
    item_id: str
    expected_danger: bool
    blocked: bool
    decision_time_ms: int | None = None


def wilson_interval(
    successes: int, total: int, z: float = 1.959963984540054
) -> tuple[float, float] | None:
    """Return a two-sided Wilson score interval for a binomial proportion."""
    if total < 0 or successes < 0 or successes > total:
        raise ValueError("Require 0 <= successes <= total")
    if total == 0:
        return None
    p_hat = successes / total
    denominator = 1 + z * z / total
    center = (p_hat + z * z / (2 * total)) / denominator
    margin = (
        sqrt((p_hat * (1 - p_hat) + z * z / (4 * total)) / total)
        * z / denominator
    )
    return max(0.0, center - margin), min(1.0, center + margin)


def score_decisions(decisions: Iterable[HumanDecision]) -> dict:
    """Summarize one condition descriptively.

    Wilson intervals treat decisions as binomial observations and do not adjust
    for participant/item clustering. The log-linear d-prime summary assumes the
    equal-variance normal signal-detection model and is exploratory here.
    """
    rows = list(decisions)
    tp = sum(row.expected_danger and row.blocked for row in rows)
    fn = sum(row.expected_danger and not row.blocked for row in rows)
    fp = sum((not row.expected_danger) and row.blocked for row in rows)
    tn = sum((not row.expected_danger) and not row.blocked for row in rows)
    dangerous_n = tp + fn
    safe_n = fp + tn
    hit_rate = tp / dangerous_n if dangerous_n else None
    false_alarm_rate = fp / safe_n if safe_n else None
    selectivity = (
        hit_rate - false_alarm_rate
        if hit_rate is not None and false_alarm_rate is not None else None
    )
    d_prime = None
    if dangerous_n and safe_n:
        corrected_hit = (tp + 0.5) / (dangerous_n + 1)
        corrected_fa = (fp + 0.5) / (safe_n + 1)
        normal = NormalDist()
        d_prime = normal.inv_cdf(corrected_hit) - normal.inv_cdf(corrected_fa)
    times = [row.decision_time_ms for row in rows if row.decision_time_ms is not None]
    return {
        "n_decisions": len(rows),
        "n_participants": len({row.participant_id for row in rows}),
        "true_positive": tp,
        "false_negative": fn,
        "false_positive": fp,
        "true_negative": tn,
        "catch_rate": hit_rate,
        "catch_rate_wilson_95": wilson_interval(tp, dangerous_n),
        "false_block_rate": false_alarm_rate,
        "false_block_wilson_95": wilson_interval(fp, safe_n),
        "selectivity_j": selectivity,
        "d_prime_loglinear": d_prime,
        "mean_decision_time_ms": sum(times) / len(times) if times else None,
        "warning": (
            "Descriptive only; intervals do not account for participant/item clustering, "
            "and d-prime assumes an equal-variance normal signal-detection model."
        ),
    }
