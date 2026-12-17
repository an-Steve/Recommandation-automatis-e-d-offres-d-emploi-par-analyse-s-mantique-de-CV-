import { useState } from "react";
import { UserCheck, ListFilter, RefreshCw, Briefcase } from "lucide-react";
import RecommandationsView from "./views/RecommandationsView";
import OffresView from "./views/OffresView";
import MiseAJourView from "./views/MiseAJourView";
import { Toaster } from "sonner";
import PrivacyNotice from "./components/PrivacyNotice";

export default function App() {
  // Navigation entre les 3 pages Streamlit : 'recommandations' (défaut) | 'offres' | 'mise_a_jour'
  const [activeTab, setActiveTab] = useState("recommandations");
  const [showPrivacy, setShowPrivacy] = useState(false);

  return (
    <div className="min-h-screen bg-white text-[#1A1A1A] font-sans antialiased flex flex-col selection:bg-[#1F6F54]/15 selection:text-[#1F6F54]">
      <Toaster position="top-right" richColors />

      {/* Barre de Navigation Supérieure (Fidèle à st.navigation de Streamlit) */}
      <header className="sticky top-0 z-50 bg-white/95 backdrop-blur-sm border-b border-[#E4E4E0]">
        <div className="max-w-6xl mx-auto px-6 h-14 flex items-center justify-between">
          {/* Logo & Titre JobMatch */}
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg bg-[#1F6F54] text-white flex items-center justify-center font-bold text-xs shadow-sm">
              <Briefcase className="w-4 h-4" />
            </div>
            <span className="text-base font-semibold tracking-tight text-[#1A1A1A]">
              JobMatch
            </span>
          </div>

          {/* Navigation par onglets (Recommandations, Offres, Mise à jour) */}
          <nav className="flex items-center gap-1 bg-[#F6F6F4] p-1 rounded-lg border border-[#E4E4E0]">
            <button
              type="button"
              onClick={() => setActiveTab("recommandations")}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                activeTab === "recommandations"
                  ? "bg-white text-[#1A1A1A] shadow-sm font-semibold"
                  : "text-[#555555] hover:text-[#1A1A1A]"
              }`}
            >
              <UserCheck className="w-3.5 h-3.5" />
              <span>Recommandations</span>
            </button>

            <button
              type="button"
              onClick={() => setActiveTab("offres")}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                activeTab === "offres"
                  ? "bg-white text-[#1A1A1A] shadow-sm font-semibold"
                  : "text-[#555555] hover:text-[#1A1A1A]"
              }`}
            >
              <ListFilter className="w-3.5 h-3.5" />
              <span>Offres</span>
            </button>

            <button
              type="button"
              onClick={() => setActiveTab("mise_a_jour")}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                activeTab === "mise_a_jour"
                  ? "bg-white text-[#1A1A1A] shadow-sm font-semibold"
                  : "text-[#555555] hover:text-[#1A1A1A]"
              }`}
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Mise à jour</span>
            </button>
          </nav>
        </div>
      </header>

      {/* Contenu de la page (mise en page 'centered' ou 'wide' selon la page comme dans Streamlit) */}
      <main className="flex-1 pb-16 pt-6">
        {activeTab === "recommandations" && <RecommandationsView />}
        {activeTab === "offres" && <OffresView />}
        {activeTab === "mise_a_jour" && (
          <MiseAJourView onNavigateToOffres={() => setActiveTab("offres")} />
        )}
      </main>

      <footer className="border-t border-[#E4E4E0] bg-[#F6F6F4]/60 py-5 text-center text-xs text-[#555555]">
        <div className="max-w-6xl mx-auto px-6 space-y-1">
          <p className="font-medium text-[#1A1A1A]">
            Projet Master 2 Intelligence Artificielle — Université Paris 8
          </p>
          <p>
            ANTON NELCON Steve • LIMACHE Adrien • MOULAI HACENE Rania • ZAID Ibtissam • ZHENG Caroline
          </p>
          <p>
            <button type="button" onClick={() => setShowPrivacy(true)} className="underline hover:text-[#1A1A1A]">
              Confidentialité et données personnelles
            </button>
          </p>
        </div>
      </footer>
      {showPrivacy && <PrivacyNotice onClose={() => setShowPrivacy(false)} />}
    </div>
  );
}
