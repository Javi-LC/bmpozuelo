# Guía para el personal del club

## Acceso y responsabilidades

Entrar en la dirección del club seguida de `/admin/`, desde el acceso protegido que
facilite el proveedor. Usar una cuenta propia; no compartir contraseñas. El administrador
asigna el grupo de cada persona desde el panel de usuarios.

| Rol | Qué puede hacer |
| --- | --- |
| Redacción del club | Crear y corregir borradores, gestionar imágenes públicas aprobadas |
| Publicación del club | Lo anterior, publicar y retirar páginas |
| Tienda del club | Gestionar ajustes y pedidos en el entorno de demostración |
| Administrador técnico | Usuarios, configuración e infraestructura |

Los grupos preexistentes de Wagtail pueden tener permisos distintos: usar los grupos
del club y revisar permisos antes de asignarlos. Evitar superusuarios para la edición diaria.
Configurar las tareas de moderación del panel con el grupo de publicación si se desea
usar el botón de envío a aprobación; el grupo de redacción no tiene publicación directa.

## Publicar contenido

Desde el inicio del panel, **Gestionar la web** ofrece accesos a la portada y a las
secciones que puedes editar. **Nueva noticia** abre el editor para escribir un texto,
darle formato, añadir enlaces y elegir una foto opcional. **Prioridad de aparición**
permite destacar noticias en la portada y en el listado: 1 aparece primero y las noticias
sin prioridad se ordenan de más recientes a más antiguas.

1. En **Páginas**, abrir la sección correspondiente: noticias, equipos, partidos o patrocinadores.
2. Añadir el tipo de página de esa sección. Rellenar título, campos y contenido.
3. Guardar borrador y previsualizar. El borrador no aparece en la API pública.
4. La persona responsable revisa el contenido y lo publica. Si se programa una publicación
   o retirada, el proveedor debe tener activa la tarea periódica de páginas programadas.

En la pestaña **Promocionar**, revisa el título SEO y la descripción para buscadores y vistas previas al compartir. Si se dejan vacíos, la web usa el título y el contenido editorial disponible. Comprueba los textos y la imagen aprobada antes de publicar.

El historial permite recuperar revisiones anteriores. Retirar una noticia no borra su historial.
Retirar una sección también la oculta en la API, junto con sus contenidos, hasta que se republique.
No borrar equipos con partidos históricos: conservarlos y retirar su publicación si corresponde.

En un partido, los goles se rellenan cuando está **Finalizado**. Un cero es válido.
Si se aplaza o cancela, cambiar el estado y retirar los marcadores. Confirmar la fecha y
hora reales; la aplicación está configurada con la zona horaria de Madrid.

## Solicitudes de socios y patrocinio

- En **Socios y patrocinio** están las solicitudes recibidas en la web. Abre una para cambiar
  su estado o añadir notas internas. Los listados se pueden exportar.
- En **Configuración → Formularios de socios y patrocinio** puedes cerrar cada formulario y
  elegir qué correo recibe los avisos. Si está vacío, se usa el correo público del club.
- Publica la página **Privacidad** antes de abrir la web al público: sin ella, los formularios
  de producción solo muestran los datos de contacto.
- Si rellenas **Enlace para hacerse socio** en **Datos del club**, los botones «Hazte socio»
  llevan a ese enlace en lugar del formulario.
- Las solicitudes se borran a los 12 meses. Asigna el grupo **Socios y patrocinio** a quien las atienda.

## Portada y catálogo

- En **Editar portada → Bloques de la portada**, mueve o elimina los bloques con sus controles.
  Añade **Texto libre** para publicar avisos con título, texto y enlaces. Guarda como borrador
  para revisar el cambio o pulsa **Publicar** para aplicarlo.
- En **Nuevo producto**, escribe el nombre, el resumen y la descripción. Si corresponde, añade
  un precio en euros, tallas o disponibilidad y una foto aprobada con texto alternativo.
  Al publicar, el producto aparece en la tienda con una ficha propia. Desde **Catálogo**
  puedes volver a editarlo o retirar su publicación. En desarrollo se puede simular un pedido
  con datos de prueba. En producción, el público solo accede al catálogo. Consulta la [guía de tienda](TIENDA.md).
- Para ordenar productos, equipos o patrocinadores, abre su listado y usa el botón de
  ordenación de Wagtail. El orden de esas páginas determina su posición en la web.
  El calendario usa la fecha de cada partido.
