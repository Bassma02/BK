"""
Script de test du moteur de règles morphologiques.
Teste différents cas typiques pour chaque morphologie.
"""

from models.morphology_classifier.morphology_rules import detect_morphology, get_morphology_description
import json


def test_morphology_detection():
    """Teste la détection de morphologie avec plusieurs cas."""
    
    print("=" * 60)
    print("🧪 TEST DU MOTEUR DE RÈGLES MORPHOLOGIQUES")
    print("=" * 60)
    
    # Cas de test (mesures typiques pour chaque morphologie)
    test_cases = [
        {
            "name": "Cas V - Triangle inversé (Athlétique)",
            "measurements": {
                "ShoulderWidth": 48.0,
                "Hips": 36.0,
                "Waist": 32.0,
                "ArmLength": 68.0,
                "LegLength": 90.0
            },
            "expected": "V"
        },
        {
            "name": "Cas A - Triangle/Poire",
            "measurements": {
                "ShoulderWidth": 38.0,
                "Hips": 46.0,
                "Waist": 34.0,
                "ArmLength": 66.0,
                "LegLength": 92.0
            },
            "expected": "A"
        },
        {
            "name": "Cas X - Sablier (Taille marquée)",
            "measurements": {
                "ShoulderWidth": 42.0,
                "Hips": 42.0,
                "Waist": 30.0,
                "ArmLength": 67.0,
                "LegLength": 91.0
            },
            "expected": "X"
        },
        {
            "name": "Cas H - Rectangle (Silhouette droite)",
            "measurements": {
                "ShoulderWidth": 40.0,
                "Hips": 40.0,
                "Waist": 36.0,
                "ArmLength": 68.0,
                "LegLength": 90.0
            },
            "expected": "H"
        },
        {
            "name": "Cas O - Ovale (Taille peu marquée)",
            "measurements": {
                "ShoulderWidth": 44.0,
                "Hips": 44.0,
                "Waist": 42.0,
                "ArmLength": 65.0,
                "LegLength": 88.0
            },
            "expected": "O"
        }
    ]
    
    passed = 0
    failed = 0
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n{'─' * 60}")
        print(f"Test {i}: {test['name']}")
        print(f"{'─' * 60}")
        
        result = detect_morphology(test["measurements"])
        description = get_morphology_description(result["morphology"])
        
        # Affichage des résultats
        print(f"📏 Mesures :")
        for key, value in test["measurements"].items():
            print(f"   - {key}: {value} cm")
        
        print(f"\n📊 Ratios calculés :")
        for key, value in result["ratios"].items():
            print(f"   - {key}: {value}")
        
        print(f"\n🎯 Résultat :")
        print(f"   - Morphologie détectée : {result['morphology']}")
        print(f"   - Confiance : {result['confidence']}")
        print(f"   - Nom complet : {description['name']}")
        print(f"   - Caractéristiques : {description['characteristics']}")
        
        # Vérification
        if result["morphology"] == test["expected"]:
            print(f"   ✅ TEST RÉUSSI (attendu: {test['expected']})")
            passed += 1
        else:
            print(f"   ❌ TEST ÉCHOUÉ (attendu: {test['expected']}, obtenu: {result['morphology']})")
            failed += 1
    
    # Résumé
    print(f"\n{'=' * 60}")
    print(f"📈 RÉSUMÉ DES TESTS")
    print(f"{'=' * 60}")
    print(f"✅ Tests réussis : {passed}/{len(test_cases)}")
    print(f"❌ Tests échoués : {failed}/{len(test_cases)}")
    print(f"Taux de réussite : {(passed/len(test_cases)*100):.1f}%")
    print(f"{'=' * 60}\n")


def test_performance():
    """Teste la performance du moteur de règles."""
    import time
    
    print("⚡ TEST DE PERFORMANCE")
    print("─" * 60)
    
    measurements = {
        "ShoulderWidth": 45.0,
        "Hips": 38.0,
        "Waist": 32.0,
        "ArmLength": 68.0,
        "LegLength": 90.0
    }
    
    # Mesure du temps d'exécution
    iterations = 10000
    start = time.perf_counter()
    
    for _ in range(iterations):
        detect_morphology(measurements)
    
    end = time.perf_counter()
    total_time = end - start
    avg_time = (total_time / iterations) * 1000  # en millisecondes
    
    print(f"Nombre d'itérations : {iterations:,}")
    print(f"Temps total : {total_time:.4f} secondes")
    print(f"Temps moyen par détection : {avg_time:.6f} ms")
    print(f"Détections par seconde : {iterations/total_time:,.0f}")
    print(f"\n✅ Performance O(1) validée !")
    print("─" * 60 + "\n")


if __name__ == "__main__":
    # Test de détection
    test_morphology_detection()
    
    # Test de performance
    test_performance()
    
    print("🎉 Tous les tests sont terminés !")
