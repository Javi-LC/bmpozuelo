"""Compone la edición de pista con un balón renderizado en 3D y fondos vectoriales."""

from balon_pista import render_ball
from generar_dosier import (
    CONTENT,
    DEEP,
    HEIGHT,
    HERE,
    INK,
    MARGIN,
    WIDTH,
    WINE,
    paginas_interiores,
)
from reportlab import rl_config
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

NIGHT = "#110B1D"
PLUM = "#371129"
PINK = "#F25388"
GLOW = "#FF857B"
ORANGE = "#FFC285"
WHITE = "#FFFCF8"
PARCHMENT = "#FFF9F3"
PALE = "#F2DDEB"
MUTED = "#594452"
ACCENT = "#9C214D"

rl_config.useA85 = False
pdf = Canvas(
    str(HERE / "dosier-balonmano-pozuelo-pista.pdf"), pagesize=(WIDTH, HEIGHT), invariant=True
)
pdf.setTitle("Balonmano Pozuelo de Calatrava · Edición de pista")
pdf.setAuthor("Grupo Maven · Comercio Electrónico")
pdf.setSubject("Dosier para el club · Variante editorial")
pdf.setCreator("Grupo Maven · Dosier de Balonmano Pozuelo")


def fill_rect(x, top, width, height, color, radius=0):
    pdf.setFillColor(HexColor(color))
    pdf.roundRect(x, HEIGHT - top - height, width, height, radius, stroke=0, fill=1)


def gradient(x, top, width, height, colors, radius=0, diagonal=True):
    bottom = HEIGHT - top - height
    pdf.saveState()
    clip = pdf.beginPath()
    clip.roundRect(x, bottom, width, height, radius)
    pdf.clipPath(clip, stroke=0, fill=0)
    pdf.linearGradient(
        x,
        bottom + height if diagonal else bottom,
        x + width,
        bottom,
        [HexColor(color) for color in colors],
    )
    pdf.restoreState()


def line(x, top, width, color, thickness=0.6):
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(thickness)
    pdf.line(x, HEIGHT - top, x + width, HEIGHT - top)


def label(value, x, top, size=9, color=ACCENT, font="BarlowBold"):
    colors = {WINE: ACCENT, DEEP: NIGHT}
    pdf.setFillColor(HexColor(colors.get(color, color)))
    pdf.setFont(font, size)
    pdf.drawString(x, HEIGHT - top - size, value)


def paragraph(value, x, top, width, size=12, color=INK, font="Barlow", leading=None):
    colors = {INK: NIGHT, WINE: ACCENT, DEEP: NIGHT}
    style = ParagraphStyle(
        "Pista",
        fontName=font,
        fontSize=size,
        leading=leading or size * 1.33,
        textColor=HexColor(colors.get(color, color)),
    )
    box = Paragraph(value, style)
    _, height = box.wrap(width, HEIGHT)
    if top + height > HEIGHT - 32:
        raise ValueError(f"Texto fuera del área de página: {value[:65]}")
    box.drawOn(pdf, x, HEIGHT - top - height)
    return top + height


def court(x, top, scale, angle, opacity):
    pdf.saveState()
    pdf.translate(x, HEIGHT - top)
    pdf.rotate(angle)
    pdf.scale(scale, scale)
    pdf.setLineWidth(1.35)
    pdf.setStrokeColor(HexColor(ORANGE))
    pdf.setStrokeAlpha(opacity)
    pdf.roundRect(-265, -130, 530, 260, 12, stroke=1, fill=0)
    pdf.line(0, -130, 0, 130)
    pdf.circle(0, 0, 31, stroke=1, fill=0)
    pdf.arc(-343, -80, -185, 80, -90, 180)
    pdf.arc(185, -80, 343, 80, 90, 180)
    pdf.setDash(4, 5)
    pdf.arc(-374, -110, -155, 110, -90, 180)
    pdf.arc(155, -110, 374, 110, 90, 180)
    pdf.restoreState()


def ball(x, top, radius):
    pdf.drawImage(
        ImageReader(render_ball()),
        x - radius,
        HEIGHT - top - radius,
        2 * radius,
        2 * radius,
        mask="auto",
    )


def screen(key, x, top, width, *, angle=0, phone=False):
    source = ImageReader(str(HERE / "capturas" / f"{key}.jpg"))
    image_width, image_height = source.getSize()
    height = width * image_height / image_width
    border = 5 if phone else 6
    radius = 11 if phone else 9
    pdf.saveState()
    pdf.translate(x, HEIGHT - top)
    pdf.rotate(angle)
    for spread, opacity in ((13, 0.1), (8, 0.16), (4, 0.28)):
        pdf.setFillColor(HexColor("#05040B"))
        pdf.setFillAlpha(opacity)
        pdf.roundRect(
            -border - spread / 2 + 3,
            -height - border - spread - 3,
            width + 2 * border + spread,
            height + 2 * border + spread,
            radius + spread / 2,
            stroke=0,
            fill=1,
        )
    pdf.setFillAlpha(1)
    pdf.setFillColor(HexColor("#5C354F"))
    pdf.roundRect(
        -border + 3,
        -height - border - 4,
        width + 2 * border,
        height + 2 * border,
        radius,
        stroke=0,
        fill=1,
    )
    pdf.setFillColor(HexColor("#211629"))
    pdf.setStrokeColor(HexColor("#9B5577"))
    pdf.setLineWidth(0.7)
    pdf.roundRect(
        -border, -height - border, width + 2 * border, height + 2 * border, radius, stroke=1, fill=1
    )
    pdf.drawImage(source, 0, -height, width, height)
    pdf.restoreState()
    return height


