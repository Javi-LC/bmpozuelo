# Condiciones para abrir la web al público

Esta lista contiene trabajo necesario del club, del frontend y del alojamiento.
La base tecnológica no acredita por sí sola que se haya completado.

## Club y asesoría

- [ ] Denominación legal, NIF, domicilio, registro y contactos oficiales confirmados.
- [ ] Textos de aviso legal, privacidad, cookies y accesibilidad revisados, versionados y publicados.
- [ ] Inventario de tratamientos, proveedores, bases jurídicas, derechos y conservación aprobado.
- [ ] Encargos, subencargados, alojamiento y transferencias internacionales revisados.
- [ ] Evidencias de derechos de fotos, logos y menores archivadas en el sistema privado del club.
- [ ] Canal de privacidad atendido y procedimiento de incidentes definido.
- [ ] Evaluada la necesidad de DPD/EIPD y el régimen de accesibilidad que corresponda.

## Frontend

- [ ] Contenidos, calendario, resultados, enlaces externos y recursos revisados por el club en preproducción.
- [ ] Enlaces legales permanentes, SEO y URLs de errores correctos.
- [ ] Evaluación de teclado, foco, contraste, lector de pantalla, zoom y móviles.
- [ ] Inventario de solicitudes externas, cookies y almacenamiento verificado en navegador limpio.
- [ ] Consentimiento previo y retirada probados si se han añadido tecnologías opcionales.
- [ ] Revisados Instagram e iSquad. Usar enlaces salientes mientras falte validar la integración y sus efectos de privacidad.
- [ ] Cachés o copias estáticas se actualizan ante publicación y retirada de contenido.
- [ ] Formularios o servicios nuevos tienen su propia revisión; no reutilizan permisos editoriales.

## Tienda y actividad deportiva

- [ ] Confirmar catálogo, tarifas, stock y recogida. Lanzar el catálogo con el circuito de pedido deshabilitado.
- [ ] Si se decide vender en línea, contratar pasarela, validar socios, revisar compra y devoluciones y probar cobros y avisos en el entorno de pruebas del proveedor.
- [ ] Verificar mayoría de edad y qué datos necesita cada ficha pública de equipo sénior.
- [ ] Confirmar enlaces de socios y entradas con sus responsables y comprobar la suscripción al calendario en clientes reales.

## Proveedor

- [ ] Dominio, HTTPS, SMTP real y recuperación de contraseña probados.
- [ ] PostgreSQL y media persistentes y privados; Gunicorn y BD sin acceso directo público.
- [ ] Panel accesible solo desde acceso protegido con MFA; cuentas individuales y roles revisados.
- [ ] Scheduler de publicación y limpieza activado cuando corresponda.
- [ ] Copias cifradas fuera del servidor, retención aprobada y restauración ensayada.
- [ ] Monitorización, alertas, responsable y tiempos de soporte acordados.
- [ ] Pruebas de carga y capacidad según tráfico y objetivos reales del club.
- [ ] CI del commit desplegado correcto y `check_launch` ejecutado.
- [ ] Calendario de seguridad y actualización de versiones asignado a un responsable.

Registrar responsable, fecha, commit y evidencias de cada revisión en el sistema privado
de gestión del club. No subir evidencias con datos personales o secretos a este repositorio.
