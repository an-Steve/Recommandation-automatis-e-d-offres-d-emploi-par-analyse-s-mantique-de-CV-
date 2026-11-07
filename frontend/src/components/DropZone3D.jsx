import React, { useState, useRef } from "react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";
import { UploadCloud, FileText, CheckCircle2, ChevronDown, Loader2 } from "lucide-react";

export default function DropZone3D({ 
  onUploadFile, 
  onFileSelect, 
  onCandidateSelect, 
  candidates = [], 
  isLoading = false,
  loadingStep = ""
}) {
  const [isDragOver, setIsDragOver] = useState(false);
  const [selectedFileName, setSelectedFileName] = useState(null);
  const fileInputRef = useRef(null);

  // Valeurs pour la perspective 3D au survol
  const x = useMotionValue(0);
  const y = useMotionValue(0);

  const mouseXSpring = useSpring(x, { stiffness: 150, damping: 20 });
  const mouseYSpring = useSpring(y, { stiffness: 150, damping: 20 });

  const rotateX = useTransform(mouseYSpring, [-0.5, 0.5], ["5deg", "-5deg"]);
  const rotateY = useTransform(mouseXSpring, [-0.5, 0.5], ["-5deg", "5deg"]);

  const handleMouseMove = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const width = rect.width;
    const height = rect.height;
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;
    x.set(mouseX / width - 0.5);
    y.set(mouseY / height - 0.5);
  };

  const handleMouseLeave = () => {
    x.set(0);
    y.set(0);
  };

  const processFile = (file) => {
    setSelectedFileName(file.name);
    if (onUploadFile) {
      onUploadFile(file);
    } else if (onFileSelect) {
      onFileSelect(file);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const file = e.dataTransfer.files[0];
      if (file.name.toLowerCase().endsWith(".pdf")) {
        processFile(file);
      } else {
        alert("Veuillez déposer un document au format PDF.");
      }
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      const file = e.target.files[0];
      processFile(file);
    }
  };

  return (
    <div className="w-full flex flex-col gap-3.5">
      {/* Zone de Dépôt 3D */}
      <motion.div
        onMouseMove={handleMouseMove}
        onMouseLeave={handleMouseLeave}
        style={{
          rotateX,
          rotateY,
          transformStyle: "preserve-3d",
        }}
        animate={{
          scale: isDragOver ? 1.01 : 1,
        }}
        transition={{ duration: 0.15 }}
        onClick={() => fileInputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragOver(true);
        }}
        onDragLeave={() => setIsDragOver(false)}
        onDrop={handleDrop}
        className={`relative cursor-pointer rounded-2xl p-7 border-2 border-dashed transition-all bg-zinc-950/80 shadow-inner ${
          isDragOver
            ? "border-cyan-400 bg-cyan-950/20"
            : "border-zinc-800 hover:border-zinc-700"
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf"
          className="hidden"
          onChange={handleFileChange}
          disabled={isLoading}
        />

        <div
          style={{ transform: "translateZ(25px)" }}
          className="flex flex-col items-center justify-center text-center gap-3 select-none pointer-events-none"
        >
          <div className="w-12 h-12 rounded-2xl bg-zinc-900 border border-zinc-800 text-cyan-400 flex items-center justify-center shadow-lg">
            {isLoading ? (
              <Loader2 className="w-6 h-6 animate-spin text-cyan-400" />
            ) : selectedFileName ? (
              <CheckCircle2 className="w-6 h-6 text-emerald-400" />
            ) : (
              <UploadCloud className="w-6 h-6 text-zinc-300" />
            )}
          </div>

          <div>
            <h3 className="text-sm font-semibold text-white tracking-tight">
              {isLoading
                ? (loadingStep || "Traitement du CV en cours...")
                : selectedFileName
                ? selectedFileName
                : "Glissez votre CV ici ou cliquez pour importer"}
            </h3>
            <p className="text-xs text-zinc-500 mt-1">
              Document PDF uniquement • Extraction instantanée des compétences
            </p>
          </div>
        </div>
      </motion.div>

      {/* Sélecteur de profils pré-chargés */}
      {candidates && candidates.length > 0 && onCandidateSelect && (
        <div className="flex flex-col gap-1.5">
          <label className="text-[11px] font-semibold text-zinc-500 uppercase tracking-wider">
            Ou choisir un profil existant :
          </label>

          <div className="relative">
            <select
              disabled={isLoading}
              onChange={(e) => {
                if (e.target.value) {
                  onCandidateSelect(e.target.value);
                }
              }}
              defaultValue=""
              className="w-full appearance-none bg-zinc-900 border border-zinc-800 text-zinc-300 text-xs rounded-xl px-3.5 py-2.5 pr-8 hover:border-zinc-700 focus:outline-none focus:border-cyan-400 transition-colors cursor-pointer font-medium"
            >
              <option value="" disabled>
                Sélectionner un profil candidat...
              </option>
              {candidates.map((c) => (
                <option key={c.id || c.candidate_id} value={c.id || c.candidate_id}>
                  {c.name || c.nom} — {c.target_contract || c.type_contrat_cible} | {c.target_role || c.poste_cible || "Data & IA"}
                </option>
              ))}
            </select>
            <ChevronDown className="w-3.5 h-3.5 text-zinc-400 absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none" />
          </div>
        </div>
      )}
    </div>
  );
}
