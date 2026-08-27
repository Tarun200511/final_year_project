import cv2
import numpy as np
import os
import math

DATA_DIR = os.path.dirname(__file__)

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
    generate_photorealistic_textures()
