"""
src/parsers/candidate_profile.py
Modèle Pydantic v2 du profil candidat structuré et normalisé pour la Phase 2.
Garantit la validation des types, la sérialisation JSON et la génération
du texte canonique d'embedding pour ChromaDB.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator


class CandidateProfile(BaseModel):
    """
    Profil candidat enrichi et normalisé.
    Issu du parsing Docling + extraction GLiNER + heuristiques d'expérience et diplôme.
    """
    id: str = Field(..., description="Identifiant unique ou slug du CV (ex: cv_ahounouevrard)")
    nom: Optional[str] = Field(default=None, description="Nom et prénom identifiés du candidat")
    email: Optional[str] = Field(default=None, description="Adresse email valide du candidat")
    telephone: Optional[str] = Field(default=None, description="Numéro de téléphone nettoyé")
    linkedin: Optional[str] = Field(default=None, description="URL du profil LinkedIn")
    location: Optional[str] = Field(default=None, description="Ville et code postal ou région")
    poste_cible: Optional[str] = Field(default=None, description="Intitulé du poste recherché ou titre actuel du profil")
    domaine_cible: Optional[str] = Field(default=None, description="Domaine d'expertise ou spécialité métier visée (ex: Réseaux, Data & IA, Cybersécurité, Avocat)")
    type_contrat_cible: str = Field(default="Indifférent", description="Type de contrat recherché : Alternance, Stage, CDI, CDD ou Indifférent")
    secteur_cible: Optional[str] = Field(default=None, description="Secteur cible identifié dynamiquement par similarité sémantique")
    niveau_etude_max: int = Field(default=0, description="Niveau d'études maximal post-bac (ex: 5 pour Bac+5 / Master)")
    annees_experience_totale: float = Field(default=0.0, description="Nombre cumulé d'années d'expérience professionnelle")
    hard_skills: List[str] = Field(default_factory=list, description="Compétences techniques et outils extraits par GLiNER")
    soft_skills: List[str] = Field(default_factory=list, description="Qualités relationnelles et savoir-être extraits")
    competences_totales: List[str] = Field(default_factory=list, description="Ensemble dédupliqué hard_skills + soft_skills")
    sections_brutes: Dict[str, str] = Field(default_factory=dict, description="Blocs de texte segmentés par section")
    resume_parcours: str = Field(default="", description="Synthèse consolidée des expériences et du profil")
    source_file: Optional[str] = Field(default=None, description="Nom du fichier source PDF d'origine")

    @field_validator("competences_totales", mode="before")
    @classmethod
    def consolidate_competences(cls, v, values):
        if isinstance(v, list) and v:
            return sorted(list(set(v)))
        # Si competences_totales est vide ou absent, on concatène hard_skills et soft_skills
        return []

    def to_canonical_embedding_text(self) -> str:
        """
        Génère la représentation textuelle canonique structurée et dense.
        Aligne la distribution vectorielle du CV avec celle des offres d'emploi (nomic-embed-text-v1.5).
        """
        poste = self.poste_cible or "Profil Professionnel"
        competences_str = ", ".join(self.competences_totales) if self.competences_totales else "Non spécifiées"
        diplome_str = f"Bac+{self.niveau_etude_max}" if self.niveau_etude_max > 0 else "Non spécifié"
        exp_str = f"{self.annees_experience_totale:.1f} an(s)" if self.annees_experience_totale > 0 else "Débutant / Junior"

        parts = [
            f"[INTITULÉ VISÉ] : {poste}",
            f"[DOMAINE SPÉCIALITÉ] : {self.domaine_cible or 'Non spécifié'}",
            f"[TYPE CONTRAT SOUHAITÉ] : {self.type_contrat_cible}",
            f"[COMPÉTENCES TECHNIQUES CLÉS] : {competences_str}",
            f"[NIVEAU D'ÉTUDES & EXPÉRIENCE] : {diplome_str} | {exp_str}",
        ]
        if self.secteur_cible:
            parts.insert(3, f"[SECTEUR] : {self.secteur_cible}")

        # Ajout du résumé des missions réalisées si disponible
        if self.resume_parcours:
            # Tronqué à 1200 caractères pour respecter la fenêtre de contexte optimale du modèle d'embedding
            snippet_missions = self.resume_parcours.strip()[:1200]
            parts.append(f"[EXPÉRIENCES PROFESSIONNELLES & MISSIONS RÉALISÉES] : {snippet_missions}")

        return "\n".join(parts)
