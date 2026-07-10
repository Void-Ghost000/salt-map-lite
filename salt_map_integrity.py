from __future__ import annotations

from collections import Counter
from copy import deepcopy
from typing import Any

from salt_map_hashing import sha256_json


INTEGRITY_SCHEMA_VERSION = "salt-map-integrity-v1"
EVENT_SCHEMA_VERSION = "salt-map-integrity-event-v1"
GENESIS_HASH = "integrity:genesis:v1"

VALID_MODES = {
    "off",
    "warn",
    "enforce",
}

EXPECTED_SEQUENCE = (
    "profile_loaded",
    "input_loaded",
    "findings_built",
    "groups_built",
    "evidence_validated",
)


class IntegrityError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"{code}: {message}")


def resolve_integrity_mode(
    profile: dict[str, Any],
    override: str | None = None,
) -> str:
    mode = (
        override
        if override is not None
        else profile.get("integrity", {}).get("mode", "off")
    )

    if mode not in VALID_MODES:
        raise IntegrityError(
            "INTEGRITY_MODE_INVALID",
            (
                f"Expected one of {sorted(VALID_MODES)}, "
                f"actual={mode!r}."
            ),
        )

    return str(mode)


def _event_payloads(
    tree: dict[str, Any],
) -> list[tuple[str, dict[str, Any]]]:
    finding_ids = sorted(
        str(finding["finding_id"])
        for finding in tree["findings"]
    )

    group_ids = sorted(
        str(group["group_id"])
        for group in tree["groups"]
    )

    memberships = sorted(
        (
            str(finding["finding_id"]),
            str(finding["group_id"]),
        )
        for finding in tree["findings"]
    )

    return [
        (
            "profile_loaded",
            {
                "profile_hash": tree["profile_hash"],
                "profile_name": tree["profile"]["name"],
                "profile_namespace": tree["profile"]["namespace"],
                "profile_version": tree["profile"]["version"],
            },
        ),
        (
            "input_loaded",
            {
                "input_file_hash": tree["input_file_hash"],
                "row_count": tree["row_count"],
                "column_count": tree["column_count"],
                "encoding": tree["encoding"],
                "delimiter": tree["delimiter"],
            },
        ),
        (
            "findings_built",
            {
                "detector_version": tree["detector_version"],
                "finding_count": tree["finding_count"],
                "finding_ids": finding_ids,
            },
        ),
        (
            "groups_built",
            {
                "group_count": tree["group_count"],
                "group_ids": group_ids,
            },
        ),
        (
            "evidence_validated",
            {
                "tree_schema_version": tree["schema_version"],
                "finding_count": tree["finding_count"],
                "group_count": tree["group_count"],
                "memberships": memberships,
            },
        ),
    ]


def _event_hash(
    index: int,
    event_type: str,
    payload_hash: str,
    previous_event_hash: str,
) -> str:
    return sha256_json(
        {
            "schema_version": EVENT_SCHEMA_VERSION,
            "index": index,
            "event_type": event_type,
            "payload_hash": payload_hash,
            "previous_event_hash": previous_event_hash,
        },
        "integrity-event",
    )


def build_manifest(
    tree: dict[str, Any],
) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    previous_event_hash = GENESIS_HASH

    for index, (event_type, payload) in enumerate(
        _event_payloads(tree),
        start=1,
    ):
        payload_hash = sha256_json(
            payload,
            "integrity-payload",
        )

        event_hash = _event_hash(
            index,
            event_type,
            payload_hash,
            previous_event_hash,
        )

        events.append(
            {
                "index": index,
                "event_type": event_type,
                "payload": deepcopy(payload),
                "payload_hash": payload_hash,
                "previous_event_hash": previous_event_hash,
                "event_hash": event_hash,
            }
        )

        previous_event_hash = event_hash

    return {
        "schema_version": INTEGRITY_SCHEMA_VERSION,
        "expected_sequence": list(EXPECTED_SEQUENCE),
        "expected_event_count": len(EXPECTED_SEQUENCE),
        "events": events,
        "chain_head": previous_event_hash,
    }


def _violation(
    code: str,
    message: str,
    event_index: int | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "code": code,
        "message": message,
    }

    if event_index is not None:
        result["event_index"] = event_index

    return result


