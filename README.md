# KLIPWEL

**Powered by BlackMamba QuickVault Engine**
**La memoria digital de tu escritorio, a un clic de distancia.**

Proyecto Windows-first · Python 3.12+ · v0.1.0  
Diseño y producto: BlackMamba / Iyari Gómez

Klipwel permanece en la bandeja de Windows. Pulsa y suelta la rueda del mouse para mostrar u ocultar un panel junto al cursor: notas, historial del portapapeles de texto, favoritos y búsqueda local.

## Arranque rápido (Windows 10/11, escritorio interactivo)

Clona el repositorio:

```powershell
git clone https://github.com/iyarigomez88-byte/klipwel.git
cd klipwel
```

El motor conserva el paquete Python `quickvault`, su ubicación de datos y el comando anterior por compatibilidad; `klipwel` es el nuevo alias CLI.

1. Instala Python 3.12 de 64 bits (incluyendo el launcher `py`) y guarda el repositorio en una carpeta permanente.
2. Abre PowerShell **en esa carpeta**; no requiere administrador.
3. Ejecuta:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\install.ps1 -Launch
```

El parámetro Bypass se limita a ese proceso; revisa los scripts antes de ejecutarlos. La instalación descarga las dependencias desde el índice de paquetes configurado, ejecuta las pruebas y Doctor Deep, y abre el panel con -Launch. Para un arranque posterior utiliza scripts/start.ps1. El programa, una vez instalado, no necesita Internet.

- El panel abre al iniciar y alterna al soltar la rueda.
- Activa **Registrar nuevo contenido del portapapeles** si deseas historial. Por seguridad comienza desactivado.
- Copia texto desde otra aplicación; vuelve a abrir el panel para actualizar la lista.
- **Nueva → Guardar nota** crea una nota; seleccionarla permite editarla.
- **Fijar** alterna favorito, **Eliminar** pide confirmación, **Copiar** coloca texto en el portapapeles. Pega con Ctrl+V donde quieras.
- Escape o cerrar la ventana ocultan el panel; la bandeja permite abrirlo y salir completamente.
- El gancho consume el clic central de forma predeterminada, incluso cuando el panel está oculto. Para conservar el comportamiento nativo (además de abrir QuickVault), cambia `consume_middle` a `false` en la configuración y reinicia. No existe aún una exclusión por aplicación.
- La bandeja es un acceso alternativo si el gancho falla.

### Autoinicio opcional

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\install.ps1 -AutoStart
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\disable-autostart.ps1
```

No se eleva el privilegio ni se crea un servicio. Se utiliza un acceso directo en el inicio del usuario.

## Doctor

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\doctor.ps1 -Deep
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\doctor.ps1 -Json
.\.venv\Scripts\python.exe -m quickvault path
```

Los estados PASS/FAIL/WARN/SKIP/MANUAL son explícitos. El Doctor valida configuración, dependencias, cifrado AES, SQLite con una base temporal y, en Windows, DPAPI y la integridad de una bóveda existente. Deep autentica los registros cifrados cuando la clave de Windows está disponible. El reporte no imprime textos ni claves. Un FAIL devuelve código 1. Las pruebas de mouse, portapapeles real, pantalla y autoinicio son manuales.

Con QuickVault cerrado, `doctor.ps1 -Repair` preserva una copia de la configuración malformada y la restablece a valores seguros. No repara ni sobrescribe la base cifrada, no regenera claves y no modifica una configuración válida.

## Arquitectura

```mermaid
flowchart TD
    M[Windows WH_MOUSE_LL] --> B[Qt queued signal]
    B --> U[PySide6 overlay and tray]
    C[Qt clipboard dataChanged] --> F[Consent and sensitive filter]
    F --> H[Clipboard history and retention]
    U --> V[Vault repository]
    H --> V
    V --> E[AES-256-GCM]
    K[DPAPI current-user key] --> E
    E --> S[(Local SQLite)]
    D[Doctor CLI] --> S
    D --> K
```

| Módulo | Responsabilidad |
| --- | --- |
| windows.py | Hook de bajo nivel WH_MOUSE_LL, hilo dedicado y salida ordenada |
| ui.py | Controlador visual, bandeja, posicionamiento y señales Qt |
| clipboard.py | Consentimiento, filtro heurístico, deduplicación, retención |
| storage.py | Repositorio SQLite, CRUD, favoritos y búsqueda en memoria |
| security.py | Cifrado autenticado por registro y protección de clave DPAPI |
| config.py | Configuración tipada, validación y escritura por reemplazo |
| doctor.py / cli.py | Diagnósticos locales, comandos y reparación conservadora |

El callback del hook emite una señal Qt en lugar de tocar la base de datos desde el hilo de entrada. La base se usa exclusivamente desde el hilo GUI; un bloqueo evita dos instancias de la aplicación. No hay indexación persistente en texto plano.

## Datos y configuración

Ubicación predeterminada: `%LOCALAPPDATA%\BlackMamba\QuickVault`.

- `vault.sqlite3`: contenido cifrado, con metadatos mínimos visibles.
- `key.dpapi`: clave AES de 256 bits, protegida por el usuario de Windows.
- `config.json`: se genera cuando modificas la captura.
- Archivos SQLite WAL/SHM pueden existir mientras el programa está activo.

Configuración inicial (puedes crear el archivo manualmente con QuickVault cerrado):

```json
{
  "capture": false,
  "consume_middle": true,
  "sensitive_filter": true,
  "history_limit": 200,
  "retention_days": 14,
  "max_chars": 100000
}
```

Las notas y favoritos no se eliminan por retención. Los límites afectan al historial no fijado. Las contraseñas no siempre son detectables; pausa captura antes de trabajar con secretos. Los textos copiados desde QuickVault quedan en el portapapeles del sistema.

### Respaldo manual

Cierra QuickVault completamente desde la bandeja y copia la carpeta de datos completa, incluyendo clave y archivos SQLite auxiliares si existen. No mezcles archivos de respaldos distintos. La copia DPAPI normalmente solo funciona bajo el mismo usuario/perfil Windows; no es una estrategia de migración entre computadoras. Verifica el respaldo en un entorno autorizado antes de borrar el original. No hay exportación portátil implementada.

## Pruebas y distribución

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\build.ps1
```

El segundo comando genera una distribución PyInstaller en `dist\Klipwel\`. Distribuye la carpeta completa, no solamente el EXE. No hay firma de código. El repositorio contiene código fuente, no binarios. La CLI de diagnóstico se mantiene disponible en el entorno Python de instalación; la distribución gráfica no tiene consola de diagnóstico.

## Validación manual antes de usar datos reales

- Inicia QuickVault; abre/cierra con rueda y bandeja, prueba autoscroll del navegador con passthrough.
- Activa captura, copia texto de prueba, reinicia, confirma persistencia y búsqueda.
- Crea, edita, fija y elimina una nota de prueba.
- Pausa captura y confirma que textos posteriores no aparecen.
- Ejecuta Doctor Deep, verifica DPAPI e integridad.
- Verifica DPI, segundo monitor, suspensión del equipo, salida de bandeja y reanudación.
- Ejecuta build.ps1 y prueba el resultado en una cuenta Windows de pruebas.

**Estado de entrega:** núcleo probado en Linux; GUI PySide6, hook físico, DPAPI, PowerShell y PyInstaller pendientes de ejecución en Windows. Véase TEST_REPORT.md y ROADMAP.md.
