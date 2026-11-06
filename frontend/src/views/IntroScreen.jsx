import React from "react";
import GlobeMesh from "../components/GlobeMesh";
import { ArrowRight, Sparkles } from "lucide-react";

export default function IntroScreen({ onEnter }) {
  return (
    <div 
      onClick={onEnter}
      className="fixed inset-0 z-50 bg-zinc-950 text-white flex flex-col items-center justify-between p-6 sm:p-12 overflow-hidden cursor-pointer select-none"
    >
      {/* Background Subtle Radial Glow */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-emerald-500/10 blur-[130px] rounded-full pointer-events-none" />

      {/* Top Header Minimalist */}
      <div className="z-10 flex items-center justify-between w-full max-w-5xl">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 font-bold text-sm">
            TM
          </div>
          <span className="text-sm font-semibold tracking-tight text-white">TalentMatch</span>
        </div>

        <div className="text-xs text-zinc-400 font-medium hidden sm:block">
          Plateforme de Recrutement Nouvelle Génération
        </div>
      </div>

      {/* Center 3D Globe Mesh */}
      <div className="absolute inset-0 flex items-center justify-center pointer-events-auto">
        <div className="w-full max-w-3xl h-[65vh] sm:h-[75vh]">
          <GlobeMesh />
        </div>
      </div>

      {/* Center Hero Overlay */}
      <div className="z-10 flex flex-col items-center text-center max-w-xl mx-auto my-auto pointer-events-none">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-zinc-900 border border-zinc-800 text-zinc-300 text-xs font-medium mb-5 backdrop-blur-md">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
          <span>Trouvez le poste parfaitement aligné avec vos compétences</span>
        </div>

        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white mb-4">
          TalentMatch
        </h1>

        <p className="text-sm sm:text-base text-zinc-400 max-w-md mb-8 leading-relaxed">
          Déposez votre CV et accédez instantanément aux meilleures opportunités d'emploi classées par affinité réelle.
        </p>

        {/* Action Button: "Cliquer pour entrer dans la page d'accueil" */}
        <div className="pointer-events-auto">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onEnter();
            }}
            className="px-7 py-3.5 rounded-xl bg-white hover:bg-zinc-100 text-zinc-950 font-semibold text-sm transition-all flex items-center gap-3 shadow-xl hover:shadow-2xl cursor-pointer"
          >
            <span>Cliquer pour entrer dans la page d'accueil</span>
            <ArrowRight className="w-4 h-4 text-zinc-950" />
          </button>
        </div>

        <div className="mt-3 text-xs text-zinc-400">
          ou cliquez n'importe où sur l'écran
        </div>
      </div>

      {/* Bottom Footer Minimalist */}
      <div className="z-10 text-xs text-zinc-400 font-medium">
        © 2026 TalentMatch • Accompagnement de carrière Tech & Data
      </div>
    </div>
  );
}
