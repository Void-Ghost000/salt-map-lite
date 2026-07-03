from pathlib import Path
import json

import salt_map_lite_tree as tree


ROOT = Path(__file__).resolve().parents[1]


def test_employee_lookup_tree_contract():
    result = tree.build_tree_result(ROOT / "sample_data" / "bad_employee_lookup.csv")

    assert result["schema_version"] == "salt-map-lite-tree-v0.1a"
    assert result["version"] == "0.1.1"
    assert result["row_count"] == 10
    assert result["column_count"] == 4
    assert result["finding_count"] == 12
    assert result["group_count"] == 3

    groups = result["groups"]

    assert [group["group_id"] for group in groups] == ["G001", "G002", "G003"]

    identity = groups[0]
    assert identity["group_type"] == "identity_consistency"
    assert identity["affected_columns"] == ["employee_id"]
    assert identity["affected_rows"] == [2, 3, 4, 5, 6]
    assert identity["child_count"] == 8

    assert "lookup_mismatch" in identity["downstream_risk"]
    assert "join_key_collision" in identity["downstream_risk"]
    assert "dedup_error" in identity["downstream_risk"]
    assert "ai_pipeline_identity_split_or_merge" in identity["downstream_risk"]

    assert any(
        child["rule_id"] == "NORMALIZED_DUPLICATE_KEY"
        and child["normalized_value"] == "emp-001"
        and child["related_rows"] == [5, 6]
        for child in identity["children"]
    )


def test_employee_lookup_json_serializable():
    result = tree.build_tree_result(ROOT / "sample_data" / "bad_employee_lookup.csv")
    encoded = json.dumps(result, ensure_ascii=False)
    decoded = json.loads(encoded)

    assert decoded["schema_version"] == "salt-map-lite-tree-v0.1a"
    assert "groups" in decoded
    assert "findings" in decoded
    assert len(decoded["groups"]) == 3
    assert len(decoded["findings"]) == 12


def test_all_sample_csvs_generate_tree():
    samples = [
        ROOT / "sample_data" / "bad_sales.csv",
        ROOT / "sample_data" / "bad_employee_lookup.csv",
        ROOT / "sample_data" / "bad_science_data.csv",
    ]

    for sample in samples:
        result = tree.build_tree_result(sample)
        assert result["schema_version"] == "salt-map-lite-tree-v0.1a"
        assert result["version"] == "0.1.1"
        assert result["group_count"] >= 1
        assert result["finding_count"] >= 1
        assert result["evidence_tier"] == "suspect_localization_only"

        for group in result["groups"]:
            assert group["group_id"].startswith("G")
            assert group["group_type"]
            assert group["title"]
            assert group["children"]
            assert group["affected_columns"]
            assert "machine_action_hint" in group

        for finding in result["findings"]:
            assert finding["finding_id"].startswith("F")
            assert finding["state_id"]
            assert finding["rule_id"]
            assert "related_rows" in finding
            assert "downstream_risk" in finding
            assert finding["evidence_tier"] == "suspect_localization_only"
