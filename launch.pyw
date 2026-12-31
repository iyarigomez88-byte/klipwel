"""Windowed local launcher. Never fall back silently to an older QuickVault."""
import ctypes
import sys
from pathlib import Path
try:
    root = Path(__file__).resolve().parent
    installed = root / 'app-runtime'
    if not (installed / 'quickvault' / '__init__.py').is_file():
        raise RuntimeError('Release not installed')
    sys.path.insert(0, str(installed))
    from quickvault import __version__
    if __version__ != '0.2.4':
        raise RuntimeError('Release mismatch')
    from quickvault.cli import main
    raise SystemExit(main(sys.argv[1:] or ['start']))
except Exception as exc:
    ctypes.windll.user32.MessageBoxW(None, 'No se pudo iniciar QuickVault. Ejecuta Doctor. (' + type(exc).__name__ + ')', 'BlackMamba QuickVault', 0x10)
    raise SystemExit(1)
