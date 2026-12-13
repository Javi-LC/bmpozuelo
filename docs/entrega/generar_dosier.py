"""Genera el dosier A4 a partir de las capturas locales conservadas con la entrega."""

from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "static" / "club" / "fonts"
for family, number in (("Barlow", 0), ("BarlowBold", 3), ("Oswald", 6)):
    pdfmetrics.registerFont(TTFont(family, str(FONTS / f"font-{number}.ttf")))

WIDTH, HEIGHT = A4
MARGIN = 45
CONTENT = WIDTH - 2 * MARGIN
PAPER = "#FAF7F1"
INK = "#231A20"
WINE = "#702642"
DEEP = "#281320"
MUTED = "#5E5158"
LINE = "#D9CDC9"
BLUSH = "#EFE1E4"
WHITE = "#FFFFFF"
PEACH = "#F2C2A4"

PDF = Canvas(str(HERE / "dosier-balonmano-pozuelo.pdf"), pagesize=A4, invariant=True)
PDF.setTitle("Balonmano Pozuelo de Calatrava · Propuesta web")
PDF.setAuthor("Grupo Maven · Comercio Electrónico")
PDF.setSubject("Dosier de entrega académica y evaluación por el club")


def rectangle(x, top, width, height, color):
    PDF.setFillColor(HexColor(color))
    PDF.rect(x, HEIGHT - top - height, width, height, fill=1, stroke=0)


def rule(x, top, width, color=LINE):
    PDF.setStrokeColor(HexColor(color))
    PDF.setLineWidth(0.65)
    PDF.line(x, HEIGHT - top, x + width, HEIGHT - top)


def label(value, x, top, size=9, color=WINE, font="BarlowBold"):
    PDF.setFillColor(HexColor(color))
    PDF.setFont(font, size)
    PDF.drawString(x, HEIGHT - top - size, value)


def paragraph(value, x, top, width, size=12, color=INK, font="Barlow", leading=None):
    style = ParagraphStyle(
        "Text",
        fontName=font,
        fontSize=size,
        leading=leading or size * 1.33,
        textColor=HexColor(color),
    )
    box = Paragraph(value, style)
    _, height = box.wrap(width, HEIGHT)
    if top + height > HEIGHT - 40:
        raise ValueError(f"Texto fuera del área de página: {value[:65]}")
    box.drawOn(PDF, x, HEIGHT - top - height)
    return top + height


def image(key, x, top, width):
    path = HERE / "capturas" / f"{key}.jpg"
    source = ImageReader(str(path))
    original_width, original_height = source.getSize()
    height = width * original_height / original_width
    PDF.drawImage(source, x, HEIGHT - top - height, width, height)
    PDF.setStrokeColor(HexColor(LINE))
    PDF.setLineWidth(0.65)
    PDF.rect(x, HEIGHT - top - height, width, height, stroke=1, fill=0)
    return height


def page(number, section, title):
    rectangle(0, 0, WIDTH, HEIGHT, PAPER)
    rectangle(0, 0, WIDTH, 8, WINE)
    label(section.upper(), MARGIN, 31)
    label(title, MARGIN, 43, 36, DEEP, "Oswald")
    rule(MARGIN, 106, CONTENT)
    rule(MARGIN, 798, CONTENT)
    label("BALONMANO POZUELO DE CALATRAVA  /  PROPUESTA WEB", MARGIN, 809, 8, MUTED)
    label(f"{number:02d} / 10", WIDTH - MARGIN - 33, 809, 8, MUTED)


def section(title, text, top, width=CONTENT, x=MARGIN):
    end = paragraph(title, x, top, width, 16, WINE, "BarlowBold", 19)
    return paragraph(text, x, end + 5, width)


def rows(entries, top):
    for heading, body in entries:
        rule(MARGIN, top, CONTENT)
        paragraph(heading, MARGIN, top + 13, 130, 12.5, WINE, "BarlowBold")
        end = paragraph(body, MARGIN + 145, top + 12, CONTENT - 145, 12)
        top = end + 18
    return top


def note(text, top, height):
    rectangle(MARGIN, top, CONTENT, height, BLUSH)
    end = paragraph(text, MARGIN + 15, top + 12, CONTENT - 30, 11.5, DEEP)
    if end > top + height - 8:
        raise ValueError("La nota supera el espacio reservado")


