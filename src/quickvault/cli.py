import argparse
import sys
from . import __version__
from .config import data_dir

def main(argv=None):
    parser = argparse.ArgumentParser(prog="quickvault")
    parser.add_argument("--version",action="version",version=__version__)
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("start",help="Launch the resident overlay")
    d = sub.add_parser("doctor",help="Diagnostics without reading private contents into logs")
    d.add_argument("--deep",action="store_true")
    d.add_argument("--json",action="store_true")
    d.add_argument("--repair",action="store_true",help="Back up and reset invalid configuration (close application first)")
    sub.add_parser("path",help="Show local data directory")
    b = sub.add_parser("backup",help="Create and authenticate an encrypted local snapshot")
    b.add_argument("--destination",help="Local parent folder (outside the vault)")
    v = sub.add_parser("verify-backup",help="Check backup hashes and authenticate all encrypted records")
    v.add_argument("folder")
    args = parser.parse_args(argv)
    root = data_dir()
    if args.command == "path":
        print(root); return 0
    if args.command in ("backup","verify-backup"):
        from pathlib import Path
        from .backup import create_backup, verify_backup
        try:
            result = (create_backup(root, Path(args.destination) if args.destination else None)
                      if args.command == "backup" else verify_backup(Path(args.folder)))
            print("Verified encrypted snapshot:", result)
            return 0
        except Exception as e:
            print("Backup failed:", type(e).__name__, file=sys.stderr)
            return 1
    if args.command == "doctor":
        from .doctor import diagnose, render, repair_config
        if args.repair:
            if args.json:
                parser.error("--repair and --json must be run separately")
            try: print(repair_config(root))
            except Exception as e:
                print("Repair failed:",type(e).__name__,file=sys.stderr); return 1
        checks = diagnose(root,args.deep)
        print(render(checks,args.json))
        return int(any(c["status"]=="FAIL" for c in checks))
    if sys.platform != "win32":
        print("QuickVault GUI requires an interactive Windows desktop. Use doctor here.",file=sys.stderr)
        return 1
    try:
        from .ui import run
    except ImportError:
        print("Missing GUI dependencies. Run scripts/install.ps1.",file=sys.stderr); return 1
    return run(root)
