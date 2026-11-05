import React from "react";
import { User, Briefcase, GraduationCap, Clock, Mail, Phone, MapPin, Award } from "lucide-react";

export default function CandidateCard({ candidate }) {
  if (!candidate) return null;

  return (
    <div className="bg-white rounded-2xl border border-zinc-200/80 p-6 shadow-sm flex flex-col gap-5">
      {/* En-tête profil */}
      <div className="flex items-start justify-between border-b border-zinc-100 pb-4">
        <div className="flex items-center gap-3.5">
          <div className="w-12 h-12 rounded-xl bg-blue-50 border border-blue-100 text-blue-700 flex items-center justify-center font-bold text-lg">
            {candidate.nom
              ? candidate.nom
                  .split(" ")
                  .map((n) => n[0])
                  .slice(0, 2)
                  .join("")
              : "CV"}
          </div>
          <div>
            <h2 className="text-base font-semibold text-zinc-900 tracking-tight">
              {candidate.nom || "Candidat Anonymisé"}
            </h2>
            <p className="text-xs text-zinc-500 flex items-center gap-1.5 mt-0.5">
              <Briefcase className="w-3.5 h-3.5 text-zinc-400" />
              <span>{candidate.poste_cible || candidate.domaine_cible || "Profil Polyvalent"}</span>
            </p>
          </div>
        </div>

        {/* Badge Contrat */}
        <span className="px-3 py-1 rounded-full text-xs font-semibold bg-zinc-900 text-white shadow-sm">
          {candidate.type_contrat_cible || "Indifférent"}
        </span>
      </div>

      {/* Métriques Clés */}
      <div className="grid grid-cols-2 gap-3">
        <div className="p-3 rounded-xl bg-zinc-50 border border-zinc-100 flex items-center gap-2.5">
          <GraduationCap className="w-4 h-4 text-blue-600" />
          <div>
            <div className="text-[11px] font-medium text-zinc-500 uppercase tracking-wider">Formation</div>
            <div className="text-sm font-semibold text-zinc-800">
              {candidate.niveau_etude_max > 0 ? `Bac+${candidate.niveau_etude_max}` : "Non spécifié"}
            </div>
          </div>
        </div>

        <div className="p-3 rounded-xl bg-zinc-50 border border-zinc-100 flex items-center gap-2.5">
          <Clock className="w-4 h-4 text-emerald-600" />
          <div>
            <div className="text-[11px] font-medium text-zinc-500 uppercase tracking-wider">Expérience</div>
            <div className="text-sm font-semibold text-zinc-800">
              {candidate.annees_experience_totale > 0
                ? `${candidate.annees_experience_totale} an(s)`
                : "Junior / Débutant"}
            </div>
          </div>
        </div>
      </div>

      {/* Coordonnées */}
      {(candidate.email || candidate.telephone || candidate.localisation) && (
        <div className="flex flex-wrap gap-3 text-xs text-zinc-500 pt-1">
          {candidate.email && (
            <span className="flex items-center gap-1.5">
              <Mail className="w-3.5 h-3.5 text-zinc-400" />
              {candidate.email}
            </span>
          )}
          {candidate.telephone && (
            <span className="flex items-center gap-1.5">
              <Phone className="w-3.5 h-3.5 text-zinc-400" />
              {candidate.telephone}
            </span>
          )}
          {candidate.localisation && (
            <span className="flex items-center gap-1.5">
              <MapPin className="w-3.5 h-3.5 text-zinc-400" />
              {candidate.localisation}
            </span>
          )}
        </div>
      )}

      {/* Hard Skills extraites */}
      <div className="pt-2">
        <div className="flex items-center justify-between text-xs font-semibold text-zinc-700 mb-2">
          <span className="flex items-center gap-1.5">
            <Award className="w-3.5 h-3.5 text-blue-600" />
            Compétences Techniques Identifiées ({candidate.hard_skills?.length || 0})
          </span>
        </div>
        <div className="flex flex-wrap gap-1.5 max-h-48 overflow-y-auto pr-1">
          {candidate.hard_skills && candidate.hard_skills.length > 0 ? (
            candidate.hard_skills.map((skill, idx) => (
              <span
                key={idx}
                className="px-2.5 py-1 rounded-lg bg-zinc-100 border border-zinc-200/80 text-xs font-medium text-zinc-800"
              >
                {skill}
              </span>
            ))
          ) : (
            <span className="text-xs text-zinc-400 italic">Aucune compétence explicite extraite.</span>
          )}
        </div>
      </div>
    </div>
  );
}
