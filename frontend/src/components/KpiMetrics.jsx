import React from "react";
import { TrendingUp, Briefcase, Zap, Cpu, Award, ShieldCheck } from "lucide-react";

export default function KpiMetrics({ currentCandidate, recommendations, matchMeta }) {
  const topScore = recommendations && recommendations.length > 0 
    ? (recommendations[0].final_score * 100).toFixed(1)
    : null;

  const totalEligible = matchMeta?.total_eligible ?? (recommendations ? recommendations.length : 0);
  const latency = matchMeta?.latency_ms ?? 38;
  const skillsCount = currentCandidate?.technical_skills?.length || 0;
  const contractType = currentCandidate?.target_contract || "Non spécifié";

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
      {/* KPI 1 : Meilleur Score */}
      <div className="p-4 rounded-xl bg-white border border-zinc-200/80 shadow-xs relative overflow-hidden group hover:border-zinc-300 transition-all">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-500">Meilleure Affinité</span>
          <div className="p-2 rounded-lg bg-emerald-50 text-emerald-600 border border-emerald-100">
            <Award className="w-4 h-4" />
          </div>
        </div>
        <div className="mt-3 flex items-baseline gap-2">
          <span className="text-2xl font-bold tracking-tight text-zinc-900">
            {topScore ? `${topScore}%` : "--"}
          </span>
          {topScore && (
            <span className="text-xs font-medium text-emerald-600 flex items-center gap-0.5">
              <TrendingUp className="w-3 h-3" /> Top 1 RRF
            </span>
          )}
        </div>
        <div className="mt-1 text-[11px] text-zinc-400">
          Score hybride dense + bm25s + rerank
        </div>
      </div>

      {/* KPI 2 : Offres Éligibles */}
      <div className="p-4 rounded-xl bg-white border border-zinc-200/80 shadow-xs relative overflow-hidden group hover:border-zinc-300 transition-all">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-500">Offres Éligibles</span>
          <div className="p-2 rounded-lg bg-sky-50 text-sky-600 border border-sky-100">
            <Briefcase className="w-4 h-4" />
          </div>
        </div>
        <div className="mt-3 flex items-baseline gap-2">
          <span className="text-2xl font-bold tracking-tight text-zinc-900">
            {totalEligible}
          </span>
          <span className="text-xs font-medium text-zinc-500">
            / 829 offres
          </span>
        </div>
        <div className="mt-1 text-[11px] text-zinc-400 flex items-center gap-1 truncate">
          <ShieldCheck className="w-3.5 h-3.5 text-sky-500 inline" />
          <span>Filtre contrat : </span>
          <span className="font-semibold text-zinc-700 capitalize">{contractType}</span>
        </div>
      </div>

      {/* KPI 3 : Compétences Extraites */}
      <div className="p-4 rounded-xl bg-white border border-zinc-200/80 shadow-xs relative overflow-hidden group hover:border-zinc-300 transition-all">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-500">Compétences Profil</span>
          <div className="p-2 rounded-lg bg-indigo-50 text-indigo-600 border border-indigo-100">
            <Cpu className="w-4 h-4" />
          </div>
        </div>
        <div className="mt-3 flex items-baseline gap-2">
          <span className="text-2xl font-bold tracking-tight text-zinc-900">
            {skillsCount}
          </span>
          <span className="text-xs font-medium text-indigo-600">
            Zero-Shot GLiNER
          </span>
        </div>
        <div className="mt-1 text-[11px] text-zinc-400 truncate">
          {currentCandidate?.technical_skills?.slice(0, 3).join(", ") || "En attente d'ingestion"}
          {skillsCount > 3 ? "..." : ""}
        </div>
      </div>

      {/* KPI 4 : Vitesse d'Inférence */}
      <div className="p-4 rounded-xl bg-white border border-zinc-200/80 shadow-xs relative overflow-hidden group hover:border-zinc-300 transition-all">
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-zinc-500">Latence Traitement</span>
          <div className="p-2 rounded-lg bg-amber-50 text-amber-600 border border-amber-100">
            <Zap className="w-4 h-4" />
          </div>
        </div>
        <div className="mt-3 flex items-baseline gap-2">
          <span className="text-2xl font-bold tracking-tight text-zinc-900">
            {latency.toFixed(0)} ms
          </span>
          <span className="text-xs font-medium text-emerald-600">
            Ultra-rapide
          </span>
        </div>
        <div className="mt-1 text-[11px] text-zinc-400">
          ChromaDB 768d + bm25s C++ SIMD
        </div>
      </div>
    </div>
  );
}
