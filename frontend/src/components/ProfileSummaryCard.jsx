import React, { useEffect, useMemo, useState } from "react";
import {
  User,
  Briefcase,
  GraduationCap,
  MapPin,
  Languages,
  Award,
  Pencil,
  Check,
  X,
  Plus,
  RefreshCw,
  ChevronDown,
  ChevronUp
} from "lucide-react";

const DEGREE_LABEL = {
  0: "Non précisé",
  2: "Bac+2",
  3: "Bac+3",
  4: "Bac+4",
  5: "Bac+5",
  8: "Doctorat"
};

const DIPLOMA_RE = /^(?:sti2d|bac(?:\s*\+?\s*\d)?|baccalaur[eé]at|brevet|master|licence|but|dut|bts|doctorat)$/i;
const CERT_RE = /^(?:toeic|toefl|ielts|ket|pet|fce|cae|voltaire|pix|ccna)(?:\s+\d+)?$/i;

const LANG_KEYWORDS = [
  "python", "java", "javascript", "typescript", "c++", "c#", "c", "sql",
  "r", "html", "css", "bash", "shell", "php", "go", "rust", "kotlin", "swift", "scala", "matlab"
];
const IA_DATA_KEYWORDS = [
  "ia", "ai", "machine learning", "deep learning", "nlp", "llm", "rag", "pytorch",
  "tensorflow", "keras", "scikit-learn", "sklearn", "pandas", "numpy", "spark",
  "langgraph", "langchain", "chromadb", "fastembed", "power bi", "tableau",
  "data", "hugging face", "transformers", "opencv", "spacy", "gliner", "xgboost"
];
const WEB_MOBILE_KEYWORDS = [
  "react", "next.js", "nextjs", "vue", "angular", "node.js", "nodejs", "express",
  "flask", "fastapi", "django", "tailwind", "bootstrap", "react native", "flutter",
  "android", "ios", "rest", "api", "graphql", "vite", "nginx"
];
const TOOLS_KEYWORDS = [
  "git", "github", "gitlab", "docker", "kubernetes", "linux", "azure", "aws",
  "gcp", "postgresql", "postgres", "mysql", "mongodb", "redis", "jupyter",
  "vs code", "vscode", "jira", "figma", "excel", "office", "ci/cd", "jenkins"
];

function sanitizeTargetRole(rawRole) {
  if (!rawRole) return "";
  const trimmed = String(rawRole).trim();
  if (!trimmed) return "";
  const looksLikeDateRange = /(?:19|20)\d{2}\s*[-–—]/.test(trimmed) || /^(?:janv|f[eé]v|mars|avr|mai|juin|juil|ao[uû]t|sept|oct|nov|d[eé]c)/i.test(trimmed);
  if (looksLikeDateRange) return "";
  return trimmed;
}

function classifySkill(skill) {
  const s = skill.toLowerCase();
  if (LANG_KEYWORDS.some((k) => s === k || s.includes(k))) return "Langages";
  if (IA_DATA_KEYWORDS.some((k) => s.includes(k))) return "IA et données";
  if (WEB_MOBILE_KEYWORDS.some((k) => s.includes(k))) return "Web et mobile";
  if (TOOLS_KEYWORDS.some((k) => s.includes(k))) return "Outils";
  return "Autres";
}

