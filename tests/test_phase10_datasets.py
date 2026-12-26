import json
import os
import tempfile

from app.core.compute_runtime import bbox_iou
from app.data.cases.case_repository import CaseRepository
from app.data.sample_generator import generate_dataset_split
from scripts.verify_manifest import verify_manifest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TREADS_PATH = os.path.join(REPO_ROOT, "app", "data", "reference_treads.json")
MANIFEST_PATH = os.path.join(REPO_ROOT, "data_manifests", "manifest.json")


def test_case_repository_expanded_to_eighteen_with_incomplete_edge_cases():
    with tempfile.TemporaryDirectory() as tmpdir:
        repo = CaseRepository(db_path=os.path.join(tmpdir, "p10_cases.db"))
        cases = repo.list_cases()
        assert len(cases) == 18

        for i in range(1, 19):
            cid = f"CASE-2026-{i:03d}"
            assert cid in repo.cases
            c = repo.get_case(cid)
            assert c["is_synthetic"] is True
            assert c["provenance"] in ("CURATED_FIXTURE", "SYNTHETIC_AUGMENTED")

        # Diverse Phase 10 coverage (010..018)
        all_tags = set()
        for i in range(10, 19):
            c = repo.get_case(f"CASE-2026-{i:03d}")
            assert c["provenance"] == "SYNTHETIC_AUGMENTED"
            all_tags.update(c.get("domain_tags", []))
        assert {"low_light", "multi_actor", "cyber_it", "occlusion", "incomplete_evidence"}.issubset(all_tags)

        # Edge-case incomplete evidence folders (016..018)
        for inc_id in ("CASE-2026-016", "CASE-2026-017", "CASE-2026-018"):
            c = repo.get_case(inc_id)
            assert c["evidence_completeness"] == "INCOMPLETE_EVIDENCE"
            assert len(c["missing_artifacts"]) >= 1
            for missing_key in c["missing_artifacts"]:
                assert c[missing_key] is None


def test_deterministic_seeded_generation_and_non_overlapping_crops():
    with tempfile.TemporaryDirectory() as tmpdir:
        d1 = os.path.join(tmpdir, "run1")
        d2 = os.path.join(tmpdir, "run2")
        d3 = os.path.join(tmpdir, "run3_diff_seed")

        m1 = generate_dataset_split(seed=1337, split="test", out_dir=d1)
        m2 = generate_dataset_split(seed=1337, split="test", out_dir=d2)
        m3 = generate_dataset_split(seed=4242, split="test", out_dir=d3)

        assert m1["provenance"] == "SYNTHETIC_AUGMENTED"
        assert m1["is_synthetic"] is True
        hashes1 = {a["name"]: a["sha256"] for a in m1["artifacts"]}
        hashes2 = {a["name"]: a["sha256"] for a in m2["artifacts"]}
        hashes3 = {a["name"]: a["sha256"] for a in m3["artifacts"]}
        assert hashes1 == hashes2, "Same seed must produce identical SHA-256 digests"
        assert hashes1 != hashes3, "Different seed must change generated digests"

        # Non-overlapping ROI check across face/plate/tread crops
        rois = m1["non_overlapping_rois"]
        crop_keys = list(rois.keys())
        assert set(crop_keys) == {"face_crop", "plate_crop", "tread_crop"}
        for i in range(len(crop_keys)):
            for j in range(i + 1, len(crop_keys)):
                iou = bbox_iou(rois[crop_keys[i]], rois[crop_keys[j]])
                assert iou == 0.0, f"Expected non-overlapping ROIs, got IoU={iou} for {crop_keys[i]} vs {crop_keys[j]}"


def test_reference_treads_metadata_schema():
    with open(TREADS_PATH, "r", encoding="utf-8") as f:
        treads = json.load(f)
    assert len(treads) == 6
    for entry in treads:
        assert len(entry["embedding"]) == 512
        assert entry["schema_version"] == "2.0.0"
        assert entry["source"]
        assert entry["provenance"] == "CURATED_FIXTURE"
        assert entry["is_synthetic"] is True
        assert entry["tread_geometry_notes"]
        assert entry["wear_state_label"] in ("LOW_WEAR", "MODERATE_WEAR", "HEAVY_WEAR")


def test_manifest_v2_complete_and_verified():
    report = verify_manifest(manifest_path=MANIFEST_PATH, repo_root=REPO_ROOT)
    assert report["status"] == "VERIFIED"
    assert report["total_entries"] >= 39  # 34 original + 5 generated demo split files
    assert report["missing"] == []
    assert report["mismatched"] == []

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    paths = {e["path"] for e in manifest["entries"]}
    assert "app/data/generated/demo/demo_scene.jpg" in paths
    assert "app/data/generated/demo/crops/face_crop.jpg" in paths
    assert "app/data/generated/demo/crops/plate_crop.jpg" in paths
    assert "app/data/generated/demo/crops/tread_crop.jpg" in paths
    assert "app/data/generated/demo/split_metadata.json" in paths
