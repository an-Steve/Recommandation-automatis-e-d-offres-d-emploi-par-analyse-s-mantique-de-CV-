import React, { useState } from "react";
import AsciiWaveCanvas from "../components/AsciiWaveCanvas";
import Extruded3DLogo from "../components/Extruded3DLogo";
import avatar1 from "../assets/framer/avatar1.jpg";
import avatar2 from "../assets/framer/avatar2.jpg";
import avatar3 from "../assets/framer/avatar3.jpg";
import { 
  ArrowRight, 
  Target, 
  ShieldCheck, 
  Sparkles,
  Mail,
  Move3d
} from "lucide-react";

export default function LandingPage({ onGoToDashboard, onOpenAuth }) {
  const [emailInput, setEmailInput] = useState("");

  const handleJoin = (e) => {
    e.preventDefault();
    if (emailInput.trim()) {
      onOpenAuth(emailInput.trim());
    } else {
      onOpenAuth();
    }
  };

  const steps = [
    {
      num: "01",
      title: "Déposez votre CV",
      desc: "Importez votre profil en un clic. Vos compétences clés, parcours et niveau de séniorité sont extraits avec clarté."
    },
    {
      num: "02",
      title: "Visualisez vos correspondances",
      desc: "Accédez à des opportunités réelles sélectionnées selon vos critères stricts de contrat (alternance, stage, CDI)."
    },
    {
      num: "03",
      title: "Postulez avec des atouts clairs",
      desc: "Chaque poste identifie vos forces validées et vous offre des conseils concrets pour préparer vos entretiens."
    }
  ];

  const benefits = [
    {
      icon: Target,
      title: "Zéro Bruit, Pertinence Maximale",
      desc: "Fini les alertes d'offres inadaptées. Seules les opportunités en adéquation avec votre bagage technique vous sont suggérées."
    },
    {
      icon: ShieldCheck,
      title: "Contrats Ciblés & Transparents",
      desc: "Alternance, stage ou premier emploi : vos préférences géographiques et contractuelles sont scrupuleusement respectées."
    },
    {
      icon: Sparkles,
      title: "Préparation Précise aux Entretiens",
      desc: "Identifiez immédiatement les compétences clés de l'annonce et vos atouts différenciateurs pour valoriser votre profil."
    }
  ];

  return (
    <div className="min-h-screen bg-black text-zinc-100 flex flex-col selection:bg-cyan-500/20 selection:text-cyan-300">
      {/* Top Bar / Minimalist Header */}
      <header className="w-full max-w-6xl mx-auto px-6 py-6 flex items-center justify-between z-20">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-zinc-900 border border-zinc-800 flex items-center justify-center">
            <span className="w-2.5 h-2.5 rounded-full bg-cyan-400 shadow-[0_0_8px_#00ffe1]"></span>
          </div>
          <span className="font-semibold text-sm tracking-tight text-white">TalentMatch</span>
        </div>

        <div className="flex items-center gap-4 text-xs">
          <a
            href="mailto:contact@talentmatch.fr"
            className="text-zinc-400 hover:text-white transition-colors hidden sm:inline-flex items-center gap-1.5"
          >
            <Mail className="w-3.5 h-3.5" />
            <span>Contact</span>
          </a>
          <button
            onClick={() => onOpenAuth()}
            className="px-4 py-2 rounded-full bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-300 hover:text-white font-medium transition-all cursor-pointer"
          >
            Se connecter
          </button>
        </div>
      </header>

      {/* Framer Enrolment Hero Section */}
      <section className="relative w-full max-w-6xl mx-auto px-6 pt-4 pb-16 flex-1 flex flex-col justify-center">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          
          {/* Left Column: Enrolment Hero Copy & Form */}
          <div className="lg:col-span-7 flex flex-col items-start text-left">
            {/* Launching Soon Badge */}
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-zinc-950/90 border border-zinc-800 text-xs text-zinc-300 mb-6 shadow-sm">
              <span className="w-2 h-2 rounded-full bg-cyan-400 animate-ping"></span>
              <span className="font-medium tracking-wide">Recrutement Tech & Data 2026</span>
            </div>

            {/* Main Headline */}
            <h1 className="text-4xl sm:text-6xl font-medium tracking-tight text-white leading-[1.1] mb-5">
              Trouvez l'offre taillée pour votre talent.
            </h1>

            {/* Subtitle */}
            <p className="text-base text-zinc-400 max-w-lg leading-relaxed mb-8">
              Rejoignez plus de 1 200 candidats et accédez instantanément à une sélection d'offres qualifiées, avec analyse de vos atouts et recommandations personnalisées.
            </p>

            {/* Framer-Style Capsule Email Input Form */}
            <form onSubmit={handleJoin} className="w-full max-w-md mb-6">
              <div className="flex items-center p-1.5 rounded-2xl bg-zinc-900/90 border border-zinc-700/60 shadow-xl focus-within:border-cyan-400/80 transition-all">
                <input
                  type="email"
                  value={emailInput}
                  onChange={(e) => setEmailInput(e.target.value)}
                  placeholder="votre.email@exemple.com"
                  className="flex-1 px-4 py-2 bg-transparent text-sm text-white placeholder-zinc-500 focus:outline-none"
                />
                <button
                  type="submit"
                  className="px-5 py-2.5 rounded-xl bg-white hover:bg-zinc-200 text-zinc-950 font-semibold text-xs transition-all cursor-pointer flex items-center gap-1.5 shadow-md shrink-0"
                >
                  <span>Rejoindre</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </form>

            {/* Secondary Direct Action */}
            <div className="flex items-center gap-3 mb-8">
              <button
                onClick={onGoToDashboard}
                className="text-xs text-zinc-400 hover:text-white transition-colors flex items-center gap-1 cursor-pointer underline underline-offset-4 decoration-zinc-700 hover:decoration-white"
              >
                <span>Accéder directement au tableau de bord des offres</span>
                <ArrowRight className="w-3 h-3" />
              </button>
            </div>

            {/* Social Proof: Overlapping Framer Avatars */}
            <div className="inline-flex items-center gap-3 px-3.5 py-1.5 rounded-full bg-zinc-950 border border-zinc-800/80">
              <div className="flex -space-x-2">
                <img
                  src={avatar1}
                  alt="Candidat 1"
                  className="w-7 h-7 rounded-full border-2 border-zinc-950 object-cover"
                />
                <img
                  src={avatar2}
                  alt="Candidat 2"
                  className="w-7 h-7 rounded-full border-2 border-zinc-950 object-cover"
                />
                <img
                  src={avatar3}
                  alt="Candidat 3"
                  className="w-7 h-7 rounded-full border-2 border-zinc-950 object-cover"
                />
              </div>
              <span className="text-xs font-medium text-zinc-300">
                Rejoint par <strong className="text-white">1 200+ candidats</strong>
              </span>
            </div>
          </div>

          {/* Right Column: Interactive 3D Card (Framer Wave Canvas + Extruded 3D Logo) */}
          <div className="lg:col-span-5 relative w-full h-[440px] sm:h-[480px] rounded-3xl overflow-hidden border border-zinc-800 bg-zinc-950 shadow-2xl flex items-center justify-center group">
            {/* Layer 1: ASCII Wave Matrix Canvas */}
            <div className="absolute inset-0 z-0">
              <AsciiWaveCanvas
                characters="●•·"
                colors={["#00ffe1"]}
                backgroundColor="#000000"
                cellSize={7}
                frequency={0.027}
                speed={0.3}
                glowIntensity={1.4}
                glowBlur={35}
              />
            </div>

            {/* Layer 2: Extruded 3D Interactive Emblem */}
            <div className="relative z-10 flex flex-col items-center justify-center">
              <Extruded3DLogo
                depth={28}
                layerSpacing={1.3}
                size={220}
                speed={7}
                dragSensitivity={0.5}
              />
            </div>

            {/* Layer 3: Interactive Hint Badge */}
            <div className="absolute bottom-4 inset-x-0 flex justify-center z-20 pointer-events-none">
              <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-zinc-950/80 backdrop-blur-md border border-zinc-800 text-[11px] text-zinc-400">
                <Move3d className="w-3.5 h-3.5 text-cyan-400" />
                <span>Interactif • Glissez pour pivoter en 3D</span>
              </div>
            </div>
          </div>

        </div>
      </section>

      {/* How it Works (3 Steps) */}
      <section className="py-16 px-6 max-w-6xl mx-auto w-full border-t border-zinc-900">
        <div className="text-center max-w-xl mx-auto mb-12">
          <span className="text-xs font-semibold uppercase tracking-wider text-cyan-400 mb-2 block">
            Parcours Simplifié
          </span>
          <h2 className="text-2xl sm:text-3xl font-medium tracking-tight text-white">
            Comment décrocher votre opportunité idéale
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {steps.map((s) => (
            <div 
              key={s.num} 
              className="p-6 rounded-2xl bg-zinc-950 border border-zinc-800/80 hover:border-zinc-700 transition-all"
            >
              <div className="text-xs font-mono text-cyan-400 font-semibold mb-3">
                {s.num}
              </div>
              <h3 className="text-base font-medium text-white mb-2">{s.title}</h3>
              <p className="text-xs text-zinc-400 leading-relaxed">
                {s.desc}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Benefits */}
      <section className="py-16 px-6 max-w-6xl mx-auto w-full border-t border-zinc-900">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {benefits.map((b, i) => {
            const Icon = b.icon;
            return (
              <div 
                key={i} 
                className="p-6 rounded-2xl bg-zinc-950 border border-zinc-800/80 hover:border-cyan-500/30 transition-all"
              >
                <div className="w-9 h-9 rounded-xl bg-zinc-900 border border-zinc-800 flex items-center justify-center text-cyan-400 mb-4">
                  <Icon className="w-4 h-4" />
                </div>
                <h3 className="text-base font-medium text-white mb-2">{b.title}</h3>
                <p className="text-xs text-zinc-400 leading-relaxed">
                  {b.desc}
                </p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Enrolment Minimalist Footer */}
      <footer className="mt-auto py-8 border-t border-zinc-900 px-6 max-w-6xl mx-auto w-full flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-zinc-500">
        <p>© 2026 TalentMatch. Tous droits réservés.</p>
        <div className="flex items-center gap-4">
          <a href="https://x.com" target="_blank" rel="noreferrer" className="text-zinc-500 hover:text-white transition-colors" aria-label="X">
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 24.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
          </a>
          <a href="https://linkedin.com" target="_blank" rel="noreferrer" className="text-zinc-500 hover:text-white transition-colors" aria-label="LinkedIn">
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M19 0h-14c-2.761 0-5 2.239-5 5v14c0 2.761 2.239 5 5 5h14c2.762 0 5-2.239 5-5v-14c0-2.761-2.238-5-5-5zm-11 19h-3v-11h3v11zm-1.5-12.268c-.966 0-1.75-.79-1.75-1.764s.784-1.764 1.75-1.764 1.75.79 1.75 1.764-.783 1.764-1.75 1.764zm13.5 12.268h-3v-5.604c0-3.368-4-3.113-4 0v5.604h-3v-11h3v1.765c1.396-2.586 7-2.777 7 2.476v6.759z"/></svg>
          </a>
          <a href="https://github.com" target="_blank" rel="noreferrer" className="text-zinc-500 hover:text-white transition-colors" aria-label="GitHub">
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path fillRule="evenodd" clipRule="evenodd" d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"/></svg>
          </a>
        </div>
      </footer>
    </div>
  );
}
