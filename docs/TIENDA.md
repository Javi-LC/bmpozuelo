# Tienda del club

La tienda está integrada en la web. El recorrido de pedido se puede probar con **pago simulado**, sin cargos ni tarjetas. Está habilitado en desarrollo y pruebas. En el perfil de producción se publica el catálogo informativo y se bloquean el carrito y la tramitación de pedidos.

## Qué gestiona el club desde el panel

| Dónde | Qué |
| --- | --- |
| Páginas › Tienda | Productos: fotos, precio de socio y de no socio, suplemento por nombre y dorsal, tallas con stock opcional, categoría y guía de tallas. |
| Fragmentos › Guías de tallas | Tablas de medidas editables (se cargan las de Stratio 2026/27). |
| Ajustes › Tienda | Activar o pausar pedidos, prefijo postal sin envío (13), gastos de envío, envío gratis a partir de un importe, instrucciones de recogida y correo de avisos. |
| Pedidos | Listado con filtros y búsqueda, exportación a CSV/Excel, cambio de estado y notas internas. Los pedidos no se pueden crear ni alterar desde el panel. |

El grupo «Tienda del club» (creado por `bootstrap_club`) puede ver y gestionar pedidos y ajustes.

## Reglas de negocio

- **Precio de socio:** el comprador lo activa en el carrito e indica su número de socio. El club
  lo comprueba antes de preparar el pedido, porque los socios se gestionan en Cluber.
- **Envío:** solo fuera de la provincia de Ciudad Real (códigos postales que no empiezan por
  `13`). Dentro de la provincia se ofrece únicamente la recogida en el club.
- **Personalización:** nombre de hasta 12 letras y dorsal de 0 a 99, solo en productos con
  suplemento.
- **Donaciones y productos digitales:** no necesitan dirección; se entregan o gestionan por correo.
- **Stock:** si una talla tiene unidades, se descuentan al confirmar el pago, con bloqueo de
  fila. Si se agota mientras alguien paga, el pedido se cancela sin cobro.
- **Precios:** se calculan siempre en el servidor con el producto publicado; el navegador solo
  envía la talla, la cantidad y la personalización.

## Datos personales

- Se piden solo nombre, correo, teléfono y, para envíos, la dirección. El número de socio solo
  si se pide el precio de socio. Se registra la fecha de aceptación de la privacidad.
- Finalidad: preparar, entregar y atender el pedido. No hay registro de usuarios, newsletter
  ni cookies de terceros en el circuito local. El formulario usa una cookie CSRF y el carrito usa una cookie de sesión.
- El estado del pedido de prueba se consulta con un enlace firmado que caduca a los 30 días. Cualquier persona que reciba el enlace puede consultarlo hasta que caduque. No debe compartirse ni registrarse en trazas de acceso.
- **Pendiente antes de publicar:** el club debe revisar el texto legal de privacidad y el aviso
  de compra (condiciones, devoluciones y desistimiento) y fijar cuánto tiempo conserva los
  pedidos para sus obligaciones contables.

## Conectar una pasarela real

`shop/payments.py` define la interfaz. Para Redsys u otro TPV por redirección:

1. Crear una clase con `name`, `label`, `start_url(order)` y la verificación de la notificación
   del banco (firma HMAC del comercio).
2. Registrarla en `GATEWAYS` y elegirla con el ajuste `SHOP_PAYMENT_GATEWAY`.
3. Guardar las claves del comercio solo en variables de entorno, nunca en Git.
4. Marcar el pedido como pagado solo tras validar la notificación servidor a servidor, nunca por
   la redirección del navegador.
5. Sustituir la habilitación de demostración por una configuración comercial explícita tras verificar pagos, errores, reintentos, cancelaciones, devolución, conciliación y validación de socios.