def audit_manifest(
    manifest: object,
) -> dict[str, Any]:
    violations: list[dict[str, Any]] = []

    if not isinstance(manifest, dict):
        return {
            "status": "fail",
            "expected_sequence": list(EXPECTED_SEQUENCE),
            "observed_sequence": [],
            "expected_event_count": len(EXPECTED_SEQUENCE),
            "observed_event_count": 0,
            "recomputed_chain_head": GENESIS_HASH,
            "declared_chain_head": None,
            "violations": [
                _violation(
                    "INTEGRITY_MANIFEST_INVALID",
                    "Manifest must be a JSON object.",
                )
            ],
        }

    declared_expected = manifest.get("expected_sequence")

    if declared_expected != list(EXPECTED_SEQUENCE):
        violations.append(
            _violation(
                "INTEGRITY_EXPECTED_SEQUENCE_TAMPERED",
                "Manifest expected_sequence differs from the tool contract.",
            )
        )

    declared_expected_count = manifest.get(
        "expected_event_count"
    )

    if declared_expected_count != len(EXPECTED_SEQUENCE):
        violations.append(
            _violation(
                "INTEGRITY_EXPECTED_COUNT_TAMPERED",
                (
                    "Manifest expected_event_count "
                    "differs from the tool contract."
                ),
            )
        )

    events = manifest.get("events")

    if not isinstance(events, list):
        events = []
        violations.append(
            _violation(
                "INTEGRITY_EVENTS_INVALID",
                "Manifest events must be a list.",
            )
        )

    observed_sequence = [
        str(event.get("event_type", ""))
        if isinstance(event, dict)
        else ""
        for event in events
    ]

    if len(events) != len(EXPECTED_SEQUENCE):
        violations.append(
            _violation(
                "INTEGRITY_EVENT_COUNT_MISMATCH",
                (
                    f"Expected {len(EXPECTED_SEQUENCE)} events, "
                    f"observed {len(events)}."
                ),
            )
        )

    observed_counts = Counter(observed_sequence)

    missing = [
        event_type
        for event_type in EXPECTED_SEQUENCE
        if observed_counts[event_type] == 0
    ]

    duplicates = sorted(
        event_type
        for event_type, count in observed_counts.items()
        if event_type and count > 1
    )

    unexpected = sorted(
        event_type
        for event_type in observed_counts
        if event_type
        and event_type not in EXPECTED_SEQUENCE
    )

    if missing:
        violations.append(
            _violation(
                "INTEGRITY_EVENT_MISSING",
                f"Missing events: {missing}",
            )
        )

    if duplicates:
        violations.append(
            _violation(
                "INTEGRITY_EVENT_DUPLICATE",
                f"Duplicate events: {duplicates}",
            )
        )

    if unexpected:
        violations.append(
            _violation(
                "INTEGRITY_EVENT_UNEXPECTED",
                f"Unexpected events: {unexpected}",
            )
        )

    if observed_sequence != list(EXPECTED_SEQUENCE):
        violations.append(
            _violation(
                "INTEGRITY_EVENT_OUT_OF_ORDER",
                (
                    "Observed event order does not exactly match "
                    "the expected sequence."
                ),
            )
        )

    previous_event_hash = GENESIS_HASH

    for position, event in enumerate(
        events,
        start=1,
    ):
        if not isinstance(event, dict):
            violations.append(
                _violation(
                    "INTEGRITY_EVENT_INVALID",
                    "Event must be a JSON object.",
                    position,
                )
            )
            continue

        declared_index = event.get("index")
        event_type = str(event.get("event_type", ""))
        payload = event.get("payload")

        if declared_index != position:
            violations.append(
                _violation(
                    "INTEGRITY_EVENT_INDEX_MISMATCH",
                    (
                        f"Expected index {position}, "
                        f"declared {declared_index!r}."
                    ),
                    position,
                )
            )

        declared_previous = event.get(
            "previous_event_hash"
        )

        if declared_previous != previous_event_hash:
            violations.append(
                _violation(
                    "INTEGRITY_PREVIOUS_HASH_MISMATCH",
                    (
                        "Declared previous_event_hash does not "
                        "match the recomputed chain."
                    ),
                    position,
                )
            )

        recomputed_payload_hash = sha256_json(
            payload,
            "integrity-payload",
        )

        if event.get("payload_hash") != recomputed_payload_hash:
            violations.append(
                _violation(
                    "INTEGRITY_PAYLOAD_HASH_MISMATCH",
                    "Payload hash does not match event payload.",
                    position,
                )
            )

        recomputed_event_hash = _event_hash(
            position,
            event_type,
            recomputed_payload_hash,
            previous_event_hash,
        )

        if event.get("event_hash") != recomputed_event_hash:
            violations.append(
                _violation(
                    "INTEGRITY_EVENT_HASH_MISMATCH",
                    "Event hash does not match recomputed event data.",
                    position,
                )
            )

        previous_event_hash = recomputed_event_hash

    declared_chain_head = manifest.get("chain_head")

    if declared_chain_head != previous_event_hash:
        violations.append(
            _violation(
                "INTEGRITY_CHAIN_HEAD_MISMATCH",
                "Manifest chain_head does not match the recomputed chain.",
            )
        )

    return {
        "status": "pass" if not violations else "fail",
        "expected_sequence": list(EXPECTED_SEQUENCE),
        "observed_sequence": observed_sequence,
        "expected_event_count": len(EXPECTED_SEQUENCE),
        "observed_event_count": len(events),
        "recomputed_chain_head": previous_event_hash,
        "declared_chain_head": declared_chain_head,
        "violations": violations,
    }


