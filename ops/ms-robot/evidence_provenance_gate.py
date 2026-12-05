"""AAX-82 evidence-linked insights provenance boundary.

This module does not enable client insight routes, does not persist insights,
and does not replace the TypeScript evidence-insights store. It only classifies
whether an insight draft may be treated as review-ready.
"""
from __future__ import annotations

ALLOWED_KINDS = frozenset({"observation", "anomaly", "hypothesis", "recommendation"})
ALLOWED_PROVENANCE = frozenset({"first_party", "third_party_estimate", "mixed_blocked"})
MAX_MODE_LENGTH = 32
MAX_IDENTITY_LENGTH = 128


class EvidenceProvenanceRefused(RuntimeError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def classify_evidence_insight(draft, mode="inspect"):
    if not isinstance(draft, dict):
        raise EvidenceProvenanceRefused("evidence_invalid")
    if not isinstance(mode, str):
        raise EvidenceProvenanceRefused("evidence_mode_unknown")
    if len(mode) > MAX_MODE_LENGTH:
        raise EvidenceProvenanceRefused("evidence_mode_unknown")
    raw_mode = mode
    # Reject control/DEL/non-ASCII in the raw mode before any strip so trailing
    # controls that strip() would remove cannot smuggle a valid inspect mode.
    if any(ord(char) < 32 or ord(char) == 127 or ord(char) > 127 for char in raw_mode):
        raise EvidenceProvenanceRefused("evidence_mode_unknown")
    requested = raw_mode.strip().lower()
    # Fail closed on any non-ASCII after normalisation so confusables and format characters
    # cannot be accepted even if a future exact-match check is loosened.
    if any(ord(char) > 127 for char in requested):
        raise EvidenceProvenanceRefused("evidence_mode_unknown")
    if requested in {"enable", "publish", "serve", "approve"}:
        raise EvidenceProvenanceRefused("evidence_route_disabled")
    if requested != "inspect":
        raise EvidenceProvenanceRefused("evidence_mode_unknown")
    raw_project = draft.get("projectId")
    if not isinstance(raw_project, str):
        raise EvidenceProvenanceRefused("evidence_project_unbound")
    if len(raw_project) > MAX_IDENTITY_LENGTH:
        raise EvidenceProvenanceRefused("evidence_project_unbound")
    if any(ord(c) < 32 or ord(c) == 127 or ord(c) > 127 for c in raw_project):
        raise EvidenceProvenanceRefused("evidence_project_unbound")
    project_id = raw_project.strip()
    if any(ord(c) < 32 or ord(c) == 127 or ord(c) > 127 for c in project_id) or not project_id:
        raise EvidenceProvenanceRefused("evidence_project_unbound")
    raw_kind = draft.get("type")
    if not isinstance(raw_kind, str):
        raise EvidenceProvenanceRefused("evidence_kind_unknown")
    # Reject control/DEL/non-ASCII in the raw kind before any strip so trailing
    # controls that strip() would remove cannot smuggle a valid kind.
    if any(ord(char) < 32 or ord(char) == 127 or ord(char) > 127 for char in raw_kind):
        raise EvidenceProvenanceRefused("evidence_kind_unknown")
    kind = raw_kind.strip().lower()
    # Fail closed on any non-ASCII after normalisation so confusables cannot bypass the allow-list.
    if any(ord(char) > 127 for char in kind) or not kind:
        raise EvidenceProvenanceRefused("evidence_kind_unknown")
    if kind not in ALLOWED_KINDS:
        raise EvidenceProvenanceRefused("evidence_kind_unknown")
    raw_provenance = draft.get("provenance")
    if not isinstance(raw_provenance, str):
        raise EvidenceProvenanceRefused("evidence_provenance_missing")
    # Reject control/DEL/non-ASCII in the raw provenance before any strip so trailing
    # controls that strip() would remove cannot smuggle a valid provenance.
    if any(ord(char) < 32 or ord(char) == 127 or ord(char) > 127 for char in raw_provenance):
        raise EvidenceProvenanceRefused("evidence_provenance_missing")
    provenance = raw_provenance.strip().lower()
    # Fail closed on any non-ASCII after normalisation so confusables cannot bypass the allow-list.
    if any(ord(char) > 127 for char in provenance) or not provenance:
        raise EvidenceProvenanceRefused("evidence_provenance_missing")
    if provenance not in ALLOWED_PROVENANCE:
        raise EvidenceProvenanceRefused("evidence_provenance_missing")
    refs = draft.get("evidenceRefs")
    if not isinstance(refs, list) or not refs:
        raise EvidenceProvenanceRefused("evidence_refs_missing")
    for ref in refs:
        if not isinstance(ref, dict):
            raise EvidenceProvenanceRefused("evidence_ref_invalid")
        raw_provider = ref.get("provider")
        if not isinstance(raw_provider, str):
            raise EvidenceProvenanceRefused("evidence_provider_unknown")
        # Reject control/DEL/non-ASCII in the raw provider before any strip so trailing
        # controls that strip() would remove cannot smuggle a valid provider.
        if any(ord(char) < 32 or ord(char) == 127 or ord(char) > 127 for char in raw_provider):
            raise EvidenceProvenanceRefused("evidence_provider_unknown")
        provider = raw_provider.strip().lower()
        if any(ord(char) > 127 for char in provider) or not provider:
            raise EvidenceProvenanceRefused("evidence_provider_unknown")
        if provider not in {"gsc", "ga4", "mangools", "other"}:
            raise EvidenceProvenanceRefused("evidence_provider_unknown")
    # Fail closed if a draft attempts to self-promote readiness or client visibility.
    if draft.get("reviewReady") is True or draft.get("clientVisible") is True:
        raise EvidenceProvenanceRefused("evidence_self_promotion_refused")
    return {
        "reviewReady": False,
        "clientVisible": False,
        "action": "none",
        "kind": kind,
        "provenance": provenance,
    }
