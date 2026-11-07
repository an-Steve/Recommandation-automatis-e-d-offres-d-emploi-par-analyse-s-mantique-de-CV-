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
import { toast } from "sonner";

export default function SettingsPage({ currentUser, onUpdateUser }) {
  const [name, setName] = useState(currentUser?.name || "Evrard Ahounou");
  const [email, setEmail] = useState(currentUser?.email || "evrard.ahounou@master2-ia.fr");
  const [contract, setContract] = useState(currentUser?.contract || "Alternance");
  const [location, setLocation] = useState("Île-de-France (Paris / Grand Paris)");
  const [remotePref, setRemotePref] = useState("Hybride (2-3j/semaine)");
  const [topK, setTopK] = useState(8);
  const [enableAdvice, setEnableAdvice] = useState(true);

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
        enableAdvice
      });
    }
    toast.success("Vos préférences ont été enregistrées avec succès !");
  };

  return (
    <div className="flex-1 overflow-y-auto bg-black text-zinc-100 p-6 sm:p-8">
      <div className="max-w-4xl mx-auto space-y-8">
        <div>
          <h1 className="text-xl sm:text-2xl font-medium tracking-tight text-white">
            Mon Compte & Préférences de Recherche
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Définissez vos critères impératifs pour que les offres affichées correspondent exactement à votre projet.
          </p>
        </div>

        <form onSubmit={handleSave} className="space-y-6">
          {/* Section 1 : Informations Profil */}
          <div className="p-6 rounded-2xl bg-zinc-950 border border-zinc-800/80 shadow-md space-y-4">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2 border-b border-zinc-800/80 pb-3">
              <User className="w-4 h-4 text-cyan-400" />
              <span>Identité Candidat</span>
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-zinc-400 mb-1.5">
                  Nom & Prénom
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    className="w-full pl-9 pr-3 py-2 bg-zinc-900 border border-zinc-800 rounded-xl text-xs text-white focus:outline-none focus:border-cyan-400 transition-colors"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-zinc-400 mb-1.5">
                  Adresse Email
                </label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full pl-9 pr-3 py-2 bg-zinc-900 border border-zinc-800 rounded-xl text-xs text-white focus:outline-none focus:border-cyan-400 transition-colors"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Section 2 : Critères de Recrutement */}
          <div className="p-6 rounded-2xl bg-zinc-950 border border-zinc-800/80 shadow-md space-y-4">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2 border-b border-zinc-800/80 pb-3">
              <Briefcase className="w-4 h-4 text-cyan-400" />
              <span>Critères de Contrat & Mobilité</span>
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-medium text-zinc-400 mb-1.5">
                  Type de Contrat Cible
                </label>
                <select
                  value={contract}
                  onChange={(e) => setContract(e.target.value)}
                  className="w-full px-3 py-2 bg-zinc-900 border border-zinc-800 rounded-xl text-xs text-white focus:outline-none focus:border-cyan-400 transition-colors cursor-pointer"
                >
                  <option value="Alternance">Alternance (Apprentissage / Pro)</option>
                  <option value="Stage">Stage (Fin d'études / Césure)</option>
                  <option value="CDI">CDI (Premier Emploi / Confirmé)</option>
                  <option value="Tous">Tous les types de contrat</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-zinc-400 mb-1.5">
                  Zone Géographique
                </label>
                <input
                  type="text"
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  className="w-full px-3 py-2 bg-zinc-900 border border-zinc-800 rounded-xl text-xs text-white focus:outline-none focus:border-cyan-400 transition-colors"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-zinc-400 mb-1.5">
                  Modalité Télétravail
                </label>
                <select
                  value={remotePref}
                  onChange={(e) => setRemotePref(e.target.value)}
                  className="w-full px-3 py-2 bg-zinc-900 border border-zinc-800 rounded-xl text-xs text-white focus:outline-none focus:border-cyan-400 transition-colors cursor-pointer"
                >
                  <option value="Hybride (2-3j/semaine)">Hybride (2-3 jours/semaine)</option>
                  <option value="100% Télétravail">100% Télétravail</option>
                  <option value="Sur site prioritaire">Sur site en présentiel</option>
                  <option value="Indifférent">Indifférent</option>
                </select>
              </div>
            </div>
          </div>

          {/* Bouton d'enregistrement */}
          <div className="flex justify-end pt-2">
            <button
              type="submit"
              className="px-6 py-2.5 rounded-xl bg-white hover:bg-zinc-200 text-zinc-950 font-semibold text-xs transition-all flex items-center gap-2 cursor-pointer shadow-md"
            >
              <Save className="w-3.5 h-3.5" />
              <span>Enregistrer mes préférences</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
