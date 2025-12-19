# models/morphology_classifier/features_utils.py

def compute_ratios(row):
    """
    Calcule quelques ratios utiles à partir d'une ligne du DataFrame.
    On suppose que le CSV contient les colonnes :
    ShoulderWidth, Hips, Waist
    """
    # .get() évite le crash si le nom a changé
    hips = row.get("Hips")
    waist = row.get("Waist")
    shoulders = row.get("ShoulderWidth")

    if hips is None or waist is None or shoulders is None:
        raise ValueError(f"Colonnes manquantes dans la ligne : {row.index}")

    ratios = {}
    ratios["shoulder_hip_ratio"] = shoulders / hips if hips != 0 else 0
    ratios["waist_hip_ratio"] = waist / hips if hips != 0 else 0
    ratios["shoulder_waist_ratio"] = shoulders / waist if waist != 0 else 0
    return ratios



def classify_morphology(row):
    """
    Règles simples pour attribuer une morphologie :
    V, A, X, H, O à partir des ratios.
    Tu pourras ajuster les seuils plus tard.
    """
    r = compute_ratios(row)
    sh = r["shoulder_hip_ratio"]
    wh = r["waist_hip_ratio"]
    sw = r["shoulder_waist_ratio"]

    # X (sablier) : épaules ≈ hanches et taille marquée
    if abs(sh - 1) < 0.1 and wh < 0.8:
        return "X"

    # V : épaules beaucoup plus larges que hanches
    if sh > 1.2:
        return "V"

    # A : hanches > épaules
    if sh < 0.85:
        return "A"

    # H : silhouette assez droite
    if 0.9 <= sh <= 1.1 and 0.8 <= wh <= 1.0:
        return "H"

    # O : taille peu marquée / ronde
    return "O"
