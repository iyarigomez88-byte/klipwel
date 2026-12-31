# BlackMamba QuickVault Keyboard — Android Alpha 0.1.0

**Klipwel · Iyari Gómez / BlackMamba**

El complemento móvil de QuickVault es un teclado Android (IME) nativo con identidad Obsidian, control explícito del historial y bóveda local. Utiliza una distribución española QWERTY propia, familiar para usuarios de teclados modernos, sin reproducir una interfaz propietaria.

## Alcance del alpha

- Teclado QWERTY con ñ, mayúsculas, números/símbolos, espacio, borrado, acción Intro y vocales acentuadas mediante pulsación larga.
- Barra de sugerencias españolas: diccionario local pequeño, sin personalización, red ni reemplazo automático. Se sugiere y completa texto bajo el consentimiento de cada toque; no es un predictor lingüístico completo.
- Barra QuickVault: historial, notas, favoritos, selector de teclado, modo privado y modo DEV.
- DEV añade Tab, Esc, flechas y símbolos frecuentes; la aplicación de destino decide cómo manejar los eventos.
- Tocar una entrada válida intenta insertarla una sola vez en la sesión de entrada activa y vuelve al teclado; la entrada se revalida antes de insertar.
- Gestor de notas: crear, editar, consultar, buscar, fijar, eliminar y limpiar clips no fijados.
- Captura manual del portapapeles; monitorización opcional solo mientras el teclado es visible y el campo no es privado. Los eventos automáticos cercanos se agrupan durante 90 ms; no se promete recuperar todas las copias en ráfaga o fuera de la sesión visible. La disponibilidad depende de Android y del fabricante.
- AES-256-GCM, clave Android Keystore no exportable, SQLite y retención transaccional, sin permisos de red o almacenamiento. No se guardan pulsaciones de teclado.

## Compilar o instalar

Requisitos de desarrollo: JDK 17, Android SDK API 35, Gradle 8.11.1 y acceso a Google Maven/Maven Central. Android Gradle Plugin 8.9.2 y Kotlin 2.1.21. La aplicación admite Android 8 (API 26) o superior; las pruebas físicas de compatibilidad todavía están pendientes.

Desde el repositorio:

```sh
cd android
gradle --no-daemon :app:testDebugUnitTest :app:lintDebug :app:assembleDebug
```

El APK de depuración queda en `app/build/outputs/apk/debug/app-debug.apk`. También se puede abrir la carpeta `android` como proyecto en Android Studio, usando Gradle 8.11.1. No se incluye un wrapper binario en esta revisión; el workflow fija y provisiona Gradle.

GitHub Actions ejecuta pruebas JVM, lint y compilación del APK. Si la ejecución aparece aprobada, su artefacto **BlackMamba-QuickVault-Android-debug** contiene el APK de prueba; los artefactos caducan según la política del workflow. El APK debug no es un release de Play Store ni está firmado con una clave de producción. Instala únicamente el artefacto de tu propio repositorio después de revisar la ejecución; Android exigirá habilitar la instalación desde la fuente seleccionada. No es necesario root, accesibilidad ni permisos de superposición.

### Build validado

[CI Android aprobada](https://github.com/iyarigomez88-byte/klipwel/actions/runs/52927882775) en el commit `542d313`: pruebas JVM, Android Lint y APK debug generados correctamente. El artefacto de esta ejecución está [disponible aquí](https://github.com/iyarigomez88-byte/klipwel/actions/runs/52927882775/artifacts/18314607388) hasta su caducidad (14 días). Consulta [TEST_REPORT.md](TEST_REPORT.md). Pendiente: validación en dispositivo físico.

### Primera ejecución

1. Abre BlackMamba QuickVault.
2. Pulsa **1. Habilitar** y autoriza el método de entrada en ajustes de Android.
3. Pulsa **2. Seleccionar** y elige BlackMamba QuickVault como teclado activo.
4. Escribe en un editor de prueba no sensible. La barra BM abre el selector de teclados del sistema.
5. Copia un texto sintético; en Historial pulsa **Guardar clip**. Toca el texto para insertarlo; ★ lo fija como favorito.
6. Opcionalmente activa la captura desde el gestor. Por defecto está deshabilitada.
7. Crea notas en el gestor y abre Notas o Favoritos desde el teclado.

Android requiere activar y seleccionar explícitamente los teclados de terceros; recuerda que un IME es una aplicación de confianza que recibe entrada. Puedes volver al teclado anterior en cualquier momento.

## Arquitectura

```mermaid
flowchart LR
    A[Android editor] <-->|InputConnection| B[QuickVaultIme]
    B --> C[Keyboard y selector Obsidian]
    B --> D[Privacy gate]
    D --> E[ClipboardAccess]
    E --> F[VaultRuntime: single worker]
    G[MainActivity / gestor] --> F
    F --> H[VaultStore]
    H --> I[CipherBox AES-GCM]
    K[Android Keystore] --> I
    I --> J[(SQLite local)]
    B --> S[Diccionario local inmutable]
```

El módulo nativo se encuentra separado del Python Windows; ambos productos comparten conceptos de AAD, política local-first y UX, **no** una base ni una clave. Android y Windows no sincronizan datos todavía.

## Seguridad / límites

- No capta teclas, no analiza retroactivamente conversaciones ni registra sugerencias. Se lee únicamente un prefijo de hasta 48 caracteres del editor activo para completar palabras, fuera de modo privado.
- El selector y la captura se cierran en contraseñas, campos con `IME_FLAG_NO_PERSONALIZED_LEARNING`, campos sin tipo de texto y modo incógnito. El estado de la sesión se revalida antes de insertar. Una aplicación que marque incorrectamente su campo podría escapar a estas heurísticas; activa modo privado o cambia de teclado al introducir credenciales.
- Se rechaza texto sensible marcado por Android, URI/intents, multiclips, patrones de secretos y textos excesivos. La detección de secretos no es exhaustiva. Las notas también aplican filtro de secretos.
- La base de datos conserva metadatos mínimos no cifrados (ID, tipo, fecha y favorito); el contenido tiene autenticación por registro. La aplicación no intenta regenerar una clave si existe la base. La eliminación de la app o de sus datos puede hacer irrecuperable la bóveda. Backup/sync portable no está habilitado.
- No se automatiza el envío de mensajes, ejecución de comandos ni Enter al insertar un clip. Las teclas explícitas del usuario siguen funcionando como teclado.
- La retención predeterminada es 200 clips no fijados y 14 días, deduplicación consecutiva; notas/favoritos no caducan. Keyboard muestra hasta 100 entradas recientes por categoría, gestor hasta 200 coincidencias; búsqueda descifra en memoria. No se conserva un historial de pulsaciones.
- Windows DPAPI y Android Keystore son protecciones diferentes; **no copies la clave ni la base entre dispositivos**. La sincronización futura exige formato portable autenticado, cifrado de extremo a extremo, emparejamiento confirmado y resolución de conflictos.

## Validación pendiente en teléfono

- Captura y pegado reales en aplicaciones distintas, modo contraseña, numérico, foco, cambio de teclado y suspensión.
- Keystore real y retención/persistencia tras reinicio; no hay emulador ni teléfono conectados al entorno de desarrollo.
- Ajustes de altura/pantalla pequeña, accesibilidad, orientación y variantes de Android/fabricantes.
- Diccionario ampliado, autocorrección con revisión, swipe typing, temas, sincronización. Ninguna de esas cuatro mejoras está implementada en el alpha.
