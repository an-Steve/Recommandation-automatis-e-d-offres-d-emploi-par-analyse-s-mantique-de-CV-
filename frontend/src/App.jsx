import React, { useState } from "react";
import { Sparkles, Briefcase, RefreshCw, UserCheck, ShieldCheck, Sun, Moon } from "lucide-react";
import RecommandationsView from "./views/RecommandationsView";
import OffresView from "./views/OffresView";
import MiseAJourView from "./views/MiseAJourView";
import { Toaster, toast } from "sonner";

export default function App() {
  // Navigation entre les 3 pages Streamlit : 'recommandations' | 'offres' | 'mise_a_jour'
  const [activeTab, setActiveTab] = useState("recommandations");

  return (
    <div className="min-h-screen bg-neutral-950 text-neutral-100 flex flex-col font-sans selection:bg-neutral-800 selection:text-white">
      <Toaster position="top-right" richColors theme="dark" />

      {/* Barre de Navigation Supérieure (Fidèle à la navigation Streamlit JobMatch) */}
      <header className="sticky top-0 z-50 bg-neutral-950/80 backdrop-blur-xl border-b border-neutral-800/80">
        <div className="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between">
          {/* Logo & Titre */}
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-xl bg-white text-neutral-950 flex items-center justify-center font-bold text-sm shadow-md">
              JM
            </div>
            <div>
              <span className="text-base font-bold tracking-tight text-white flex items-center gap-1.5">
                JobMatch
              </span>
              <span className="text-[10px] text-neutral-500 block -mt-0.5">Master 2 IA • Architecture LangGraph</span>
            </div>
          </div>

          {/* Onglets de Navigation Streamlit */}
          <nav className="flex items-center bg-neutral-900/90 border border-neutral-800 p-1 rounded-xl">
            <button
              type="button"
              onClick={() => setActiveTab("recommandations")}
              className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                activeTab === "recommandations"
                  ? "bg-white text-neutral-900 shadow-sm"
                  : "text-neutral-400 hover:text-white"
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Recommandations</span>
            </button>

            <button
              type="button"
              onClick={() => setActiveTab("offres")}
              className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                activeTab === "offres"
                  ? "bg-white text-neutral-900 shadow-sm"
                  : "text-neutral-400 hover:text-white"
              }`}
            >
              <Briefcase className="w-3.5 h-3.5" />
              <span>Offres</span>
            </button>

            <button
              type="button"
              onClick={() => setActiveTab("mise_a_jour")}
              className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                activeTab === "mise_a_jour"
                  ? "bg-white text-neutral-900 shadow-sm"
                  : "text-neutral-400 hover:text-white"
              }`}
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Mise à jour</span>
            </button>
          </nav>

          {/* Badge Système */}
          <div className="hidden sm:flex items-center gap-2">
            <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-950/60 border border-emerald-800/40 text-[11px] text-emerald-400">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              <span>Moteurs ONNX & Graphe Actif</span>
            </div>
          </div>
        </div>
      </header>

      {/* Contenu Principal */}
      <main className="flex-1 pb-16">
        {activeTab === "recommandations" && <RecommandationsView />}
        {activeTab === "offres" && <OffresView />}
        {activeTab === "mise_a_jour" && (
          <MiseAJourView onNavigateToOffres={() => setActiveTab("offres")} />
        )}
      </main>

      {/* Footer minimaliste */}
      <footer className="border-t border-neutral-900 py-6 text-center text-xs text-neutral-600 bg-neutral-950">
        <p>Projet Master 2 IA • Système de Recommandation d'Offres d'Emploi par Analyse Sémantique de CV</p>
      </footer>
    </div>
  );
}
