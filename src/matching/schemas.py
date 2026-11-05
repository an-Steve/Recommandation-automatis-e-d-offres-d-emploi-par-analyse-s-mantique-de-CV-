"""
src/matching/schemas.py
Modèles de données Pydantic v2 pour les résultats de recommandation et de matching.
Structure directement exploitable par l'interface UI (Streamlit / FastAPI).
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class JobRecommendation(BaseModel):
    """
    Détail d'une offre d'emploi recommandée pour un candidat.
    """
    job_id: str = Field(..., description="Hash unique de l'offre")
    poste: str = Field(..., description="Intitulé du poste")
    company: str = Field(..., description="Entreprise recruteuse")
    location: str = Field(default="France", description="Localisation géographique")
    type_de_contrat: str = Field(..., description="Type de contrat (CDI, Stage, Alternance...)")
    secteur: str = Field(..., description="Secteur métier")
    source_url: Optional[str] = Field(default=None, description="Lien source de candidature")
    source: Optional[str] = Field(default=None, description="Origine du scraping (wttj, indeed, linkedin)")
    
    # Métriques de pertinence
    final_score: float = Field(..., description="Score final de matching normalisé [0.0, 1.0]")
    match_percentage: float = Field(..., description="Score final exprimé en pourcentage (ex: 88.5%)")
    rank: int = Field(..., description="Position dans le classement final (1, 2, ...)")
    
    # Décomposition des scores par canal
    channel_scores: Dict[str, float] = Field(
        default_factory=dict,
        description="Scores détaillés : dense (cosinus), sparse (bm25), skills (jaccard), rerank (cross-encoder)"
    )

    # Explicabilité des compétences
    matched_skills: List[str] = Field(default_factory=list, description="Compétences communes validées (Forces)")
    missing_skills: List[str] = Field(default_factory=list, description="Compétences manquantes (Skill Gaps)")
    extra_skills: List[str] = Field(default_factory=list, description="Compétences bonus du candidat")
    skill_coverage_rate: float = Field(default=0.0, description="Taux de couverture des compétences requises [0.0, 1.0]")
    
    # Critères académiques et séniorité
    niveau_etude_min: int = Field(default=0, description="Niveau d'études minimum requis (Bac+X)")
    experience_status: str = Field(default="conforme", description="Statut séniorité : conforme, acceptable, ecart")


class RecommendationResult(BaseModel):
    """
    Résultat complet de recommandation pour un profil candidat.
    """
    candidate_id: str = Field(..., description="Identifiant du candidat")
    candidate_name: str = Field(..., description="Nom complet du candidat")
    poste_cible: Optional[str] = Field(default=None, description="Poste recherché")
    domaine_cible: Optional[str] = Field(default=None, description="Domaine de spécialité")
    type_contrat_cible: Optional[str] = Field(default=None, description="Contrat souhaité")
    secteur_cible: Optional[str] = Field(default=None, description="Secteur attribué")
    
    total_eligible_offers: int = Field(..., description="Nombre d'offres éligibles après filtrage")
    execution_latency_ms: float = Field(..., description="Temps total d'exécution du matching en millisecondes")
    recommendations: List[JobRecommendation] = Field(default_factory=list, description="Top-K offres recommandées")