def cover():
    gradient(0, 0, WIDTH, HEIGHT, (NIGHT, PLUM, "#6A2246", NIGHT))
    court(455, 446, 1.64, -25, 0.22)
    gradient(MARGIN, 53, 53, 5, (PINK, ORANGE), radius=2, diagonal=False)
    label("COMERCIO ELECTRÓNICO  /  DOSIER DE PRESENTACIÓN", MARGIN, 73, 11, ORANGE)
    label("BALONMANO", MARGIN - 3, 93, 93, WHITE, "Oswald")
    label("POZUELO", MARGIN - 3, 200, 104, GLOW, "Oswald")
    label("DE CALATRAVA", MARGIN + 1, 332, 24, WHITE, "Oswald")
    paragraph(
        "Una web para seguir al club, encontrar la próxima jornada y acercarse a la cantera.",
        MARGIN,
        382,
        313,
        17,
        PALE,
    )
    ball(475, 430, 111)
    screen("inicio-ordenador", 43, 489, 404, angle=2.7)
    screen("inicio-movil", 437, 524, 108, angle=-5, phone=True)
    line(MARGIN, 764, CONTENT, "#9B5577")
    label("Grupo Maven · Propuesta para el club", MARGIN, 780, 11, WHITE)
    label("13 DE DICIEMBRE DE 2026", WIDTH - MARGIN - 111, 782, 8.5, ORANGE)
    pdf.showPage()


def page(number, section, title):
    gallery = 4 <= number <= 8
    if gallery:
        gradient(0, 0, WIDTH, HEIGHT, (NIGHT, PLUM, "#210E27", NIGHT))
        court(437, 427, 1.36, -28, 0.12)
    else:
        gradient(0, 0, WIDTH, HEIGHT, ("#FFFDF9", PARCHMENT, "#F6DFE8"))
    gradient(0, 0, WIDTH, 104, (NIGHT, "#40142D", "#78203E"))
    court(WIDTH - 43, 52, 0.7, -24, 0.23)
    gradient(0, 103, WIDTH, 2, (PINK, ORANGE, "#832347"), diagonal=False)
    label(section.upper(), MARGIN, 22, 10, ORANGE)
    label(title, MARGIN, 37, 36, WHITE, "Oswald")
    line(MARGIN, 798, CONTENT, "#76516D" if gallery else "#D4AEC1")
    label(
        "BALONMANO POZUELO DE CALATRAVA  /  PROPUESTA WEB",
        MARGIN,
        808,
        8,
        PALE if gallery else MUTED,
    )
    label(f"{number:02d} / 10", WIDTH - MARGIN - 33, 806, 10, ORANGE if gallery else ACCENT)


def section(title, text, top, width=CONTENT, x=MARGIN):
    gradient(x, top + 3, 3, 18, (PINK, "#FFAC77"), radius=1)
    end = paragraph(title, x + 12, top, width - 12, 16, ACCENT, "BarlowBold", 19)
    return paragraph(text, x + 12, end + 5, width - 12)


def rows(entries, top):
    for heading, body in entries:
        fill_rect(MARGIN, top + 6, 132, 32, "#F1DDE6", radius=7)
        paragraph(heading, MARGIN + 10, top + 13, 115, 11.6, ACCENT, "BarlowBold")
        line(MARGIN + 151, top, CONTENT - 151, "#D7AFC3")
        end = paragraph(body, MARGIN + 151, top + 12, CONTENT - 151, leading=14.7)
        top = end + 13
    return top


def note(text, top, height):
    fill_rect(MARGIN + 3, top + 4, CONTENT, height, "#E4C0D4", radius=12)
    gradient(MARGIN, top, CONTENT, height, ("#351529", "#772348", "#953054"), radius=12)
    end = paragraph(text, MARGIN + 15, top + 12, CONTENT - 30, 11.5, WHITE)
    if end > top + height - 8:
        raise ValueError("La nota supera el espacio reservado")


def pair(key, title, desktop, mobile, top):
    gradient(MARGIN - 8, top + 34, CONTENT + 16, 285, ("#29182F", "#2C132D", "#191123"), radius=15)
    label(title, MARGIN, top - 1, 22, WHITE, "Oswald")
    desk_width, mobile_width = 346, 108
    mobile_x = WIDTH - MARGIN - mobile_width - 4
    label("ORDENADOR", MARGIN + 3, top + 42, 8, ORANGE)
    label("MÓVIL", mobile_x, top + 42, 8, ORANGE)
    desk_height = screen(f"{key}-ordenador", MARGIN + 3, top + 59, desk_width)
    phone_height = screen(f"{key}-movil", mobile_x, top + 59, mobile_width, phone=True)
    end_desktop = paragraph(
        desktop, MARGIN + 3, top + 70 + desk_height, desk_width, 10, PALE, leading=11.6
    )
    end_mobile = paragraph(
        mobile, mobile_x, top + 70 + phone_height, mobile_width, 10, PALE, leading=11.6
    )
    if max(end_desktop, end_mobile) > top + 316:
        raise ValueError(f"Pie demasiado largo: {key}")


if __name__ == "__main__":
    cover()
    paginas_interiores(
        page=page,
        section=section,
        label=label,
        rows=rows,
        note=note,
        pair=pair,
        paragraph=paragraph,
        next_page=pdf.showPage,
    )
    pdf.save()
