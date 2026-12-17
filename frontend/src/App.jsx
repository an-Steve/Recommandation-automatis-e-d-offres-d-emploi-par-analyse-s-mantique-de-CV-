import { useState } from "react";
import { UserCheck, ListFilter, RefreshCw, Briefcase } from "lucide-react";
import RecommandationsView from "./views/RecommandationsView";
import OffresView from "./views/OffresView";
import MiseAJourView from "./views/MiseAJourView";
import OpeningScreen from "./components/OpeningScreen";
import { Toaster } from "sonner";
import PrivacyNotice from "./components/PrivacyNotice";
import { segmentedTabClass } from "./lib/utils";

const NAV_TABS = [
  { id: "recommandations", label: "Recommandations", Icon: UserCheck },
  { id: "offres", label: "Offres", Icon: ListFilter },
  { id: "mise_a_jour", label: "Mise à jour", Icon: RefreshCw }
];

export default function App() {
  const [showOpening, setShowOpening] = useState(true);
  // Navigation entre les 3 pages Streamlit : 'recommandations' (défaut) | 'offres' | 'mise_a_jour'
  const [activeTab, setActiveTab] = useState("recommandations");
  const [showPrivacy, setShowPrivacy] = useState(false);

  return (
    <div className="min-h-screen bg-white text-[#1A1A1A] font-sans antialiased flex flex-col selection:bg-[#1F6F54]/15 selection:text-[#1F6F54]">
      {showOpening && <OpeningScreen onComplete={() => setShowOpening(false)} />}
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
            {NAV_TABS.map(({ id, label, Icon }) => {
              const isActive = activeTab === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => setActiveTab(id)}
                  className={`flex items-center gap-2 px-3 py-1.5 ${segmentedTabClass(isActive)}`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  <span>{label}</span>
                </button>
              );
            })}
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
          <p className="font-semibold text-[#1F6F54]">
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
