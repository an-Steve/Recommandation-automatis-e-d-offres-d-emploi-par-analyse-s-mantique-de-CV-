import React from "react";
import { Sparkles, Database, Cpu, User, LogIn, Menu, ShieldCheck } from "lucide-react";

export default function Navbar({ 
  activeTab, 
  currentUser, 
  onOpenAuth, 
  onToggleSidebar 
}) {
  const getTabLabel = () => {
    switch (activeTab) {
      case "intro":
        return "Intro 3D Globe Mesh";
      case "landing":
        return "Accueil & Présentation";
      case "dashboard":
        return "Dashboard Analytics & Matching";
      case "settings":
        return "Paramètres & Préférences";
      default:
        return "Dashboard";
    }
  };

  return (
    <header className="sticky top-0 z-40 bg-white/90 backdrop-blur-md border-b border-zinc-200/80 px-4 sm:px-6 h-14 flex items-center justify-between">
      {/* Left : Mobile toggle & Breadcrumb */}
      <div className="flex items-center gap-3">
        <button
          onClick={onToggleSidebar}
          className="lg:hidden p-1.5 rounded-lg text-zinc-500 hover:bg-zinc-100 transition-colors"
          title="Ouvrir le menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-2 text-xs">
          <span className="text-zinc-400 font-medium hidden sm:inline">Catalyst</span>
          <span className="text-zinc-300 hidden sm:inline">/</span>
          <span className="font-semibold text-zinc-800">{getTabLabel()}</span>
        </div>
      </div>

      {/* Right : System status & User Action */}
      <div className="flex items-center gap-3">
        {/* Pipeline badges */}
        <div className="hidden md:flex items-center gap-2 text-xs">
          <span className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-zinc-100 text-zinc-700 text-[11px] font-medium border border-zinc-200/60">
            <Database className="w-3 h-3 text-sky-600" />
            829 Offres
          </span>
          <span className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-zinc-100 text-zinc-700 text-[11px] font-medium border border-zinc-200/60">
            <Cpu className="w-3 h-3 text-emerald-600" />
            FastEmbed + RRF
          </span>
        </div>

        {/* User CTA or Avatar */}
        {currentUser ? (
          <div className="flex items-center gap-2 pl-2 border-l border-zinc-200">
            <div className="w-7 h-7 rounded-full bg-zinc-900 text-white font-bold text-xs flex items-center justify-center">
              {currentUser.name ? currentUser.name.charAt(0).toUpperCase() : "U"}
            </div>
            <span className="text-xs font-semibold text-zinc-800 hidden sm:inline">
              {currentUser.name}
            </span>
          </div>
        ) : (
          <button
            onClick={onOpenAuth}
            className="flex items-center gap-1.5 py-1.5 px-3 rounded-lg bg-zinc-900 hover:bg-zinc-800 text-white text-xs font-medium transition-colors shadow-xs cursor-pointer"
          >
            <LogIn className="w-3.5 h-3.5" />
            <span>Connexion</span>
          </button>
        )}
      </div>
    </header>
  );
}
