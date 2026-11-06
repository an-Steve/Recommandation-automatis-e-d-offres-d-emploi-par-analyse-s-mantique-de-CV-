import React from "react";
import { TrendingUp, Briefcase, Award, CheckCircle2, ShieldCheck } from "lucide-react";

export default function KpiMetrics({ currentCandidate, recommendations, matchMeta }) {
  const topScore = recommendations && recommendations.length > 0 
    ? Math.round(recommendations[0].match_percentage || (recommendations[0].final_score * 100))
    : null;

  const totalOffers = recommendations ? recommendations.length : 0;
  const skillsCount = currentCandidate?.technical_skills?.length || 0;
  const contractType = currentCandidate?.target_contract || "Alternance";

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
      {/* KPI 1 : Meilleure Correspondance */}
      <div className="p-4 rounded-xl bg-white border border-zinc-200/90 shadow-2xs">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-500">Compatibilité Maximale</span>
          <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 border border-emerald-100 flex items-center justify-center">
            <Award className="w-4 h-4" />
          </div>
        </div>
        <div className="mt-2.5 flex items-baseline gap-2">
          <span className="text-2xl font-bold tracking-tight text-zinc-950">
            {topScore ? `${topScore}%` : "--"}
          </span>
          {topScore && (
            <span className="text-xs font-semibold text-emerald-600 flex items-center gap-0.5">
              <TrendingUp className="w-3.5 h-3.5" /> Forte adéquation
            </span>
          )}
        </div>
        <p className="mt-1 text-[11px] text-zinc-400">
          Basé sur votre parcours et vos compétences
        </p>
      </div>

      {/* KPI 2 : Postes Correspondants */}
      <div className="p-4 rounded-xl bg-white border border-zinc-200/90 shadow-2xs">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-500">Postes Recommandés</span>
          <div className="w-8 h-8 rounded-lg bg-sky-50 text-sky-600 border border-sky-100 flex items-center justify-center">
            <Briefcase className="w-4 h-4" />
          </div>
        </div>
        <div className="mt-2.5 flex items-baseline gap-2">
          <span className="text-2xl font-bold tracking-tight text-zinc-950">
            {totalOffers}
          </span>
          <span className="text-xs font-medium text-zinc-500">
            opportunités ciblées
          </span>
        </div>
        <p className="mt-1 text-[11px] text-zinc-400">
          Triées de la plus adaptée à la moins adaptée
        </p>
      </div>

      {/* KPI 3 : Compétences Reconnues */}
      <div className="p-4 rounded-xl bg-white border border-zinc-200/90 shadow-2xs">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-500">Compétences Détectées</span>
          <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 border border-indigo-100 flex items-center justify-center">
            <CheckCircle2 className="w-4 h-4" />
          </div>
        </div>
        <div className="mt-2.5 flex items-baseline gap-2">
          <span className="text-2xl font-bold tracking-tight text-zinc-950">
            {skillsCount}
          </span>
          <span className="text-xs font-semibold text-indigo-600">
            points forts
          </span>
        </div>
        <p className="mt-1 text-[11px] text-zinc-400 truncate">
          {currentCandidate?.technical_skills?.slice(0, 3).join(", ") || "En attente de profil"}
          {skillsCount > 3 ? "..." : ""}
        </p>
      </div>

      {/* KPI 4 : Critère de Contrat */}
      <div className="p-4 rounded-xl bg-white border border-zinc-200/90 shadow-2xs">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-500">Contrat Cible</span>
          <div className="w-8 h-8 rounded-lg bg-amber-50 text-amber-600 border border-amber-100 flex items-center justify-center">
            <ShieldCheck className="w-4 h-4" />
          </div>
        </div>
        <div className="mt-2.5 flex items-baseline gap-2">
          <span className="text-xl font-bold tracking-tight text-zinc-950 capitalize">
            {contractType}
          </span>
          <span className="text-xs font-semibold text-emerald-600">
            Actif
          </span>
        </div>
        <p className="mt-1 text-[11px] text-zinc-400">
          Toutes les offres respectent ce critère
        </p>
      </div>
    </div>
  );
}
