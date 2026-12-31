# Deployment — BlackMamba QuickVault

## Actualización segura de v0.2.3 a v0.2.4

El repositorio es Klipwel, el producto es BlackMamba QuickVault y el módulo Python sigue siendo `quickvault`. La v0.2.4 no cambia el directorio de datos ni el formato de registros.

1. Cierra completamente la versión anterior mediante **Salir** en la bandeja (guarda los borradores).
2. Con el intérprete de la versión anterior, ejecuta `quickvault doctor --deep` y `quickvault backup`. Verifica el respaldo con `quickvault verify-backup <ruta>`. Si hay un FAIL, detén la actualización.
3. Mantén la instalación anterior y sus accesos directos. Clona la versión nueva en otra carpeta permanente, no sobre archivos de la instalación activa.
4. Ejecuta `scripts/install.ps1`. Esta revisión utiliza la distribución Python `blackmamba-quickvault`; v0.1.0 usaba `klipwel`, que posee el mismo módulo. No mezcles ambas distribuciones en un único entorno virtual.
5. Ejecuta Doctor Deep con la nueva versión. Solo después inicia `scripts/start.ps1` y verifica con datos no sensibles el flujo de la ruedita, notas, pausa de captura y bandeja.
6. Si la revisión funciona, sustituye los accesos directos manualmente o instala con `-AutoStart`. No se realiza de forma predeterminada.

**Rollback:** cierra la nueva aplicación y vuelve a iniciar la anterior. Los índices SQLite son aditivos y no cambian los datos. No borres/reemplacES automáticamente la bóveda ni la clave; para investigar una corrupción, conserva la base original y un respaldo consistente por separado.

## Reutilización autorizada de un runtime probado

Cuando exista un intérprete Python con las dependencias ya validadas, es posible instalar el paquete en un directorio nuevo `app-runtime` dentro de esta carpeta con:

```powershell
& 'C:\ruta\python.exe' -m pip install --no-deps --target app-runtime .
& 'C:\ruta\python.exe' launch.pyw
```

Ejecuta `launch.pyw` con `pythonw.exe` para uso diario. El launcher comprueba la versión 0.2.4 antes de iniciar y no recurre silenciosamente a una versión distinta. No copies un conjunto parcial de archivos Python sobre una edición instalada. Si pip falla, resuelve el entorno de build o usa una instalación nueva; no declares que se instaló si no se validó.

## Comprobación manual
- Captura inicialmente pausada en un perfil nuevo; activa y copia texto sintético.
- Pega texto seleccionado mediante rueda → giro → rueda en un editor normal; comprueba que el overlay desaparece y no hay pegado doble.
- Cambia de aplicación antes de confirmar: no debe inyectarse texto en una ventana distinta.
- Comprueba bloque multilínea en una terminal reconocida: solo copiar para revisión.
- Verifica segundo monitor, DPI, minimización, reinicio, IPC, favorito, nota, búsqueda, modal y salida de bandeja.
- Prueba `scripts/build.ps1` en Windows y ejecuta toda la carpeta generada; no distribuyas solo el EXE.

El repositorio contiene fuentes, recursos de marca y pruebas; no incluye un intérprete, bases privadas, claves DPAPI, snapshots ni instaladores firmados.
