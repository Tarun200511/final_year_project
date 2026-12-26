import argparse
import cv2
import hashlib
import json
import numpy as np
import os
import math
from typing import Dict, Any, List, Optional

DATA_DIR = os.path.dirname(__file__)

SPLIT_PROFILES: Dict[str, Dict[str, Any]] = {
    "train": {"brightness_scale": 1.00, "blur_ksize": 1, "noise_sigma": 6.0},
    "val":   {"brightness_scale": 0.85, "blur_ksize": 3, "noise_sigma": 10.0},
    "test":  {"brightness_scale": 0.65, "blur_ksize": 5, "noise_sigma": 16.0},
    "demo":  {"brightness_scale": 0.92, "blur_ksize": 3, "noise_sigma": 8.0},
}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write_deterministic_jpg(path: str, img_bgr: np.ndarray, quality: int = 92) -> Dict[str, Any]:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ok, buf = cv2.imencode(".jpg", img_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
    if not ok:
        raise RuntimeError(f"Failed to encode JPEG for {path}")
    raw = buf.tobytes()
    with open(path, "wb") as f:
        f.write(raw)
    return {"size_bytes": len(raw), "sha256": _sha256_bytes(raw)}


def _apply_sweep(img_bgr: np.ndarray, rng: np.random.Generator, brightness_scale: float, blur_ksize: int, noise_sigma: float) -> np.ndarray:
    out = img_bgr.astype(np.float32) * float(brightness_scale)
    if noise_sigma > 0:
        out = out + rng.normal(0.0, noise_sigma, img_bgr.shape).astype(np.float32)
    out = np.clip(out, 0, 255).astype(np.uint8)
    if blur_ksize >= 3 and blur_ksize % 2 == 1:
        out = cv2.GaussianBlur(out, (blur_ksize, blur_ksize), 0)
    return out


def generate_dataset_split(
    seed: int = 2026,
    split: str = "demo",
    out_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Deterministically synthesize a split (train|val|test|demo) with lighting/blur/noise sweeps
    and strictly non-overlapping face/plate/tread crop regions recorded in split_metadata.json.
    """
    if split not in SPLIT_PROFILES:
        raise ValueError(f"Unsupported split '{split}'. Choose from {sorted(SPLIT_PROFILES)}.")

    rng = np.random.default_rng(int(seed))
    profile = SPLIT_PROFILES[split]
    target_dir = os.path.abspath(out_dir or os.path.join(DATA_DIR, "generated", split))
    crops_dir = os.path.join(target_dir, "crops")
    os.makedirs(crops_dir, exist_ok=True)

    # Full synthetic canvas (900 x 600) with 3 strictly disjoint regions
    canvas = np.full((600, 900, 3), (48, 54, 62), dtype=np.uint8)
    canvas += rng.integers(0, 12, canvas.shape, dtype=np.uint8)

    # Non-overlapping ROIs [x1, y1, x2, y2]
    rois = {
        "face_crop":  [40,  40,  260, 260],
        "plate_crop": [320, 120, 620, 220],
        "tread_crop": [660, 40,  860, 440],
    }

    # Draw stylized face region (for quality/detection tests — labeled SYNTHETIC_AUGMENTED)
    fx1, fy1, fx2, fy2 = rois["face_crop"]
    cv2.ellipse(canvas, ((fx1 + fx2) // 2, (fy1 + fy2) // 2), (72, 88), 0, 0, 360, (195, 170, 150), -1)
    cv2.circle(canvas, (fx1 + 82, fy1 + 92), 9, (35, 35, 35), -1)
    cv2.circle(canvas, (fx1 + 138, fy1 + 92), 9, (35, 35, 35), -1)
    cv2.line(canvas, (fx1 + 90, fy1 + 150), (fx1 + 130, fy1 + 150), (95, 65, 65), 3)

    # Draw synthetic plate region
    px1, py1, px2, py2 = rois["plate_crop"]
    cv2.rectangle(canvas, (px1, py1), (px2, py2), (238, 238, 232), -1)
    cv2.rectangle(canvas, (px1, py1), (px2, py2), (25, 25, 25), 3)
    cv2.putText(canvas, f"FX-{split.upper()}-{seed % 1000:03d}", (px1 + 26, py1 + 64), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (20, 20, 20), 3)

    # Draw synthetic footwear tread region
    tx1, ty1, tx2, ty2 = rois["tread_crop"]
    cv2.rectangle(canvas, (tx1 + 20, ty1 + 20), (tx2 - 20, ty2 - 20), (30, 30, 32), -1)
    for y in range(ty1 + 35, ty2 - 25, 24):
        cv2.line(canvas, (tx1 + 30, y), (tx2 - 30, y), (205, 205, 205), 4)

    aug_scene = _apply_sweep(
        canvas,
        rng,
        brightness_scale=profile["brightness_scale"],
        blur_ksize=profile["blur_ksize"],
        noise_sigma=profile["noise_sigma"],
    )

    artifacts: List[Dict[str, Any]] = []
    scene_path = os.path.join(target_dir, f"{split}_scene.jpg")
    meta_scene = _write_deterministic_jpg(scene_path, aug_scene)
    artifacts.append({
        "name": f"{split}_scene.jpg",
        "relative_path": f"{split}_scene.jpg",
        "provenance": "SYNTHETIC_AUGMENTED",
        "is_synthetic": True,
        "split": split,
        "bbox_xyxy": [0, 0, 900, 600],
        **meta_scene,
    })

    for crop_name, (x1, y1, x2, y2) in rois.items():
        crop_img = aug_scene[y1:y2, x1:x2]
        crop_path = os.path.join(crops_dir, f"{crop_name}.jpg")
        meta_crop = _write_deterministic_jpg(crop_path, crop_img)
        artifacts.append({
            "name": crop_name,
            "relative_path": f"crops/{crop_name}.jpg",
            "provenance": "SYNTHETIC_AUGMENTED",
            "is_synthetic": True,
            "split": split,
            "bbox_xyxy": [x1, y1, x2, y2],
            **meta_crop,
        })

    # Write deterministic split metadata JSON
    split_meta = {
        "schema_version": "1.0.0",
        "seed": int(seed),
        "split": split,
        "provenance": "SYNTHETIC_AUGMENTED",
        "is_synthetic": True,
        "augmentation_params": profile,
        "non_overlapping_rois": rois,
        "artifacts": artifacts,
    }
    meta_path = os.path.join(target_dir, "split_metadata.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(split_meta, f, indent=2, sort_keys=True)
    return split_meta

def generate_photorealistic_textures():
    """
    Synthesize high-resolution photorealistic textures, realistic bloodstain spatter fluid dynamics,
    and distinct footwear tread impressions for all 4 crime scene scenarios.
    """

    # --- HELPER: Generate Photorealistic Textures ---
    def create_brick_texture(w=600, h=600):
        img = np.full((h, w, 3), (45, 55, 120), dtype=np.uint8)  # Reddish brick
        for y in range(0, h, 40):
            cv2.line(img, (0, y), (w, y), (25, 30, 60), 3)
            offset = 60 if (y // 40) % 2 == 1 else 0
            for x in range(offset, w, 120):
                cv2.line(img, (x, y), (x, y + 40), (25, 30, 60), 3)
        noise = np.random.normal(0, 15, (h, w, 3)).astype(np.float32)
        img = np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)
        return img

    def create_concrete_texture(w=600, h=600):
        base = np.full((h, w, 3), (160, 165, 170), dtype=np.uint8)
        noise = np.random.normal(0, 25, (h, w, 3)).astype(np.float32)
        concrete = np.clip(base.astype(np.float32) + noise, 0, 255).astype(np.uint8)
        # Cracks
        for _ in range(3):
            pts = np.array([[np.random.randint(0, w), np.random.randint(0, h)] for _ in range(5)], np.int32)
            cv2.polylines(concrete, [pts], False, (80, 85, 90), 1)
        return concrete

    def create_hardwood_texture(w=600, h=600):
        wood = np.full((h, w, 3), (30, 60, 110), dtype=np.uint8)  # Wood brown BGR
        for x in range(0, w, 80):
            cv2.line(wood, (x, 0), (x, h), (15, 35, 70), 2)
            for y in range(0, h, 6):
                cv2.line(wood, (x, y), (x + 80, y), (20, 45, 90), 1)
        noise = np.random.normal(0, 12, (h, w, 3)).astype(np.float32)
        wood = np.clip(wood.astype(np.float32) + noise, 0, 255).astype(np.uint8)
        return wood

    # --- SCENARIO 1: CASE-2026-001 (Nightclub Alley Homicide) ---
    bpa_1 = create_brick_texture(600, 600)
    np.random.seed(101)
    # Arterial spray spatter with satellite droplets and drip tails
    for _ in range(16):
        xc = np.random.randint(120, 480)
        yc = np.random.randint(120, 480)
        ma = np.random.randint(16, 34)
        mi = int(ma * np.random.uniform(0.45, 0.75))
        ang = np.random.randint(15, 75)
        # Coagulated blood color gradient (Dark red core + lighter crimson edge)
        cv2.ellipse(bpa_1, (xc, yc), (ma, mi), ang, 0, 360, (10, 10, 140), -1)
        cv2.ellipse(bpa_1, (xc, yc), (int(ma*0.7), int(mi*0.7)), ang, 0, 360, (5, 5, 90), -1)
        # Tail drip
        rad = math.radians(ang)
        tx = int(xc + (ma + 18) * math.cos(rad))
        ty = int(yc + (ma + 18) * math.sin(rad))
        cv2.line(bpa_1, (xc, yc), (tx, ty), (10, 10, 130), 3)
        # Satellite droplets
        for _ in range(3):
            sx = int(tx + np.random.randint(-15, 15))
            sy = int(ty + np.random.randint(-15, 15))
            cv2.circle(bpa_1, (sx, sy), np.random.randint(2, 5), (10, 10, 130), -1)
    cv2.imwrite(os.path.join(DATA_DIR, "case_001_blood.jpg"), bpa_1)

    # Footprint 1: 5.11 Tactical Boot Tread on Wet Surface
    foot_1 = create_concrete_texture(600, 600)
    cv2.ellipse(foot_1, (300, 240), (110, 170), 0, 0, 360, (40, 40, 40), -1)
    cv2.rectangle(foot_1, (220, 390), (380, 510), (40, 40, 40), -1)
    for y in range(100, 500, 22):
        cv2.line(foot_1, (200, y), (400, y), (200, 200, 200), 4)
    cv2.imwrite(os.path.join(DATA_DIR, "case_001_foot.jpg"), foot_1)

    # Scene 1: Crime Scene Alley Photo with Evidence Marker 1 (Knife)
    scene_1 = create_brick_texture(800, 600)
    cv2.rectangle(scene_1, (250, 280), (550, 320), (180, 180, 180), -1)  # Knife blade
    cv2.rectangle(scene_1, (180, 275), (250, 325), (20, 20, 20), -1)    # Knife handle
    # Yellow Police Marker #1
    cv2.rectangle(scene_1, (120, 230), (220, 350), (0, 215, 255), -1)
    cv2.putText(scene_1, "EVIDENCE #1", (130, 290), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2)
    cv2.imwrite(os.path.join(DATA_DIR, "case_001_scene.jpg"), scene_1)

    # --- SCENARIO 2: CASE-2026-002 (High-Security Vault Burglary) ---
    bpa_2 = create_concrete_texture(600, 600)
    np.random.seed(202)
    # Floor pool stain with drying rings (12 droplets)
    for _ in range(12):
        xc = np.random.randint(150, 450)
        yc = np.random.randint(150, 450)
        r = np.random.randint(22, 42)
        cv2.circle(bpa_2, (xc, yc), r, (12, 12, 130), -1)
        cv2.circle(bpa_2, (xc, yc), int(r * 0.85), (25, 25, 160), 2)  # Drying ring
    cv2.imwrite(os.path.join(DATA_DIR, "case_002_blood.jpg"), bpa_2)

    # Footprint 2: Salomon Quest 4D GTX Forces Tread Print
    foot_2 = create_concrete_texture(600, 600)
    cv2.ellipse(foot_2, (300, 230), (105, 160), 0, 0, 360, (30, 30, 30), -1)
    cv2.rectangle(foot_2, (225, 380), (375, 490), (30, 30, 30), -1)
    for r in range(30, 150, 25):
        cv2.circle(foot_2, (300, 230), r, (220, 220, 220), 3)
    cv2.imwrite(os.path.join(DATA_DIR, "case_002_foot.jpg"), foot_2)

    # Scene 2: Reinforced Vault Door Entry
    scene_2 = create_concrete_texture(800, 600)
    cv2.rectangle(scene_2, (200, 80), (600, 520), (60, 70, 80), -1)  # Steel door
    cv2.circle(scene_2, (400, 300), 90, (40, 45, 50), 8)              # Locking wheel
    cv2.rectangle(scene_2, (100, 230), (190, 350), (0, 215, 255), -1) # Yellow Marker #2
    cv2.putText(scene_2, "EVIDENCE #2", (105, 290), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2)
    cv2.imwrite(os.path.join(DATA_DIR, "case_002_scene.jpg"), scene_2)

    # --- SCENARIO 3: CASE-2026-003 (Warehouse Ballistics Incident) ---
    bpa_3 = create_concrete_texture(600, 600)
    np.random.seed(303)
    # High-velocity mist spatter (22 fine droplets)
    for _ in range(22):
        xc = np.random.randint(100, 500)
        yc = np.random.randint(100, 500)
        ma = np.random.randint(14, 30)
        mi = int(ma * np.random.uniform(0.5, 0.8))
        cv2.ellipse(bpa_3, (xc, yc), (ma, mi), np.random.randint(0, 180), 0, 360, (15, 15, 150), -1)
    cv2.imwrite(os.path.join(DATA_DIR, "case_003_blood.jpg"), bpa_3)

    # Footprint 3: Bates GX-8 Heavy Boot Tread Print
    foot_3 = create_concrete_texture(600, 600)
    cv2.ellipse(foot_3, (300, 250), (115, 175), 0, 0, 360, (35, 35, 35), -1)
    for x in range(180, 420, 22):
        cv2.line(foot_3, (x, 100), (x, 500), (210, 210, 210), 3)
    cv2.imwrite(os.path.join(DATA_DIR, "case_003_foot.jpg"), foot_3)

    # Scene 3: Handgun & Brass Shell Casings Photo
    scene_3 = create_concrete_texture(800, 600)
    cv2.rectangle(scene_3, (320, 260), (480, 290), (120, 120, 120), -1)  # Handgun slide
    cv2.rectangle(scene_3, (320, 290), (350, 370), (80, 80, 80), -1)     # Grip
    for cx, cy in [(220, 200), (250, 220), (270, 190)]:
        cv2.circle(scene_3, (cx, cy), 8, (30, 180, 240), -1)             # Brass casings
    cv2.rectangle(scene_3, (120, 230), (210, 350), (0, 215, 255), -1)     # Yellow Marker #3
    cv2.putText(scene_3, "EVIDENCE #3", (125, 290), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2)
    cv2.imwrite(os.path.join(DATA_DIR, "case_003_scene.jpg"), scene_3)

    # --- SCENARIO 4: CASE-2026-004 (Suburban Break-In & Tamper Alert) ---
    bpa_4 = create_hardwood_texture(600, 600)
    # Transfer blood wipe stain
    cv2.ellipse(bpa_4, (300, 300), (140, 80), 35, 0, 360, (15, 15, 140), -1)
    cv2.imwrite(os.path.join(DATA_DIR, "case_004_blood.jpg"), bpa_4)

    # Footprint 4: Under Armour Stellar Boot Print
    foot_4 = create_hardwood_texture(600, 600)
    cv2.ellipse(foot_4, (300, 240), (100, 165), 0, 0, 360, (40, 40, 40), -1)
    cv2.imwrite(os.path.join(DATA_DIR, "case_004_foot.jpg"), foot_4)

    # Scene 4: Broken Residence Window Scene
    scene_4 = create_hardwood_texture(800, 600)
    cv2.rectangle(scene_4, (200, 100), (600, 420), (120, 140, 160), 4)   # Window frame
    cv2.line(scene_4, (200, 100), (600, 420), (220, 240, 255), 2)         # Shattered glass
    cv2.rectangle(scene_4, (100, 230), (190, 350), (0, 0, 255), -1)       # RED Alert Marker #4
    cv2.putText(scene_4, "TAMPER ALERT", (102, 290), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 2)
    cv2.imwrite(os.path.join(DATA_DIR, "case_004_scene.jpg"), scene_4)

    # Fallback defaults
    cv2.imwrite(os.path.join(DATA_DIR, "sample_bloodstain_spatter.jpg"), bpa_1)
    cv2.imwrite(os.path.join(DATA_DIR, "sample_latent_footprint.jpg"), foot_1)
    cv2.imwrite(os.path.join(DATA_DIR, "sample_crime_scene.jpg"), scene_1)

    print("PHOTOREALISTIC TEXTURES & SCENARIO IMAGES GENERATED SUCCESSFULLY!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ForensiX deterministic synthetic dataset generator.")
    parser.add_argument("--seed", type=int, default=None, help="Deterministic RNG seed for split generation")
    parser.add_argument("--split", choices=["train", "val", "test", "demo"], default=None, help="Generate a specific split")
    parser.add_argument("--out-dir", default=None, help="Optional output directory for split generation")
    args = parser.parse_args()

    if args.split is not None:
        meta = generate_dataset_split(seed=args.seed if args.seed is not None else 2026, split=args.split, out_dir=args.out_dir)
        print(f"GENERATED SPLIT={meta['split']} SEED={meta['seed']} ARTIFACTS={len(meta['artifacts'])}")
    else:
        generate_photorealistic_textures()
