import React from "react";
import { 
  LayoutDashboard, 
  Home, 
  Settings, 
  Bookmark, 
  LogIn, 
  LogOut, 
  UserCheck, 
  Sparkles, 
  Briefcase, 
  Folder, 
  ChevronRight, 
  Users, 
  UploadCloud 
} from "lucide-react";
import sparkleSvg from "../assets/framer/sparkle.svg";

export default function LeftSidebar({
  activeTab,
  setActiveTab,
  currentUser,
  contractFilter,
  onContractFilterChange,
  candidates = [],
  currentCandidate,
  onSelectCandidate,
  onOpenUpload,
  onOpenAuth,
  onLogout,
  bookmarksCount = 0
}) {
  const navItems = [
    { id: "dashboard", label: "Opportunités", icon: LayoutDashboard },
    { id: "favorites", label: "Favoris & Suivi", icon: Bookmark, badge: bookmarksCount },
    { id: "settings", label: "Profil & Critères", icon: Settings },
    { id: "landing", label: "Page d'Accueil", icon: Home },
  ];

  const contractTypes = [
    { id: "Tous", label: "Tous les contrats" },
    { id: "Alternance", label: "Alternances" },
    { id: "Stage", label: "Stages" },
    { id: "CDI", label: "CDI / Emplois" },
  ];

  return (
    <aside className="w-64 bg-zinc-950 text-zinc-300 border-r border-zinc-800/80 flex flex-col justify-between shrink-0 select-none min-h-screen">
      {/* Brand Header */}
      <div>
        <div className="p-4 border-b border-zinc-800/80 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-zinc-900 border border-zinc-800 flex items-center justify-center p-1.5">
              <img src={sparkleSvg} alt="TalentMatch" className="w-4 h-4 text-cyan-400" />
            </div>
            <div>
              <div className="text-xs font-bold tracking-tight text-white flex items-center gap-1.5">
                <span>TalentMatch</span>
                <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 shadow-[0_0_6px_#00ffe1]"></span>
              </div>
              <div className="text-[10px] text-zinc-500">Recrutement Intelligent</div>
            </div>
          </div>
          <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-zinc-900 text-zinc-400 border border-zinc-800">
            v2.4
          </span>
        </div>

        {/* Navigation Section */}
        <div className="p-3">
          <div className="px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-zinc-500">
            Espace Candidat
          </div>
          <nav className="space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs font-medium transition-all cursor-pointer ${
                    isActive
                      ? "bg-zinc-900 text-white font-semibold border border-zinc-800 shadow-sm"
                      : "text-zinc-400 hover:text-white hover:bg-zinc-900/60"
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <Icon className={`w-4 h-4 ${isActive ? "text-cyan-400" : "text-zinc-400"}`} />
                    <span>{item.label}</span>
                  </div>
                  {item.badge !== undefined && item.badge > 0 && (
                    <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-cyan-500/20 text-cyan-300 font-mono font-bold">
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Filtres Rapides de Contrats (Inspiré de Tools / Presets dans retouch) */}
        <div className="px-3 py-2">
          <div className="px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-zinc-500">
            Filtre par Contrat
          </div>
          <div className="space-y-1">
            {contractTypes.map((c) => {
              const isSelected = contractFilter === c.id;
              return (
                <button
                  key={c.id}
                  onClick={() => onContractFilterChange(c.id)}
                  className={`w-full flex items-center justify-between px-3 py-1.5 rounded-lg text-xs transition-colors cursor-pointer ${
                    isSelected
                      ? "bg-zinc-900/90 text-cyan-300 font-medium border border-zinc-800"
                      : "text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/40"
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <span className={`w-1.5 h-1.5 rounded-full ${isSelected ? "bg-cyan-400 shadow-[0_0_6px_#00ffe1]" : "bg-zinc-700"}`}></span>
                    <span>{c.label}</span>
                  </div>
                  {isSelected && <ChevronRight className="w-3 h-3 text-cyan-400" />}
                </button>
              );
            })}
          </div>
        </div>

        {/* Profils Démo Disponibles */}
        {candidates && candidates.length > 0 && (
          <div className="px-3 py-2">
            <div className="px-3 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-zinc-500">
              Profils Démo Chargés
            </div>
            <div className="space-y-1 max-h-36 overflow-y-auto">
              {candidates.map((cand) => {
                const isCurrent = currentCandidate?.candidate_id === cand.candidate_id;
                return (
                  <button
                    key={cand.candidate_id}
                    onClick={() => onSelectCandidate(cand.candidate_id)}
                    className={`w-full flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs transition-all text-left truncate cursor-pointer ${
                      isCurrent
                        ? "bg-cyan-500/10 text-cyan-300 border border-cyan-500/20 font-medium"
                        : "text-zinc-400 hover:text-white hover:bg-zinc-900/40"
                    }`}
                  >
                    <div className="w-5 h-5 rounded-full bg-zinc-800 text-zinc-300 text-[10px] font-bold flex items-center justify-center shrink-0">
                      {cand.name ? cand.name.charAt(0) : "C"}
                    </div>
                    <span className="truncate">{cand.name || cand.candidate_id}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </div>

      {/* User Session Footer (Inspiré de retouch userData footer) */}
      <div className="p-3 border-t border-zinc-800/80">
        {currentUser ? (
          <div className="p-2.5 rounded-xl bg-zinc-900/80 border border-zinc-800 flex items-center justify-between">
            <div className="flex items-center gap-2.5 overflow-hidden">
              <div className="w-8 h-8 rounded-lg bg-cyan-500/10 border border-cyan-500/20 text-cyan-400 font-bold text-xs flex items-center justify-center shrink-0">
                {currentUser.name ? currentUser.name.charAt(0).toUpperCase() : "C"}
              </div>
              <div className="truncate text-left">
                <div className="text-xs font-medium text-white truncate flex items-center gap-1">
                  <span>{currentUser.name || "Candidat"}</span>
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                </div>
                <div className="text-[10px] text-zinc-400 truncate">
                  {currentUser.contract || "Alternance"}
                </div>
              </div>
            </div>
            <button
              onClick={onLogout}
              title="Se déconnecter"
              className="p-1.5 text-zinc-400 hover:text-red-400 hover:bg-zinc-800 rounded-lg transition-colors cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>
        ) : (
          <button
            onClick={onOpenAuth}
            className="w-full py-2.5 px-3 rounded-xl bg-white hover:bg-zinc-200 text-zinc-950 font-semibold text-xs transition-colors flex items-center justify-center gap-2 shadow-md cursor-pointer"
          >
            <LogIn className="w-3.5 h-3.5" />
            <span>Connexion / Inscription</span>
          </button>
        )}
      </div>
    </aside>
  );
}
