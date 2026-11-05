import React from "react";
import { 
  LayoutDashboard, 
  Home, 
  Settings, 
  Sparkles, 
  FileText, 
  LogIn, 
  LogOut, 
  User, 
  CheckCircle2, 
  Layers,
  Briefcase,
  Globe
} from "lucide-react";

export default function Sidebar({ 
  activeTab, 
  setActiveTab, 
  currentUser, 
  onOpenAuth, 
  onLogout 
}) {
  const navItems = [
    { id: "intro", label: "Intro 3D Globe Mesh", icon: Globe },
    { id: "landing", label: "Accueil & Concept", icon: Home },
    { id: "dashboard", label: "Dashboard Matching", icon: LayoutDashboard },
    { id: "settings", label: "Mon Compte & Préférences", icon: Settings },
  ];

  return (
    <aside className="w-64 bg-zinc-950 text-zinc-200 border-r border-zinc-800 flex flex-col justify-between shrink-0 select-none min-h-screen">
      {/* Header Brand */}
      <div>
        <div className="p-5 border-b border-zinc-800/80 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <div className="text-sm font-semibold tracking-tight text-white flex items-center gap-1.5">
                Catalyst <span className="text-[10px] uppercase font-bold tracking-wider px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">IA</span>
              </div>
              <div className="text-[11px] text-zinc-400">Recruitment SaaS</div>
            </div>
          </div>
        </div>

        {/* Navigation list */}
        <div className="p-3">
          <div className="px-3 py-2 text-[10px] font-semibold uppercase tracking-wider text-zinc-400">
            Navigation
          </div>
          <nav className="space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-xs font-medium transition-all cursor-pointer ${
                    isActive
                      ? "bg-zinc-800 text-white shadow-sm font-semibold border border-zinc-700/60"
                      : "text-zinc-300 hover:text-white hover:bg-zinc-900"
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? "text-emerald-400" : "text-zinc-400"}`} />
                  {item.label}
                </button>
              );
            })}
          </nav>

          {/* Quick Metrics Badge */}
          <div className="mt-6 mx-1 p-3 rounded-xl bg-zinc-900/60 border border-zinc-800/80">
            <div className="flex items-center justify-between text-[11px] text-zinc-400 mb-1.5">
              <span>Dataset Actif</span>
              <span className="flex items-center gap-1 text-emerald-400 font-mono text-[10px]">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span> Live
              </span>
            </div>
            <div className="space-y-1 text-xs">
              <div className="flex justify-between text-zinc-300">
                <span>Offres Indexées</span>
                <span className="font-semibold text-white">829</span>
              </div>
              <div className="flex justify-between text-zinc-300">
                <span>Profils Benchmarks</span>
                <span className="font-semibold text-white">66</span>
              </div>
              <div className="flex justify-between text-zinc-300">
                <span>Filtre Contrats</span>
                <span className="text-emerald-400 font-medium">100% Strict</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* User Session Footer */}
      <div className="p-3 border-t border-zinc-800/80">
        {currentUser ? (
          <div className="p-2 rounded-xl bg-zinc-900 border border-zinc-800 flex items-center justify-between">
            <div className="flex items-center gap-2.5 overflow-hidden">
              <div className="w-8 h-8 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 flex items-center justify-center font-bold text-xs shrink-0">
                {currentUser.name ? currentUser.name.charAt(0).toUpperCase() : "U"}
              </div>
              <div className="truncate text-left">
                <div className="text-xs font-semibold text-white truncate">
                  {currentUser.name || "Candidat"}
                </div>
                <div className="text-[10px] text-zinc-400 truncate">
                  {currentUser.email || "candidat@master2-ia.fr"}
                </div>
              </div>
            </div>
            <button
              onClick={onLogout}
              title="Se déconnecter"
              className="p-1.5 text-zinc-400 hover:text-rose-400 hover:bg-zinc-800 rounded-lg transition-colors cursor-pointer"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <button
            onClick={onOpenAuth}
            className="w-full py-2.5 px-3 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-zinc-950 font-semibold text-xs transition-colors flex items-center justify-center gap-2 shadow-sm cursor-pointer"
          >
            <LogIn className="w-4 h-4" />
            Connexion / Inscription
          </button>
        )}
      </div>
    </aside>
  );
}
