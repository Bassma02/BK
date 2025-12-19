import math

def point_in_circle(px, py, cx, cy, r):
    return (px - cx) ** 2 + (py - cy) ** 2 <= r ** 2

def validate_pose_in_circle(landmarks, img_w, img_h, circle_ratio=0.40):
    """
    circle_ratio = rayon du cercle par rapport à min(w,h).
    Exemple: 0.40 => cercle occupe ~80% de la hauteur (diamètre)
    """

    # ---- Cercle au centre ----
    cx, cy = img_w / 2, img_h / 2
    r = min(img_w, img_h) * circle_ratio

    def lm_px(lm):
        return (lm.x * img_w, lm.y * img_h)

    # points importants
    nose = landmarks["nose"]
    left_ankle = landmarks["left_ankle"]
    right_ankle = landmarks["right_ankle"]
    left_shoulder = landmarks["left_shoulder"]
    right_shoulder = landmarks["right_shoulder"]
    left_hip = landmarks["left_hip"]
    right_hip = landmarks["right_hip"]

    # 1) tête visible ?
    nx, ny = lm_px(nose)
    head_ok = 0 <= nx <= img_w and 0 <= ny <= img_h and nose.visibility > 0.5

    # 2) pieds visibles ?
    lax, lay = lm_px(left_ankle)
    rax, ray = lm_px(right_ankle)
    feet_ok = (
        0 <= lax <= img_w and 0 <= lay <= img_h and left_ankle.visibility > 0.5
        and 0 <= rax <= img_w and 0 <= ray <= img_h and right_ankle.visibility > 0.5
    )

    # 3) centre du corps dans le cercle (milieu hanches)
    hip_mid_x = (lm_px(left_hip)[0] + lm_px(right_hip)[0]) / 2
    hip_mid_y = (lm_px(left_hip)[1] + lm_px(right_hip)[1]) / 2
    centered_ok = point_in_circle(hip_mid_x, hip_mid_y, cx, cy, r * 0.75)

    # 4) tout le corps dans le cercle (tête + pieds dans cercle)
    body_in_circle_ok = (
        point_in_circle(nx, ny, cx, cy, r) and
        point_in_circle(lax, lay, cx, cy, r) and
        point_in_circle(rax, ray, cx, cy, r)
    )

    # 5) taille du corps correcte (pas trop loin / pas trop proche)
    body_height_px = abs(ray - ny)  # approx: nez -> cheville droite
    height_ratio = body_height_px / img_h
    # plage idéale: entre 0.70 et 0.92 de l'image (à ajuster)
    distance_ok = 0.70 <= height_ratio <= 0.92

    # 6) épaules presque horizontales (posture)
    lsx, lsy = lm_px(left_shoulder)
    rsx, rsy = lm_px(right_shoulder)
    shoulder_tilt = abs(rsy - lsy) / img_h  # écart vertical normalisé
    posture_ok = shoulder_tilt <= 0.03  # tolérance (3% hauteur image)

    ok = all([head_ok, feet_ok, centered_ok, body_in_circle_ok, distance_ok, posture_ok])

    details = {
        "head_ok": head_ok,
        "feet_ok": feet_ok,
        "centered_ok": centered_ok,
        "body_in_circle_ok": body_in_circle_ok,
        "distance_ok": distance_ok,
        "posture_ok": posture_ok,
        "height_ratio": round(height_ratio, 3),
        "shoulder_tilt": round(shoulder_tilt, 3),
        "circle": {"cx": cx, "cy": cy, "r": r}
    }

    return ok, details
