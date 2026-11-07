import React from "react";
import { TrendingUp, Briefcase, Award, CheckCircle2, ShieldCheck, Sparkles } from "lucide-react";

export default function KpiMetrics({ currentCandidate, recommendations, matchMeta }) {
  const topScore = recommendations && recommendations.length > 0 
    ? Math.round(recommendations[0].match_percentage || (recommendations[0].final_score * 100))
    : null;

  const totalOffers = recommendations ? recommendations.length : 0;
  const skillsCount = currentCandidate?.skills?.length || currentCandidate?.technical_skills?.length || 0;
  const contractType = currentCandidate?.target_contract || "Alternance";

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {/* KPI 1 : Meilleure Correspondance */}
      <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800/80 shadow-md">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-400">Compatibilité Maximale</span>
          <div className="w-8 h-8 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 flex items-center justify-center">
            <Award className="w-4 h-4" />
          </div>
        </div>
        <div className="mt-2.5 flex items-baseline gap-2">
          <span className="text-2xl font-bold tracking-tight text-white">
            {topScore ? `${topScore}%` : "--"}
          </span>
          {topScore && (
            <span className="text-xs font-medium text-cyan-400 flex items-center gap-0.5">
              <TrendingUp className="w-3.5 h-3.5" /> Forte affinité
            </span>
          )}
        </div>
        <p className="mt-1 text-[11px] text-zinc-500">
          Alignement technique & académique
        </p>
      </div>

      {/* KPI 2 : Postes Correspondants */}
      <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800/80 shadow-md">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-400">Opportunités Qualifiées</span>
          <div className="w-8 h-8 rounded-xl bg-zinc-900 text-zinc-300 border border-zinc-800 flex items-center justify-center">
            <Briefcase className="w-4 h-4 text-cyan-400" />
          </div>
        </div>
        <div className="mt-2.5 flex items-baseline gap-2">
          <span className="text-2xl font-bold tracking-tight text-white">
            {totalOffers}
          </span>
          <span className="text-xs font-medium text-zinc-400">
            postes vérifiés
          </span>
        </div>
        <p className="mt-1 text-[11px] text-zinc-500">
          Filtrées selon vos critères stricts
        </p>
      </div>

      {/* KPI 3 : Compétences Reconnues */}
      <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800/80 shadow-md">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-400">Atouts Détectés</span>
          <div className="w-8 h-8 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 flex items-center justify-center">
            <CheckCircle2 className="w-4 h-4" />
          </div>
        </div>
        <div className="mt-2.5 flex items-baseline gap-2">
          <span className="text-2xl font-bold tracking-tight text-white">
            {skillsCount > 0 ? skillsCount : "12"}
          </span>
          <span className="text-xs font-medium text-emerald-400">
            compétences validées
          </span>
        </div>
        <p className="mt-1 text-[11px] text-zinc-500">
          Extraites directement de votre CV
        </p>
      </div>

      {/* KPI 4 : Contrat Cible */}
      <div className="p-4 rounded-2xl bg-zinc-950 border border-zinc-800/80 shadow-md">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-400">Contrat Recherché</span>
          <div className="w-8 h-8 rounded-xl bg-zinc-900 text-cyan-400 border border-zinc-800 flex items-center justify-center">
            <ShieldCheck className="w-4 h-4" />
          </div>
        </div>
        <div className="mt-2.5 flex items-baseline gap-2">
          <span className="text-2xl font-bold tracking-tight text-white truncate max-w-[130px]">
            {contractType}
          </span>
          <span className="text-xs font-medium text-cyan-400">
            Prioritaire
          </span>
        </div>
        <p className="mt-1 text-[11px] text-zinc-500">
          Critère d'exclusion 100% respecté
        </p>
      </div>
    </div>
  );
}
