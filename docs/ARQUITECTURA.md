# Arquitectura y decisiones

La gestión cotidiana corresponde al panel editorial. El mantenimiento técnico corresponde
a un proveedor o responsable con acceso al alojamiento; son funciones distintas.

## Componentes

| Componente | Función | Decisión |
| --- | --- | --- |
| Django 5.2 LTS | Servidor, seguridad, usuarios, migraciones | Ecosistema consolidado y soporte prolongado |
| Wagtail 7.4 LTS | Edición, revisión, permisos, historial | Panel en español sin programar cada contenido |
| PostgreSQL 18 | Persistencia en producción | Datos exportables con herramientas estándar |
| SQLite | Desarrollo y pruebas rápidas | No permitido por el perfil de producción |
| Django templates | Frontend público | HTML facilitado, conectado al CMS con recursos y fuentes locales |
| API Wagtail v2 | Lectura por otros frontends | Solo contenidos públicos; contrato documentado |
| Gunicorn / WhiteNoise | Aplicación y estáticos | Un proceso de despliegue sin servidor extra de estáticos |
| Caddy | HTTPS y acceso al panel por redes autorizadas | Certificados automáticos; no sirve archivos media directamente |
| uv | Instalación reproducible | Dependencias resueltas en `uv.lock` |

La API v2 de Wagtail es de lectura. Se mantiene como interfaz estable para evitar que
la implementación visual dependa de las operaciones internas del CMS.
[Documentación oficial de la API](https://docs.wagtail.org/en/v7.4/advanced_topics/api/v2/configuration.html).

## Flujo de datos

```mermaid
flowchart LR
    E[Personal del club] --> V[VPN con MFA del proveedor]
    V --> C[Caddy HTTPS]
    P[Visitantes] --> C
    C --> D[Django y Wagtail]
    D --> DB[(PostgreSQL)]
    D --> M[Archivos privados y rendiciones aprobadas]
    F[Frontend del otro equipo] -->|API pública de lectura| D
```

La VPN y su MFA son un requisito del alojamiento, no un servicio incluido en Compose.
El proxy bloquea `/admin/` si la dirección remota no está en `ADMIN_CIDRS`. Sin un acceso
administrativo protegido, la configuración no se considera lista para publicación.

## Contenidos

| Modelo | Contenido | Relación |
| --- | --- | --- |
| `HomePage` | Introducción y raíz del sitio | Una por instalación |
| `InfoPage` | Información institucional | Hija de inicio |
| `LegalPage` | Texto legal, tipo, versión, revisión | Hija de inicio; nace en borrador |
| `SectionPage` | Noticias, equipos, partidos o patrocinadores | Hija de inicio |
| `NewsPage` | Resumen, cuerpo, fecha e imagen | Sección noticias |
| `TeamPage` | Categoría, temporada e información pública | Sección equipos |
| `MatchPage` | Equipo, rival, hora, instalación, estado y resultado | Sección partidos |
| `SponsorPage` | Información, logo y URL | Sección patrocinadores |
| `ProductPage` | Ficha, galería, variantes, precios y guía de tallas | Hija de la página de tienda |
| `ShopSettings`, `Order`, `OrderLine` | Ajustes y pedidos del circuito simulado | Módulo `shop/`. El perfil de producción desactiva los pedidos |
| `SupportSettings`, `MembershipRequest`, `SponsorshipRequest` | Ajustes y solicitudes de contacto | Módulo `support/`. Fuera de la API; permisos propios en el panel |
| `PublicImage` | Activo público, crédito y referencia de derechos | Original privado; rendiciones verificadas |
| `ClubSettings` | Identidad legal y contactos públicos | Ajustes del sitio |

Las temporadas se expresan como `2026/2027`; deben ser años consecutivos. Las horas se
guardan con zona horaria y se muestran según `Europe/Madrid`. El resultado puede ser 0;
`null` significa que no hay resultado, y solo se admiten marcadores en partidos finalizados.
Un equipo con partidos relacionados no se elimina accidentalmente: la relación está protegida.

Las fichas deportivas sénior permiten añadir datos biográficos con visibilidad individual. El HTML y la API excluyen las fichas privadas, los equipos de formación y escuela y los menores identificados por su fecha de nacimiento. La edad y la autorización requieren revisión editorial.

La tienda conserva el catálogo en producción. El carrito, el formulario y la pasarela simulada quedan en desarrollo y pruebas. Los socios y las entradas se pueden enlazar a servicios externos previamente configurados. Consultar [tienda](TIENDA.md) y [privacidad](LEGAL.md).

## Evolución

No es necesario reemplazar el servidor para cambiar el frontend. Añadir campos requiere una
migración y actualizar su contrato cuando sean públicos. Se puede añadir un idioma con la
configuración de locales de Wagtail; inicialmente solo está habilitado español.

El alojamiento recomendado es una aplicación y PostgreSQL gestionados en el EEE, con copias,
monitorización y soporte contratado. Compose es una alternativa portable para un proveedor
que administre servidores. No ofrece alta disponibilidad ni escalado multinodo por sí solo.
El volumen media debe sustituirse por almacenamiento privado compartido antes de usar
varias instancias. La carga y los objetivos de servicio deben medirse antes del lanzamiento.

Las dependencias y las imágenes Docker están fijadas; deben actualizarse mediante cambios
verificados. Renovate está configurado pero debe activarlo el propietario del repositorio.
No hay fusión automática ni despliegue automático sobre un servidor real.