export default function ProfileSummaryCard({
  profile,
  selectedContracts = [],
  isLoading = false,
  onRerunWithOverrides
}) {
  const rawSkills = profile?.competences || profile?.competences_totales || [];
  const rawSoftSkills = profile?.soft_skills || [];

  // Séparer diplômes / certifications parfois remontés dans competences
  const { cleanSkills, extraDiplomas, extraCerts } = useMemo(() => {
    const clean = [];
    const diplomas = [];
    const certs = [];
    for (const s of rawSkills) {
      if (DIPLOMA_RE.test(s.trim())) {
        diplomas.push(s.trim());
      } else if (CERT_RE.test(s.trim())) {
        certs.push(s.trim());
      } else {
        clean.push(s);
      }
    }
    return { cleanSkills: clean, extraDiplomas: diplomas, extraCerts: certs };
  }, [rawSkills]);

  const [isEditing, setIsEditing] = useState(false);
  const [showAllSkills, setShowAllSkills] = useState(false);
  const [draftDomain, setDraftDomain] = useState(profile?.domain || "");
  const [draftRole, setDraftRole] = useState(sanitizeTargetRole(profile?.target_role || profile?.poste_cible));
  const [draftSkills, setDraftSkills] = useState(cleanSkills);
  const [newSkillInput, setNewSkillInput] = useState("");

  useEffect(() => {
    setDraftDomain(profile?.domain || "");
    setDraftRole(sanitizeTargetRole(profile?.target_role || profile?.poste_cible));
    setDraftSkills(cleanSkills);
    setIsEditing(false);
  }, [profile, cleanSkills]);

  const groupedSkills = useMemo(() => {
    const groups = {
      "Langages": [],
      "IA et données": [],
      "Web et mobile": [],
      "Outils": [],
      "Qualités personnelles": [...rawSoftSkills],
      "Autres": []
    };
    for (const s of draftSkills) {
      groups[classifySkill(s)].push(s);
    }
    return Object.entries(groups).filter(([, items]) => items.length > 0);
  }, [draftSkills, rawSoftSkills]);

  const totalSkillsCount = draftSkills.length + rawSoftSkills.length;
  const visibleLimitPerCat = showAllSkills ? 999 : 4;

  const domainText = profile?.domain || "Non précisé";
  const roleText = sanitizeTargetRole(profile?.target_role || profile?.poste_cible) || "Non précisé";
  const contractsList = selectedContracts.length > 0
    ? selectedContracts
    : (profile?.desired_contract_types?.length > 0
      ? profile.desired_contract_types
      : (profile?.cv_contract_type ? [profile.cv_contract_type] : []));
  const contractText = contractsList.length > 0 ? contractsList.join(", ") : "Non précisé";
  const availabilityText = profile?.availability_date || "Non précisé";

  const degreeNum = profile?.parcours_academique ?? profile?.niveau_etude_max ?? 0;
  const degreeBase = DEGREE_LABEL[degreeNum] || `Bac+${degreeNum}`;
  const degreeWithStatus = degreeNum > 0 && profile?.education_in_progress ? `${degreeBase} en cours` : degreeBase;
  const detailParts = [profile?.education_detail || null, ...extraDiplomas].filter(Boolean);
  const educationText = degreeNum > 0
    ? (detailParts.length > 0 ? `${degreeWithStatus} (${detailParts.join(" · ")})` : degreeWithStatus)
    : (detailParts.length > 0 ? detailParts.join(" · ") : "Non précisé");

  const otherExperiences = profile?.other_experiences || [];

  const expYears = profile?.total_experience_years ?? profile?.annees_experience_totale ?? 0;
  const breakdown = profile?.experience_breakdown || {};
  const breakdownLabels = [
    breakdown.alternance ? `Alternance : ${breakdown.alternance} an(s)` : null,
    breakdown.stages ? `Stages : ${breakdown.stages} an(s)` : null,
    breakdown.emplois ? `Emplois : ${breakdown.emplois} an(s)` : null
  ].filter(Boolean);

  const locationText = profile?.location || "Non précisé";
  const languagesText = (profile?.spoken_languages || []).length > 0
    ? profile.spoken_languages.join(" · ")
    : "Non précisé";
  const certsAll = Array.from(new Set([...(profile?.certifications || []), ...extraCerts]));
  const certsText = certsAll.length > 0 ? certsAll.join(" · ") : "Non précisé";

  const handleAddSkill = () => {
    const val = newSkillInput.trim();
    if (!val) return;
    if (!draftSkills.some((s) => s.toLowerCase() === val.toLowerCase())) {
      setDraftSkills((prev) => [...prev, val]);
    }
    setNewSkillInput("");
  };

  const handleRemoveSkill = (skillToRemove) => {
    setDraftSkills((prev) => prev.filter((s) => s !== skillToRemove));
  };

  const handleApplyCorrections = () => {
    if (!onRerunWithOverrides) return;
    onRerunWithOverrides({
      domain: draftDomain.trim(),
      target_role: draftRole.trim(),
      competences: draftSkills
    });
    setIsEditing(false);
  };

  return (
    <div className="border border-[#C6E4DA] rounded-xl p-5 bg-[#F2FBF7] space-y-4">
      {/* En-tête */}
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-[#C6E4DA]">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-[#1F6F54] text-white flex items-center justify-center">
            <User className="w-4 h-4" />
          </div>
          <h5 className="font-semibold text-sm text-[#1A1A1A] font-serif">
            Votre profil tel que nous l'avons compris
          </h5>
        </div>

        <button
          type="button"
          onClick={() => setIsEditing((prev) => !prev)}
          className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-medium bg-white border border-[#C6E4DA] text-[#1F6F54] hover:bg-[#E8F4F0] transition-colors cursor-pointer"
        >
          {isEditing ? <X className="w-3.5 h-3.5" /> : <Pencil className="w-3.5 h-3.5" />}
          <span>{isEditing ? "Annuler" : "Corriger mon profil"}</span>
        </button>
      </div>

      {/* Mode édition manuelle */}
      {isEditing ? (
        <div className="bg-white border border-[#C6E4DA] rounded-lg p-4 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] font-semibold text-[#1A1A1A] mb-1">
                Domaine
              </label>
              <input
                type="text"
                value={draftDomain}
                onChange={(e) => setDraftDomain(e.target.value)}
                placeholder="ex. Intelligence Artificielle & Data"
                className="w-full bg-[#F6F6F4] border border-[#E4E4E0] rounded-md px-3 py-1.5 text-xs text-[#1A1A1A] focus:outline-none focus:border-[#1F6F54]"
              />
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-[#1A1A1A] mb-1">
                Poste visé
              </label>
              <input
                type="text"
                value={draftRole}
                onChange={(e) => setDraftRole(e.target.value)}
                placeholder="ex. Data Scientist / Développeur Full Stack"
                className="w-full bg-[#F6F6F4] border border-[#E4E4E0] rounded-md px-3 py-1.5 text-xs text-[#1A1A1A] focus:outline-none focus:border-[#1F6F54]"
              />
            </div>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-[#1A1A1A] mb-1.5">
              Compétences ({draftSkills.length})
            </label>
            <div className="flex flex-wrap gap-1.5 mb-2.5">
              {draftSkills.map((s) => (
                <span
                  key={s}
                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-[#E8F4F0] text-[#1F6F54] border border-[#C6E4DA] text-[11px] font-medium"
                >
                  <span>{s}</span>
                  <button
                    type="button"
                    onClick={() => handleRemoveSkill(s)}
                    className="hover:text-[#B91C1C] cursor-pointer"
                    title="Supprimer"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              ))}
            </div>

            <div className="flex gap-2">
              <input
                type="text"
                value={newSkillInput}
                onChange={(e) => setNewSkillInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    handleAddSkill();
                  }
                }}
                placeholder="Ajouter une compétence (ex. PyTorch, React)..."
                className="flex-1 bg-[#F6F6F4] border border-[#E4E4E0] rounded-md px-3 py-1.5 text-xs text-[#1A1A1A] focus:outline-none focus:border-[#1F6F54]"
              />
              <button
                type="button"
                onClick={handleAddSkill}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-md text-xs font-medium bg-[#E8F4F0] text-[#1F6F54] border border-[#C6E4DA] hover:bg-[#D5ECE4] cursor-pointer"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Ajouter</span>
              </button>
            </div>
          </div>

          <div className="flex justify-end pt-1">
            <button
              type="button"
              disabled={isLoading}
              onClick={handleApplyCorrections}
              className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg text-xs font-medium bg-[#1F6F54] hover:bg-[#185943] text-white transition-colors disabled:opacity-50 cursor-pointer"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Relancer les recommandations avec mes corrections</span>
            </button>
          </div>
        </div>
      ) : (
        <>
          {/* Grille d'informations structurées */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            <div className="bg-white rounded-lg p-3 border border-[#E4E4E0]">
              <span className="text-[11px] text-[#777777] block mb-0.5">Domaine</span>
              <span className="text-xs font-semibold text-[#1A1A1A] block">{domainText}</span>
            </div>

            <div className="bg-white rounded-lg p-3 border border-[#E4E4E0]">
              <span className="text-[11px] text-[#777777] block mb-0.5">Poste visé</span>
              <span className="text-xs font-semibold text-[#1A1A1A] block">{roleText}</span>
            </div>

            <div className="bg-white rounded-lg p-3 border border-[#E4E4E0]">
              <span className="text-[11px] text-[#777777] block mb-0.5">Contrat & Disponibilité</span>
              <span className="text-xs font-semibold text-[#1A1A1A] block">
                {contractText} · {availabilityText}
              </span>
            </div>

            <div className="bg-white rounded-lg p-3 border border-[#E4E4E0]">
              <span className="text-[11px] text-[#777777] flex items-center gap-1 mb-0.5">
                <GraduationCap className="w-3 h-3 text-[#1F6F54]" />
                <span>Études & Formation</span>
              </span>
              <span className="text-xs font-semibold text-[#1A1A1A] block">{educationText}</span>
            </div>

            <div className="bg-white rounded-lg p-3 border border-[#E4E4E0]">
              <span className="text-[11px] text-[#777777] flex items-center gap-1 mb-0.5">
                <Briefcase className="w-3 h-3 text-[#1F6F54]" />
                <span>Expérience dans la tech</span>
              </span>
              <span className="text-xs font-semibold text-[#1A1A1A] block">
                {expYears > 0 ? `${expYears} an(s)` : "Non précisé"}
              </span>
              {breakdownLabels.length > 0 && (
                <span className="text-[11px] text-[#555555] block mt-0.5">
                  {breakdownLabels.join(" · ")}
                </span>
              )}
              {otherExperiences.length > 0 && (
                <span className="text-[11px] text-[#555555] block mt-1 pt-1 border-t border-[#E4E4E0]">
                  <strong className="text-[#1A1A1A]">Autre expérience :</strong> {otherExperiences.join(" · ")}
                </span>
              )}
            </div>

            <div className="bg-white rounded-lg p-3 border border-[#E4E4E0] space-y-1">
              <div className="flex items-center gap-1 text-[11px] text-[#777777]">
                <MapPin className="w-3 h-3 text-[#1F6F54]" />
                <span>Localisation :</span>
                <span className="font-semibold text-[#1A1A1A]">{locationText}</span>
              </div>
              <div className="flex items-center gap-1 text-[11px] text-[#777777]">
                <Languages className="w-3 h-3 text-[#1F6F54]" />
                <span>Langues :</span>
                <span className="font-semibold text-[#1A1A1A]">{languagesText}</span>
              </div>
              <div className="flex items-center gap-1 text-[11px] text-[#777777]">
                <Award className="w-3 h-3 text-[#1F6F54]" />
                <span>Certifications :</span>
                <span className="font-semibold text-[#1A1A1A]">{certsText}</span>
              </div>
            </div>
          </div>

          {/* Compétences regroupées par catégorie */}
          {groupedSkills.length > 0 && (
            <div className="bg-white rounded-lg p-3.5 border border-[#E4E4E0] space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-[#1A1A1A]">
                  Compétences extraites ({totalSkillsCount})
                </span>
                {totalSkillsCount > 12 && (
                  <button
                    type="button"
                    onClick={() => setShowAllSkills((prev) => !prev)}
                    className="inline-flex items-center gap-1 text-xs font-medium text-[#1F6F54] hover:underline cursor-pointer"
                  >
                    <span>{showAllSkills ? "Réduire" : `Voir tout (${totalSkillsCount})`}</span>
                    {showAllSkills ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                  </button>
                )}
              </div>

              <div className="space-y-2">
                {groupedSkills.map(([category, items]) => {
                  const visibleItems = items.slice(0, visibleLimitPerCat);
                  const hiddenCount = items.length - visibleItems.length;
                  return (
                    <div key={category} className="flex flex-wrap items-center gap-1.5">
                      <span className="text-[11px] font-semibold text-[#1F6F54] min-w-[130px]">
                        {category} :
                      </span>
                      {visibleItems.map((s) => (
                        <span
                          key={s}
                          className="px-2 py-0.5 rounded bg-[#E8F4F0] text-[#1F6F54] border border-[#C6E4DA] text-[11px] font-medium"
                        >
                          {s}
                        </span>
                      ))}
                      {hiddenCount > 0 && (
                        <span className="text-[11px] text-[#777777]">
                          +{hiddenCount}
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
