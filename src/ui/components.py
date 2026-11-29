"""src/ui/components.py — éléments d'affichage partagés entre les pages."""

import base64
import hashlib
import io
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, List, Optional, Sequence, Tuple, TypeVar

import streamlit as st
import streamlit.components.v1 as st_components

from i18n_theme import get_lang, get_theme, t

T = TypeVar("T")

MAX_PREVIEW_PAGES = 12


def badges(skills: List[str], color: str) -> str:
    """Une seule chaîne Markdown pour toutes les pastilles (un seul élément Streamlit)."""
    clean = (s.replace("[", "(").replace("]", ")") for s in skills)
    return " ".join(f":{color}-badge[{s}]" for s in clean)


def format_date(iso: Optional[str]) -> Optional[str]:
    """'2026-11-28' (ou '2026-11-28T10:00:00') -> '28/11/2026' ; None si absente ou illisible."""
    try:
        year, month, day = (iso or "")[:10].split("-")
        return f"{int(day):02d}/{int(month):02d}/{int(year)}"
    except ValueError:
        return None


def format_file_size(size_bytes: int) -> str:
    """Formate une taille en octets de façon lisible (ex. '1.0 Mo' / '1.0 MB')."""
    unit_mb = "Mo" if get_lang() == "fr" else "MB"
    unit_kb = "Ko" if get_lang() == "fr" else "KB"
    if size_bytes >= 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} {unit_mb}"
    return f"{max(1, round(size_bytes / 1024))} {unit_kb}"


@st.cache_data(show_spinner=False, max_entries=12)
def render_pdf_pages_b64(pdf_hash: str, content: bytes) -> Tuple[int, List[str]]:
    """Convertit les pages d'un PDF en images JPEG encodées base64 (moteur PDFium) pour un aperçu fiable."""
    _ = pdf_hash  # clé de cache dédiée au contenu du PDF
    try:
        import pypdfium2 as pdfium

        doc = pdfium.PdfDocument(content)
        total = len(doc)
        pages_b64: List[str] = []
        try:
            for idx in range(min(total, MAX_PREVIEW_PAGES)):
                page = doc[idx]
                bitmap = page.render(scale=1.5)
                pil_img = bitmap.to_pil().convert("RGB")
                buf = io.BytesIO()
                pil_img.save(buf, format="JPEG", quality=88, optimize=True)
                pages_b64.append(base64.b64encode(buf.getvalue()).decode("ascii"))
                page.close()
        finally:
            doc.close()
        return total, pages_b64
    except Exception:
        return 0, []


def render_pdf_preview(content: bytes, height: int = 500) -> int:
    """Affiche l'aperçu scrollable d'un PDF dans la zone dédiée via URL.createObjectURL / URL.revokeObjectURL.

    Retourne le nombre total de pages détectées (0 si le rendu natif en repli a été utilisé).
    """
    pdf_hash = hashlib.sha256(content).hexdigest()
    total_pages, pages_b64 = render_pdf_pages_b64(pdf_hash, content)
    dark = get_theme() == "dark"
    bg = "#161B22" if dark else "#F7F7F5"
    sheet_border = "#2B313B" if dark else "#E2E2DC"
    scroll_thumb = "#3B4350" if dark else "#C8C8C0"
    badge_bg = "rgba(22, 27, 34, 0.85)" if dark else "rgba(255, 255, 255, 0.9)"
    badge_fg = "#96A0AE" if dark else "#63666E"

    if pages_b64:
        pages_json = json.dumps(pages_b64)
        html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%;
    height: 100%;
    background: {bg};
    overflow-x: hidden;
    overflow-y: auto;
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  }}
  body::-webkit-scrollbar {{ width: 7px; }}
  body::-webkit-scrollbar-thumb {{ background: {scroll_thumb}; border-radius: 999px; }}
  .pages {{
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 12px;
    padding: 8px 6px 12px 6px;
    width: 100%;
  }}
  .page-wrap {{
    position: relative;
    width: 100%;
    max-width: 100%;
    background: #FFFFFF;
    border: 1px solid {sheet_border};
    border-radius: 6px;
    overflow: hidden;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.08);
  }}
  .page-wrap img {{
    display: block;
    width: 100%;
    max-width: 100%;
    height: auto;
  }}
  .page-num {{
    position: absolute;
    right: 8px;
    bottom: 8px;
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 999px;
    background: {badge_bg};
    color: {badge_fg};
    border: 1px solid {sheet_border};
  }}
