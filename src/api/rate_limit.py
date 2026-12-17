"""
src/api/rate_limit.py
Limitation de débit par adresse IP, sans dépendance externe.

Pourquoi : une analyse de CV mobilise Docling, le reranker et un LLM pendant plusieurs dizaines de secondes.
Sans limite, quelques scripts suffisent à rendre le site indisponible (OWASP A06 « Insecure Design »).

Hypothèse : le backend tourne dans **un seul processus** (gunicorn --workers 1, voir Dockerfile.backend), donc
les compteurs en mémoire sont partagés par tous les threads. Avec plusieurs processus ou serveurs, il faudrait
un stockage commun : Flask-Limiter avec Redis.

L'adresse du client vient de `request.remote_addr`, corrigée par ProxyFix (main.py) selon TRUSTED_PROXY_HOPS.
"""

import re
import threading
import time
from collections import defaultdict, deque
from functools import wraps
from typing import Deque, Dict, List, Tuple

from flask import jsonify, request

from src.config import settings

PERIODS = {"second": 1, "minute": 60, "hour": 3600, "day": 86400}
_RULE_RE = re.compile(r"^\s*(\d+)\s*/\s*(second|minute|hour|day)s?\s*$")


def parse_limits(spec: str) -> List[Tuple[int, int]]:
    """« 5/minute;30/hour » -> [(5, 60), (30, 3600)]. Lève ValueError si la règle est mal écrite."""
    rules = []
    for part in filter(None, (p.strip() for p in spec.split(";"))):
        m = _RULE_RE.match(part)
        if not m:
            raise ValueError(f"Limite invalide : {part!r} (attendu : « 10/minute »)")
        rules.append((int(m.group(1)), PERIODS[m.group(2)]))
    return rules


class RateLimiter:
    """Fenêtre glissante : on garde l'horodatage des appels récents de chaque (règle, IP)."""

    def __init__(self, clock=time.monotonic):
        self._hits: Dict[Tuple[str, str], Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._clock = clock

    def check(self, scope: str, key: str, spec: str) -> int:
        """0 si l'appel est accepté (et compté), sinon le nombre de secondes à attendre."""
        now = self._clock()
        rules = parse_limits(spec)
        longest = max(period for _, period in rules)
        with self._lock:
            hits = self._hits[(scope, key)]
            while hits and now - hits[0] >= longest:
                hits.popleft()
            for limit, period in rules:
                recent = [t for t in hits if now - t < period]
                if len(recent) >= limit:
                    return max(1, int(period - (now - recent[0])) + 1)
            hits.append(now)
            self._maybe_cleanup(now, longest)
        return 0

    def _maybe_cleanup(self, now: float, longest: int) -> None:
        """Évite que la mémoire grossisse avec des IP qui ne reviennent jamais."""
        if len(self._hits) < 10_000:
            return
        for k in [k for k, v in self._hits.items() if not v or now - v[-1] >= longest]:
            del self._hits[k]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()


def client_ip() -> str:
    return request.remote_addr or "inconnu"


def rate_limited(setting_name: str):
    """Décorateur : applique la limite définie par le réglage `setting_name` (ex. "RATE_LIMIT_RECOMMEND")."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            refused = enforce(view.__name__, getattr(settings, setting_name))
            return refused if refused is not None else view(*args, **kwargs)
        wrapper._rate_limited = True  # la limite par défaut (main.py) ne s'ajoute pas à celle-ci
        return wrapper
    return decorator


def enforce(scope: str, spec: str):
    """None si l'appel passe, sinon la réponse 429 (avec Retry-After)."""
    if not settings.RATE_LIMIT_ENABLED or request.method == "OPTIONS":
        return None
    wait = limiter.check(scope, client_ip(), spec)
    if not wait:
        return None
    response = jsonify({"error": f"Trop de requêtes. Réessayez dans {wait} s."})
    response.status_code = 429
    response.headers["Retry-After"] = str(wait)
    return response
