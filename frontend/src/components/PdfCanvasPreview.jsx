import React, { useEffect, useRef, useState } from "react";
import * as pdfjsLib from "pdfjs-dist";
import pdfWorkerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { Loader2, AlertCircle } from "lucide-react";

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorkerUrl;

/**
 * Affiche toutes les pages d'un fichier PDF sur des canvas HTML5 via PDF.js,
 * sans barre d'outils ni panneau latéral du navigateur, ajusté à la largeur du bloc.
 */
export default function PdfCanvasPreview({ file }) {
  const containerRef = useRef(null);
  const pagesHostRef = useRef(null);
  const [containerWidth, setContainerWidth] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const updateWidth = () => {
      const nextWidth = Math.max(0, el.clientWidth - 24);
      setContainerWidth((prev) => (Math.abs(prev - nextWidth) > 2 ? nextWidth : prev));
    };

    updateWidth();

    if (typeof ResizeObserver !== "undefined") {
      const observer = new ResizeObserver(updateWidth);
      observer.observe(el);
      return () => observer.disconnect();
    }

    window.addEventListener("resize", updateWidth);
    return () => window.removeEventListener("resize", updateWidth);
  }, []);

  useEffect(() => {
    if (!file || containerWidth <= 0) return;

    let cancelled = false;
    let loadingTask = null;
    let activeRenderTask = null;

    const renderPdf = async () => {
      setLoading(true);
      setError(null);

      try {
        const buffer = await file.arrayBuffer();
        if (cancelled) return;

        loadingTask = pdfjsLib.getDocument({ data: new Uint8Array(buffer) });
        const pdfDoc = await loadingTask.promise;
        if (cancelled) {
          return;
        }

        const host = pagesHostRef.current;
        if (!host) return;
        host.innerHTML = "";

        const dpr = Math.min(window.devicePixelRatio || 1, 3);

        for (let pageNum = 1; pageNum <= pdfDoc.numPages; pageNum += 1) {
          if (cancelled) break;

          const page = await pdfDoc.getPage(pageNum);
          if (cancelled) break;

          const baseViewport = page.getViewport({ scale: 1 });
          const scale = containerWidth / baseViewport.width;
          const viewport = page.getViewport({ scale });

          const canvas = document.createElement("canvas");
          canvas.width = Math.floor(viewport.width * dpr);
          canvas.height = Math.floor(viewport.height * dpr);
          canvas.style.width = `${Math.floor(viewport.width)}px`;
          canvas.style.height = `${Math.floor(viewport.height)}px`;
          canvas.className = "block mx-auto bg-white shadow-xs rounded border border-[#E4E4E0]";

          host.appendChild(canvas);

          const ctx = canvas.getContext("2d", { alpha: false });
          if (!ctx) continue;

          activeRenderTask = page.render({
            canvasContext: ctx,
            viewport,
            transform: dpr !== 1 ? [dpr, 0, 0, dpr, 0, 0] : undefined
          });

          await activeRenderTask.promise;
          activeRenderTask = null;
        }
      } catch (err) {
        if (!cancelled && err?.name !== "RenderingCancelledException") {
          setError("Impossible d'afficher l'aperçu de ce PDF.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    renderPdf();

    return () => {
      cancelled = true;
      if (activeRenderTask) {
        try {
          activeRenderTask.cancel();
        } catch {
          // ignore cancellation errors
        }
      }
      if (loadingTask && typeof loadingTask.destroy === "function") {
        loadingTask.destroy().catch(() => {});
      }
    };
  }, [file, containerWidth]);

  return (
    <div
      ref={containerRef}
      className="relative rounded-lg border border-[#C6E4DA] bg-[#F6F6F4] p-3 max-h-[520px] overflow-y-auto"
    >
      {loading && (
        <div className="flex items-center justify-center gap-2 py-8 text-xs text-[#555555]">
          <Loader2 className="w-4 h-4 animate-spin text-[#1F6F54]" />
          <span>Chargement de l'aperçu du CV...</span>
        </div>
      )}

      {error && (
        <div className="flex items-center justify-center gap-2 py-6 text-xs text-[#B91C1C]">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div ref={pagesHostRef} className="space-y-3" />
    </div>
  );
}
