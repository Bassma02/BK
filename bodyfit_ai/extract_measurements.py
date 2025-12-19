import cv2
import mediapipe as mp
import math
import sys
import argparse
import json

from guidance import validate_pose_in_circle  # ✅ guidage

mp_pose = mp.solutions.pose
POSE_LM = mp_pose.PoseLandmark


# =========================
# UTILITAIRES GÉOMÉTRIQUES
# =========================

def distance_px(p1, p2, w, h):
    """Distance euclidienne en pixels"""
    x1, y1 = p1.x * w, p1.y * h
    x2, y2 = p2.x * w, p2.y * h
    return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2)


def midpoint(p1, p2):
    """Milieu 2D entre deux landmarks"""
    class P: pass
    m = P()
    m.x = (p1.x + p2.x) / 2
    m.y = (p1.y + p2.y) / 2
    m.z = 0
    return m


# =========================
# ÉTAPE 1 — EXTRACTION 2D + GUIDAGE
# =========================

def extract_measurements_2d(image_path: str, enable_guidance=True):
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Image introuvable : {image_path}")

    h, w, _ = img.shape
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    with mp_pose.Pose(static_image_mode=True) as pose:
        results = pose.process(img_rgb)

    if not results.pose_landmarks:
        print("❌ Aucun corps détecté")
        return None

    lm = results.pose_landmarks.landmark

    # -------------------------
    # ✅ GUIDAGE (avant mesures)
    # -------------------------
    if enable_guidance:
        keypoints = {
            "nose": lm[POSE_LM.NOSE.value],
            "left_ankle": lm[POSE_LM.LEFT_ANKLE.value],
            "right_ankle": lm[POSE_LM.RIGHT_ANKLE.value],
            "left_shoulder": lm[POSE_LM.LEFT_SHOULDER.value],
            "right_shoulder": lm[POSE_LM.RIGHT_SHOULDER.value],
            "left_hip": lm[POSE_LM.LEFT_HIP.value],
            "right_hip": lm[POSE_LM.RIGHT_HIP.value],
        }

        ok, details = validate_pose_in_circle(keypoints, w, h)

        if not ok:
            print("❌ Photo refusée (guidage non respecté).")
            print("Détails :", details)
            return None
        else:
            print("✅ Photo acceptée (guidage OK).")

    # -------------------------
    # Points clés pour mesures
    # -------------------------
    ls = lm[POSE_LM.LEFT_SHOULDER.value]
    rs = lm[POSE_LM.RIGHT_SHOULDER.value]
    lh = lm[POSE_LM.LEFT_HIP.value]
    rh = lm[POSE_LM.RIGHT_HIP.value]
    le = lm[POSE_LM.LEFT_ELBOW.value]
    re = lm[POSE_LM.RIGHT_ELBOW.value]
    lw = lm[POSE_LM.LEFT_WRIST.value]
    rw = lm[POSE_LM.RIGHT_WRIST.value]
    lk = lm[POSE_LM.LEFT_KNEE.value]
    rk = lm[POSE_LM.RIGHT_KNEE.value]
    la = lm[POSE_LM.LEFT_ANKLE.value]
    ra = lm[POSE_LM.RIGHT_ANKLE.value]
    nose = lm[POSE_LM.NOSE.value]

    mid_ankles = midpoint(la, ra)

    # Hauteur corps en pixels (nez → chevilles)
    body_height_px = distance_px(nose, mid_ankles, w, h)
    if body_height_px <= 1:  # sécurité anti division par 0
        print("❌ body_height_px invalide (trop petit).")
        return None

    measurements_px = {
        "body_height_px": body_height_px,
        "shoulder_width_px": distance_px(ls, rs, w, h),
        "hip_width_px": distance_px(lh, rh, w, h),

        # moyenne gauche/droite
        "arm_length_px": (
            (distance_px(ls, le, w, h) + distance_px(le, lw, w, h)) +
            (distance_px(rs, re, w, h) + distance_px(re, rw, w, h))
        ) / 2,

        "leg_length_px": (
            (distance_px(lh, lk, w, h) + distance_px(lk, la, w, h)) +
            (distance_px(rh, rk, w, h) + distance_px(rk, ra, w, h))
        ) / 2
    }

    return measurements_px


# =========================
# ÉTAPE 2 — PIXELS → CM
# =========================

def convert_px_to_cm(measures_px: dict, height_cm: float):
    # scale = cm / px  (conversion)
    scale = height_cm / measures_px["body_height_px"]

    ShoulderWidth = measures_px["shoulder_width_px"] * scale
    Hips = measures_px["hip_width_px"] * scale
    ArmLength = measures_px["arm_length_px"] * scale
    LegLength = measures_px["leg_length_px"] * scale

    # approximation taille (waist) -> largeur, pas "tour"
    Waist = (ShoulderWidth + Hips) / 2 * 0.9

    return {
        "ShoulderWidth": ShoulderWidth,
        "Hips": Hips,
        "Waist": Waist,
        "ArmLength": ArmLength,
        "LegLength": LegLength,
        "scale_cm_per_px": scale  # ✅ utile pour debug
    }


# =========================
# PIPELINE COMPLET
# =========================

def extract_measurements(image_path: str, height_cm: float, enable_guidance=True):
    px = extract_measurements_2d(image_path, enable_guidance=enable_guidance)
    if px is None:
        return None

    cm = convert_px_to_cm(px, height_cm)
    return cm


# =========================
# MAIN — TEST LOCAL
# =========================

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("image", help="Chemin vers l'image")
    parser.add_argument("--height", type=float, required=True, help="Taille réelle en cm")
    parser.add_argument("--no-guidance", action="store_true", help="Désactiver le guidage")

    args = parser.parse_args()

    print(f"\n📸 Analyse : {args.image}")
    print(f"📏 Taille réelle : {args.height} cm")

    measurements_cm = extract_measurements(
        args.image,
        args.height,
        enable_guidance=(not args.no_guidance)
    )

    if measurements_cm is None:
        sys.exit(0)

    ratio = measurements_cm["ShoulderWidth"] / measurements_cm["Hips"] if measurements_cm["Hips"] != 0 else None

    from models.morphology_classifier.predict import predict_from_measurements

    morphology = predict_from_measurements(
        shoulders=measurements_cm["ShoulderWidth"],
        hips=measurements_cm["Hips"],
        waist=measurements_cm["Waist"],
        arm_length=measurements_cm["ArmLength"],
        leg_length=measurements_cm["LegLength"]
    )

    output = {
        "measurements_cm": {k: round(v, 2) for k, v in measurements_cm.items() if k != "scale_cm_per_px"},
        "scale_cm_per_px": round(measurements_cm["scale_cm_per_px"], 5),
        "ratio_shoulder_hips": round(ratio, 2) if ratio else None,
        "morphology": morphology
    }

    print("\n=== RESULTAT FINAL ===")
    print(json.dumps(output, indent=4, ensure_ascii=False))
