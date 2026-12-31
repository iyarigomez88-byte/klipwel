# Roadmap · Klipwel / BlackMamba QuickVault

**Objetivo:** convertir el portapapeles de Windows en una memoria operativa local, rápida, verificable y controlada por el usuario. Las casillas completadas corresponden a implementación de software; no representan validaciones físicas que todavía no se han realizado.

## v0.1 — Foundation (histórico)
- [x] Overlay residente, historial y notas.
- [x] AES-256-GCM, clave DPAPI, SQLite, Doctor CLI.
- [x] Instalación por PowerShell, pruebas y repositorio GitHub.

## v0.2.0–0.2.3 — Context & Wheel Engine (histórico)
- [x] Cronología estable, búsqueda por texto, filtros contextuales/temporales, favoritos.
- [x] Temas, icono, splash, firma Iyari Gómez e IPC de instancia única.
- [x] Retención configurable, protección de borradores y backup consistente.
- [x] Selector compacto sin botones, navegación circular, repeticiones, indicador de actividad.
- [x] Primer clic abre, giro selecciona y segundo clic confirma; ocultar antes de pegar a destino verificado.
- [x] Fallback manual para terminales multilínea y destinos no comprobables.
- [x] Recuperar esta versión de trabajo como base del repositorio.

## v0.2.4 — Reliability Update
- [x] Captura y retención en una única transacción; reintento correcto tras fallo sin avanzar secuencia.
- [x] Validación del clip en SQLite antes de confirmar; error de lectura invalida la selección.
- [x] Marcador MIME de copias propias; una copia externa igual no se descarta por coincidencia textual.
- [x] Índices SQLite sobre metadatos, refresco agrupado y previsualizaciones acotadas.
- [x] Ignorar eventos de mouse marcados como inyectados y evitar captura tardía de otro destino.
- [x] Escritura de configuración con archivo temporal único; validación estricta de snapshots.
- [x] Dependencia Qt Essentials, CLI compatible, entry point de build corregido y CI matricial.
- [x] README, SECURITY, CHANGELOG, DEPLOYMENT y pruebas de regresión.
- [ ] Verificación interactiva del clic central físico, rueda de alta resolución, foco y pegado en el ASUS.
- [x] Verificar IPC y DPAPI Windows en CI (43/43 en Python 3.12 y 3.13; Doctor healthy).
- [ ] Repetir Doctor sobre una bóveda real de prueba en el ASUS, con autorización del usuario.
- [ ] Ejecutar build Windows y smoke test del paquete distribuible.

## v0.3 — Workflow Engine
**Prioridad:** productividad sin ejecutar acciones no confirmadas.

- [ ] Panel de notas favoritas y bloques de trabajo seleccionables.
- [ ] Cola de comandos y fragmentos importados explícitamente, con vista previa, orden y pegado confirmado individualmente; nunca enviar Enter automáticamente.
- [ ] Preferencias de gesto, pausa rápida y exclusiones de captura/overlay por aplicación.
- [ ] Recuperar foco de controles concretos cuando Windows lo permita; mejorar el aviso de activación/pegado fallido.
- [ ] Benchmark con 200, 1.000 y 5.000 registros sintéticos y paginación para historiales extensos.
- [ ] Pruebas DPI, multimonitor, suspensión, multitáctil/trackpad y accesibilidad.

**Criterio de salida:** pruebas de rueda y pegado reales en Windows, sin doble inserción, sin captura cuando está pausada y sin pérdida de borradores.

## v0.4 — Vault Recovery & Privacy
- [ ] Restauración explícita con validación previa, confirmación y snapshot de rollback.
- [ ] Exportación portable cifrada con contraseña/KDF y autenticación; diseño y revisión antes de implementar.
- [ ] Autolock opcional y control de exposición de metadatos; historial de revisiones de notas.
- [ ] Exclusiones de aplicaciones sensibles, temporizador de limpieza de portapapeles opcional y documentación de límites.
- [ ] Dependencias fijadas con hashes y revisión de seguridad.

**Criterio de salida:** prueba de recuperación reproducible con datos sintéticos; una clave inválida no debe sobrescribir una bóveda existente.

## Android — línea Cross-Platform Engine (alpha independiente)

- [x] IME QWERTY español con identidad Obsidian, vocales acentuadas, símbolos y modo DEV.
- [x] Selector móvil de historial/notas/favoritos con inserción explícita en la sesión activa.
- [x] Sugerencias de diccionario local básico, sin aprendizaje de pulsaciones.
- [x] Gestor local de notas, búsqueda, favoritos y captura voluntaria.
- [x] AES-GCM, Android Keystore, SQLite y modo privado; sin red.
- [x] Proyecto Gradle, tests JVM y workflow de APK debug.
- [x] CI Android: tests JVM, lint y compilación APK debug aprobados; [ejecución verificada](https://github.com/iyarigomez88-byte/klipwel/actions/runs/52927882775).
- [ ] Verificar Keystore, IME, privacidad, captura y pegado en un teléfono Android real.
- [ ] Modelo de diccionario ampliado, swipe typing, autocorrección opcional, temas y métricas solamente locales.
- [ ] Protocolo de sincronización Windows/Android cifrado de extremo a extremo, con emparejamiento voluntario y conflictos/rollback.

**Criterio de salida:** APK instalable con validación en dispositivo, sin grabar pulsaciones ni leer el portapapeles de un campo protegido; no activar sincronización hasta su revisión de seguridad.

## v1.0 — Stable Desktop Release
- [ ] Instalador versionado, binario firmado, actualización voluntaria con rollback y guía para soporte.
- [ ] Acciones de CI y pruebas de compatibilidad verdes en Windows 10/11 para entornos soportados.
- [ ] Auditoría independiente de amenazas y documentación de recuperación.
- [ ] Integración local autorizada con herramientas externas mediante API mínima y consentimiento explícito.

**Principio permanente:** local-first, sin telemetría, sin ejecución de comandos implícita, sin publicación de datos privados. No se asignan fechas hasta completar los criterios de cada fase.
