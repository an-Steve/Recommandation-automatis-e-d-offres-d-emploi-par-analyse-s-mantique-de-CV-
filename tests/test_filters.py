"""
tests/test_filters.py
Suite de tests pour les filtres d'éligibilité (Phase 3 - Étape 1).
Vérifie la robustesse de :
1. La normalisation des types de contrats (Alternance, Stage, CDI, CDD, Indifférent).
2. L'inférence déterministe des secteurs cibles à partir d'intitulés de poste.
3. Le filtrage strict des offres (un alternant ne reçoit JAMAIS de CDI).
4. Le repli adaptatif (relaxation du secteur si le pool est trop restreint tout en maintenant le contrat strict).
"""

import sys
from pathlib import Path

# Encodage sécurisé Windows console
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.matching.filters import EligibilityFilter


def test_contract_normalization():
    print("\n🧪 TEST 1 : Normalisation des types de contrats...")
    assert EligibilityFilter.normalize_contract("Alternance") == "alternance"
    assert EligibilityFilter.normalize_contract("recherche apprentissage") == "apprentissage"
    assert EligibilityFilter.normalize_contract("Stage de fin d'études") == "stage"
    assert EligibilityFilter.normalize_contract("CDI temps plein") == "cdi"
    assert EligibilityFilter.normalize_contract("CDD 6 mois") == "cdd"
    assert EligibilityFilter.normalize_contract("Indifférent") == "indifférent"
    assert EligibilityFilter.normalize_contract(None) is None
    print("✅ TEST 1 VALIDÉ : Contrats normalisés avec exactitude.")


def test_domain_to_sector_inference():
    print("\n🧪 TEST 2 : Inférence du secteur à partir de l'intitulé/domaine...")
    assert EligibilityFilter.infer_sector_from_domain("Alternance en Data Science et IA") == "it_data"
    assert EligibilityFilter.infer_sector_from_domain("Administration systèmes & réseaux") == "it_data"
    assert EligibilityFilter.infer_sector_from_domain("Avocat droit des affaires et fiscalité") == "rh_juridique"
    assert EligibilityFilter.infer_sector_from_domain("Contrôleur de gestion junior") == "finance_gestion"
    assert EligibilityFilter.infer_sector_from_domain("Ingénieur mécanique et automatisme") == "industrie_ingenierie"
    assert EligibilityFilter.infer_sector_from_domain("Infirmier en bloc opératoire") == "sante_medical"
    print("✅ TEST 2 VALIDÉ : Inférence syntaxique des secteurs confirmée.")


def test_strict_contract_filtering():
    print("\n🧪 TEST 3 : Filtrage strict des contrats...")
    mock_offers = [
        {"id": "off_1", "poste": "Data Scientist", "type_de_contrat": "Alternance", "secteur": "it_data"},
        {"id": "off_2", "poste": "Data Engineer", "type_de_contrat": "CDI", "secteur": "it_data"},
        {"id": "off_3", "poste": "Stage NLP", "type_de_contrat": "Stage", "secteur": "it_data"},
        {"id": "off_4", "poste": "Juriste Droit Social", "type_de_contrat": "CDI", "secteur": "rh_juridique"},
        {"id": "off_5", "poste": "Comptable", "type_de_contrat": "CDD / Freelance", "secteur": "finance_gestion"},
    ]

    # Candidat cherchant une Alternance en IT/Data
    filtered, meta = EligibilityFilter.filter_offers(
        offers=mock_offers,
        type_contrat_cible="Alternance",
        secteur_cible="it_data",
        min_results_threshold=1
    )

    assert len(filtered) == 1
    assert filtered[0]["id"] == "off_1"
    assert filtered[0]["type_de_contrat"] == "Alternance"
    print(f"✅ TEST 3 VALIDÉ : Seules les offres en Alternance ont été retenues ({len(filtered)} offre).")


def test_adaptive_relaxation_mechanism():
    print("\n🧪 TEST 4 : Mécanisme d'assouplissement adaptatif (relaxation secteur)...")
    # Simulation : Beaucoup d'offres en Alternance mais seulement 1 en rh_juridique
    mock_offers = [
        {"id": "off_alt_rh_1", "poste": "Assistant RH", "type_de_contrat": "Alternance", "secteur": "rh_juridique"},
        {"id": "off_alt_it_1", "poste": "Dev Python", "type_de_contrat": "Alternance", "secteur": "it_data"},
        {"id": "off_alt_it_2", "poste": "Data Analyst", "type_de_contrat": "Alternance", "secteur": "it_data"},
        {"id": "off_alt_com_1", "poste": "Marketing", "type_de_contrat": "Alternance", "secteur": "commerce_marketing"},
        {"id": "off_cdi_rh_1", "poste": "Juriste Senior", "type_de_contrat": "CDI", "secteur": "rh_juridique"},
    ]

    # Seuil minimal = 3 offres. En rh_juridique strict, il n'y en a qu'1.
    # L'algorithme doit détendre le secteur mais MAINTENIR le contrat Alternance strict !
    filtered, meta = EligibilityFilter.filter_offers(
        offers=mock_offers,
        type_contrat_cible="Alternance",
        secteur_cible="rh_juridique",
        min_results_threshold=3,
        strict_contract=True
    )

    assert meta["relaxed"] is True
    assert len(filtered) == 4  # Les 4 alternances
    # Vérification qu'AUCUN CDI ne s'est infiltré
    for o in filtered:
        assert o["type_de_contrat"] == "Alternance", f"Erreur : une offre non-alternance est passée ({o})"
    print(f"✅ TEST 4 VALIDÉ : Assouplissement réussi avec préservation stricte du contrat ({len(filtered)} offres).")


if __name__ == "__main__":
    print("=" * 80)
    print("🚀 VALIDATION DES FILTRES D'ÉLIGIBILITÉ (PHASE 3 - ÉTAPE 1)")
    print("=" * 80)
    test_contract_normalization()
    test_domain_to_sector_inference()
    test_strict_contract_filtering()
    test_adaptive_relaxation_mechanism()
    print("\n🎯 TOUS LES TESTS DE FILTRAGE SONT VALIDÉS À 100% !")
