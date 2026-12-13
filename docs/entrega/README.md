# Entrega académica · Balonmano Pozuelo de Calatrava

[Dosier para el club (PDF)](dosier-balonmano-pozuelo.pdf) · [Fuente editable](generar_dosier.py) · [Capturas originales](capturas/) · [Verificación técnica](../VALIDACION-CIERRE.md)

[Variante editorial Pista (PDF)](dosier-balonmano-pozuelo-pista.pdf) · [Fuente de la variante](generar_variante.py)

El dosier contiene diez páginas. Las páginas 4 a 8 reúnen veinte capturas de la web ejecutada en Chromium, en ventanas de 1280 × 760 y 390 × 720 con escala 1,5. Los encuadres se tomaron desde la portada, las secciones públicas, la ficha de producto y el reto, con una base local separada cargada desde los materiales del proyecto. La ilustración de la portada forma parte de la web. Las imágenes de evidencia son capturas del navegador y se conservan a resolución original para su ampliación.

La tienda se capturó en modo demostración. La partida de ordenador muestra una ronda concluida por teclado. La de móvil muestra un tiro por toque con movimiento reducido. No se cargaron servicios externos ni se registraron datos de compradores para las capturas.

El contexto del encargo y el grupo se contrastaron con la [bitácora académica](../academico/BITACORA-Tercera-iteracion.pdf). Para el alcance técnico se utilizaron el código de la entrega, la [guía del club](../CLUB.md), la [guía de tienda](../TIENDA.md) y las [condiciones de lanzamiento](../LANZAMIENTO.md).

## Edición y regeneración

Editar el texto y la composición en `generar_dosier.py`. Mantener las capturas en `capturas/` y las tipografías locales del repositorio en `static/club/fonts/`. Desde la raíz:

```sh
uv run --no-project --python 3.14 --with reportlab==5.1.3 python docs/entrega/generar_dosier.py
```

El comando genera `dosier-balonmano-pozuelo.pdf` en la misma carpeta. ReportLab se instala en el entorno temporal de la herramienta y queda fuera de las dependencias de la web.

La variante **Pista** comparte el contenido y las capturas del dosier. Editar su composición en `generar_variante.py` y la ilustración del balón en `balon_pista.py`. Para regenerar el PDF de la variante:

```sh
uv run --no-project --python 3.14 --with reportlab==5.1.3 --with numpy==2.4.4 python docs/entrega/generar_variante.py
```
