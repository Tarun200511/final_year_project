import os
import tempfile

import numpy as np

from app.ai.ballistics import BallisticsEngine
from app.ai.bpa import BloodstainAnalyzer
from app.ai.grounded_agent import GroundedAgent
from app.ai.point_cloud import chunk_points, parse_pcd, parse_ply, voxel_downsample
from app.ai.profiler import SuspectProfilerEngine
from app.core.db import init_schema
from app.legal.indian_legal_code import StatementLedger
from app.legal.rag_index import HybridRAGIndex


def test_bpa_irls_ransac_recovers_ground_truth_and_rejects_outliers():
    analyzer = BloodstainAnalyzer()
    true_origin = np.array([120.0, -80.0, 450.0], dtype=float)
    rng = np.random.default_rng(7)

    # 8 clean rays pointing through true_origin with small realistic noise (+/- 2mm)
    surface_points = [
        np.array([-200.0, 0.0, 120.0]),
        np.array([340.0, 0.0, 210.0]),
        np.array([50.0, 0.0, 800.0]),
        np.array([290.0, 0.0, 680.0]),
        np.array([-150.0, 0.0, 620.0]),
        np.array([400.0, 0.0, 350.0]),
        np.array([-40.0, 0.0, 300.0]),
        np.array([210.0, 0.0, 50.0]),
    ]
    lines = []
    for p in surface_points:
        noisy_target = true_origin + rng.normal(0.0, 2.0, size=3)
        d = noisy_target - p
        d = d / np.linalg.norm(d)
        lines.append((p, d))

    # Inject 2 severe outlier rays aiming 900 mm away from true_origin
    outlier_target = true_origin + np.array([750.0, -400.0, 550.0])
    for p_out in (np.array([-500.0, 0.0, 100.0]), np.array([600.0, 0.0, 900.0])):
        d_out = outlier_target - p_out
        d_out = d_out / np.linalg.norm(d_out)
        lines.append((p_out, d_out))

    res = analyzer.calculate_3d_area_of_origin(lines, inlier_threshold_mm=30.0)
    est_origin = np.array(res["origin_3d_mm"], dtype=float)
    unweighted = np.array(res["unweighted_origin_3d_mm"], dtype=float)

    err_robust = float(np.linalg.norm(est_origin - true_origin))
    err_unweighted = float(np.linalg.norm(unweighted - true_origin))

    assert res["solver_method"] == "irls_ransac"
    assert err_robust < 15.0, f"Expected robust origin error <15mm, got {err_robust:.2f}mm"
    assert err_robust < err_unweighted, f"Expected IRLS/RANSAC ({err_robust:.2f}) < unweighted ({err_unweighted:.2f})"
    assert 8 in res["outlier_indices"] and 9 in res["outlier_indices"]
    assert res["inlier_count"] == 8
    assert res["outlier_count"] == 2
    assert len(res["per_ray_residuals_mm"]) == 10


def test_ballistics_rk4_error_bounds_vs_euler():
    engine = BallisticsEngine()
    res = engine.calculate_trajectory_3d(
        origin_3d_mm=(0.0, -1000.0, 1400.0),
        target_3d_mm=(0.0, 14000.0, 1200.0),
        calibre="9mm",
        muzzle_velocity_ms=380.0,
        bullet_mass_grams=8.0,
        drag_coefficient_cd=0.29,
        dt=0.001,
    )
    assert res["integrator"] == "rk4"
    assert res["terminal_velocity_ms"] < res["muzzle_velocity_ms"]
    assert res["terminal_kinetic_energy_j"] < res["initial_kinetic_energy_j"]
    # RK4 half-step convergence error should be tightly bounded and smaller than Euler drift
    assert res["rk4_step_convergence_error_mm"] < 2.0
    assert res["rk4_step_convergence_error_mm"] <= res["euler_vs_rk4_position_error_mm"] + 1e-6


def test_profiler_uncertainty_bounds():
    profiler = SuspectProfilerEngine()
    profile = profiler.generate_suspect_profile(shoe_length_mm=290.0, tread_wear_percent=30.0, bpa_impact_velocity_ms=2.8)
    bounds = profile["uncertainty_bounds"]
    for key in ("height_cm", "weight_kg", "stride_cm", "assailant_force_n"):
        b = bounds[key]
        assert b["min"] < b["median"] < b["max"], f"Invalid interval for {key}: {b}"
        assert b["basis"]


