from __future__ import annotations

from copy import deepcopy

import pytest

from salt_map_hashing import normalize_token
from salt_map_profile import (
    ProfileError,
    build_cthc_code,
    canonicalize_value,
    cthc_hash,
    infer_semantic_type,
    load_profile,
    profile_hash,
    resolve_column_profile,
    validate_profile,
)


def test_default_profile_loads_and_validates():
    profile = load_profile()

    assert profile["schema_version"] == "salt-map-profile-v0.2"
    assert profile["profile"]["name"] == "default"
    assert profile["integrity"]["mode"] == "off"


def test_profile_hash_is_independent_of_dictionary_key_order():
    profile = load_profile()

    reordered = {
        "integrity": profile["integrity"],
        "columns": profile["columns"],
        "semantic_defaults": profile["semantic_defaults"],
        "profile": profile["profile"],
        "schema_version": profile["schema_version"],
    }

    assert profile_hash(profile) == profile_hash(reordered)


def test_user_override_wins_over_auto_inference():
    profile = load_profile()
    profile = deepcopy(profile)

    profile["columns"]["employee_id"] = {
        "semantic_type": "free_text",
        "normalization": {
            "trim_whitespace": False
        },
        "severity_overrides": {}
    }

    resolved = resolve_column_profile(
        "employee_id",
        ["001", "002", "003"],
        profile,
    )

    assert resolved["inferred_type"] == "identifier"
    assert resolved["semantic_type"] == "free_text"
    assert resolved["semantic_source"] == "user_override"


def test_unsupported_semantic_type_fails_loud():
    profile = load_profile()
    profile = deepcopy(profile)

    profile["columns"]["employee_id"] = {
        "semantic_type": "magical_identifier"
    }

    with pytest.raises(ProfileError, match="UNSUPPORTED_SEMANTIC_TYPE"):
        validate_profile(profile)


def test_identifier_canonicalization_preserves_leading_zeros():
    profile = load_profile()
    normalization = profile["semantic_defaults"]["identifier"]

    assert (
        canonicalize_value(
            "  EMP-001  ",
            "identifier",
            normalization,
        )
        == "emp-001"
    )

    assert (
        canonicalize_value(
            "00123",
            "identifier",
            normalization,
        )
        == "00123"
    )


def test_inference_distinguishes_identifier_and_numeric():
    identifier = infer_semantic_type(
        "employee_id",
        ["001", "002", "003"],
    )
    numeric = infer_semantic_type(
        "amount",
        ["10", "20", "30"],
    )

    assert identifier["semantic_type"] == "identifier"
    assert numeric["semantic_type"] == "numeric"


def test_cthc_tokens_are_normalized_deterministically():
    profile_a = load_profile()
    profile_b = deepcopy(profile_a)

    profile_a["profile"]["domain"] = "Business Operations"
    profile_b["profile"]["domain"] = "business_operations"

    code_a = build_cthc_code(
        profile_a,
        "identifier",
        "identity consistency",
        "identifier v1",
    )
    code_b = build_cthc_code(
        profile_b,
        "identifier",
        "identity_consistency",
        "identifier_v1",
    )

    assert normalize_token("Business Operations") == "business_operations"
    assert code_a == code_b
    assert cthc_hash(code_a) == cthc_hash(code_b)

