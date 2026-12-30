import re
from .config import Config

PATTERNS = tuple(re.compile(p, re.I) for p in (
    r"-----BEGIN [^-]*PRIVATE KEY-----",
    r"\b(?:gh[pousr]_[a-z0-9_]{20,}|github_pat_[a-z0-9_]{20,}|sk-[a-z0-9_-]{20,}|AKIA[A-Z0-9]{16})\b",
    r"\b(?:password|passwd|contraseña|api[_ -]?key|access[_ -]?token|authorization)\s*[:=]\s*\S+",
    r"\bBearer\s+[a-z0-9._~+/-]{12,}",
))

def allowed(text: str, config: Config, concealed=False) -> bool:
    return (config.capture and not concealed and bool(text.strip())
            and len(text) <= config.max_chars
            and not (config.sensitive_filter and any(p.search(text) for p in PATTERNS)))

class ClipboardHistory:
    def __init__(self, vault, config):
        self.vault, self.config = vault, config
        self.last = None

    def ingest(self, text, concealed=False):
        if not allowed(text, self.config, concealed):
            self.last = None
            return False
        if text == self.last:
            return False
        self.vault.add("clipboard", text)
        self.last = text
        self.vault.prune(self.config.history_limit, self.config.retention_days)
        return True
