from __future__ import annotations

import json
import re
import unicodedata
from copy import deepcopy
from pathlib import Path
from typing import Any

from salt_map_hashing import normalize_token, sha256_json


PROFILE_SCHEMA_VERSION = "salt-map-profile-v0.2"

SUPPORTED_SEMANTIC_TYPES = {
    "identifier",
    "numeric",
    "date",
    "category",
    "free_text",
    "unknown",
}

IDENTIFIER_HINTS = {
    "id",
    "key",
    "code",
    "sku",
    "account",
    "employee",
    "invoice",
    "serial",
    "zip",
    "postal",
    "phone",
    "uuid",
    "guid",
}

DATE_HINTS = {
    "date",
    "time",
    "datetime",
    "timestamp",
    "created",
    "updated",
    "dob",
    "birthday",
}

INTEGRITY_MODES = {"off", "warn", "enforce"}

ROOT = Path(__file__).resolve().parent
DEFAULT_PROFILE_PATH = ROOT / "profiles" / "default.json"


class ProfileError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"{code}: {message}")


def _require_mapping(value: object, location: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ProfileError(
            "PROFILE_SCHEMA_INVALID",
            f"{location} must be a JSON object.",
        )
    return value


def validate_profile(profile: dict[str, Any]) -> None:
    allowed_top_level = {
        "schema_version",
        "profile",
        "semantic_defaults",
        "columns",
        "integrity",
    }

    missing = allowed_top_level - set(profile)
    if missing:
        raise ProfileError(
            "PROFILE_SCHEMA_INVALID",
            f"Missing top-level keys: {sorted(missing)}",
        )

    unknown = set(profile) - allowed_top_level
    if unknown:
        raise ProfileError(
            "PROFILE_SCHEMA_INVALID",
            f"Unsupported top-level keys: {sorted(unknown)}",
        )

    if profile["schema_version"] != PROFILE_SCHEMA_VERSION:
        raise ProfileError(
            "PROFILE_SCHEMA_INVALID",
            f"Expected schema_version={PROFILE_SCHEMA_VERSION!r}, "
            f"actual={profile['schema_version']!r}.",
        )

    metadata = _require_mapping(profile["profile"], "profile")
    required_metadata = {
        "name",
        "namespace",
        "domain",
        "region",
        "use_case",
        "version",
    }

    missing_metadata = required_metadata - set(metadata)
    if missing_metadata:
        raise ProfileError(
            "PROFILE_SCHEMA_INVALID",
            f"Missing profile metadata: {sorted(missing_metadata)}",
        )

    defaults = _require_mapping(
        profile["semantic_defaults"],
        "semantic_defaults",
    )

    missing_defaults = SUPPORTED_SEMANTIC_TYPES - set(defaults)
    if missing_defaults:
        raise ProfileError(
            "PROFILE_SCHEMA_INVALID",
            f"Missing semantic defaults: {sorted(missing_defaults)}",
        )

    for semantic_type, normalization in defaults.items():
        if semantic_type not in SUPPORTED_SEMANTIC_TYPES:
            raise ProfileError(
                "UNSUPPORTED_SEMANTIC_TYPE",
                f"Unsupported semantic default: {semantic_type!r}.",
            )

        _require_mapping(
            normalization,
            f"semantic_defaults.{semantic_type}",
        )

    columns = _require_mapping(profile["columns"], "columns")

    for column_name, override in columns.items():
        override = _require_mapping(
            override,
            f"columns.{column_name}",
        )

        semantic_type = override.get("semantic_type")
        if semantic_type not in SUPPORTED_SEMANTIC_TYPES:
            raise ProfileError(
                "UNSUPPORTED_SEMANTIC_TYPE",
                f"Column {column_name!r} uses unsupported semantic_type "
                f"{semantic_type!r}.",
            )

        if "normalization" in override:
            _require_mapping(
                override["normalization"],
                f"columns.{column_name}.normalization",
            )

        if "severity_overrides" in override:
            _require_mapping(
                override["severity_overrides"],
                f"columns.{column_name}.severity_overrides",
            )

    integrity = _require_mapping(profile["integrity"], "integrity")
    mode = integrity.get("mode")

    if mode not in INTEGRITY_MODES:
        raise ProfileError(
            "PROFILE_SCHEMA_INVALID",
            f"integrity.mode must be one of {sorted(INTEGRITY_MODES)}, "
            f"actual={mode!r}.",
        )


def load_profile(path: str | Path | None = None) -> dict[str, Any]:
    resolved_path = Path(path) if path is not None else DEFAULT_PROFILE_PATH

    if not resolved_path.exists():
        raise ProfileError(
            "PROFILE_NOT_FOUND",
            f"Profile file does not exist: {resolved_path}",
        )

    try:
        raw_text = resolved_path.read_text(encoding="utf-8-sig")
        profile = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ProfileError(
            "PROFILE_INVALID_JSON",
            f"{resolved_path}: line {exc.lineno}, column {exc.colno}: "
            f"{exc.msg}",
        ) from exc

    profile = _require_mapping(profile, "root")
    validate_profile(profile)

    return profile


def profile_hash(profile: dict[str, Any]) -> str:
    validate_profile(profile)
    return sha256_json(profile, "profile")


def _looks_numeric(value: str) -> bool:
    cleaned = value.strip()
    cleaned = cleaned.replace(",", "")
    cleaned = cleaned.replace("NT$", "")
    cleaned = cleaned.replace("$", "")
    cleaned = cleaned.replace("％", "%")

    if cleaned.endswith("%"):
        cleaned = cleaned[:-1].strip()

    return bool(
        re.fullmatch(
            r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?",
            cleaned,
        )
    )


def _looks_date_like(value: str) -> bool:
    cleaned = value.strip()

    patterns = (
        r"\d{4}-\d{1,2}-\d{1,2}",
        r"\d{4}/\d{1,2}/\d{1,2}",
        r"\d{1,2}/\d{1,2}/\d{4}",
        r"\d{4}-\d{1,2}-\d{1,2}[T\s]\d{1,2}:\d{2}",
    )

    return any(re.fullmatch(pattern, cleaned) for pattern in patterns)


def infer_semantic_type(
    column: str,
    values: list[str],
) -> dict[str, Any]:
    normalized_name = normalize_token(column)
    name_tokens = set(normalized_name.split("_"))

    non_empty = [
        unicodedata.normalize("NFKC", str(value))
        for value in values
        if str(value).strip() != ""
    ]

    if not non_empty:
        return {
            "semantic_type": "unknown",
            "confidence": 0.0,
            "reasons": ["column_has_no_non_empty_values"],
        }

    if name_tokens & IDENTIFIER_HINTS:
        return {
            "semantic_type": "identifier",
            "confidence": 0.95,
            "reasons": ["column_name_contains_identifier_hint"],
        }

    numeric_count = sum(_looks_numeric(value) for value in non_empty)
    date_count = sum(_looks_date_like(value) for value in non_empty)

    numeric_ratio = numeric_count / len(non_empty)
    date_ratio = date_count / len(non_empty)

    leading_zero_count = sum(
        bool(re.fullmatch(r"0+\d+", value.strip()))
        for value in non_empty
    )

    unique_ratio = len({value.strip() for value in non_empty}) / len(non_empty)
    average_length = sum(len(value) for value in non_empty) / len(non_empty)

    if name_tokens & DATE_HINTS and date_ratio >= 0.50:
        return {
            "semantic_type": "date",
            "confidence": 0.90,
            "reasons": [
                "column_name_contains_date_hint",
                "values_are_date_like",
            ],
        }

    if date_ratio >= 0.90:
        return {
            "semantic_type": "date",
            "confidence": 0.85,
            "reasons": ["values_are_mostly_date_like"],
        }

    if numeric_ratio >= 0.90 and leading_zero_count > 0:
        return {
            "semantic_type": "identifier",
            "confidence": 0.75,
            "reasons": [
                "values_are_mostly_numeric",
                "leading_zero_values_detected",
            ],
        }

    if numeric_ratio >= 0.90:
        return {
            "semantic_type": "numeric",
            "confidence": 0.85,
            "reasons": ["values_are_mostly_numeric"],
        }

    if len(non_empty) >= 8 and unique_ratio <= 0.25:
        return {
            "semantic_type": "category",
            "confidence": 0.70,
            "reasons": ["low_unique_ratio"],
        }

    if average_length >= 32:
        return {
            "semantic_type": "free_text",
            "confidence": 0.65,
            "reasons": ["long_average_text_length"],
        }

    return {
        "semantic_type": "unknown",
        "confidence": 0.30,
        "reasons": ["insufficient_semantic_evidence"],
    }


def resolve_column_profile(
    column: str,
    values: list[str],
    profile: dict[str, Any],
) -> dict[str, Any]:
    validate_profile(profile)

    inferred = infer_semantic_type(column, values)
    override = profile["columns"].get(column)

    if override is not None:
        semantic_type = override["semantic_type"]
        semantic_source = "user_override"
    elif inferred["semantic_type"] != "unknown":
        semantic_type = inferred["semantic_type"]
        semantic_source = "auto_infer"
    else:
        semantic_type = "unknown"
        semantic_source = "default_unknown"

    normalization = deepcopy(
        profile["semantic_defaults"][semantic_type]
    )

    severity_overrides: dict[str, str] = {}

    if override is not None:
        normalization.update(override.get("normalization", {}))
        severity_overrides.update(
            override.get("severity_overrides", {})
        )

    if (
        semantic_type == "identifier"
        and normalization.get("preserve_leading_zeros", True) is not True
    ):
        raise ProfileError(
            "PROFILE_SCHEMA_INVALID",
            f"Identifier column {column!r} must preserve leading zeros.",
        )

    return {
        "column": column,
        "inferred_type": inferred["semantic_type"],
        "semantic_type": semantic_type,
        "semantic_source": semantic_source,
        "inference_confidence": inferred["confidence"],
        "inference_reasons": inferred["reasons"],
        "normalization": normalization,
        "severity_overrides": severity_overrides,
    }


def canonicalize_value(
    raw_value: object,
    semantic_type: str,
    normalization: dict[str, Any],
) -> str:
    if semantic_type not in SUPPORTED_SEMANTIC_TYPES:
        raise ProfileError(
            "UNSUPPORTED_SEMANTIC_TYPE",
            f"Unsupported semantic_type={semantic_type!r}.",
        )

    text = unicodedata.normalize("NFKC", str(raw_value))

    if normalization.get("trim_whitespace", False):
        text = text.strip()

    if normalization.get("collapse_internal_whitespace", False):
        text = re.sub(r"\s+", " ", text)

    if not normalization.get("case_sensitive", True):
        text = text.casefold()

    # Identifier values are deliberately never cast to numbers.
    # This preserves leading zeros such as 00123.
    return text


def build_cthc_code(
    profile: dict[str, Any],
    semantic_type: str,
    rule_family: str,
    normalization_version: str,
) -> str:
    validate_profile(profile)

    metadata = profile["profile"]

    tokens = [
        metadata["domain"],
        metadata["region"],
        metadata["use_case"],
        semantic_type,
        rule_family,
        normalization_version,
    ]

    normalized_tokens = [normalize_token(token) for token in tokens]

    if any(not token for token in normalized_tokens):
        raise ProfileError(
            "PROFILE_SCHEMA_INVALID",
            "CTHC classification tokens must not normalize to empty values.",
        )

    return ".".join(normalized_tokens)


def cthc_hash(cthc_code: str) -> str:
    return sha256_json(
        {"cthc_code": cthc_code},
        "cthc",
    )
