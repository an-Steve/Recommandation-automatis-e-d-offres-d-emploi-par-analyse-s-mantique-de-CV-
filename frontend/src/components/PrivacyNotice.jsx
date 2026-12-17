import { X } from "lucide-react";

// Information des personnes (RGPD, art. 13) : ce qui est collecté, pourquoi, combien de temps, et leurs droits.
// À relire par l'équipe avant une mise en ligne publique (responsable du traitement, contact).
export default function PrivacyNotice({ onClose }) {
  return (
    <div
      className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="privacy-title"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-lg max-w-xl w-full max-h-[85vh] overflow-y-auto p-6 text-sm text-[#333333] space-y-3"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between">
          <h2 id="privacy-title" className="text-base font-semibold text-[#1A1A1A]">
            Confidentialité et données personnelles
          </h2>
          <button type="button" onClick={onClose} aria-label="Fermer" className="text-[#555555] hover:text-[#1A1A1A]">
            <X className="w-4 h-4" />
          </button>
        </div>

        <p>
          <strong>Responsable :</strong> l'équipe du projet Master 2 IA de l'Université Paris 8 (voir le pied de page).
          Ce site est un démonstrateur universitaire, sans usage commercial.
        </p>
        <p>
          <strong>Ce que nous traitons :</strong> le texte de votre CV et ce que nous en extrayons (nom, e-mail,
          téléphone, compétences, diplôme, expérience), les offres recommandées et les lettres de motivation générées.
        </p>
        <p>
          <strong>Pourquoi :</strong> uniquement pour calculer vos recommandations et rédiger vos lettres
          (base légale : votre demande). Aucune revente, aucune publicité, aucun partage avec des recruteurs.
        </p>
        <p>
          <strong>Où :</strong> le traitement a lieu sur notre serveur (Microsoft Azure, Europe). Les modèles d'IA
          tournent sur ce serveur : votre CV n'est envoyé à aucun service d'IA externe. Le fichier lui-même n'est pas
          conservé, seulement le texte et le profil extraits. Seule la police d'écriture est chargée depuis Fontshare.
        </p>
        <p>
          <strong>Combien de temps :</strong> 30 jours au plus, puis suppression automatique. Les sauvegardes du
          serveur, qui servent seulement en cas de panne, sont effacées au bout de 7 jours.
        </p>
        <p>
          <strong>Vos droits :</strong> après une analyse, le bouton « Supprimer mes données » efface immédiatement
          votre profil, vos recommandations et vos lettres. Pour toute autre demande (accès, rectification), contactez
          l'équipe ; vous pouvez aussi saisir la CNIL (cnil.fr).
        </p>
        <p className="text-xs text-[#777777]">
          Sécurité : connexion chiffrée (HTTPS), fichiers vérifiés avant lecture, nombre d'analyses limité par
          adresse IP, routes d'administration protégées.
        </p>
      </div>
    </div>
  );
}
