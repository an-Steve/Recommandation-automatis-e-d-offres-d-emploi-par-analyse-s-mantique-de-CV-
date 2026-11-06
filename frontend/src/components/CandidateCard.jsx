import React from "react";
import { User, Briefcase, GraduationCap, Clock, Mail, Phone, MapPin, Award } from "lucide-react";

export default function CandidateCard({ candidate }) {
  if (!candidate) return null;

  const name = candidate.name || candidate.nom || "Candidat";
  const role = candidate.target_role || candidate.poste_cible || candidate.domain || candidate.domaine_cible || "Data & Intelligence Artificielle";
  const contract = candidate.target_contract || candidate.type_contrat_cible || "Alternance";
  const skills = candidate.technical_skills || candidate.hard_skills || [];
  const education = candidate.education_level || candidate.niveau_etude_max;
  const experience = candidate.years_of_experience ?? candidate.annees_experience_totale;

  return (
    <div className="bg-white rounded-xl border border-zinc-200 p-5 shadow-2xs flex flex-col gap-4">
      {/* En-tête profil */}
      <div className="flex items-start justify-between border-b border-zinc-100 pb-3.5">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-zinc-900 text-white flex items-center justify-center font-bold text-sm">
            {name.substring(0, 2).toUpperCase()}
          </div>
          <div>
            <h2 className="text-sm font-bold text-zinc-950 tracking-tight">
              {name}
            </h2>
            <p className="text-xs text-zinc-500 flex items-center gap-1 mt-0.5">
              <Briefcase className="w-3 h-3 text-zinc-400" />
              <span>{role}</span>
            </p>
          </div>
        </div>

        {/* Badge Contrat */}
        <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200">
          {contract}
        </span>
      </div>

      {/* Métriques Clés */}
      <div className="grid grid-cols-2 gap-2.5">
        <div className="p-2.5 rounded-lg bg-zinc-50 border border-zinc-100 flex items-center gap-2">
          <GraduationCap className="w-4 h-4 text-zinc-500" />
          <div>
            <div className="text-[10px] font-medium text-zinc-400 uppercase">Niveau</div>
            <div className="text-xs font-semibold text-zinc-800">
              {education ? `Bac +${education}` : "Master 2 (Bac +5)"}
            </div>
          </div>
        </div>

        <div className="p-2.5 rounded-lg bg-zinc-50 border border-zinc-100 flex items-center gap-2">
          <Clock className="w-4 h-4 text-zinc-500" />
          <div>
            <div className="text-[10px] font-medium text-zinc-400 uppercase">Expérience</div>
            <div className="text-xs font-semibold text-zinc-800">
              {experience !== undefined && experience > 0 ? `${experience} an(s)` : "Étudiant / Débutant"}
            </div>
          </div>
        </div>
      </div>

      {/* Coordonnées */}
      {(candidate.email || candidate.telephone || candidate.location) && (
        <div className="flex flex-wrap gap-2 text-[11px] text-zinc-500">
          {candidate.email && (
            <span className="flex items-center gap-1">
              <Mail className="w-3 h-3 text-zinc-400" />
              {candidate.email}
            </span>
          )}
          {candidate.location && (
            <span className="flex items-center gap-1">
              <MapPin className="w-3 h-3 text-zinc-400" />
              {candidate.location}
            </span>
          )}
        </div>
      )}

      {/* Compétences du profil */}
      <div>
        <div className="text-[11px] font-semibold text-zinc-700 mb-1.5 flex items-center gap-1">
          <Award className="w-3 h-3 text-zinc-500" />
          <span>Compétences reconnues ({skills.length}) :</span>
        </div>
        <div className="flex flex-wrap gap-1 max-h-36 overflow-y-auto">
          {skills.length > 0 ? (
            skills.map((skill, idx) => (
              <span
                key={idx}
                className="px-2 py-0.5 rounded bg-zinc-100 border border-zinc-200/60 text-[11px] font-medium text-zinc-700"
              >
                {skill}
              </span>
            ))
          ) : (
            <span className="text-xs text-zinc-400 italic">Compétences en cours de détection...</span>
          )}
        </div>
      </div>
    </div>
  );
}
