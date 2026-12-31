# Changelog

## Android 0.1.0-alpha — Cross-Platform Engine (2026-12-31)

- Añade módulo IME Kotlin independiente: teclado español, selector Obsidian, sugerencias de diccionario básico, modo DEV, historial, notas, favoritos y gestión local.
- Bóveda SQLite con AES-256-GCM y Android Keystore, captura voluntaria y modo privado; no registra teclas ni tiene acceso de red.
- Configura compilación, pruebas JVM/lint y APK debug en CI. La versión Windows permanece 0.2.4; sincronización y validación física aún pendientes.


## 0.2.4 — Reliability Update (2026-12-31)

### Integrado
- Código y recursos visuales de la entrega 0.2.3, incluyendo selector mediante clic central, Context Engine, backup, IPC local y preferencias.
- Alias histórico `klipwel` y nuevo `quickvault` dentro del paquete de distribución `blackmamba-quickvault`.

### Corregido y reforzado
- La captura y poda se confirman juntas; si falla SQLite, se revierte y no se pierde la posibilidad de reintentar la secuencia.
- Validación del clip al confirmar: una selección eliminada o no legible no pega otro clip inadvertidamente.
- Copias de QuickVault identificadas por marcador MIME en lugar de una ventana temporal de igualdad de texto.
- No se sustituye una ventana original desconocida por una capturada tardíamente.
- Eventos de mouse marcados como inyectados no accionan el selector.
- Reemplazo de configuración con temporal único, flush y fsync; respaldo rechaza sidecars SQLite no manifestados.
- Doctor conserva comprobaciones incluso con Python optimizado, sin depender de asserts.
- Instalador conserva opción Launch y Doctor, comprueba dependencias y evita colisiones con la distribución histórica Klipwel.

### Optimizado
- Índices SQLite solo de metadatos, un commit por captura, refresco visual agrupado y previews limitadas/cached en memoria.
- Instalación usa PySide6-Essentials, sin módulos Qt Addons/WebEngine/PDF innecesarios.
- Entrypoint absoluto para PyInstaller, pruebas de regresión aisladas y CI Windows/Linux con Python 3.12/3.13.

### Compatibilidad y límites
El esquema de registros y AAD de AES se conservan; solo se añaden índices. No se migra ni reemplaza la clave. La revisión física del mouse, DPAPI/IPC Windows actual y el build ejecutable quedan pendientes de validación de esta revisión.