def pair(key, title, desktop, mobile, top):
    label(title, MARGIN, top, 19, DEEP, "Oswald")
    desk_width, mobile_width = 359, 115
    mobile_x = WIDTH - MARGIN - mobile_width
    label("ORDENADOR", MARGIN, top + 33, 8)
    label("MÓVIL", mobile_x, top + 33, 8)
    desk_height = image(f"{key}-ordenador", MARGIN, top + 48, desk_width)
    phone_height = image(f"{key}-movil", mobile_x, top + 48, mobile_width)
    end_desktop = paragraph(desktop, MARGIN, top + 55 + desk_height, desk_width, 10.1, MUTED)
    end_mobile = paragraph(mobile, mobile_x, top + 55 + phone_height, mobile_width, 10.1, MUTED)
    if max(end_desktop, end_mobile) > top + 319:
        raise ValueError(f"Pie demasiado largo: {key}")


def paginas_interiores(
    *,
    page=page,
    section=section,
    label=label,
    rows=rows,
    note=note,
    pair=pair,
    paragraph=paragraph,
    next_page=PDF.showPage,
):
    """Compone el contenido compartido por las dos ediciones del dosier."""
    page(2, "01 Contexto · 02 Objetivos · 03 Diseño", "Del encargo a la web")
    section(
        "01  Contexto",
        "El Balonmano Pozuelo de Calatrava reúne competición, escuela y actividad local. "
        "La bitácora describe una presencia previa con web, tienda y perfiles sociales. El encargo "
        "recogido "
        "por el equipo pedía reunir partidos y noticias, dar visibilidad a los equipos y facilitar "
        "el acceso "
        "a tienda, socios y entradas desde la web.",
        126,
    )
    section(
        "02  Qué queremos conseguir",
        "Que la afición encuentre horarios y resultados con rapidez, que las "
        "familias localicen la información de escuela y que quienes quieran apoyar al club "
        "encuentren las vías "
        "para hacerse socios, acudir a partidos o conocer el catálogo y a los patrocinadores.",
        248,
    )
    label("03  Cómo llegamos a esta versión", MARGIN, 374, 16, WINE)
    rows(
        [
            (
                "Requisitos",
                "Ordenamos las necesidades recogidas en la bitácora alrededor de la jornada, los "
                "equipos, "
                "la cantera y la información necesaria para colaborar con el club.",
            ),
            (
                "Prototipo",
                "Partimos del prototipo visual del equipo. Conservamos su identidad visual y "
                "conectamos sus "
                "secciones a un panel que permite editar y publicar contenidos.",
            ),
            (
                "Iteraciones",
                "La primera tienda era informativa. La versión actual añade fichas, tallas y un "
                "recorrido "
                "de pedido de prueba. También incorpora el calendario suscribible, la búsqueda de "
                "noticias y el reto.",
            ),
            (
                "Comprobación",
                "Capturamos la aplicación en ordenador y móvil. Probamos navegación, búsqueda y la "
                "interacción con el reto. Las condiciones de salida figuran al final del dosier.",
            ),
        ],
        405,
    )
    note(
        "La bitácora resume peticiones atribuidas al club. Las actas o transcripciones de "
        "entrevistas "
        "y la aceptación final siguen pendientes de aportar a la entrega.",
        681,
        64,
    )
    next_page()

    page(3, "04 Decisiones · 05 Diferenciadores", "Lo que aporta la propuesta")
    rows(
        [
            (
                "Públicos y móvil",
                "Afición, familias y personal del club tienen necesidades distintas. La portada "
                "prioriza la jornada y la navegación da acceso a equipos, escuela, noticias y "
                "tienda.",
            ),
            (
                "Contenidos del club",
                "El personal puede preparar borradores, revisar y publicar desde un panel. "
                "Una persona técnica se ocupa de actualizaciones, copias, acceso seguro y "
                "alojamiento.",
            ),
            (
                "Privacidad",
                "La navegación prescinde de publicidad y seguimiento propios. Las fichas de "
                "formación "
                "y escuela quedan fuera de la publicación individual. El club debe confirmar los "
                "derechos de uso y "
                "qué datos son necesarios en cada ficha sénior.",
            ),
            (
                "Tienda",
                "Hay catálogo, tallas, personalización y precios de socio donde proceda. El "
                "circuito local "
                "incluye carrito, pedido, entrega y pago simulado. No cobra ni pide tarjetas. La "
                "versión de producción "
                "mantiene el catálogo y bloquea los pedidos. El número de socio no se valida "
                "contra "
                "Cluber.",
            ),
        ],
        126,
    )
    label("Qué la distingue", MARGIN, 477, 25, DEEP, "Oswald")
    section(
        "Un calendario que acompaña a la afición",
        "Las jornadas se pueden filtrar por equipo, descargar o "
        "añadir al calendario personal. Los horarios que faltan aparecen como pendientes.",
        529,
    )
    section(
        "El reto de 7 metros",
        "Una ronda de cinco lanzamientos contra la portera simulada. Funciona con "
        "teclado o toque y respeta el movimiento reducido. La mejor ronda dura hasta recargar. "
        "No hay "
        "ranking público, cuentas, rivales en línea ni premios.",
        623,
    )
    next_page()

    page(4, "06 Capturas · Identidad", "La puerta de entrada")
    pair(
        "inicio",
        "Portada",
        "El inicio presenta la temporada y ofrece accesos directos al calendario y al reto.",
        "La portada concentra la información y las acciones principales.",
        117,
    )
    pair(
        "club",
        "El club",
        "La presentación del club da paso a su historia, palmarés y actividad social.",
        "La historia se recorre en una sola columna.",
        445,
    )
    next_page()

    page(5, "06 Capturas · Competición", "Equipos y jornada")
    pair(
        "equipos",
        "Equipos",
        "La vista de equipo reúne su identidad, la información deportiva y el acceso al "
        "calendario.",
        "La composición se adapta al ancho del teléfono.",
        117,
    )
    pair(
        "partidos",
        "Partidos",
        "El calendario ofrece filtros y opciones para suscribirse o descargar las fechas.",
        "La consulta de jornadas conserva las acciones de calendario.",
        445,
    )
    next_page()

    page(6, "06 Capturas · Cantera y actualidad", "Información para las familias")
    pair(
        "noticias",
        "Noticias",
        "El listado ofrece búsqueda y categorías para localizar publicaciones.",
        "La búsqueda queda al inicio y las noticias aparecen debajo.",
        117,
    )
    pair(
        "escuela",
        "Escuela",
        "La sección explica la actividad de base y permite consultar la documentación municipal.",
        "El acceso a la información práctica se adapta al móvil.",
        445,
    )
    next_page()

    page(7, "06 Capturas · Apoyo al club", "Patrocinio y catálogo")
    pair(
        "patrocinadores",
        "Patrocinadores",
        "El listado organiza los colaboradores y muestra sus identidades visuales.",
        "Los logotipos se reorganizan en una cuadrícula estrecha.",
        117,
    )
    pair(
        "tienda",
        "Catálogo",
        "Los filtros agrupan equipaciones y otros artículos del catálogo gestionado por el club.",
        "Los filtros preceden a las fichas del catálogo.",
        445,
    )
    next_page()

    page(8, "06 Capturas · Interacción", "Elegir equipación y jugar")
    pair(
        "producto",
        "Ficha de producto",
        "La ficha de la demostración muestra la equipación y sus opciones de precio y talla.",
        "Precio, talla y personalización en una columna.",
        117,
    )
    pair(
        "reto",
        "Reto de 7 metros",
        "La partida probada desde teclado muestra el resultado al completar los cinco tiros.",
        "La captura se tomó después de un tiro táctil.",
        445,
    )
    next_page()

    page(9, "07 Antes de publicar", "Qué queda por hacer")
    paragraph(
        "La versión puede presentarse al club y revisarse con su personal. La apertura al público "
        "depende "
        "de las siguientes decisiones y comprobaciones.",
        MARGIN,
        128,
        CONTENT,
        15,
        DEEP,
    )
    rows(
        [
            (
                "Club · contenidos",
                "Confirmar identidad, contactos, calendario, resultados, catálogo, derechos "
                "de fotos y marcas y qué datos se publican de la plantilla. Nombrar "
                "responsables de "
                "edición y revisión.",
            ),
            (
                "Club y asesoría",
                "Completar y validar los avisos de identidad, privacidad, cookies y accesibilidad. "
                "Revisar derechos de imagen, proveedores y conservación de datos antes de "
                "publicar.",
            ),
            (
                "Equipo técnico",
                "Probar con personal del club el flujo de publicación, revisar lectores de "
                "pantalla "
                "y móviles reales, y revisar rendimiento, calendario y enlaces desde el dominio "
                "definitivo.",
            ),
            (
                "Proveedor",
                "Configurar dominio, alojamiento, correo y acceso protegido al panel. Ensayar una "
                "restauración y acordar quién recibe alertas y atiende incidencias.",
            ),
            (
                "Servicios externos",
                "Confirmar enlaces y condiciones de Cluber e iSquad. La conexión automática con "
                "Instagram requiere autorización y una prueba con la cuenta del club. El "
                "calendario "
                "local se "
                "actualiza desde el panel y no es un marcador en directo.",
            ),
            (
                "Si se habilita venta",
                "Contratar y probar una pasarela de pago, definir devoluciones y entrega, "
                "verificar la "
                "condición de socio y acordar quién atiende pedidos. Separar esa decisión de la "
                "salida del catálogo.",
            ),
        ],
        197,
    )
    note(
        "Las capturas de las páginas 4 a 8 corresponden a la ejecución local de la web de entrega, "
        "con los materiales del proyecto. Los contenidos y precios visibles son de revisión.",
        706,
        66,
    )
    next_page()

    page(10, "08 Costes y mantenimiento", "Operar la web")
    paragraph(
        "Importes pendientes de oferta y decisión del club. La propuesta permite valorar el coste "
        "de una salida informativa y presupuestar la venta en línea por separado.",
        MARGIN,
        128,
        CONTENT,
        15,
        DEEP,
    )
    rows(
        [
            (
                "Dominio",
                "Comprobar si se conserva el dominio del club. Presupuestar renovación, gestión y "
                "traslado si corresponde. Mantener la titularidad y el acceso en el club.",
            ),
            (
                "Alojamiento y correo",
                "Pedir una oferta que incluya web, base de datos, espacio de imágenes, "
                "copias externas, recuperación, correo, monitorización y soporte. Revisar "
                "renovación e impuestos.",
            ),
            (
                "Licencias y pagos",
                "El panel de código abierto y la web actual no requieren complementos de pago. "
                "Presupuestar la pasarela, las comisiones y cada servicio externo que se contrate.",
            ),
            (
                "Tiempo del club",
                "Reservar un bloque breve antes de cada jornada para horarios y noticias y otro "
                "después para resultados. Al cambiar de temporada, revisar equipos, permisos y "
                "catálogo. "
                "La dedicación se medirá en una primera jornada piloto con las personas "
                "responsables.",
            ),
            (
                "Soporte técnico",
                "Acordar una revisión periódica de actualizaciones, accesos y copias, más el "
                "tiempo de atención de incidencias. Si se vende en línea, sumar preparación y "
                "atención de pedidos.",
            ),
        ],
        198,
    )
    note(
        "La decisión inicial es acordar quién mantiene la información y qué proveedor sostendrá la "
        "web. "
        "Con esos responsables y una oferta de alojamiento se puede calendarizar una prueba previa "
        "al lanzamiento.",
        696,
        71,
    )
    next_page()


if __name__ == "__main__":
    rectangle(0, 0, WIDTH, HEIGHT, DEEP)
    rectangle(MARGIN, 52, 36, 4, PEACH)
    label("COMERCIO ELECTRÓNICO  /  DOSIER DE PRESENTACIÓN", MARGIN, 68, 11, PEACH)
    paragraph("Balonmano Pozuelo<br/>de Calatrava", MARGIN, 105, CONTENT, 62, WHITE, "Oswald", 66)
    paragraph(
        "Una web para seguir al club, encontrar la próxima jornada y acercarse a la cantera.",
        MARGIN,
        267,
        427,
        20,
        WHITE,
    )
    image("inicio-ordenador", MARGIN, 358, CONTENT)
    label("Portada de la web actual · versión local", MARGIN, 670, 10, PEACH)
    rule(MARGIN, 729, CONTENT, "#805462")
    label("Grupo Maven · Propuesta para el club", MARGIN, 750, 14, WHITE)
    label("13 DE DICIEMBRE DE 2026", WIDTH - MARGIN - 127, 753, 9.5, PEACH)
    PDF.showPage()
    paginas_interiores()
    PDF.save()
