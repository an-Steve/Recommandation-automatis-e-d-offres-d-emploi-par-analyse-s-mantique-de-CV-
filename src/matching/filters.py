"""
src/matching/filters.py
Module de filtrage déterministe d'éligibilité pour le moteur de matching (Phase 3 - Étage 1).
Applique les filtres structurels obligatoires :
1. Type de contrat (Alternance, Stage, CDI, CDD, Indifférent).
2. Secteur / Domaine métier (it_data, finance_gestion, etc.).

Comporte un mode strict et un mode de repli automatique (fallback adaptatif)
pour garantir qu'un candidat obtienne toujours un ensemble pertinent d'offres éligibles.
"""

import logging
import re
import unicodedata
from typing import List, Dict, Any, Optional, Set, Tuple

logger = logging.getLogger(__name__)

def _strip_accents(text: str) -> str:
    """Supprime les accents et convertit en minuscules."""
    if not text:
        return ""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()

# Normalisation canonique des contrats reconnus
CONTRACT_MAPPINGS = {
    "alternance": {"Alternance"},
    "apprentissage": {"Alternance"},
    "contrat pro": {"Alternance"},
    "stage": {"Stage"},
    "stagiaire": {"Stage"},
    "cdi": {"CDI"},
    "cdd": {"CDD / Freelance", "CDD Temps partiel"},
    "freelance": {"CDD / Freelance"},
    "temps partiel": {"Temps partiel", "CDD Temps partiel"},
    "indifférent": None,  # Accepte tous les contrats
    "indifferent": None,
}

# Racines de mots-clés normalisées sans accents
DOMAIN_TO_SECTOR_KEYWORDS = {
    "it_data": [
        "data", "ia", "intelligence artificielle", "python", "machine learning", "deep learning",
        "developpeur", "developer", "logiciel", "web", "cloud", "devops", "systeme", "reseau",
        "cyber", "securite", "fullstack", "backend", "frontend", "informatique", "it"
    ],
    "rh_juridique": [
        "droit", "juridique", "juriste", "avocat", "ressources humaines", "recrutement",
        "talent", "paie", "rh", "social"
    ],
    "finance_gestion": [
        "finance", "comptable", "comptabilite", "gestion", "audit", "controle de gestion",
        "banque", "tresorerie", "fiscalite", "fiscal"
    ],
    "commerce_marketing": [
        "marketing", "communication", "vente", "commercial", "business", "growth",
        "e-commerce", "content", "community", "relation client"
    ],
    "industrie_ingenierie": [
        "ingenieur", "mecanique", "electronique", "electrotechnique", "automatisme",
        "production", "qualite", "maintenance", "process", "energie"
    ],
    "sante_medical": [
        "sante", "medical", "infirmier", "biologie", "pharmacie", "clinique", "soin"
    ],
    "btp_construction": [
        "btp", "chantier", "travaux", "genie civil", "batiment", "architecte", "conducteur de travaux"
    ],
}


