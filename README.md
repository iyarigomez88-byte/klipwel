<div align="center">

<img src="src/quickvault/assets/icon.png" alt="BlackMamba QuickVault" width="110">

# KLIPWEL · BLACKMAMBA QUICKVAULT

**La memoria digital de tu escritorio, a un clic de distancia.**

![Version](https://img.shields.io/badge/version-0.2.4-36d399)
![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB)
![Local](https://img.shields.io/badge/arquitectura-local--first-172229)
[![CI](https://github.com/iyarigomez88-byte/klipwel/actions/workflows/ci.yml/badge.svg)](https://github.com/iyarigomez88-byte/klipwel/actions/workflows/ci.yml)

**Diseño, ingeniería y producto · Iyari Gómez / BlackMamba**

[Instalación](#instalación) · [Arquitectura](#arquitectura) · [Doctor](#doctor) · [Roadmap](ROADMAP.md) · [Seguridad](SECURITY.md)

</div>

![Pantalla de arranque de QuickVault](src/quickvault/assets/splash.jpg)

Klipwel es el repositorio de BlackMamba QuickVault: un gestor local de portapapeles y notas privadas para Windows. Mantiene una memoria de trabajo cifrada, accesible desde la rueda del mouse, sin tener que abandonar la aplicación en la que estás trabajando.

## El gesto que importa

**Pulsa la rueda → gira → pulsa otra vez.**

1. El primer clic central abre un selector compacto junto al cursor y recuerda la ventana original.
2. Gira la rueda para recorrer circularmente el historial de texto y selecciona el clip deseado.
3. Pulsa otra vez: QuickVault copia exactamente el elemento elegido, oculta el selector, verifica el destino e intenta pegar mediante Ctrl+V **una sola vez**.

Si cambia la ventana, el contenido del portapapeles, falta la selección o Windows bloquea la inserción, no se debe inyectar texto en otra aplicación; cuando el clip sigue siendo válido queda copiado para pegarlo manualmente. No envía Enter. Los bloques multilínea destinados a terminales independientes reconocidas requieren confirmación manual mediante pegado.

## Motor v0.2.4 — Reliability Update

| Subsistema | Implementación |
| --- | --- |
| Quick Selector | Historial compacto sin botones; confirmación con rueda, navegación circular, temas rotativos, contador, favoritos y LED local. |
| Context Engine | Búsqueda con filtros combinables por texto, contexto, fechas, tipo y orden cronológico. |
| Vault | SQLite con AES-256-GCM por registro; clave protegida mediante DPAPI CurrentUser. |
| Clipboard | Captura voluntaria, filtros heurísticos, exclusión de formatos ocultos, secuencia Windows y marcador de copias propias. |
| Reliability | Guardado y retención atómicos, validación de selecciones caducadas, respaldo verificado y errores visibles. |
| Performance | Índices de metadatos, actualización agrupada del selector, vista previa acotada; dependencia Qt Essentials en lugar de toda la suite. |
| Doctor | Diagnóstico profundo, JSON, reparación explícita solo de configuración y pruebas automatizadas. |

La v0.2.4 recupera la interfaz y las funciones de la v0.2.3 previamente entregada, preservando los archivos de bóveda, clave, nombre del módulo Python y formato de cifrado. Las mejoras de SQLite son índices aditivos; no se reescriben los contenidos cifrados ni se regeneran claves.

## Instalación

**Requisitos:** Windows 10/11, escritorio interactivo, Python 3.12 de 64 bits recomendado, permisos normales de usuario, Internet para instalar dependencias. El programa funciona localmente después de instalarse.

Abre PowerShell:

```powershell
git clone https://github.com/iyarigomez88-byte/klipwel.git
cd klipwel
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\install.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

El instalador crea o reutiliza un entorno virtual propio, instala el paquete, ejecuta `pip check`, las pruebas y Doctor Deep. `-Launch` inicia la aplicación al finalizar. Bypass se limita a ese proceso de PowerShell; revisa los scripts antes de ejecutarlos. No requiere elevar privilegios.

Si ya tienes una versión funcional, **no desinstales ni borres la anterior**. Sigue el procedimiento de actualización segura de [DEPLOYMENT.md](DEPLOYMENT.md): cierre limpio, respaldo verificado, instalación en otra carpeta y validación antes de sustituir accesos directos. No se actualiza automáticamente el ASUS ni se cambian sus datos al publicar en GitHub.

### Uso diario

- QuickVault residente se inicia en la bandeja junto al reloj; abre el gestor grande con clic derecho en la bandeja → **Gestor y configuración**.
- Activa **Registrar nuevo contenido del portapapeles** para empezar a guardar historial. Por defecto está pausado. Al activar captura o iniciar con ella habilitada, se evalúa una vez el texto actual, evitando repetir el último registrado.
- **Nueva → Guardar nota** crea una nota privada. Selecciónala para editarla; los borradores requieren confirmación antes de descartarse.
- **Fijar** conserva un favorito de forma indefinida; no lo mueve de posición. Las notas y favoritos no caducan por retención.
- El selector rápido también permite doble clic o Enter para confirmar, y cuando tiene foco: Esc para ocultar, Ctrl+D para alternar favorito, Ctrl+F para ver favoritos, Ctrl+N para abrir el gestor.
- A través del menú contextual puedes acceder al gestor, favoritos y operaciones del selector.
- Cada apertura del selector alterna entre seis temas. Los indicadores de actividad representan eventos locales, no audio.
- Si abres desde la bandeja o desde una segunda instancia, no se presume un destino de pegado: puedes copiar la selección y pegarla manualmente. Cerrar el overlay no detiene el programa; **Salir** en la bandeja sí.
- `consume_middle: true` reserva la pulsación central al selector; cambia a `false` con el programa cerrado para permitir además el clic nativo. La rotación se intercepta mientras está visible el selector. No existe aún una exclusión por aplicación.

### Autoinicio opcional

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\install.ps1 -AutoStart
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\disable-autostart.ps1
```

Crea o elimina únicamente un acceso directo del usuario; no instala servicios.

## Arquitectura

```mermaid
flowchart TD
    M[Mouse Windows: WH_MOUSE_LL] --> H[Hilo de entrada nativo]
    H --> Q[Señales Qt encoladas]
    Q --> S[Selector rápido]
    S --> V[Validación de selección y destino]
    V --> P[Portapapeles + SendInput condicionado]
    C[Portapapeles del sistema] --> F[Consentimiento y filtros]
    F --> T[Transacción: captura y retención]
    G[Gestor de notas y contexto] --> R[Repositorio]
    S --> R
    T --> R
    R --> E[AES-256-GCM]
    K[DPAPI CurrentUser] --> E
    E --> D[(SQLite local)]
    B[Backup y Doctor] --> D
    B --> K
```

| Módulo | Responsabilidad |
| --- | --- |
| `windows.py` / `wininput.py` | Hook dedicado, HWND/PID de origen, secuencia de portapapeles, paste condicionado y sin reintentar una inyección parcial. |
| `quickpanel.py` | Selección circular, validación de registro, tema, actualización agrupada, confirmación y fallback manual. |
| `ui.py` / `instance.py` | Gestor, búsqueda, bandeja, borradores, activación IPC de una sola instancia y coordinación Qt. |
| `clipboard.py` / `context.py` | Filtros de captura, deduplicación, clasificación heurística y previsualización acotada. |
| `storage.py` / `security.py` | CRUD, retención transaccional, índices de metadatos, cifrado autenticado y DPAPI. |
| `config.py` / `themes.py` | Configuración validada con reemplazo atómico y estilos visuales. |
| `backup.py` / `doctor.py` / `cli.py` | Backups consistentes, autenticación de registros, diagnósticos y consola. |

El hilo del mouse no toca SQLite ni los widgets. Las consultas, la selección y la bóveda interactiva permanecen en el hilo GUI; el respaldo utiliza una conexión SQLite independiente. La búsqueda descifra en memoria; no existe un índice persistente de textos ni telemetría.

## Datos y configuración

Localización: `%LOCALAPPDATA%\BlackMamba\QuickVault`.

| Archivo | Contenido |
| --- | --- |
| `vault.sqlite3` | Registros cifrados y metadatos mínimos (ID, tipo, fecha, favorito). |
| `key.dpapi` | Clave AES protegida por el perfil actual de Windows. |
| `config.json` | Preferencias no sensibles, captura y retención. |
| `vault.sqlite3-wal` / `-shm` | Archivos auxiliares de SQLite, mientras están en uso. |

Configuración inicial (cambia los valores con el programa cerrado o desde el gestor):

```json
{
  "capture": false,
  "consume_middle": true,
  "sensitive_filter": true,
  "history_limit": 200,
  "retention_days": 14,
  "max_chars": 100000,
  "theme": "obsidian",
  "chronological": "asc",
  "quick_theme": "obsidian"
}
```

Los límites afectan solo a clips no fijados. Las etiquetas contextuales son heurísticas, no atribución de origen ni clasificación infalible. Las copias propias no retroalimentan el historial; las copias externas repetidas se contabilizan por secuencia en Windows. El filtro no reconoce todos los secretos. Pausa la captura antes de manipular credenciales.

## Doctor

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\doctor.ps1 -Deep
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\doctor.ps1 -Json
.\.venv\Scripts\python.exe -m quickvault path
```

Comprueba dependencias, assets, configuración, roundtrip AES y SQLite con datos sintéticos, DPAPI y estado de la bóveda. Con `--deep`, autentica los registros cuando DPAPI está disponible. Nunca imprime payloads o claves. Un FAIL devuelve código 1; WARN, SKIP y MANUAL no se presentan como pruebas aprobadas.

Con QuickVault cerrado, `doctor.ps1 -Repair` conserva la configuración inválida con otro nombre y restablece valores seguros. No repara una base dañada ni reemplaza claves.

## Respaldo y recuperación

Desde la bandeja elige **Crear respaldo cifrado**, o ejecuta:

```powershell
.\.venv\Scripts\python.exe -m quickvault backup
.\.venv\Scripts\python.exe -m quickvault verify-backup "C:\ruta\al\respaldo"
```

Destino predeterminado: `%LOCALAPPDATA%\BlackMamba\QuickVault-backups`. Copia consistente de SQLite (incluido WAL confirmado), clave DPAPI y configuración si existe, con hashes, verificación de integridad y autenticación de registros. Un snapshot verificado debe ser autocontenido; WAL, SHM o journal no manifestados son rechazados.

Conserva los respaldos privados, bajo el mismo perfil Windows. Los hashes detectan cambios accidentales; no son firma contra un atacante con acceso a archivos. No implementa restore automático ni exportación portable todavía. Para un respaldo manual, cierra la aplicación y guarda **toda** la carpeta de datos sin mezclar archivos.

## Pruebas y distribución

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1
```

CI está configurada para Windows y Linux con Python 3.12 y 3.13, pruebas Qt offscreen, verificación de dependencias y Doctor. Consulta [TEST_REPORT.md](TEST_REPORT.md) para resultados efectivos y limitaciones; no equivale a una prueba física del mouse.

El build PyInstaller usa el entry point absoluto `frozen_entry.py` y empaqueta los recursos de marca en `dist\BlackMambaQuickVault\`. Distribuye la carpeta completa, no solo el EXE. La CLI conserva los alias `quickvault` y `klipwel` (paquete de distribución `blackmamba-quickvault`). Aún no se publica un binario firmado ni en PyPI.

## Android — BlackMamba QuickVault Keyboard (alpha)

El proyecto incorpora un módulo Android nativo independiente en [`android/`](android/README.md): teclado IME QWERTY español, selector de historial, notas y favoritos, modo DEV, sugerencias locales básicas y bóveda cifrada con Android Keystore. El selector inserta texto elegido explícitamente en el editor activo. Captura opt-in, bloqueo de funciones de bóveda en campos privados y sin permisos de red.

El paquete Android tiene versión propia **0.1.0-alpha**; el producto Windows conserva **0.2.4**. No existe sincronización entre ambos todavía. La compilación/test/lint de Android y el APK de depuración se publican en [Android QuickVault CI](https://github.com/iyarigomez88-byte/klipwel/actions/workflows/android-ci.yml) si la ejecución termina correctamente. Ver [guía Android](android/README.md) para habilitar el teclado y comprobarlo en el teléfono.

## Estado y evolución

[CHANGELOG.md](CHANGELOG.md) · [ROADMAP.md](ROADMAP.md) · [SECURITY.md](SECURITY.md) · [DEPLOYMENT.md](DEPLOYMENT.md) · [TEST_REPORT.md](TEST_REPORT.md)

QuickVault no es un gestor de contraseñas ni un sistema de aislamiento contra malware. Los datos de una bóveda real y sus respaldos **no pertenecen al repositorio**. Las pruebas físicas y el empaquetado Windows requieren validación interactiva. No se ha definido una licencia de redistribución en este repositorio.

**BlackMamba · Iyari Gómez — arquitectura local, control del usuario y productividad.**
