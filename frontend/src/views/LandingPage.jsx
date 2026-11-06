import React from "react";
import GlobeMesh from "../components/GlobeMesh";
import { 
  ArrowRight, 
  CheckCircle2, 
  ShieldCheck, 
  FileText, 
  Search, 
  Briefcase, 
  Target, 
  Sparkles,
  Globe
} from "lucide-react";

export default function LandingPage({ onGoToDashboard, onOpenAuth, onOpenIntro }) {
  const steps = [
    {
      num: "1",
      title: "Déposez votre CV",
      desc: "Importez votre document au format PDF. Vos compétences, formations et expériences sont analysées instantanément."
    },
    {
      num: "2",
      title: "Découvrez vos correspondances",
      desc: "Accédez à une sélection d'offres triées de la plus pertinente à la moins pertinente, selon vos critères stricts de contrat."
    },
    {
      num: "3",
      title: "Postulez avec des atouts clairs",
      desc: "Chaque opportunité détaille vos points forts validés et vous donne des conseils concrets pour réussir vos entretiens."
    }
  ];

  const benefits = [
    {
      icon: Target,
      title: "Pertinence Garantie",
      desc: "Fini les alertes d'offres non pertinentes. Notre algorithme évalue l'adéquation globale entre votre profil et les attentes réelles des entreprises."
    },
    {
      icon: ShieldCheck,
      title: "Respect Strict de Vos Critères",
      desc: "Vous recherchez une alternance ou un stage de fin d'études ? Les offres présentées respectent scrupuleusement votre type de contrat recherché."
    },
    {
      icon: Sparkles,
      title: "Préparation aux Recruteurs",
      desc: "Visualisez en un coup d'œil les compétences déjà acquises et celles à mettre en avant pour maximiser vos chances d'embauche."
    }
  ];

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col selection:bg-emerald-500/20 selection:text-emerald-300">
      {/* Hero Section */}
      <section className="relative overflow-hidden pt-12 pb-20 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto w-full">
        {/* Glow backdrop */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[550px] h-[350px] bg-emerald-500/10 blur-[130px] rounded-full pointer-events-none -z-10" />

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          {/* Left Hero Content */}
          <div className="lg:col-span-7 flex flex-col items-start text-left">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-zinc-900 border border-zinc-800 text-xs text-zinc-300 mb-6">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
              <span>Plateforme de Recrutement pour Candidats Tech & Data</span>
            </div>

            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-white leading-tight">
              Trouvez l'offre qui correspond exactement à vos{" "}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 to-teal-300">
                compétences
              </span>
            </h1>

            <p className="mt-5 text-base text-zinc-400 max-w-xl leading-relaxed">
              Importez votre CV. Notre plateforme analyse vos atouts et sélectionne les meilleures opportunités du marché, classées par ordre d'adéquation réelle, avec des conseils sur mesure pour chaque candidature.
            </p>

            <div className="mt-8 flex flex-col sm:flex-row items-center gap-3.5 w-full sm:w-auto">
              <button
                onClick={onGoToDashboard}
                className="w-full sm:w-auto px-6 py-3.5 rounded-xl bg-white hover:bg-zinc-100 text-zinc-950 font-semibold text-sm transition-all flex items-center justify-center gap-2 cursor-pointer shadow-lg"
              >
                <span>Accéder aux Opportunités</span>
                <ArrowRight className="w-4 h-4" />
              </button>

              <button
                onClick={onOpenAuth}
                className="w-full sm:w-auto px-5 py-3.5 rounded-xl bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-300 font-medium text-sm transition-all flex items-center justify-center gap-2 cursor-pointer"
              >
                <span>Créer un profil candidat</span>
              </button>
            </div>
          </div>

          {/* Right Hero: 3D Interactive Card */}
          <div className="lg:col-span-5 relative flex items-center justify-center">
            <div className="w-full h-[380px] rounded-2xl bg-zinc-900/60 border border-zinc-800/80 p-2 overflow-hidden relative group">
              <GlobeMesh className="rounded-xl" />
              <div className="absolute bottom-3 inset-x-3 text-center z-10 pointer-events-none">
                <span className="text-[11px] text-zinc-400 bg-zinc-950/80 px-3 py-1 rounded-full border border-zinc-800">
                  Réseau d'opportunités en temps réel
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Comment ça fonctionne pour vous (3 Étapes Utilisateur) */}
      <section className="py-16 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto w-full border-t border-zinc-900">
        <div className="text-center max-w-xl mx-auto mb-12">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-emerald-400 mb-2">
            Simplicité & Efficacité
          </h2>
          <p className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
            Comment trouver votre prochain poste
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {steps.map((s) => (
            <div 
              key={s.num} 
              className="p-6 rounded-2xl bg-zinc-900/40 border border-zinc-800/80 hover:border-zinc-700 transition-all"
            >
              <div className="w-9 h-9 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 font-bold text-sm flex items-center justify-center mb-4">
                {s.num}
              </div>
              <h3 className="text-base font-semibold text-white mb-2">{s.title}</h3>
              <p className="text-xs text-zinc-400 leading-relaxed">
                {s.desc}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Avantages Candidat */}
      <section className="py-16 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto w-full border-t border-zinc-900">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {benefits.map((b, i) => {
            const Icon = b.icon;
            return (
              <div 
                key={i} 
                className="p-6 rounded-2xl bg-zinc-900/30 border border-zinc-800/80 hover:border-emerald-500/30 transition-all"
              >
                <div className="w-10 h-10 rounded-xl bg-zinc-800 border border-zinc-700/60 flex items-center justify-center text-emerald-400 mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-base font-semibold text-white mb-2">{b.title}</h3>
                <p className="text-xs text-zinc-400 leading-relaxed">
                  {b.desc}
                </p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-auto py-8 border-t border-zinc-900 text-center text-xs text-zinc-400">
        <p>© 2026 TalentMatch • Accompagnement de carrière pour les talents Tech & Data</p>
      </footer>
    </div>
  );
}
