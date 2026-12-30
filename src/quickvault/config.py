from dataclasses import dataclass, fields
from pathlib import Path
import json
import os
import sys

def data_dir() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "BlackMamba" / "QuickVault"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "blackmamba-quickvault"

@dataclass
class Config:
    capture: bool = False
    consume_middle: bool = True
    sensitive_filter: bool = True
    history_limit: int = 200
    retention_days: int = 14
    max_chars: int = 100_000

    def __post_init__(self):
        for name in ("capture", "consume_middle", "sensitive_filter"):
            if type(getattr(self, name)) is not bool:
                raise ValueError(f"{name} debe ser booleano")
        for name, lo, hi in (("history_limit", 1, 5000), ("retention_days", 1, 365), ("max_chars", 100, 1_000_000)):
            val = getattr(self, name)
            if type(val) is not int or not lo <= val <= hi:
                raise ValueError(f"{name} fuera de rango")

    @classmethod
    def load(cls, root: Path):
        path = root / "config.json"
        if not path.exists():
            return cls()
        obj = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(obj, dict):
            raise ValueError("config.json debe contener un objeto")
        return cls(**{f.name: obj[f.name] for f in fields(cls) if f.name in obj})

    def save(self, root: Path):
        from dataclasses import asdict
        self.__post_init__()
        root.mkdir(parents=True, exist_ok=True)
        tmp = root / "config.tmp"
        tmp.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        tmp.replace(root / "config.json")
