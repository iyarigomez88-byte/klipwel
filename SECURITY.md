# Seguridad y privacidad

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
- El pegado sintético requiere una confirmación explícita de la selección y un destino verificado; si no puede comprobarse, el usuario conserva el control con Ctrl+V.

## Incidencias
Para reportar una vulnerabilidad, describe versión, sistema, pasos y resultado usando datos sintéticos. No adjuntes tu base, clave DPAPI, capturas privadas ni credenciales. No se ha establecido un canal público de contacto; utiliza el canal privado del mantenedor.

## Context Engine v0.2.0
Las categorías se derivan en memoria y no se persisten. La clasificación de posibles nombres y comandos es aproximada. Las preferencias de tema/orden no incluyen texto privado. IPC por QLocalServer usa el ámbito de usuario, únicamente solicita mostrar la ventana y devuelve una confirmación; no acepta instrucciones arbitrarias ni transfiere datos de la bóveda. Una conexión local autorizada puede mostrar el panel. Las condiciones de amenaza del usuario Windows y la protección DPAPI permanecen iguales.

## Copias v0.2.1
El respaldo usa SQLite backup, verifica integridad, hashes y registros AES, copia únicamente clave DPAPI protegida y configuración. No exporta secretos descifrados. No incluye restauración automática. Los archivos temporales se limpian ante fallos normales; una interrupción abrupta podría dejar una carpeta .partial que no debe tratarse como respaldo completado.

## Selector de rueda v0.2.3
El hook consume la rotación únicamente durante la visualización del selector. El destino de pegado se recuerda cuando el usuario invoca por la rueda, se comprueba por HWND y PID y se verifica de nuevo antes de SendInput. El selector se oculta antes de enviar Ctrl+V y comprueba que el portapapeles no cambió. No se envía Enter; los bloques multilínea se dejan en el portapapeles para revisión manual en terminales independientes reconocidas. No se identifican terminales integradas en otros programas. No se intenta evitar UIPI. El contador usa coincidencia exacta de texto descifrado en memoria; no crea metadatos de contenido persistentes adicionales. Los LED y barras muestran actividad de eventos locales, no audio.

## Reliability Update v0.2.4
- La captura y retención son atómicas. Los índices aditivos contienen solo tipo, favorito y fecha; el formato de las filas y el AAD siguen siendo v1.
- Las copias propias llevan un identificador MIME aleatorio por instancia para evitar realimentación del historial; no es una frontera criptográfica ni garantiza que pueda reconocer todas las copias del sistema.
- Antes de confirmar se relee el ID de selección. Si el clip desapareció, se exige elegir otro explícitamente; una lectura fallida deja el selector sin selección. No se inventa un destino cuando el hook no pudo capturarlo.
- No se usan eventos de mouse marcados como inyectados para iniciar o confirmar gestos. Esto no equivale a una defensa frente a malware ni a una garantía de accesibilidad/compatibilidad con todo driver.
- El HWND y PID permiten comprobar la ventana de origen, no la identidad del control de texto dentro de ella. Los terminales integrados o no reconocidos y las aplicaciones con comportamientos especiales requieren cuidado; nunca se envía Enter automáticamente.
- El respaldo rechaza WAL, SHM y journal no manifestados, y valida configuración si existe. Los hashes por sí solos no autentican el manifiesto frente a un atacante.
- Las claves, bases, configuraciones locales y respaldos nunca deben subir a Git. Los tests usan fixtures sintéticos.

## Android IME (0.1.0-alpha)
La aplicación móvil es un método de entrada optativo con una base y una clave separadas del escritorio. Cifrado por registro AES-256-GCM y clave en Android Keystore; no declara permisos de Internet, accesibilidad, micrófono ni almacenamiento compartido. Captura deshabilitada de inicio y limitada a sesiones visibles/no privadas, además de acciones manuales explícitas. El teclado no guarda pulsaciones ni aprende del usuario; las sugerencias básicas consultan un prefijo corto de la entrada activa solo fuera de campos privados. Las heurísticas dependen de cómo la app anfitriona clasifica sus campos y no detectan todos los datos sensibles. Android puede restringir el acceso al portapapeles. No hay sincronización, exportación o recuperación portable; no borres una instalación con datos importantes. Véase [modelo y limitaciones Android](android/README.md).