def build_integrity_bundle(
    tree: dict[str, Any],
    mode: str,
) -> dict[str, Any]:
    if mode not in VALID_MODES:
        raise IntegrityError(
            "INTEGRITY_MODE_INVALID",
            f"Unsupported mode: {mode!r}.",
        )

    claim_boundary = {
        "proves": (
            "Declared manifest order, expected event-set completeness, "
            "payload integrity, and hash-chain consistency for the "
            "generated local bundle."
        ),
        "does_not_prove": (
            "The actual runtime execution path, semantic correctness, "
            "original user intent, causality, or that an AI-generated "
            "hash is authoritative."
        ),
    }

    if mode == "off":
        return {
            "schema_version": INTEGRITY_SCHEMA_VERSION,
            "mode": "off",
            "status": "off",
            "chain_head": None,
            "manifest": None,
            "audit": {
                "status": "off",
                "violations": [],
            },
            "claim_boundary": claim_boundary,
        }

    manifest = build_manifest(tree)
    audit = audit_manifest(manifest)

    return {
        "schema_version": INTEGRITY_SCHEMA_VERSION,
        "mode": mode,
        "status": audit["status"],
        "chain_head": audit["recomputed_chain_head"],
        "manifest": manifest,
        "audit": audit,
        "claim_boundary": claim_boundary,
    }


def integrity_exit_code(
    mode: str,
    status: str,
) -> int:
    outcomes = {
        ("off", "off"): 0,
        ("warn", "pass"): 0,
        ("warn", "fail"): 1,
        ("enforce", "pass"): 0,
        ("enforce", "fail"): 2,
    }

    key = (mode, status)

    if key not in outcomes:
        raise IntegrityError(
            "INTEGRITY_OUTCOME_INVALID",
            (
                "Unsupported mode/status combination: "
                f"{mode!r}/{status!r}."
            ),
        )

    return outcomes[key]


def should_write_formal_outputs(
    mode: str,
    status: str,
) -> bool:
    return not (
        mode == "enforce"
        and status == "fail"
    )


def integrity_diagnostic_payload(
    tree: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema_version": "salt-map-integrity-diagnostic-v1",
        "input_file": tree.get("input_file"),
        "input_file_hash": tree.get("input_file_hash"),
        "profile": tree.get("profile"),
        "profile_hash": tree.get("profile_hash"),
        "detector_version": tree.get("detector_version"),
        "finding_count": tree.get("finding_count"),
        "group_count": tree.get("group_count"),
        "integrity": deepcopy(tree.get("integrity")),
        "claim_boundary": tree.get("claim_boundary"),
    }


def render_integrity_diagnostic_markdown(
    tree: dict[str, Any],
) -> str:
    bundle = tree["integrity"]
    audit = bundle["audit"]

    violation_lines = []

    for violation in audit.get("violations", []):
        index_text = (
            f" event={violation['event_index']};"
            if "event_index" in violation
            else ""
        )

        violation_lines.append(
            (
                f"- `{violation['code']}`;"
                f"{index_text} {violation['message']}"
            )
        )

    if not violation_lines:
        violation_lines.append("- None.")

    violations = "\n".join(violation_lines)

    return f"""# SALT-MAP Lite Integrity Diagnostic

## Result

- Mode: `{bundle['mode']}`
- Status: `{bundle['status']}`
- Input file: `{tree['input_file']}`
- Input hash: `{tree['input_file_hash']}`
- Profile hash: `{tree['profile_hash']}`
- Chain head: `{bundle.get('chain_head') or 'N/A'}`

## Violations

{violations}

## Claim Boundary

This gate checks declared manifest sequence, completeness, payload hashes, event hashes, and chain consistency.

It does not prove semantic correctness, causality, original user intent, or that an AI-generated hash is authoritative.
"""
