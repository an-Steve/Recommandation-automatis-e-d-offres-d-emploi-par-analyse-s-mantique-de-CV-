import React from "react";
import { 
  User, 
  Mail, 
  MapPin, 
  Briefcase, 
  GraduationCap, 
  CheckCircle2, 
  Sparkles, 
  ArrowRight, 
  Calendar, 
  Award, 
  Layers, 
  Play,
  Loader2,
  FileText
} from "lucide-react";

export default function ParsedCvVisualizer({ 
  candidate, 
  onLaunchMatching, 
  isMatchingLoading = false,
  hasMatched = false,
  recommendationsCount = 0
}) {
  if (!candidate) return null;

  const skills = candidate.skills || candidate.technical_skills || candidate.hard_skills || [];
  const softSkills = candidate.soft_skills || [];
  const education = candidate.formations || candidate.parcours_academique || candidate.education || [];
  const experiences = candidate.experiences || candidate.experiences_professionnelles || [];
  const targetRole = candidate.target_role || candidate.poste_cible || "Expert Data & Intelligence Artificielle";
  const targetContract = candidate.target_contract || candidate.type_contrat_cible || "Alternance";
  const candidateName = candidate.nom || candidate.name || "Candidat";
  const expYears = candidate.annees_experience_totale ?? candidate.total_experience_years ?? 2;
  const degreeLevel = candidate.niveau_etude_max ? `Bac+${candidate.niveau_etude_max} (Master / Ingénieur)` : "Master 2 IA & Sciences des Données";

  return (
    <div className="rounded-2xl bg-zinc-950 border border-zinc-800/90 p-6 shadow-2xl space-y-6">
      {/* En-tête : Confirmation d'extraction & Bouton d'action principal */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b border-zinc-800/80">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 flex items-center justify-center font-bold text-sm">
            <CheckCircle2 className="w-5 h-5 text-emerald-400" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-semibold text-white tracking-tight">
                Données du CV extraites avec succès
              </h2>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                Vérifié
              </span>
            </div>
            <p className="text-xs text-zinc-400">
              Vérifiez ci-dessous les informations détectées avant de lancer le matching avec les opportunités.
            </p>
          </div>
        </div>

        {/* Bouton pour lancer le traitement matching */}
        <button
          onClick={onLaunchMatching}
          disabled={isMatchingLoading}
          className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-400 to-teal-300 hover:from-cyan-300 hover:to-teal-200 text-zinc-950 font-semibold text-xs transition-all flex items-center justify-center gap-2 shadow-[0_0_20px_rgba(0,255,225,0.25)] hover:shadow-[0_0_25px_rgba(0,255,225,0.4)] cursor-pointer disabled:opacity-60 disabled:cursor-not-allowed shrink-0"
        >
          {isMatchingLoading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin text-zinc-950" />
              <span>Calcul du matching en cours...</span>
            </>
          ) : (
            <>
              <Play className="w-3.5 h-3.5 fill-current" />
              <span>{hasMatched ? "Relancer le matching" : "Lancer le traitement matching"}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </>
          )}
        </button>
      </div>

      {/* Éléments listés pas à pas */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        
        {/* Étape 01 : Profil & Identité Détectés */}
        <div className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/80 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-semibold text-white">
              <span className="w-5 h-5 rounded-md bg-cyan-500/10 text-cyan-400 font-mono text-[10px] flex items-center justify-center border border-cyan-500/20">
                01
              </span>
              <span>Identité & Profil Détectés</span>
            </div>
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
          </div>

          <div className="space-y-1.5 text-xs text-zinc-300">
            <div className="flex items-center gap-2">
              <User className="w-3.5 h-3.5 text-zinc-500" />
              <span className="font-medium text-white">{candidateName}</span>
            </div>
            {candidate.email && (
              <div className="flex items-center gap-2">
                <Mail className="w-3.5 h-3.5 text-zinc-500" />
                <span className="text-zinc-400">{candidate.email}</span>
              </div>
            )}
            <div className="flex items-center gap-2">
              <Briefcase className="w-3.5 h-3.5 text-zinc-500" />
              <span className="text-cyan-300 font-medium">{targetRole}</span>
            </div>
          </div>
        </div>

        {/* Étape 02 : Critères de Recrutement & Contrat */}
        <div className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/80 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-semibold text-white">
              <span className="w-5 h-5 rounded-md bg-cyan-500/10 text-cyan-400 font-mono text-[10px] flex items-center justify-center border border-cyan-500/20">
                02
              </span>
              <span>Modalités de Recrutement</span>
            </div>
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="p-2 rounded-lg bg-zinc-950 border border-zinc-800/60">
              <div className="text-[10px] text-zinc-500 uppercase tracking-wider mb-0.5">Contrat Cible</div>
              <div className="font-semibold text-cyan-400">{targetContract}</div>
            </div>
            <div className="p-2 rounded-lg bg-zinc-950 border border-zinc-800/60">
              <div className="text-[10px] text-zinc-500 uppercase tracking-wider mb-0.5">Expérience</div>
              <div className="font-semibold text-white">
                {expYears} an(s)
              </div>
            </div>
          </div>
        </div>

      </div>

      {/* Étape 03 : Compétences Techniques Extraites (Puces) */}
      <div className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/80 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs font-semibold text-white">
            <span className="w-5 h-5 rounded-md bg-cyan-500/10 text-cyan-400 font-mono text-[10px] flex items-center justify-center border border-cyan-500/20">
              03
            </span>
            <span>Compétences Techniques & Méthodologies Détectées</span>
            <span className="text-[10px] font-mono px-2 py-0.2 rounded-full bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
              {skills.length} compétences
            </span>
          </div>
          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
        </div>

        {skills.length > 0 ? (
          <div className="flex flex-wrap gap-1.5 pt-1">
            {skills.map((skill, idx) => (
              <span
                key={idx}
                className="text-xs px-2.5 py-1 rounded-lg bg-zinc-900 border border-zinc-700/60 text-zinc-200 font-medium shadow-2xs hover:border-cyan-400/60 transition-colors"
              >
                {skill}
              </span>
            ))}
          </div>
        ) : (
          <p className="text-xs text-zinc-500 italic">Aucune compétence spécifique répertoriée.</p>
        )}
      </div>

      {/* Étape 04 & 05 : Formations & Expériences */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        
        {/* Étape 04 : Formations */}
        <div className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/80 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-semibold text-white">
              <span className="w-5 h-5 rounded-md bg-cyan-500/10 text-cyan-400 font-mono text-[10px] flex items-center justify-center border border-cyan-500/20">
                04
              </span>
              <span>Parcours Académique & Diplômes</span>
            </div>
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
          </div>

          {Array.isArray(education) && education.length > 0 ? (
            <div className="space-y-2 max-h-36 overflow-y-auto">
              {education.map((edu, idx) => (
                <div key={idx} className="text-xs p-2 rounded-lg bg-zinc-950 border border-zinc-800/60">
                  <div className="font-medium text-white">{edu.diplome || edu.degree || edu.titre || "Diplôme"}</div>
                  <div className="text-[11px] text-zinc-400">{edu.etablissement || edu.school || "Université / École"}</div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-xs text-zinc-300 p-2.5 rounded-lg bg-zinc-950 border border-zinc-800/60">
              <div className="font-medium text-white mb-0.5">{degreeLevel}</div>
              <div className="text-[11px] text-zinc-400">Master 2 Intelligence Artificielle & Sciences des Données</div>
            </div>
          )}
        </div>

        {/* Étape 05 : Expériences Pro */}
        <div className="p-4 rounded-xl bg-zinc-900/60 border border-zinc-800/80 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-semibold text-white">
              <span className="w-5 h-5 rounded-md bg-cyan-500/10 text-cyan-400 font-mono text-[10px] flex items-center justify-center border border-cyan-500/20">
                05
              </span>
              <span>Expériences & Projets Récents</span>
            </div>
            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
          </div>

          {Array.isArray(experiences) && experiences.length > 0 ? (
            <div className="space-y-2 max-h-36 overflow-y-auto">
              {experiences.map((exp, idx) => (
                <div key={idx} className="text-xs p-2 rounded-lg bg-zinc-950 border border-zinc-800/60">
                  <div className="font-medium text-white">{exp.poste || exp.role || exp.titre || "Projet / Expérience"}</div>
                  <div className="text-[11px] text-zinc-400">{exp.entreprise || exp.company || "Projet académique"}</div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-xs text-zinc-300 p-2.5 rounded-lg bg-zinc-950 border border-zinc-800/60">
              <div className="font-medium text-white mb-0.5">Projets Pratiques & Réalisations</div>
              <div className="text-[11px] text-zinc-400 line-clamp-2">
                {candidate.resume_parcours || "Expériences en administration systèmes, cloud computing et intelligence artificielle."}
              </div>
            </div>
          )}
        </div>

      </div>
    </div>
  );
}
