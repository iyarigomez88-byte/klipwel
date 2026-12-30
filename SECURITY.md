# Klipwel — Seguridad y privacidad

QuickVault es un proyecto local de productividad, no un gestor de contraseñas ni una frontera contra malware.

## Diseño
- AES-256-GCM por registro con nonce aleatorio de 96 bits y datos autenticados que enlazan ID y tipo. Texto y notas cifrados; ID, tipo, fecha y favorito son metadatos visibles.
- DPAPI CurrentUser protege la clave AES; no se guarda la clave en texto plano. Si falta y existe la base, el programa no genera una clave sustituta.
- SQLite no recibe títulos o textos en claro; búsquedas descifran en memoria sin índices persistentes.
- Captura inicialmente pausada, filtro heurístico de patrones, exclusión de formatos de portapapeles marcados como ocultos cuando se reconocen, longitud máxima y retención.
- Sin telemetría, servidor o elevación. El Doctor no imprime contenido ni claves.

## Límites y amenazas
- Un proceso del mismo usuario que acceda a DPAPI o al proceso de QuickVault, un administrador, malware, volcados de memoria, capturas de pantalla y software de accesibilidad pueden obtener contenido. Ocultar el panel no bloquea la bóveda ni borra su memoria. No hay contraseña maestra.
- Un texto copiado puede permanecer en el portapapeles, historial de Windows o sincronización en nube. Pausa captura, desactiva historial/sincronización del sistema si procede, y limpia el portapapeles cuando sea necesario.
- El filtro no detecta todos los secretos ni todas las marcas de exclusión. No hay lista de aplicaciones excluidas. No uses QuickVault para guardar claves bancarias, contraseñas o tokens.
- El cifrado autentica payload e identidad, no garantiza la integridad de toda la base, orden, fechas, ni impide eliminación/reversión de registros. secure_delete no garantiza borrado forense por WAL, copias y SSD.
- La clave se vincula al perfil Windows; sin el respaldo o perfil correspondiente podrían perderse las notas. No existe recuperación por contraseña ni migración entre equipos.
- WH_MOUSE_LL requiere sesión interactiva; no actúa en escritorios seguros ni necesariamente en aplicaciones elevadas. El sistema puede retirar hooks lentos. La bandeja permite acceso manual; no hay watchdog del hook en esta versión.
- Las dependencias tienen rangos de versiones; todavía no hay lockfile con hashes, firma de binario ni auditoría externa.
- No hay pegado sintético: el usuario controla Ctrl+V; evita inyectar teclas en una ventana equivocada.

## Incidencias
Para reportar una vulnerabilidad, describe versión, sistema, pasos y resultado usando datos sintéticos. No adjuntes tu base, clave DPAPI, capturas privadas ni credenciales. No se ha establecido un canal público de contacto; utiliza el canal privado del mantenedor.
