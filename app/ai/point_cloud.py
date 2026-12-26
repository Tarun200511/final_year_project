import math
from typing import Any, Dict, List, Tuple

import numpy as np


def parse_ply(raw_bytes: bytes) -> List[Dict[str, Any]]:
    """Parse an ASCII PLY point cloud file into ForensiX node dicts."""
    text = raw_bytes.decode("utf-8", errors="ignore")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines or lines[0].lower() != "ply":
        raise ValueError("Invalid PLY header.")

    vertex_count = 0
    properties: List[str] = []
    in_vertex = False
    header_end = -1

    for idx, ln in enumerate(lines):
        parts = ln.split()
        low = parts[0].lower()
        if low == "format" and len(parts) >= 2 and parts[1].lower() != "ascii":
            raise ValueError("Only ASCII PLY point clouds are supported in edge parser.")
        if low == "element" and len(parts) >= 3:
            in_vertex = parts[1].lower() == "vertex"
            if in_vertex:
                vertex_count = int(parts[2])
        elif low == "property" and in_vertex and len(parts) >= 3:
            properties.append(parts[-1].lower())
        elif low == "end_header":
            header_end = idx
            break

    if header_end < 0:
        raise ValueError("PLY missing end_header.")

    idx_x = properties.index("x") if "x" in properties else 0
    idx_y = properties.index("y") if "y" in properties else 1
    idx_z = properties.index("z") if "z" in properties else 2
    idx_r = properties.index("red") if "red" in properties else (properties.index("r") if "r" in properties else -1)
    idx_g = properties.index("green") if "green" in properties else (properties.index("g") if "g" in properties else -1)
    idx_b = properties.index("blue") if "blue" in properties else (properties.index("b") if "b" in properties else -1)

    nodes: List[Dict[str, Any]] = []
    data_lines = lines[header_end + 1 : header_end + 1 + vertex_count] if vertex_count > 0 else lines[header_end + 1 :]
    for ln in data_lines:
        parts = ln.split()
        if len(parts) < 3:
            continue
        x, y, z = float(parts[idx_x]), float(parts[idx_y]), float(parts[idx_z])
        if idx_r >= 0 and idx_g >= 0 and idx_b >= 0 and max(idx_r, idx_g, idx_b) < len(parts):
            rgb = [int(float(parts[idx_r])), int(float(parts[idx_g])), int(float(parts[idx_b]))]
        else:
            rgb = [148, 163, 184]
        nodes.append({
            "x": round(x, 2),
            "y": round(y, 2),
            "z": round(z, 2),
            "rgb": rgb,
            "reflectivity": 0.5,
            "classification": "PLY_UPLOAD",
        })
    return nodes


def parse_pcd(raw_bytes: bytes) -> List[Dict[str, Any]]:
    """Parse an ASCII PCD point cloud file into ForensiX node dicts."""
    text = raw_bytes.decode("utf-8", errors="ignore")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]

    fields: List[str] = []
    data_start = -1
    for idx, ln in enumerate(lines):
        parts = ln.split()
        key = parts[0].upper()
        if key == "FIELDS":
            fields = [f.lower() for f in parts[1:]]
        elif key == "DATA":
            if len(parts) < 2 or parts[1].lower() != "ascii":
                raise ValueError("Only ASCII PCD point clouds are supported in edge parser.")
            data_start = idx + 1
            break

    if data_start < 0:
        raise ValueError("PCD missing DATA header.")

    idx_x = fields.index("x") if "x" in fields else 0
    idx_y = fields.index("y") if "y" in fields else 1
    idx_z = fields.index("z") if "z" in fields else 2
    idx_int = fields.index("intensity") if "intensity" in fields else -1

    nodes: List[Dict[str, Any]] = []
    for ln in lines[data_start:]:
        parts = ln.split()
        if len(parts) < 3:
            continue
        x, y, z = float(parts[idx_x]), float(parts[idx_y]), float(parts[idx_z])
        refl = round(float(parts[idx_int]), 3) if (0 <= idx_int < len(parts)) else 0.5
        nodes.append({
            "x": round(x, 2),
            "y": round(y, 2),
            "z": round(z, 2),
            "rgb": [148, 163, 184],
            "reflectivity": refl,
            "classification": "PCD_UPLOAD",
        })
    return nodes


def voxel_downsample(points: List[Dict[str, Any]], voxel_size_mm: float = 25.0) -> List[Dict[str, Any]]:
    """Downsample 3D point cloud using deterministic voxel-grid centroid averaging."""
    if not points or voxel_size_mm <= 0.0:
        return list(points)

    buckets: Dict[Tuple[int, int, int], List[Dict[str, Any]]] = {}
    for pt in points:
        key = (
            int(math.floor(float(pt["x"]) / voxel_size_mm)),
            int(math.floor(float(pt["y"]) / voxel_size_mm)),
            int(math.floor(float(pt["z"]) / voxel_size_mm)),
        )
        buckets.setdefault(key, []).append(pt)

    out: List[Dict[str, Any]] = []
    for _, group in sorted(buckets.items(), key=lambda kv: kv[0]):
        arr = np.array([[p["x"], p["y"], p["z"]] for p in group], dtype=np.float64)
        mean_xyz = np.mean(arr, axis=0)
        rgbs = np.array([p.get("rgb", [148, 163, 184]) for p in group], dtype=np.float64)
        mean_rgb = [int(round(v)) for v in np.mean(rgbs, axis=0)]
        mean_refl = float(np.mean([p.get("reflectivity", 0.5) for p in group]))
        cls = group[0].get("classification", "UNKNOWN")
        out.append({
            "x": round(float(mean_xyz[0]), 2),
            "y": round(float(mean_xyz[1]), 2),
            "z": round(float(mean_xyz[2]), 2),
            "rgb": mean_rgb,
            "reflectivity": round(mean_refl, 2),
            "classification": cls,
        })
    return out


def chunk_points(
    points: List[Dict[str, Any]],
    chunk_size: int = 400,
    chunk_index: int = 0,
) -> Dict[str, Any]:
    """Return a deterministic slice and pagination metadata for streaming point clouds."""
    size = max(1, int(chunk_size))
    total = len(points)
    total_chunks = max(1, int(math.ceil(total / size))) if total > 0 else 1
    idx = max(0, min(total_chunks - 1, int(chunk_index)))
    start = idx * size
    end = min(total, start + size)
    return {
        "chunk_index": idx,
        "chunk_size": size,
        "total_chunks": total_chunks,
        "total_points": total,
        "has_more": end < total,
        "points": points[start:end],
    }
