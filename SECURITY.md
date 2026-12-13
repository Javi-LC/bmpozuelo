# Seguridad

Reportar incidencias de forma privada al propietario del repositorio. No publicar
credenciales, datos de deportistas o pruebas con información real en issues públicos.
El club debe definir un canal privado operativo antes del lanzamiento.

## Propiedades de la base

- Contenido público separado de las cuentas y de la administración.
- API solo de lectura, sin borradores, restricciones desbloqueadas por sesión ni inventario media.
- Los originales del CMS y su inventario de documentos quedan fuera de las rutas públicas. Los PDF estáticos de escuela y patrocinio se publican de forma explícita.
- Cada petición a una rendición comprueba su aprobación editorial; no hay caché persistente.
- Roles de redacción y publicación separados; cuentas individuales sin registro público.
- CSRF, contraseñas de al menos 12 caracteres, sesiones limitadas y bloqueo de intentos por cuenta.
- Producción con HTTPS, cookies seguras, hosts explícitos y PostgreSQL obligatorio.
- Contenedor sin root, raíz de solo lectura y BD sin puerto público en Compose.
- El perfil de producción bloquea el carrito y las rutas de pedido y pago simulados.
- HTML y API excluyen las fichas privadas, los equipos de formación y escuela y los menores con fecha de nacimiento conocida.

## Límites conocidos

La VPN y MFA los aporta el proveedor. Axes no sustituye protección ante ataques volumétricos.
Una persona autorizada puede publicar información inapropiada: revisar contenido y permisos.
La aprobación de una foto no verifica documentos legales ni borra copias descargadas.
El historial editorial conserva datos hasta aplicar una política específica.
El backup incluido es local y sin cifrar; se debe cifrar y replicar según OPERACIONES.md.
Queda por definir y probar una política CSP para la web y el panel Wagtail. Si se configura
el marco externo de iSquad, revisar también sus condiciones y cookies antes de publicarlo.

No reducir estos controles para resolver una incidencia visual. Antes de añadir endpoints,
formularios, usuarios públicos, pagos o almacenes externos, revisar sus límites de acceso
y probar que no revelan información mediante relaciones, originales, revisiones o cachés.
