"""Local, heuristic multi-label classification. Nothing is persisted or transmitted."""
import re
from datetime import datetime, timedelta

LABELS = {
    "link": "Enlace",
    "code": "Código / comando",
    "name": "Posible nombre",
    "number": "Número",
    "date": "Fecha / hora",
    "email": "Correo",
    "text": "Texto",
}
COLORS = {
    "link": "#60a5fa", "code": "#34d399", "name": "#c084fc",
    "number": "#fb923c", "date": "#facc15", "email": "#22d3ee", "text": "#94a3b8",
}
PATTERNS = {
    "link": re.compile(r"\b(?:https?://|www\.)\S+|(?<![@\w])\b(?:[A-Za-z0-9-]+\.)+(?:com|org|net|mx|io|edu|gov|dev|app|info)\b", re.I),
    "email": re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
    "code": re.compile(r"(?im)^[ \t]*(?:git|python(?:3)?|py|pip(?:3)?|npm|npx|node|docker|cd|ls|dir|winget|powershell|curl|sudo|ssh|chmod|import|from|def|class|SELECT|INSERT|UPDATE)\s+\S|[{};]\s*$|\b(?:function|const|return)\s+\w"),
    "date": re.compile(r"\b(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}|(?:[01]?\d|2[0-3]):[0-5]\d(?::[0-5]\d)?)\b"),
    "number": re.compile(r"\d"),
    "name": re.compile(r"(?<!\w)[A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]+(?:[ \t]+[A-ZÁÉÍÓÚÜÑ][a-záéíóúüñ]+){1,4}(?!\w)"),
}
ORDER = ("link", "email", "code", "name", "date", "number")

def classify(text: str) -> tuple[str, ...]:
    """Return potential labels; names and code are guesses, not identities."""
    # Bound pattern scanning independently of the allowed note size.
    target = text[:100_000]
    labels = tuple(label for label in ORDER if PATTERNS[label].search(target))
    return labels or ("text",)

def date_range(mode: str, day=None, now=None):
    """Local calendar bounds, using exclusive end. None means unbounded."""
    now = now or datetime.now()
    today = now.date()
    if mode == "all":
        return None, None
    if mode == "today":
        start, end = today, today + timedelta(days=1)
    elif mode in ("7", "30"):
        start = today - timedelta(days=int(mode)-1)
        end = today + timedelta(days=1)
    elif mode == "day" and day is not None:
        start, end = day, day + timedelta(days=1)
    else:
        raise ValueError("Filtro de fecha inválido")
    return datetime.combine(start, datetime.min.time()).timestamp(), datetime.combine(end, datetime.min.time()).timestamp()


def preview_text(text: str) -> str:
    """Limit work for timeline rendering; the full encrypted item is unchanged."""
    preview = " ".join(text[:4096].split())[:300]
    return preview or "(Sin texto visible al inicio)"
