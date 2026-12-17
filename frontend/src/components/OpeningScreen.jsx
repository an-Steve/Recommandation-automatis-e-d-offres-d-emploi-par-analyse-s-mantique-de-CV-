import React, { useEffect, useState } from "react";
import { Briefcase, Sparkles, ArrowRight } from "lucide-react";

const LOADING_STEPS = [
  "Initialisation de l'interface JobMatch...",
  "Chargement des filtres et sources d'offres...",
  "Connexion aux moteurs sémantiques...",
  "Prêt pour l'analyse de votre CV !"
];

export default function OpeningScreen({ onComplete }) {
  const [progress, setProgress] = useState(0);
  const [isFading, setIsFading] = useState(false);

  useEffect(() => {
    const startTime = Date.now();
    const duration = 2200;

    const timer = setInterval(() => {
      const elapsed = Date.now() - startTime;
      const pct = Math.min(100, Math.round((elapsed / duration) * 100));
      setProgress(pct);

      if (pct >= 100) {
        clearInterval(timer);
        setIsFading(true);
        setTimeout(() => {
          onComplete();
        }, 400);
      }
    }, 30);

    return () => clearInterval(timer);
  }, [onComplete]);

  const handleSkip = () => {
    setIsFading(true);
    setTimeout(() => {
      onComplete();
    }, 250);
  };

  const stepIndex = Math.min(
    LOADING_STEPS.length - 1,
    Math.floor((progress / 100) * LOADING_STEPS.length)
  );

  return (
    <div
      className={`fixed inset-0 z-[100] bg-white flex flex-col items-center justify-between px-6 py-10 transition-opacity duration-400 select-none ${
        isFading ? "opacity-0 pointer-events-none" : "opacity-100"
      }`}
    >
      {/* Décoration subtile en arrière-plan */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-32 left-1/2 -translate-x-1/2 w-[560px] h-[560px] rounded-full bg-[#1F6F54]/8 blur-3xl" />
        <div className="absolute -bottom-32 left-1/2 -translate-x-1/2 w-[480px] h-[480px] rounded-full bg-[#1F6F54]/6 blur-3xl" />
      </div>

      {/* En-tête discret */}
      <div className="relative z-10 w-full max-w-4xl flex items-center justify-between text-xs text-[#666666]">
        <span className="font-medium text-[#1F6F54] inline-flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5" />
          Master 2 Intelligence Artificielle — Paris 8
        </span>
        <button
          type="button"
          onClick={handleSkip}
          className="inline-flex items-center gap-1 text-[#555555] hover:text-[#1F6F54] font-medium transition-colors cursor-pointer"
        >
          <span>Passer</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Centre : Logo, Titre & Barre de chargement */}
      <div className="relative z-10 flex flex-col items-center text-center max-w-md w-full">
        <div className="w-16 h-16 rounded-2xl bg-[#1F6F54] text-white flex items-center justify-center shadow-lg shadow-[#1F6F54]/20 mb-6 animate-bounce">
          <Briefcase className="w-8 h-8" />
        </div>

        <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-[#1A1A1A] mb-2">
          JobMatch
        </h1>
        <p className="text-sm text-[#555555] mb-8 leading-relaxed">
          Recommandation automatisée d'offres d'emploi par analyse sémantique de CV
        </p>

        {/* Barre de progression */}
        <div className="w-full space-y-2.5">
          <div className="w-full h-2 bg-[#F0F0EC] rounded-full overflow-hidden border border-[#E4E4E0]">
            <div
              className="h-full bg-[#1F6F54] rounded-full transition-all duration-100 ease-out"
              style={{ width: `${progress}%` }}
            />
          </div>

          <div className="flex items-center justify-between text-xs">
            <span className="text-[#555555] font-medium">
              {LOADING_STEPS[stepIndex]}
            </span>
            <span className="font-semibold text-[#1F6F54] tabular-nums">
              {progress}%
            </span>
          </div>
        </div>
      </div>

      {/* Pied de page avec noms de l'équipe en vert */}
      <div className="relative z-10 text-center text-xs space-y-1">
        <p className="font-semibold text-[#1F6F54]">
          ANTON NELCON Steve • LIMACHE Adrien • MOULAI HACENE Rania • ZAID Ibtissam • ZHENG Caroline
        </p>
      </div>
    </div>
  );
}