</style>
</head>
<body>
  <div id="pages" class="pages"></div>
  <script>
    (function () {{
      const pagesB64 = {pages_json};
      const container = document.getElementById("pages");
      const objectUrls = [];

      function b64ToBlob(b64, mime) {{
        const binary = atob(b64);
        const len = binary.length;
        const bytes = new Uint8Array(len);
        for (let i = 0; i < len; i++) bytes[i] = binary.charCodeAt(i);
        return new Blob([bytes], {{ type: mime }});
      }}

      pagesB64.forEach((b64, idx) => {{
        const blob = b64ToBlob(b64, "image/jpeg");
        const url = URL.createObjectURL(blob);
        objectUrls.push(url);

        const wrap = document.createElement("div");
        wrap.className = "page-wrap";

        const img = document.createElement("img");
        img.src = url;
        img.alt = "Page " + (idx + 1);
        wrap.appendChild(img);

        if (pagesB64.length > 1) {{
          const badge = document.createElement("span");
          badge.className = "page-num";
          badge.textContent = (idx + 1) + " / {total_pages}";
          wrap.appendChild(badge);
        }}
        container.appendChild(wrap);
      }});

      function revokeAll() {{
        while (objectUrls.length) {{
          URL.revokeObjectURL(objectUrls.pop());
        }}
      }}
      window.addEventListener("pagehide", revokeAll);
      window.addEventListener("beforeunload", revokeAll);
    }})();
  </script>
</body>
</html>"""
    else:
        pdf_b64 = base64.b64encode(content).decode("ascii")
        html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body, iframe {{ width: 100%; height: 100%; border: 0; background: {bg}; overflow: hidden; }}
</style>
</head>
<body>
  <iframe id="pdf-frame" title="CV PDF"></iframe>
  <script>
    (function () {{
      const binary = atob("{pdf_b64}");
      const bytes = new Uint8Array(binary.length);
      for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
      const blob = new Blob([bytes], {{ type: "application/pdf" }});
      const blobUrl = URL.createObjectURL(blob);
      document.getElementById("pdf-frame").src = blobUrl + "#view=FitH&navpanes=0";
      function cleanup() {{ URL.revokeObjectURL(blobUrl); }}
      window.addEventListener("pagehide", cleanup);
      window.addEventListener("beforeunload", cleanup);
    }})();
  </script>
</body>
</html>"""

    if hasattr(st, "iframe"):
        st.iframe(html, width="stretch", height=height)
    else:
        st_components.html(html, height=height, scrolling=False)
    return total_pages


def _clock(seconds: float) -> str:
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def _animated_progress(elapsed: float, server_progress: float) -> float:
    """Progression fluide : rapide jusqu'à ~30 %, ralentit vers ~90 %, n'atteint 100 % qu'à la fin."""
    if elapsed <= 10.0:
        est = 0.04 + 0.26 * (1.0 - math.exp(-elapsed / 3.5))
    else:
        base = 0.04 + 0.26 * (1.0 - math.exp(-10.0 / 3.5))
        est = base + (0.90 - base) * (1.0 - math.exp(-(elapsed - 10.0) / 45.0))
    return min(0.90, max(est, min(0.90, server_progress)))


