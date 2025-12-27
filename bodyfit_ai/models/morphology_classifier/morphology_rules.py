# models/morphology_classifier/morphology_rules.py
"""
Moteur de règles déterministe pour la classification de morphologie.
Basé sur des ratios anthropométriques standards.

Performance : O(1) - Aucune boucle, aucun ML, calcul instantané.
"""


def compute_ratios(measurements: dict) -> dict:
    """
    Calcule les ratios anthropométriques à partir des mesures.
    
    Args:
        measurements: dict contenant les clés suivantes :
            - ShoulderWidth (float): largeur d'épaules en cm
            - Hips (float): largeur de hanches en cm
            - Waist (float): tour de taille en cm
            - ArmLength (float): longueur de bras en cm
            - LegLength (float): longueur de jambes en cm
    
    Returns:
        dict: ratios calculés
    """
    shoulders = measurements["ShoulderWidth"]
    hips = measurements["Hips"]
    waist = measurements["Waist"]
    arm_length = measurements["ArmLength"]
    leg_length = measurements["LegLength"]
    
    # Protection contre division par zéro
    hips_safe = hips if hips > 0 else 1.0
    waist_safe = waist if waist > 0 else 1.0
    leg_length_safe = leg_length if leg_length > 0 else 1.0
    
    ratios = {
        # Ratio épaules / hanches (indicateur principal)
        "shoulder_hip_ratio": shoulders / hips_safe,
        
        # Ratio taille / hanches (mesure de la taille marquée)
        "waist_hip_ratio": waist / hips_safe,
        
        # Ratio épaules / taille (largeur haute vs. milieu)
        "shoulder_waist_ratio": shoulders / waist_safe,
        
        # Ratio longueur bras / jambes (proportions verticales)
        "arm_leg_ratio": arm_length / leg_length_safe,
        
        # Ratio torse / jambes (proportions corps haut/bas)
        # Approximation : torse ≈ arm_length
        "torso_leg_ratio": arm_length / leg_length_safe
    }
    
    return ratios


def detect_morphology(measurements: dict) -> dict:
    """
    Détecte la morphologie corporelle selon la classification standard (V, A, H, X, O).
    
    Morphologies :
        - V (Triangle inversé) : Épaules larges, hanches étroites
        - A (Triangle / Poire) : Hanches larges, épaules étroites
        - X (Sablier) : Épaules ≈ Hanches, taille marquée
        - H (Rectangle) : Silhouette droite, peu de différence
        - O (Ovale / Pomme) : Taille peu marquée, silhouette ronde
    
    Args:
        measurements: dict avec ShoulderWidth, Hips, Waist, ArmLength, LegLength
    
    Returns:
        dict contenant :
            - morphology (str): 'V', 'A', 'H', 'X', ou 'O'
            - ratios (dict): tous les ratios calculés
            - confidence (str): niveau de certitude de la classification
    """
    ratios = compute_ratios(measurements)
    
    sh_ratio = ratios["shoulder_hip_ratio"]
    wh_ratio = ratios["waist_hip_ratio"]
    
    # =============================
    # RÈGLES DE CLASSIFICATION
    # =============================
    
    # Morphologie X (Sablier)
    # - Épaules ≈ Hanches (ratio proche de 1.0)
    # - Taille marquée (waist/hip < 0.80)
    if 0.95 <= sh_ratio <= 1.10 and wh_ratio < 0.80:
        morphology = "X"
        confidence = "high"
    
    # Morphologie V (Triangle inversé)
    # - Épaules nettement plus larges que hanches
    elif sh_ratio > 1.15:
        morphology = "V"
        confidence = "high" if sh_ratio > 1.25 else "medium"
    
    # Morphologie A (Triangle / Poire)
    # - Hanches plus larges que épaules
    elif sh_ratio < 0.90:
        morphology = "A"
        confidence = "high" if sh_ratio < 0.80 else "medium"
    
    # Morphologie H (Rectangle)
    # - Silhouette droite, taille peu marquée
    # - Épaules ≈ Hanches, mais taille non marquée
    elif 0.90 <= sh_ratio <= 1.15 and wh_ratio >= 0.80:
        morphology = "H"
        confidence = "medium"
    
    # Morphologie O (Ovale / Pomme)
    # - Taille très peu marquée
    # - Silhouette plus ronde
    else:
        morphology = "O"
        confidence = "low"
    
    return {
        "morphology": morphology,
        "ratios": {
            "shoulder_hip": round(ratios["shoulder_hip_ratio"], 3),
            "waist_hip": round(ratios["waist_hip_ratio"], 3),
            "shoulder_waist": round(ratios["shoulder_waist_ratio"], 3),
            "arm_leg": round(ratios["arm_leg_ratio"], 3)
        },
        "confidence": confidence
    }


def get_morphology_description(morphology: str) -> dict:
    """
    Retourne une description détaillée de la morphologie.
    
    Args:
        morphology: code morphologie ('V', 'A', 'H', 'X', 'O')
    
    Returns:
        dict avec description et recommandations
    """
    descriptions = {
        "V": {
            "name": "Triangle Inversé",
            "characteristics": "Épaules larges, hanches étroites, silhouette athlétique",
            "tips": "Équilibrer avec le bas du corps, mettre en valeur les jambes"
        },
        "A": {
            "name": "Triangle / Poire",
            "characteristics": "Hanches larges, épaules étroites, taille définie",
            "tips": "Équilibrer avec le haut du corps, mettre en valeur la taille"
        },
        "X": {
            "name": "Sablier",
            "characteristics": "Épaules et hanches équilibrées, taille marquée",
            "tips": "Mettre en valeur les courbes naturelles, cintrés recommandés"
        },
        "H": {
            "name": "Rectangle",
            "characteristics": "Silhouette droite, peu de différence entre mesures",
            "tips": "Créer des courbes, jouer avec les volumes et textures"
        },
        "O": {
            "name": "Ovale / Pomme",
            "characteristics": "Taille peu marquée, formes arrondies",
            "tips": "Créer une verticalité, allonger la silhouette"
        }
    }
    
    return descriptions.get(morphology, {
        "name": "Non défini",
        "characteristics": "Classification non disponible",
        "tips": "Consulter un expert"
    })
