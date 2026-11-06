import React from "react";
import { User, LogIn, Menu, ShieldCheck } from "lucide-react";

export default function Navbar({ 
  activeTab, 
  currentUser, 
  onOpenAuth, 
  onToggleSidebar 
}) {
  const getTabLabel = () => {
    switch (activeTab) {
      case "intro":
        return "Animation 3D";
      case "landing":
        return "Présentation";
      case "dashboard":
        return "Mes Opportunités";
      case "settings":
        return "Mon Profil & Critères";
      default:
        return "Tableau de Bord";
    }
  };

  return (
    <header className="sticky top-0 z-40 bg-white/95 backdrop-blur-md border-b border-zinc-200/80 px-4 sm:px-6 h-14 flex items-center justify-between">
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
          <span className="text-zinc-400 font-medium hidden sm:inline">TalentMatch</span>
          <span className="text-zinc-300 hidden sm:inline">/</span>
          <span className="font-semibold text-zinc-900">{getTabLabel()}</span>
        </div>
      </div>

      {/* Right : User Profile Action */}
      <div className="flex items-center gap-3">
        {currentUser ? (
          <div className="flex items-center gap-2.5">
            <span className="text-xs font-semibold text-zinc-800 hidden sm:inline">
              {currentUser.name}
            </span>
            <div className="w-8 h-8 rounded-full bg-zinc-900 text-white font-bold text-xs flex items-center justify-center">
              {currentUser.name ? currentUser.name.charAt(0).toUpperCase() : "C"}
            </div>
          </div>
        ) : (
          <button
            onClick={onOpenAuth}
            className="flex items-center gap-1.5 py-1.5 px-3 rounded-lg bg-zinc-900 hover:bg-zinc-800 text-white text-xs font-medium transition-colors shadow-2xs cursor-pointer"
          >
            <LogIn className="w-3.5 h-3.5" />
            <span>Connexion</span>
          </button>
        )}
      </div>
    </header>
  );
}
