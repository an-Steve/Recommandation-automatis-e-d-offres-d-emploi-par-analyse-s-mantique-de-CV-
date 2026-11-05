import React from "react";
import { 
  Sparkles, 
  ArrowRight, 
  CheckCircle2, 
  Cpu, 
  Search, 
  Zap, 
  ShieldCheck, 
  FileText, 
  Database, 
  Layers, 
  Bot, 
  BarChart3,
  ExternalLink
} from "lucide-react";

export default function LandingPage({ onGoToDashboard, onOpenAuth }) {
  const steps = [
    {
      num: "01",
      title: "Ingestion & Layout Parsing",
      tech: "Docling v2 + PyPDF + RapidOCR",
      desc: "Détection granulaire de la structure des CVs en 2 colonnes sans perte de relations logiques."
    },
    {
      num: "02",
      title: "Extraction d'Entités Zero-Shot",
      tech: "GLiNER Multi-label",
      desc: "Extraction instantanée des compétences techniques, formations, diplômes et types de contrats cibles."
    },
    {
      num: "03",
      title: "Matching Hybride & RRF",
      tech: "FastEmbed 768d + bm25s + Reciprocal Rank Fusion",
      desc: "Filtrage strict sur les contrats, combiné à la recherche sémantique dense et lexicale sparse C++."
    },
    {
      num: "04",
      title: "Re-ranking & Explicabilité SLM",
      tech: "FlashRank + Qwen 2.5 0.5B",
      desc: "Cross-encoder de ré-ordonnancement fin et génération de justifications détaillées avec détection des Skill Gaps."
    }
  ];

  const highlights = [
    {
      icon: ShieldCheck,
      title: "Filtres Déterministes Rigoureux",
      desc: "Aucune offre de CDI n'est imposée à un profil en recherche d'alternance ou de stage. Le pipeline garantit une conformité contractuelle à 100%."
    },
    {
      icon: BarChart3,
      title: "Skill Gap Analysis Dynamique",
      desc: "Visualisez en un coup d'œil les compétences déjà validées (vert émeraude) et les compétences manquantes ou à acquérir (ambre)."
    },
    {
      icon: Bot,
      title: "Explicabilité SLM Locale",
      desc: "Chaque recommandation est auditée par une SLM locale Qwen 2.5 ultra-légère expliquant les atouts et les axes de progression du candidat."
    }
  ];

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col selection:bg-emerald-500/30 selection:text-emerald-300">
      {/* Hero Section */}
      <section className="relative overflow-hidden pt-12 pb-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto w-full">
        {/* Glow background */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[350px] bg-emerald-500/10 blur-[120px] rounded-full pointer-events-none -z-10" />

        <div className="flex flex-col items-center text-center max-w-3xl mx-auto">
          {/* Badge */}
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-zinc-900 border border-zinc-800 text-xs text-zinc-300 mb-8 shadow-xs">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            <span className="font-semibold text-emerald-400">Phase 4 Active</span>
            <span className="text-zinc-600">|</span>
            <span>Architecture Catalyst SaaS & Matching Hybride</span>
          </div>

          {/* Headline */}
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-white leading-tight">
            Le matching intelligent pour les talents de la{" "}
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 via-teal-300 to-sky-400">
              Data & de l'IA
            </span>
          </h1>

          {/* Subheading */}
          <p className="mt-6 text-base sm:text-lg text-zinc-400 max-w-2xl leading-relaxed">
            Déposez votre CV, laissez notre moteur multi-niveaux analyser votre parcours et classer <strong className="text-zinc-200">829 offres réelles</strong> du marché par ordre de pertinence absolue, avec explicabilité complète et analyse des écarts de compétences.
          </p>

          {/* CTA Buttons */}
          <div className="mt-10 flex flex-col sm:flex-row items-center gap-4 w-full sm:w-auto">
            <button
              onClick={onGoToDashboard}
              className="w-full sm:w-auto px-6 py-3.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-zinc-950 font-semibold text-sm transition-all shadow-lg shadow-emerald-500/20 flex items-center justify-center gap-2.5 cursor-pointer"
            >
              <span>Accéder au Dashboard de Matching</span>
              <ArrowRight className="w-4 h-4" />
            </button>
            <button
              onClick={onOpenAuth}
              className="w-full sm:w-auto px-6 py-3.5 rounded-xl bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-200 font-medium text-sm transition-all flex items-center justify-center gap-2 cursor-pointer"
            >
              <span>Créer un compte ou Tester un profil</span>
            </button>
          </div>
        </div>

        {/* Live Metrics Grid */}
        <div className="mt-20 grid grid-cols-2 lg:grid-cols-4 gap-4 p-6 rounded-2xl bg-zinc-900/60 border border-zinc-800/80 backdrop-blur-sm">
          <div className="text-center p-3 border-r border-zinc-800/60 last:border-none">
            <div className="text-3xl font-extrabold text-white tracking-tight">829</div>
            <div className="text-xs text-zinc-400 mt-1">Offres Réelles Indexées</div>
          </div>
          <div className="text-center p-3 sm:border-r border-zinc-800/60 last:border-none">
            <div className="text-3xl font-extrabold text-emerald-400 tracking-tight">66</div>
            <div className="text-xs text-zinc-400 mt-1">Profils CV Benchmarqués</div>
          </div>
          <div className="text-center p-3 border-r border-zinc-800/60 last:border-none">
            <div className="text-3xl font-extrabold text-white tracking-tight">100%</div>
            <div className="text-xs text-zinc-400 mt-1">Conformité des Contrats</div>
          </div>
          <div className="text-center p-3">
            <div className="text-3xl font-extrabold text-sky-400 tracking-tight">&lt; 50ms</div>
            <div className="text-xs text-zinc-400 mt-1">Latence Hybride RRF</div>
          </div>
        </div>
      </section>

      {/* Pipeline Architecture Section */}
      <section className="py-16 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto w-full border-t border-zinc-900">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-emerald-400 mb-2">
            Architecture Technique
          </h2>
          <p className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
            Un pipeline multi-étages sans compromis
          </p>
          <p className="text-sm text-zinc-400 mt-2">
            Chaque étape est calibrée pour éliminer le bruit et maximiser la précision sémantique et lexicale.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {steps.map((s) => (
            <div 
              key={s.num} 
              className="p-5 rounded-2xl bg-zinc-900/40 border border-zinc-800/70 hover:border-zinc-700 transition-all flex flex-col justify-between"
            >
              <div>
                <div className="text-xs font-mono font-bold text-emerald-400 mb-3">{s.num}</div>
                <h3 className="text-sm font-semibold text-white mb-1.5">{s.title}</h3>
                <div className="text-[11px] font-mono text-zinc-400 bg-zinc-800/60 px-2 py-0.5 rounded inline-block mb-3">
                  {s.tech}
                </div>
                <p className="text-xs text-zinc-400 leading-relaxed">
                  {s.desc}
                </p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Highlights / Features Section */}
      <section className="py-16 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto w-full border-t border-zinc-900">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {highlights.map((h, i) => {
            const Icon = h.icon;
            return (
              <div 
                key={i} 
                className="p-6 rounded-2xl bg-zinc-900/30 border border-zinc-800/80 hover:border-emerald-500/40 transition-all group"
              >
                <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 mb-4 group-hover:scale-105 transition-transform">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-base font-semibold text-white mb-2">{h.title}</h3>
                <p className="text-xs text-zinc-400 leading-relaxed">
                  {h.desc}
                </p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-auto py-8 border-t border-zinc-900 text-center text-xs text-zinc-400">
        <p>Projet Universel de Recrutement IA — Master 2 IA 2024-2026</p>
        <p className="mt-1 text-[11px] text-zinc-500">Moteur propulsé par Docling, GLiNER, FastEmbed, ChromaDB, bm25s, FlashRank et Qwen 2.5.</p>
      </footer>
    </div>
  );
}
