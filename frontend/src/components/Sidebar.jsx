import React from "react";
import { 
  LayoutDashboard, 
  Home, 
  Settings, 
  LogIn, 
  LogOut, 
  Globe,
  Briefcase,
  Bookmark
} from "lucide-react";

export default function Sidebar({ 
  activeTab, 
  setActiveTab, 
  currentUser, 
  onOpenAuth, 
  onLogout 
}) {
  const navItems = [
    { id: "intro", label: "Animation 3D", icon: Globe },
    { id: "landing", label: "Présentation", icon: Home },
    { id: "dashboard", label: "Mes Recommandations", icon: LayoutDashboard },
    { id: "settings", label: "Mon Profil & Critères", icon: Settings },
  ];

  return (
    <aside className="w-60 bg-zinc-950 text-zinc-200 border-r border-zinc-800/80 flex flex-col justify-between shrink-0 select-none min-h-screen">
      {/* Header Brand */}
      <div>
        <div className="p-4 border-b border-zinc-800/80 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 font-bold text-xs">
              TM
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight text-white">
                TalentMatch
              </div>
              <div className="text-[10px] text-zinc-400">Recrutement Tech & Data</div>
            </div>
          </div>
        </div>

        {/* Navigation list */}
        <div className="p-3">
          <div className="px-3 py-2 text-[10px] font-semibold uppercase tracking-wider text-zinc-400">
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
                  className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg text-xs font-medium transition-all cursor-pointer ${
                    isActive
                      ? "bg-zinc-800/90 text-white font-semibold shadow-xs"
                      : "text-zinc-400 hover:text-white hover:bg-zinc-900"
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? "text-emerald-400" : "text-zinc-400"}`} />
                  {item.label}
                </button>
              );
            })}
          </nav>
        </div>
      </div>

      {/* User Session Footer */}
      <div className="p-3 border-t border-zinc-800/80">
        {currentUser ? (
          <div className="p-2.5 rounded-xl bg-zinc-900 border border-zinc-800 flex items-center justify-between">
            <div className="flex items-center gap-2.5 overflow-hidden">
              <div className="w-8 h-8 rounded-full bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 flex items-center justify-center font-bold text-xs shrink-0">
                {currentUser.name ? currentUser.name.charAt(0).toUpperCase() : "C"}
              </div>
              <div className="truncate text-left">
                <div className="text-xs font-semibold text-white truncate">
                  {currentUser.name || "Candidat"}
                </div>
                <div className="text-[10px] text-zinc-400 truncate">
                  {currentUser.contract || "Alternance"}
                </div>
              </div>
            </div>
            <button
              onClick={onLogout}
              title="Se déconnecter"
              className="p-1.5 text-zinc-400 hover:text-rose-400 hover:bg-zinc-800 rounded-lg transition-colors cursor-pointer"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>
        ) : (
          <button
            onClick={onOpenAuth}
            className="w-full py-2 px-3 rounded-lg bg-white hover:bg-zinc-100 text-zinc-950 font-semibold text-xs transition-colors flex items-center justify-center gap-2 shadow-xs cursor-pointer"
          >
            <LogIn className="w-3.5 h-3.5" />
            Connexion / Inscription
          </button>
        )}
      </div>
    </aside>
  );
}