- Para cambiar el texto general de la tienda, edita la página **Tienda del club** desde
  **Páginas**. Si aún no existe, crea una **Página informativa** bajo **Inicio** y elige
  **Información de tienda** en **Uso del contenido**.
- En **Configuración → Datos del club → Selección manual de Instagram** puedes pegar enlaces
  a publicaciones públicas y elegir miniaturas aprobadas. Esta selección aparece mientras
  no haya publicaciones sincronizadas. El bloque **Redes sociales** permite mover u ocultar
  la sección desde el editor de portada.

### Sincronización de Instagram

1. Autoriza la cuenta profesional del club mediante [Instagram API con Instagram Login](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login)
   con el permiso de lectura `instagram_business_basic`.
2. En **Datos del club**, configura la URL de ese perfil y la referencia interna que cubra
   los derechos de publicación de las imágenes de esa cuenta en la web. Usa la selección
   manual si la autorización no cubre todo el perfil.
3. Guarda el token de esa cuenta como `INSTAGRAM_ACCESS_TOKEN` en el entorno privado
   del servidor. Si la app de Meta emplea otra versión, define `INSTAGRAM_API_VERSION`.
4. Después de aplicar las migraciones, ejecuta `python manage.py sync_instagram` para
   comprobar la conexión. Para que se actualice cada hora, ejecuta
   `python manage.py sync_instagram --watch` como proceso supervisado, o activa el servicio
   `instagram` con `docker compose --profile instagram up -d instagram` en el despliegue autorizado.

La primera sincronización recorre las páginas que devuelve Meta y copia las miniaturas
al almacenamiento de Wagtail. El navegador recibe solo seis publicaciones iniciales y
carga las siguientes con **Ver más publicaciones**. Si la API falla, se conservan las
publicaciones ya importadas. Renueva el token con Meta cuando corresponda.

## Imágenes y menores

La pantalla de edición de un equipo incluye **Plantilla pública** y **Cuerpo técnico**.
Cada ficha tiene un control de visibilidad, desactivado por defecto para filas nuevas.
Las fichas sénior admiten datos biográficos. Antes de activar la visibilidad, confirma que la
persona es adulta y que procede publicar los campos elegidos. El sitio oculta las fichas de
formación y escuela y las de menores identificados por su fecha de nacimiento. La junta y
los hitos se editan desde la página del club. Los logos se cambian en las páginas de patrocinadores.

Los partidos incluyen **Horario confirmado**: dejarlo desmarcado cuando solo se conoce
la fecha. Las jornadas importadas de la guía no tienen horarios ni resultados inventados.

Antes de subir un archivo, confirmar que puede difundirse públicamente, incluyendo la
licencia del fotógrafo y la legitimación sobre las personas identificables. Las miniaturas
pueden ser públicas aunque la página esté en borrador. Este panel no es un archivo privado.

Añadir crédito, una referencia interna del expediente o licencia y la confirmación de derechos.
La referencia debe ser un código, no datos del menor ni el propio consentimiento.
Los justificantes se conservan en el sistema privado aprobado por el club. Añadir también
un texto alternativo al usar la imagen en una página.

Ante una retirada, abrir la imagen y desmarcar su aprobación. Esto bloquea las nuevas
peticiones a sus rendiciones y evita que se muestre en las páginas. Revisar además la noticia,
los textos y cualquier copia en redes, CDN o frontend. Las copias descargadas por terceros
no desaparecen automáticamente. Comunicar la solicitud al responsable de privacidad.

No introducir aquí DNI, fechas de nacimiento completas, domicilios de deportistas,
informes médicos, datos bancarios o consentimientos. No se ha habilitado publicación
de documentos ni formularios de inscripción.

## Identidad y páginas legales

En **Configuración → Datos del club**, completar denominación, NIF, domicilio, registro
y correos oficiales.
Los correos son públicos: usar direcciones funcionales del club.

Las páginas de aviso legal, privacidad, cookies y accesibilidad están inicialmente en borrador.
El responsable debe aportar textos adecuados a los tratamientos y servicios reales, registrar
versión y fecha de revisión y publicarlos. No publicar una plantilla vacía ni inventar datos.

## Cuándo llamar al proveedor

Errores de acceso, cambios de dominio, correo o funcionalidades, restauraciones, caídas
y actualizaciones corresponden al proveedor. El personal editorial no necesita ejecutar
comandos para publicar contenido. Si una cuenta se bloquea por intentos fallidos, esperar
30 minutos o pedir al administrador que la desbloquee mediante el procedimiento técnico.
