# Seguridad

Reportar incidencias de forma privada al propietario del repositorio. No publicar
credenciales, datos de deportistas o pruebas con información real en issues públicos.
El club debe definir un canal privado operativo antes del lanzamiento.

## Propiedades de la base

- Contenido público separado de las cuentas y de la administración.
- API solo de lectura, sin borradores, restricciones desbloqueadas por sesión ni inventario media.
- Originales y documentos no se sirven por las rutas públicas.
- Cada petición a una rendición comprueba su aprobación editorial; no hay caché persistente.
- Roles de redacción y publicación separados; cuentas individuales sin registro público.
- CSRF, contraseñas de al menos 12 caracteres, sesiones limitadas y bloqueo de intentos por cuenta.
- Producción con HTTPS, cookies seguras, hosts explícitos y PostgreSQL obligatorio.
- Contenedor sin root, raíz de solo lectura y BD sin puerto público en Compose.

## Límites conocidos

La VPN y MFA los aporta el proveedor. Axes no sustituye protección ante ataques volumétricos.
Una persona autorizada puede publicar información inapropiada: revisar contenido y permisos.
La aprobación de una foto no verifica documentos legales ni borra copias descargadas.
El historial editorial conserva datos hasta aplicar una política específica.
El backup incluido es local y sin cifrar; se debe cifrar y replicar según OPERACIONES.md.
No se ha implementado CSP para una interfaz aún por construir: definirla y probarla con
el frontend final, distinguiendo sus necesidades de las del panel Wagtail.

No reducir estos controles para resolver una incidencia visual. Antes de añadir endpoints,
formularios, usuarios públicos, pagos o almacenes externos, revisar sus límites de acceso
y probar que no revelan información mediante relaciones, originales, revisiones o cachés.
