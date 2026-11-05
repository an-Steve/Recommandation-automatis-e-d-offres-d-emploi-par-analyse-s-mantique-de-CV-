import React, { useState } from "react";
import { 
  User, 
  Mail, 
  Briefcase, 
  MapPin, 
  ShieldCheck, 
  Sliders, 
  Save, 
  CheckCircle2, 
  Bell,
  Sparkles
} from "lucide-react";

export default function SettingsPage({ currentUser, onUpdateUser }) {
  const [name, setName] = useState(currentUser?.name || "Ahounou Evrard");
  const [email, setEmail] = useState(currentUser?.email || "ahounou.evrard@master2-ia.fr");
  const [contract, setContract] = useState(currentUser?.contract || "Alternance");
  const [location, setLocation] = useState("Île-de-France (Paris / Grand Paris)");
  const [remotePref, setRemotePref] = useState("Hybride (2-3j/semaine)");
  const [topK, setTopK] = useState(5);
  const [enableSlmAudit, setEnableSlmAudit] = useState(true);
  const [saved, setSaved] = useState(false);

  const handleSave = (e) => {
    e.preventDefault();
    if (onUpdateUser) {
      onUpdateUser({
        ...currentUser,
        name,
        email,
        contract,
        location,
        remotePref,
        topK,
        enableSlmAudit
      });
    }
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="max-w-4xl mx-auto py-8 px-4 sm:px-6">
      <div className="mb-8">
        <h1 className="text-2xl font-bold tracking-tight text-zinc-900">
          Paramètres du Compte & Préférences de Matching
        </h1>
        <p className="text-xs text-zinc-500 mt-1">
          Ajustez vos filtres d'éligibilité pour calibrer l'algorithme hybride à votre profil de recherche.
        </p>
      </div>

      {saved && (
        <div className="mb-6 p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-3 animate-in fade-in duration-200">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>Vos préférences ont été enregistrées avec succès et appliquées au moteur de matching.</span>
        </div>
      )}

      <form onSubmit={handleSave} className="space-y-6">
        {/* Section 1 : Informations Candidat */}
        <div className="p-6 rounded-2xl bg-white border border-zinc-200 shadow-xs">
          <h2 className="text-sm font-semibold text-zinc-900 mb-4 flex items-center gap-2">
            <User className="w-4 h-4 text-emerald-600" />
            Informations Personnelles
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-zinc-700 mb-1">
                Nom complet
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 focus:outline-hidden focus:ring-2 focus:ring-emerald-500"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-zinc-700 mb-1">
                Adresse email
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 focus:outline-hidden focus:ring-2 focus:ring-emerald-500"
              />
            </div>
          </div>
        </div>

        {/* Section 2 : Préférences de Contrat (Filtrage Strict) */}
        <div className="p-6 rounded-2xl bg-white border border-zinc-200 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-zinc-900 flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
              Contrat Cible & Localisation
            </h2>
            <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
              Filtre Déterministe
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-zinc-700 mb-1">
                Type de contrat impératif
              </label>
              <select
                value={contract}
                onChange={(e) => setContract(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 bg-white focus:outline-hidden focus:ring-2 focus:ring-emerald-500 font-medium"
              >
                <option value="Alternance">Alternance / Contrat d'apprentissage ou pro</option>
                <option value="Stage">Stage de fin d'études</option>
                <option value="CDI">CDI (Contrat à Durée Indéterminée)</option>
                <option value="CDD">CDD</option>
                <option value="Freelance">Freelance / Indépendant</option>
              </select>
              <p className="text-[11px] text-zinc-400 mt-1">
                Le moteur exclura automatiquement toutes les offres ne correspondant pas à ce contrat.
              </p>
            </div>

            <div>
              <label className="block text-xs font-medium text-zinc-700 mb-1">
                Localisation cible
              </label>
              <div className="relative">
                <MapPin className="w-4 h-4 text-zinc-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-zinc-200 focus:outline-hidden focus:ring-2 focus:ring-emerald-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-zinc-700 mb-1">
                Politique Télétravail préférée
              </label>
              <select
                value={remotePref}
                onChange={(e) => setRemotePref(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-zinc-200 bg-white focus:outline-hidden focus:ring-2 focus:ring-emerald-500"
              >
                <option value="Hybride (2-3j/semaine)">Hybride (2 à 3 jours / semaine)</option>
                <option value="100% Télétravail">100% Télétravail / Full Remote</option>
                <option value="Sur site">Sur site uniquement</option>
                <option value="Indifférent">Indifférent</option>
              </select>
            </div>
          </div>
        </div>

        {/* Section 3 : Paramètres Algorithmiques */}
        <div className="p-6 rounded-2xl bg-white border border-zinc-200 shadow-xs">
          <h2 className="text-sm font-semibold text-zinc-900 mb-4 flex items-center gap-2">
            <Sliders className="w-4 h-4 text-emerald-600" />
            Paramètres du Pipeline Hybride
          </h2>

          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs font-medium text-zinc-800">Nombre d'offres affichées (Top K)</div>
                <div className="text-[11px] text-zinc-500">Sélectionne les offres les plus pertinentes après re-ranking FlashRank</div>
              </div>
              <div className="flex items-center gap-2">
                {[5, 10, 15].map((k) => (
                  <button
                    key={k}
                    type="button"
                    onClick={() => setTopK(k)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                      topK === k
                        ? "bg-zinc-900 text-white"
                        : "bg-zinc-100 text-zinc-600 hover:bg-zinc-200"
                    }`}
                  >
                    Top {k}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center justify-between pt-3 border-t border-zinc-100">
              <div>
                <div className="text-xs font-medium text-zinc-800">Activer le module d'audit SLM Qwen 2.5</div>
                <div className="text-[11px] text-zinc-500">Génère un rapport argumenté d'adéquation et de Skill Gap par IA locale</div>
              </div>
              <input
                type="checkbox"
                checked={enableSlmAudit}
                onChange={(e) => setEnableSlmAudit(e.target.checked)}
                className="w-4 h-4 text-emerald-600 rounded border-zinc-300 focus:ring-emerald-500"
              />
            </div>
          </div>
        </div>

        {/* Bouton de sauvegarde */}
        <div className="flex justify-end">
          <button
            type="submit"
            className="py-2.5 px-6 rounded-xl bg-zinc-950 hover:bg-zinc-800 text-white font-medium text-xs transition-colors shadow-sm flex items-center gap-2 cursor-pointer"
          >
            <Save className="w-4 h-4" />
            Enregistrer les modifications
          </button>
        </div>
      </form>
    </div>
  );
}