class EligibilityFilter:
    """
    Filtre déterministe d'éligibilité pour restreindre l'espace de recherche des offres.
    """

    @staticmethod
    def normalize_contract(contract_input: Optional[str]) -> Optional[str]:
        """Normalise une chaîne de contrat brute vers une clé canonique."""
        if not contract_input:
            return None
        c_clean = contract_input.lower().strip()
        for key in CONTRACT_MAPPINGS:
            if key in c_clean:
                return key
        return None

    @staticmethod
    def infer_sector_from_domain(domain_or_title: Optional[str]) -> Optional[str]:
        """Déduit le secteur d'activité le plus probable à partir d'un intitulé ou domaine."""
        if not domain_or_title:
            return None
        text = _strip_accents(domain_or_title)
        for sector, keywords in DOMAIN_TO_SECTOR_KEYWORDS.items():
            for kw in keywords:
                # Vérifie correspondance mot entier ou racine pluriel (ex: reseau -> reseaux, systeme -> systemes)
                kw_norm = _strip_accents(kw)
                pattern = r"\b" + re.escape(kw_norm) + r"(?:s|x)?\b"
                if re.search(pattern, text):
                    return sector
        return None

    @classmethod
    def get_allowed_contracts(cls, candidate_contract: Optional[str]) -> Optional[Set[str]]:
        """
        Retourne l'ensemble des valeurs de 'type_de_contrat' autorisées dans la base.
        Si None, tous les contrats sont acceptés.
        """
        norm = cls.normalize_contract(candidate_contract)
        if not norm or norm not in CONTRACT_MAPPINGS:
            return None
        return CONTRACT_MAPPINGS[norm]

    @classmethod
    def filter_offers(
        cls,
        offers: List[Dict[str, Any]],
        type_contrat_cible: Optional[str] = None,
        secteur_cible: Optional[str] = None,
        domaine_cible: Optional[str] = None,
        min_results_threshold: int = 5,
        strict_contract: bool = True
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Filtre une liste d'offres (dictionnaires) selon le contrat et le secteur.
        
        Args:
            offers: Liste de dictionnaires d'offres (doivent contenir 'type_de_contrat' et 'secteur').
            type_contrat_cible: Contrat recherché par le candidat (ex: 'Alternance', 'Stage', 'CDI').
            secteur_cible: Secteur explicite (ex: 'it_data').
            domaine_cible: Domaine métier textuel pour inférence du secteur si absent.
            min_results_threshold: Nombre minimal d'offres souhaité avant de déclencher un assouplissement.
            strict_contract: Si True, ne déroge JAMAIS au type de contrat même en cas de repli.
            
        Returns:
            Tuple: (liste_offres_filtrees, metadonnees_filtrage)
        """
        if not offers:
            return [], {"total_in": 0, "total_out": 0, "relaxed": False}

        # 1. Résolution du contrat autorisé
        allowed_contracts = cls.get_allowed_contracts(type_contrat_cible)

        # 2. Résolution du secteur cible
        resolved_sector = secteur_cible
        if not resolved_sector and domaine_cible:
            resolved_sector = cls.infer_sector_from_domain(domaine_cible)

        meta = {
            "total_in": len(offers),
            "requested_contract": type_contrat_cible,
            "allowed_contracts": list(allowed_contracts) if allowed_contracts else "all",
            "resolved_sector": resolved_sector,
            "relaxed": False,
            "relaxation_reason": None,
        }

        # Étape 1 : Filtrage Strict (Contrat + Secteur)
        strict_results = []
        for o in offers:
            c_val = o.get("type_de_contrat") or o.get("metadata", {}).get("type_de_contrat")
            s_val = o.get("secteur") or o.get("metadata", {}).get("secteur")

            # Vérification contrat
            if allowed_contracts is not None and c_val not in allowed_contracts:
                continue

            # Vérification secteur
            if resolved_sector and s_val and s_val != resolved_sector:
                continue

            strict_results.append(o)

        # Si le filtrage strict produit suffisamment d'offres, on le retourne directement
        if len(strict_results) >= min_results_threshold:
            meta["total_out"] = len(strict_results)
            return strict_results, meta

        # Étape 2 : Assouplissement adaptatif (Relaxation du Secteur en priorité)
        # On maintient le contrat strict si demandé (un stagiaire ne veut jamais de CDI)
        relaxed_results = []
        for o in offers:
            c_val = o.get("type_de_contrat") or o.get("metadata", {}).get("type_de_contrat")
            if strict_contract and allowed_contracts is not None and c_val not in allowed_contracts:
                continue
            relaxed_results.append(o)

        meta["relaxed"] = True
        meta["relaxation_reason"] = (
            f"Filtre strict trop restrictif ({len(strict_results)} offres trouvées < seuil {min_results_threshold}). "
            f"Élargissement du secteur en maintenant le contrat '{type_contrat_cible}'."
        )
        meta["total_out"] = len(relaxed_results)

        # Si même avec assouplissement c'est vide et strict_contract=False, on rend tout
        if not relaxed_results and not strict_contract:
            meta["total_out"] = len(offers)
            return offers, meta

        return relaxed_results, meta
