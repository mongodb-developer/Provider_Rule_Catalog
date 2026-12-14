"""Synthetic policies using a single illustrative Opera-style DSL."""

from datetime import datetime, timezone

# Each paragraph describes one numbered clause. The clause arguments vary by operator.
RULES = [
    (
        "OP-101", "Active state license", "Credentialing",
        "Verify that a provider holds an active license in the state where they practice.",
        [
            ("scope", "Apply this rule to providers delivering care in the service state.",
             {"op": "exists", "field": "service.state"}),
            ("status", "Confirm that the provider's state license is active.",
             {"op": "eq", "field": "license.status", "value": "active"}),
            ("jurisdiction", "Match the license jurisdiction to the service state.",
             {"op": "eq_field", "field": "license.state", "other": "service.state"}),
        ],
    ),
    (
        "OP-102", "Credential renewal grace period", "Credentialing",
        "Allow a short grace period after credential expiration when a returning provider has already submitted a renewal.",
        [
            ("scope", "Apply to providers returning for scheduled credential renewal.",
             {"op": "eq", "field": "provider.status", "value": "returning"}),
            ("dates", "Require an existing credential expiration date.",
             {"op": "exists", "field": "credential.expiresAt"}),
            ("application", "Require a submitted renewal application.",
             {"op": "eq", "field": "renewal.status", "value": "submitted"}),
            ("receipt", "Confirm that the renewal application was received by expiration.",
             {"op": "lte_field", "field": "renewal.receivedAt", "other": "credential.expiresAt"}),
            ("window", "Allow up to 30 calendar days after credential expiration.",
             {"op": "between", "field": "credential.daysSinceExpiry", "min": 0, "max": 30}),
            ("exception", "Exclude providers with a suspended license.",
             {"op": "neq", "field": "license.status", "value": "suspended"}),
            ("evidence", "Require a source reference for the renewal receipt.",
             {"op": "exists", "field": "renewal.receiptId"}),
            ("review", "Route applicable exceptions to credentialing review.",
             {"op": "route", "queue": "credentialing-review"}),
        ],
    ),
    (
        "OP-103", "Missing credential renewal documents", "Credentialing",
        "Route incomplete renewal packets to manual review when required supporting documents are missing.",
        [
            ("scope", "Apply to renewal cases with a submitted packet.",
             {"op": "eq", "field": "renewal.status", "value": "submitted"}),
            ("documents", "Check for missing items on the credential renewal checklist.",
             {"op": "gt", "field": "renewal.missingDocuments", "value": 0}),
            ("review", "Send incomplete packets to credentialing intake.",
             {"op": "route", "queue": "credentialing-intake"}),
        ],
    ),
    (
        "OP-104", "Renewal reminder schedule", "Credentialing",
        "Send advance notices for upcoming credential expiration and stop reminders once the renewal is submitted.",
        [
            ("scope", "Apply to active providers.",
             {"op": "eq", "field": "provider.status", "value": "active"}),
            ("window", "Send reminders 60, 30, and 15 days before expiration.",
             {"op": "in", "field": "credential.daysUntilExpiry", "values": [60, 30, 15]}),
            ("guard", "Skip reminders when the renewal has been submitted.",
             {"op": "neq", "field": "renewal.status", "value": "submitted"}),
        ],
    ),
    (
        "OP-105", "Exclusion screening", "Compliance",
        "Verify providers against exclusion lists and send possible matches for manual review before clearance.",
        [
            ("screen", "Require a completed exclusion-list screening.",
             {"op": "exists", "field": "screening.completedAt"}),
            ("match", "Flag potential matches from the screening result.",
             {"op": "eq", "field": "screening.status", "value": "possible_match"}),
            ("review", "Send the flagged match to compliance review.",
             {"op": "route", "queue": "compliance-review"}),
        ],
    ),
    (
        "OP-106", "Malpractice coverage lapse", "Compliance",
        "Flag a gap in professional liability insurance coverage and check for a replacement policy.",
        [
            ("coverage", "Require the prior policy's expiration date.",
             {"op": "exists", "field": "insurance.previousEnd"}),
            ("gap", "Check whether the new policy began after the previous policy ended.",
             {"op": "gt_field", "field": "insurance.currentStart", "other": "insurance.previousEnd"}),
            ("review", "Route the lapse to insurance verification.",
             {"op": "route", "queue": "insurance-verification"}),
        ],
    ),
    (
        "OP-107", "Directory accepting-new-patients flag", "Directory",
        "Confirm the provider's availability for new patients by practice location before publishing the directory listing.",
        [
            ("location", "Require a practice location identifier.",
             {"op": "exists", "field": "location.id"}),
            ("status", "Require an accepting-new-patients value for the location.",
             {"op": "exists", "field": "location.acceptingNewPatients"}),
            ("evidence", "Record the timestamp of the location's attestation.",
             {"op": "exists", "field": "location.attestedAt"}),
        ],
    ),
    (
        "OP-108", "Practice address verification", "Directory",
        "Verify the street address and postal code of the location where the provider sees patients.",
        [
            ("street", "Require a street address for the service location.",
             {"op": "exists", "field": "service.address.street"}),
            ("postal", "Require a postal code for the service location.",
             {"op": "exists", "field": "service.address.postalCode"}),
            ("review", "Send mismatched addresses to directory verification.",
             {"op": "route", "queue": "directory-verification"}),
        ],
    ),
]


def sample_rules():
    for row, (rule_id, title, category, description, sections) in enumerate(RULES, 2):
        paragraphs = [
            {"position": position, "section": section, "text": text}
            for position, (section, text, _) in enumerate(sections, 1)
        ]
        yield {
            "_id": f"{rule_id}:1",
            "ruleId": rule_id,
            "version": 1,
            "title": title,
            "category": category,
            "description": description,
            "effectiveFrom": datetime(2026, 1, 1, tzinfo=timezone.utc),
            "source": {"file": "synthetic_provider_rules.csv", "row": row},
            "paragraphs": paragraphs,
            "dsl": {
                "version": "demo/1",
                "clauses": [
                    {"paragraph": position, **clause}
                    for position, (_, _, clause) in enumerate(sections, 1)
                ],
            },
            "rerankText": "\n".join([title, description, *(p["text"] for p in paragraphs)]),
        }
