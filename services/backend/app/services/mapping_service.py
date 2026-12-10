"""Structured field mapping: visible field wording → semantic key → approved value."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.models.enums import (
    APPROVED_FACT_STATUSES,
    FactStatus,
    ProposalSource,
    ProposalStatus,
)
from app.schemas.common import PageContext, PageField
from app.schemas.forms import FieldProposal, MappingCounts, MissingField, PageSummary
from app.services import i18n
from app.services.mapping_rules import match_field, validate_value

UNFILLABLE_TYPES = {"file", "password"}
CHECKBOX_KEYWORDS = ("declar", "consent", "agree", "undertak", "certif", "confirm", "ಒಪ್ಪಿಗೆ", "सहमति", "घोषण")


@dataclass
class MappingResult:
    proposals: list[FieldProposal] = field(default_factory=list)
    missing: list[MissingField] = field(default_factory=list)
    counts: MappingCounts = field(default_factory=MappingCounts)
    page: PageSummary = field(default_factory=PageSummary)
    warnings: list[str] = field(default_factory=list)

    @property
    def has_proposals(self) -> bool:
        return any(item.status == ProposalStatus.PROPOSED.value for item in self.proposals)


def _split_camel(text: str) -> str:
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text or "")


def field_text(field: PageField) -> str:
    parts = [
        field.label,
        field.aria_label or "",
        field.placeholder or "",
        _split_camel(field.name or ""),
        _split_camel(field.id or ""),
    ]
    return " | ".join(part for part in parts if part)


def _approved_fact_lookup(facts: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for fact in facts:
        grouped.setdefault(fact["field_key"], []).append(fact)
    for key, items in grouped.items():
        items.sort(
            key=lambda item: (
                item["status"] in APPROVED_FACT_STATUSES,
                item.get("last_confirmed_at") or item.get("updated_at") or "",
            ),
            reverse=True,
        )
    return grouped


def _all_facts_for(owner_facts: dict[str, list[dict]], key: str) -> list[dict]:
    return owner_facts.get(key, [])


def analyze_page(
    page: PageContext,
    facts: list[dict],
    language: str,
    *,
    approved_statuses: set[str] | None = None,
) -> MappingResult:
    approved_statuses = approved_statuses or APPROVED_FACT_STATUSES
    grouped = _approved_fact_lookup(facts)
    result = MappingResult(
        page=PageSummary(
            url=page.url or None,
            title=page.title or None,
            field_count=len(page.fields),
            form_found=bool(page.fields),
        )
    )

    seen_keys: dict[str, int] = {}

    for index, field in enumerate(page.fields):
        label = field.display_label[:160]
        if field.visible is False:
            continue
        text = field_text(field)
        field_type = field.type if field.type else "unknown"

        # Unfillable controls -------------------------------------------------
        if field_type in UNFILLABLE_TYPES:
            result.proposals.append(
                FieldProposal(
                    field_id=field.field_id,
                    label=label,
                    field_type=field_type,
                    proposed_value=None,
                    source=ProposalSource.UNKNOWN.value,
                    status=ProposalStatus.UNSUPPORTED.value,
                    requires_confirmation=True,
                    explanation="I cannot fill this kind of field. Please use it yourself.",
                )
            )
            continue

        blocked = match_field(text)[1]
        if blocked:
            key = blocked[0][0]
            if key == "captcha":
                explanation = "This is a verification code. Please enter it yourself."
            elif key == "application_number":
                explanation = "This looks like a reference number from the office, not your personal information."
            else:
                explanation = i18n.t("declaration_blocked", language)
            result.proposals.append(
                FieldProposal(
                    field_id=field.field_id,
                    label=label,
                    field_type=field_type,
                    proposed_value=None,
                    source=ProposalSource.UNKNOWN.value,
                    status=ProposalStatus.BLOCKED.value,
                    requires_confirmation=True,
                    explanation=explanation,
                )
            )
            continue

        if field_type == "checkbox" and any(word in text.lower() for word in CHECKBOX_KEYWORDS):
            result.proposals.append(
                FieldProposal(
                    field_id=field.field_id,
                    label=label,
                    field_type=field_type,
                    proposed_value=None,
                    source=ProposalSource.UNKNOWN.value,
                    status=ProposalStatus.BLOCKED.value,
                    requires_confirmation=True,
                    explanation=i18n.t("declaration_blocked", language),
                )
            )
            continue

        matches, _ = match_field(text)
        if not matches:
            result.proposals.append(
                FieldProposal(
                    field_id=field.field_id,
                    label=label,
                    field_type=field_type,
                    proposed_value=None,
                    source=ProposalSource.UNKNOWN.value,
                    status=ProposalStatus.UNSUPPORTED.value,
                    requires_confirmation=True,
                    explanation="I do not have saved information that matches this field. Please fill it yourself or add it to your information.",
                )
            )
            continue

        key, weight, _pattern = matches[0]
        ambiguous = len(matches) > 1 and matches[1][1] == weight and matches[1][0] != key

        if field.current_value:
            result.proposals.append(
                FieldProposal(
                    field_id=field.field_id,
                    label=label,
                    field_type=field_type,
                    proposed_value=None,
                    source=ProposalSource.UNKNOWN.value,
                    status=ProposalStatus.EXISTING_VALUE.value,
                    requires_confirmation=False,
                    explanation="This field already has a value. I left it unchanged.",
                    matched_key=key,
                )
            )
            result.counts.existing += 1
            continue

        if ambiguous:
            result.proposals.append(
                FieldProposal(
                    field_id=field.field_id,
                    label=label,
                    field_type=field_type,
                    proposed_value=None,
                    source=ProposalSource.UNKNOWN.value,
                    status=ProposalStatus.UNCERTAIN.value,
                    requires_confirmation=True,
                    explanation="I am not sure which information this field wants. Please check it yourself.",
                    matched_key=key,
                )
            )
            result.counts.uncertain += 1
            continue

        if field_type == "checkbox":
            result.proposals.append(
                FieldProposal(
                    field_id=field.field_id,
                    label=label,
                    field_type=field_type,
                    proposed_value=None,
                    source=ProposalSource.UNKNOWN.value,
                    status=ProposalStatus.BLOCKED.value,
                    requires_confirmation=True,
                    explanation="Tick boxes are left for you to decide.",
                    matched_key=key,
                )
            )
            continue

        candidates = _all_facts_for(grouped, key)
        approved = [fact for fact in candidates if fact["status"] in approved_statuses]
        unconfirmed = [fact for fact in candidates if fact["status"] not in approved_statuses]

        if not approved:
            if unconfirmed:
                explanation = i18n.t("unverified_fact", language, field=i18n.field_label(key, language))
                result.proposals.append(
                    FieldProposal(
                        field_id=field.field_id,
                        label=label,
                        field_type=field_type,
                        proposed_value=None,
                        source=ProposalSource.UNKNOWN.value,
                        status=ProposalStatus.UNCERTAIN.value,
                        requires_confirmation=True,
                        explanation=explanation,
                        matched_key=key,
                    )
                )
                result.counts.uncertain += 1
            else:
                question = i18n.t("missing_question", language, field=i18n.field_label(key, language))
                result.proposals.append(
                    FieldProposal(
                        field_id=field.field_id,
                        label=label,
                        field_type=field_type,
                        proposed_value=None,
                        source=ProposalSource.UNKNOWN.value,
                        status=ProposalStatus.MISSING.value,
                        requires_confirmation=True,
                        explanation=question,
                        matched_key=key,
                    )
                )
                result.missing.append(MissingField(field_id=field.field_id, label=label, question=question))
                result.counts.missing += 1
            continue

        fact = approved[0]
        ok, transformed, reason = validate_value(key, field_type, fact["value"], field.options)
        sensitive = bool(fact.get("sensitive")) or key in {
            "full_name", "date_of_birth", "address", "phone", "email", "annual_income",
            "aadhaar_last4", "aadhaar_number", "bank_account_number", "ration_card_number",
        }
        if not ok:
            result.proposals.append(
                FieldProposal(
                    field_id=field.field_id,
                    label=label,
                    field_type=field_type,
                    proposed_value=None,
                    source=ProposalSource.CONFIRMED_PROFILE.value,
                    status=ProposalStatus.UNCERTAIN.value,
                    requires_confirmation=True,
                    explanation=f"I could not use your saved {i18n.field_label(key, language)}: {reason}",
                    matched_key=key,
                    options=field.options,
                )
            )
            result.counts.uncertain += 1
            continue

        result.proposals.append(
            FieldProposal(
                field_id=field.field_id,
                label=label,
                field_type=field_type,
                proposed_value=transformed,
                source=ProposalSource.CONFIRMED_PROFILE.value,
                status=ProposalStatus.PROPOSED.value,
                requires_confirmation=True if sensitive else True,
                explanation=None,
                matched_key=key,
                options=field.options,
            )
        )
        result.counts.proposed += 1
        seen_keys[key] = seen_keys.get(key, 0) + 1

    # A duplicate mapping is not an error (e.g. address repeated), but a missing
    # value block for the same field should not be duplicated in the question list.
    unique_missing: list[MissingField] = []
    seen_field_ids: set[str] = set()
    for item in result.missing:
        if item.field_id not in seen_field_ids:
            unique_missing.append(item)
            seen_field_ids.add(item.field_id)
    result.missing = unique_missing
    return result


def summarize_mode(facts: list[dict]) -> dict[str, int]:
    counts = {status.value: 0 for status in FactStatus}
    for fact in facts:
        counts[fact["status"]] = counts.get(fact["status"], 0) + 1
    return counts
