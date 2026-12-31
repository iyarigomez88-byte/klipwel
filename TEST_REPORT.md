# Test report · Klipwel / BlackMamba QuickVault v0.2.4

Date: 2026-12-31 · Isolated Linux environment, Python 3.12.16.

## Executed verification of this revision

| Check | Result |
| --- | --- |
| Clean venv install from source (Qt Essentials, cryptography and package assets) | PASS |
| pip check | PASS — no broken requirements |
| unittest discovery | 43 discovered; **37 passed, 6 skipped, 0 failures** |
| Python compileall | PASS |
| Installed package CLI version | 0.2.4 |
| Doctor Deep JSON with empty isolated data directory | healthy=true; 6 PASS, 1 WARN (Linux), 2 SKIP (Windows/no vault), 4 MANUAL |

Qt regression tests ran in independent offscreen subprocesses with synthetic data, using the reduced dependency set (PySide6-Essentials 6.12.1, cryptography 51.0.1). They covered the compact selector, wheel navigation and confirmation, selection expiry, failure handling, own clipboard writes vs repeated identical external copies, modal behavior, notes, theme, draft and mocked focus/paste. The previous Qt smoke cases were ported into the isolated regression suite.

Core tests verify encryption, authentication, opt-in capture, sensitive patterns, SQLite retention and transaction rollback, sequence retry, configuration rollback, search, backups and rejection of unexpected SQLite sidecars.

## Skips and pending verification

- Four Windows-only checks: actual DPAPI backup, DPAPI roundtrip, persisted DPAPI key and native input structure.
- Two local IPC checks: Unix socket creation is blocked by the execution sandbox (PermissionError). The tests remain enabled where sockets are permitted, including Windows.
- Physical mouse, wheel/driver and real cross-application clipboard/paste, focus, DPI/multi-monitor, startup shortcut, PowerShell installation and Windows PyInstaller packaging require interactive Windows validation.
- CI is configured for Windows/Linux on Python 3.12 and 3.13; see CI results below.
- No installed ASUS release or user vault has been modified during this repository update.

## Prior version context

The retained v0.2.3 package reported 34/34 automated checks on an ASUS Windows environment, including mocked wheel/paste behavior. This is historical evidence from that package, not a repeat of those Windows checks for the v0.2.4 revision.


## GitHub Actions verification

[CI run #3](https://github.com/iyarigomez88-byte/klipwel/actions/runs/52917057307) tested product commit `90d362b`:

| Runner | Result |
| --- | --- |
| Windows, Python 3.12 | **43/43 passed, 0 failures, 0 skips**; Doctor healthy |
| Windows, Python 3.13 | **43/43 passed, 0 failures, 0 skips**; Doctor healthy |
| Ubuntu, Python 3.12 and 3.13 | Dependency installation passed, Qt import failed because runner lacked libEGL.so.1 |

Windows logs explicitly confirm the IPC and DPAPI tests. Native input structure tests and simulated paste are not physical mouse validation. The follow-up CI configuration installs the necessary Linux Qt system libraries before importing Qt; subsequent matrix results are available under [Actions](https://github.com/iyarigomez88-byte/klipwel/actions).
