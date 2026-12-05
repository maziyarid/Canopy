"""AAX-82 execution boundary. Recommendations stay proposal-only.

This module does not publish, mutate a site, write to a provider, or create
an Agiflow task. It only classifies whether an insight may be shown as a
proposal. PR #24 already owns the TypeScript journal contract; this gate is
the promotion-readiness proof that execute/publish modes stay refused.
"""
from __future__ import annotations

REFUSED_MODES = frozenset({"execute", "publish", "apply", "mutate", "delete"})
MAX_MODE_LENGTH = 32
MAX_FIELD_LENGTH = 256


class RecommendationExecutionRefused(RuntimeError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _reject_raw_controls(value: str, code: str) -> None:
    """Reject control/DEL/non-ASCII in the raw value before any strip/lower.
    Trailing controls that strip() would remove cannot smuggle a valid value.
    """
    if not isinstance(value, str):
        raise RecommendationExecutionRefused(code)
    if len(value) > MAX_FIELD_LENGTH:
        raise RecommendationExecutionRefused(code)
    if any(ord(char) < 32 or ord(char) == 127 or ord(char) > 127 for char in value):
        raise RecommendationExecutionRefused(code)


def classify_recommendation(insight, mode="propose"):
    if not isinstance(insight, dict):
        raise RecommendationExecutionRefused("recommendation_insight_invalid")
    raw_mode = mode if isinstance(mode, str) else ""
    _reject_raw_controls(raw_mode, "recommendation_mode_unknown")
    requested = raw_mode.strip().lower()
    if any(ord(char) > 127 for char in requested):
        raise RecommendationExecutionRefused("recommendation_mode_unknown")
    if requested in REFUSED_MODES:
        raise RecommendationExecutionRefused("recommendation_execution_disabled")
    if requested != "propose":
        raise RecommendationExecutionRefused("recommendation_mode_unknown")

    raw_disposition = str(insight.get("recommendationDisposition") or "")
    _reject_raw_controls(raw_disposition, "recommendation_not_proposal_only")
    disposition = raw_disposition.strip()
    if any(ord(char) > 127 for char in disposition):
        raise RecommendationExecutionRefused("recommendation_not_proposal_only")

    raw_action = str(insight.get("recommendedAction") or "")
    _reject_raw_controls(raw_action, "recommendation_action_missing")
    action = raw_action.strip()
    if any(ord(char) > 127 for char in action):
        raise RecommendationExecutionRefused("recommendation_action_missing")

    evidence = insight.get("evidenceRefs")
    if disposition != "proposal_only":
        raise RecommendationExecutionRefused("recommendation_not_proposal_only")
    if not action:
        raise RecommendationExecutionRefused("recommendation_action_missing")
    if not isinstance(evidence, list) or not evidence:
        raise RecommendationExecutionRefused("recommendation_evidence_missing")
    return {
        "recommendationDisposition": "proposal_only",
        "executed": False,
        "publisherInvoked": False,
        "action": "none",
    }
