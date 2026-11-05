import React, { useState, useRef } from "react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";
import { UploadCloud, FileText, Sparkles, CheckCircle2, ChevronDown } from "lucide-react";

export default function DropZone3D({ onFileSelect, onCandidateSelect, candidates = [], isLoading = false }) {
  const [isDragOver, setIsDragOver] = useState(false);
  const [selectedFileName, setSelectedFileName] = useState(null);
  const fileInputRef = useRef(null);

  // Valeurs pour la perspective 3D au survol (OriginKit / 3D Card Tilt)
  const x = useMotionValue(0);
  const y = useMotionValue(0);

  // Amortissement fluide de la rotation
  const mouseXSpring = useSpring(x, { stiffness: 150, damping: 20 });
  const mouseYSpring = useSpring(y, { stiffness: 150, damping: 20 });

  const rotateX = useTransform(mouseYSpring, [-0.5, 0.5], ["7deg", "-7deg"]);
  const rotateY = useTransform(mouseXSpring, [-0.5, 0.5], ["-7deg", "7deg"]);

  const handleMouseMove = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const width = rect.width;
    const height = rect.height;
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;
    const xPct = mouseX / width - 0.5;
    const yPct = mouseY / height - 0.5;
    x.set(xPct);
    y.set(yPct);
  };

  const handleMouseLeave = () => {
    x.set(0);
    y.set(0);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const file = e.dataTransfer.files[0];
      if (file.name.toLowerCase().endsWith(".pdf")) {
        setSelectedFileName(file.name);
        onFileSelect(file);
      } else {
        alert("Veuillez déposer un document au format PDF.");
      }
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      const file = e.target.files[0];
      setSelectedFileName(file.name);
      onFileSelect(file);
    }
  };

  return (
    <div className="w-full flex flex-col gap-4">
      {/* Container 3D Tilt interactif */}
      <motion.div
        onMouseMove={handleMouseMove}
        onMouseLeave={handleMouseLeave}
        style={{
          rotateX,
          rotateY,
          transformStyle: "preserve-3d",
        }}
        animate={{
          scale: isDragOver ? 1.02 : 1,
        }}
        transition={{ duration: 0.2 }}
        onClick={() => fileInputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragOver(true);
        }}
        onDragLeave={() => setIsDragOver(false)}
        onDrop={handleDrop}
        className={`relative cursor-pointer rounded-2xl p-8 border-2 transition-all duration-300 bg-white shadow-xl shadow-zinc-200/50 ${
          isDragOver
            ? "border-blue-600 bg-blue-50/30"
            : "border-zinc-200/80 hover:border-zinc-400"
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
          style={{ transform: "translateZ(40px)" }}
          className="flex flex-col items-center justify-center text-center gap-3 select-none pointer-events-none"
        >
          <div className="w-14 h-14 rounded-2xl bg-zinc-900 text-white flex items-center justify-center shadow-lg shadow-zinc-900/20">
            {selectedFileName ? (
              <CheckCircle2 className="w-7 h-7 text-emerald-400 animate-pulse" />
            ) : (
              <UploadCloud className="w-7 h-7 text-zinc-100" />
            )}
          </div>

          <div>
            <h3 className="text-lg font-semibold text-zinc-900 tracking-tight">
              {selectedFileName ? selectedFileName : "Glissez-déposez votre CV (PDF)"}
            </h3>
            <p className="text-sm text-zinc-500 mt-1 max-w-xs">
              Extraction Zero-Shot (GLiNER) & Matching Hybride sur 829 offres réelles.
            </p>
          </div>

          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-zinc-100 border border-zinc-200/80 text-xs font-medium text-zinc-600">
            <Sparkles className="w-3.5 h-3.5 text-blue-600" />
            <span>Format PDF textuel ou scanné (OCR ONNX inclus)</span>
          </div>
        </div>
      </motion.div>

      {/* Sélecteur d'échantillons du Dataset pour test immédiat */}
      <div className="flex flex-col gap-2 pt-1">
        <div className="flex items-center justify-between text-xs font-medium text-zinc-500 px-1">
          <span>Ou testez en 1 clic un candidat du dataset ({candidates.length}) :</span>
        </div>

        <div className="relative">
          <select
            disabled={isLoading}
            onChange={(e) => {
              if (e.target.value) {
                onCandidateSelect(e.target.value);
              }
            }}
            defaultValue=""
            className="w-full appearance-none bg-white border border-zinc-200 text-zinc-800 text-sm rounded-xl px-4 py-2.5 pr-10 hover:border-zinc-300 focus:outline-none focus:ring-2 focus:ring-blue-600/20 focus:border-blue-600 transition-colors shadow-sm cursor-pointer"
          >
            <option value="" disabled>
              Sélectionner un profil candidat réel (Master 2 IA)...
            </option>
            {candidates.map((c) => (
              <option key={c.id} value={c.id}>
                {c.nom} — {c.type_contrat_cible} | {c.poste_cible} (Bac+{c.niveau_etude_max})
              </option>
            ))}
          </select>
          <ChevronDown className="w-4 h-4 text-zinc-400 absolute right-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
        </div>
      </div>
    </div>
  );
}