def test_point_cloud_ply_pcd_voxel_and_chunking():
    ply_data = (
        "ply\n"
        "format ascii 1.0\n"
        "element vertex 5\n"
        "property float x\n"
        "property float y\n"
        "property float z\n"
        "property uchar red\n"
        "property uchar green\n"
        "property uchar blue\n"
        "end_header\n"
        "1.0 1.0 1.0 255 0 0\n"
        "2.0 2.0 2.0 255 0 0\n"
        "50.0 50.0 50.0 0 255 0\n"
        "100.0 0.0 0.0 0 0 255\n"
        "200.0 0.0 0.0 200 200 200\n"
    ).encode("utf-8")
    nodes_ply = parse_ply(ply_data)
    assert len(nodes_ply) == 5
    down = voxel_downsample(nodes_ply, voxel_size_mm=20.0)
    # First two points (1,1,1) and (2,2,2) collapse into 1 voxel
    assert len(down) == 4

    pcd_data = (
        "# .PCD v0.7\n"
        "FIELDS x y z intensity\n"
        "DATA ascii\n"
        "10.0 20.0 30.0 0.8\n"
        "40.0 50.0 60.0 0.4\n"
    ).encode("utf-8")
    nodes_pcd = parse_pcd(pcd_data)
    assert len(nodes_pcd) == 2
    assert nodes_pcd[0]["reflectivity"] == 0.8

    # Chunk pagination covers all points without loss or overlap
    c0 = chunk_points(nodes_ply, chunk_size=2, chunk_index=0)
    c1 = chunk_points(nodes_ply, chunk_size=2, chunk_index=1)
    c2 = chunk_points(nodes_ply, chunk_size=2, chunk_index=2)
    assert c0["total_chunks"] == 3 and c0["has_more"] is True
    assert c2["has_more"] is False
    assert len(c0["points"]) + len(c1["points"]) + len(c2["points"]) == 5


def test_rag_rrf_precision_at_1_and_calibrated_refusal():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "rrf_test.db")
        init_schema(db_path)

        stmts = StatementLedger(db_path=db_path)
        stmts.record_statement(
            case_id="CASE-2026-005",
            name="Witness M. Joshi",
            role="EYE_WITNESS",
            legal_type="CRPC_161_POLICE_EXAMINATION",
            text="Saw suspect drop a blue canvas backpack near CSMT ticket counter.",
            officer="INV-5502-MUM",
        )

        index = HybridRAGIndex(db_path=db_path)
        index.refresh()

        eval_pairs = [
            ("IPC 302 murder punishment", "302", None),
            ("BNS 109 attempt to murder", "307", None),
            ("Article 22(2) arrest magistrate", "22(2)", None),
            ("CrPC 161 witness police examination", "161", None),
            ("blue canvas backpack CSMT ticket counter", "STMT-", "CASE-2026-005"),
        ]
        hits_at_1 = 0
        for q, expected_sub, cid in eval_pairs:
            res = index.search(q, top_k=3, case_id=cid)
            assert res, f"No results for {q}"
            assert "rrf_score" in res[0] and "lex_rank" in res[0] and "vec_rank" in res[0]
            assert res[0]["retrieval_mode"] in ("fts5_rrf_hybrid", "like_rrf_hybrid")
            if expected_sub in res[0]["source_id"] or expected_sub in res[0]["chunk_id"]:
                hits_at_1 += 1

        precision_at_1 = hits_at_1 / len(eval_pairs)
        assert precision_at_1 == 1.0, f"Expected precision@1=1.0, got {precision_at_1}"

        # Exact statute boost should be > 0 for IPC 302 query
        ipc_hit = index.search("IPC 302", top_k=1)[0]
        assert ipc_hit["statute_boost"] > 0.0

        # Calibrated abstention on unindexed statute & missing facts
        agent = GroundedAgent(db_path=db_path)
        assert agent.query("IPC Section 888 penalty").status == "INSUFFICIENT_EVIDENCE"
        assert agent.query("DNA sequencing toxicology report").status == "INSUFFICIENT_EVIDENCE"
        assert agent.query("Best pizza topping in Naples").status == "INSUFFICIENT_EVIDENCE"
