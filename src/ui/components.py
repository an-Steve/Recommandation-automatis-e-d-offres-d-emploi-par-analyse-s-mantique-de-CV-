"""src/ui/components.py — éléments d'affichage partagés entre les pages."""

import math
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, List, Optional, Sequence, Tuple, TypeVar

import streamlit as st

T = TypeVar("T")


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


def _clock(seconds: float) -> str:
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def run_async_job(submit: Callable[[], str], poll: Callable[[str], dict], *, title: str, tips: Sequence[str] = (),
                  poll_every_s: float = 2.0) -> dict:
    """Lance une tâche serveur (`submit` renvoie son identifiant) puis l'interroge toutes les `poll_every_s`
    secondes en affichant sa progression RÉELLE (étape en cours et pourcentage fournis par le serveur).
    `poll` renvoie {status, label, progress, result} et lève une exception si la tâche a échoué.
    Renvoie le `result` de la tâche terminée."""
    holder = st.empty()
    start = time.monotonic()
    job_id = submit()
    while True:
        job = poll(job_id)
        if job.get("status") == "done":
            holder.empty()
            return job["result"]
        elapsed = time.monotonic() - start
        with holder.container(border=True):
            st.markdown(f"**{title}**")
            st.progress(min(0.99, float(job.get("progress") or 0)),
                        text=f"{job.get('label') or 'Traitement'}…  ·  {_clock(elapsed)} écoulées")
            st.caption("Ne quittez pas cette page.")
            if tips:
                st.caption(f":material/lightbulb: {tips[int(elapsed // 12) % len(tips)]}")
        time.sleep(poll_every_s)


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
                st.progress(progress, text=f"{label}…  ·  {_clock(elapsed)} écoulées")
                if elapsed > 1.5 * typical_s:
                    st.caption("Cela prend plus de temps que d'habitude, mais le serveur travaille toujours. "
                               "Ne quittez pas cette page.")
                else:
                    usual = f"{round(typical_s / 60)} min" if typical_s >= 90 else f"{round(typical_s)} s"
                    st.caption(f"Durée habituelle : environ {usual}. Ne quittez pas cette page.")
                if tips:
                    st.caption(f":material/lightbulb: {tips[int(elapsed // 12) % len(tips)]}")
            time.sleep(1)
    holder.empty()
    return future.result()