def _async_stage_label(progress: float, server_stage: Optional[str]) -> str:
    """Fait évoluer le statut par étapes claires tout au long de l'analyse."""
    if server_stage in ("retrieve", "widen", "rerank", "explain", "validate") or progress >= 0.60:
        return t("stage_comparing_offers")
    if server_stage == "extract" or progress >= 0.30:
        return t("stage_extracting_skills")
    return t("stage_reading_cv")


def run_async_job(
    submit: Callable[[], str],
    poll: Callable[[str], dict],
    *,
    title: str,
    tips: Sequence[str] = (),
    poll_every_s: float = 2.0,
) -> dict:
    """Lance une tâche serveur (`submit` renvoie son identifiant) puis l'interroge toutes les `poll_every_s`
    secondes en affichant une barre animée fluide (0 -> ~30 % -> ~90 %, puis 100 % à la fin), les étapes
    d'avancement, le chronomètre et les conseils."""
    holder = st.empty()
    start = time.monotonic()
    job_id = submit()
    last_poll = -poll_every_s
    job: dict = {"status": "running", "progress": 0.0, "stage": "parse"}
    shown_progress = 0.0
    tick_s = 0.5

    while True:
        now = time.monotonic()
        elapsed = now - start
        if now - last_poll >= poll_every_s:
            job = poll(job_id)
            last_poll = now

        if job.get("status") == "done":
            with holder.container(border=True):
                st.markdown(f"**{title}**")
                st.progress(1.0, text=f"{t('stage_done')}  ·  {_clock(elapsed)} {t('elapsed_suffix')}")
                st.caption(t("dont_leave_page"))
                if tips:
                    st.caption(f":material/lightbulb: {tips[int(elapsed // 12) % len(tips)]}")
            time.sleep(0.35)
            holder.empty()
            return job["result"]

        server_prog = float(job.get("progress") or 0.0)
        shown_progress = max(shown_progress, _animated_progress(elapsed, server_prog))
        label = _async_stage_label(shown_progress, job.get("stage"))

        with holder.container(border=True):
            st.markdown(f"**{title}**")
            st.progress(shown_progress, text=f"{label}  ·  {_clock(elapsed)} {t('elapsed_suffix')}")
            st.caption(t("dont_leave_page"))
            if tips:
                st.caption(f":material/lightbulb: {tips[int(elapsed // 12) % len(tips)]}")
        time.sleep(tick_s)


def run_with_progress(task: Callable[[], T], *, title: str, stages: Sequence[Tuple[float, str]],
                      typical_s: float, tips: Sequence[str] = ()) -> T:
    """Exécute `task` (long, bloquant, sans appel Streamlit) dans un thread, et pendant ce temps affiche :
    une barre de progression ESTIMÉE, le temps écoulé, l'étape en cours et la durée habituelle.

    Le serveur ne renvoie aucune progression réelle : la barre suit une courbe qui ralentit (jamais 100 %
    avant la fin), et les étapes sont indicatives. Au-delà de 1,5 fois la durée habituelle, un message
    rassure l'utilisateur. `stages` = [(part de la durée habituelle à partir de laquelle l'étape commence, texte)].
    Relève l'exception de `task` s'il y en a une.
    """
    holder = st.empty()
    start = time.monotonic()
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(task)
        while not future.done():
            elapsed = time.monotonic() - start
            label = [text for threshold, text in stages if elapsed >= threshold * typical_s][-1]
            progress = min(0.95, 1 - math.exp(-elapsed / typical_s))
            with holder.container(border=True):
                st.markdown(f"**{title}**")
                st.progress(progress, text=f"{label}…  ·  {_clock(elapsed)} {t('elapsed_suffix')}")
                if elapsed > 1.5 * typical_s:
                    st.caption(t("longer_than_usual"))
                else:
                    usual = f"{round(typical_s / 60)} min" if typical_s >= 90 else f"{round(typical_s)} s"
                    st.caption(t("usual_duration", usual=usual))
                if tips:
                    st.caption(f":material/lightbulb: {tips[int(elapsed // 12) % len(tips)]}")
            time.sleep(1)
    holder.empty()
    return future.result()
