import React from "react";
import GlobeMesh from "../components/GlobeMesh";
import { ArrowRight, Sparkles, ShieldCheck, Database, Cpu } from "lucide-react";

export default function IntroScreen({ onEnter }) {
  return (
    <div 
      onClick={onEnter}
      className="fixed inset-0 z-50 bg-zinc-950 text-white flex flex-col items-center justify-between p-6 sm:p-12 overflow-hidden cursor-pointer select-none"
    >
      {/* Background Glows */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[650px] h-[650px] bg-emerald-500/10 blur-[140px] rounded-full pointer-events-none" />
      <div className="absolute top-1/3 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[350px] h-[350px] bg-cyan-500/10 blur-[100px] rounded-full pointer-events-none" />

      {/* Top Header Badge */}
      <div className="z-10 flex items-center justify-between w-full max-w-6xl">
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-zinc-900/80 border border-zinc-800 text-xs font-mono text-zinc-300 backdrop-blur-md">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
          <span className="text-emerald-400 font-semibold">OriginKit 3D</span>
          <span className="text-zinc-600">|</span>
          <span>Mesh Globe Engine</span>
        </div>

        <div className="hidden sm:flex items-center gap-4 text-xs font-mono text-zinc-400">
          <span>829 OFFRES INDEXÉES</span>
          <span className="text-zinc-700">•</span>
          <span>66 PROFILS M2 IA</span>
          <span className="text-zinc-700">•</span>
          <span className="text-emerald-400">RRF FUSION</span>
        </div>
      </div>

      {/* Center 3D Globe Mesh */}
      <div className="absolute inset-0 flex items-center justify-center pointer-events-auto">
        <div className="w-full max-w-4xl h-[70vh] sm:h-[80vh]">
          <GlobeMesh />
        </div>
      </div>

      {/* Center / Bottom Call to Action Hero Overlay */}
      <div className="z-10 flex flex-col items-center text-center max-w-2xl mx-auto my-auto pointer-events-none">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs font-semibold mb-4 tracking-wide uppercase backdrop-blur-sm">
          <Sparkles className="w-3.5 h-3.5" />
          Intelligence Artificielle de Recrutement
        </div>

        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white mb-4 drop-shadow-sm">
          CATALYST{" "}
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 via-teal-300 to-cyan-400">
            ANALYTICS
          </span>
        </h1>

        <p className="text-sm sm:text-base text-zinc-400 max-w-lg mb-8 leading-relaxed">
          Le réseau universel d'appariement sémantique et lexical pour les profils Data, IA et Systèmes.
        </p>

        {/* Action Button: "Cliquer pour entrer dans la page d'accueil" */}
        <div className="pointer-events-auto relative group">
          <div className="absolute -inset-1 bg-gradient-to-r from-emerald-500 to-cyan-500 rounded-2xl blur-sm opacity-60 group-hover:opacity-100 transition duration-300 animate-pulse"></div>
          
          <button
            onClick={(e) => {
              e.stopPropagation();
              onEnter();
            }}
            className="relative px-8 py-4 rounded-xl bg-zinc-950 border border-emerald-500/50 hover:bg-zinc-900 text-white font-semibold text-sm transition-all flex items-center gap-3 shadow-2xl cursor-pointer"
          >
            <span>Cliquer pour entrer dans la page d'accueil</span>
            <ArrowRight className="w-4 h-4 text-emerald-400 group-hover:translate-x-1 transition-transform" />
          </button>
        </div>

        <div className="mt-4 text-[11px] text-zinc-400 font-mono tracking-wider">
          ou cliquez n'importe où sur l'écran
        </div>
      </div>

      {/* Bottom Footer Info */}
      <div className="z-10 flex items-center justify-between w-full max-w-6xl text-[11px] text-zinc-400 font-mono pt-4 border-t border-zinc-900/60">
        <div>MASTER 2 IA • PROJET DE RECRUTEMENT UNIVERSEL</div>
        <div className="flex items-center gap-2 text-zinc-400">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
          <span>PIPELINE 4 ÉTAGES ACTIF</span>
        </div>
      </div>
    </div>
  );
}
