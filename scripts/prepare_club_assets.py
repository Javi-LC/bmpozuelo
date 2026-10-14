"""Curación del material facilitado. Ejecutar: uv run --with pymupdf==1.28.2 python ..."""

import hashlib
import io
import json
import re
from pathlib import Path

import pymupdf
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DEST = ROOT / "resources" / "club"
IMAGES = DEST / "images"
IMAGES.mkdir(parents=True, exist_ok=True)
manifest = {}


def raster(key, source):
    source = Path(source)
    target = IMAGES / f"{key}.webp"
    if source.suffix.lower() == ".svg":
        doc = pymupdf.open(source)
        page = doc[0]
        scale = min(800 / page.rect.width, 400 / page.rect.height)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=True)
        image = Image.open(io.BytesIO(pix.tobytes("png")))
    else:
        image = ImageOps.exif_transpose(Image.open(source))
    image.thumbnail((1000, 1400))
    image.save(target, "WEBP", quality=90)
    manifest[key] = {"file": f"images/{key}.webp", "source": str(source.relative_to(ROOT))}
    return key


guide_path = ASSETS / "Guia-de-la-Liga-Guerreras-Iberdrola-2026-2027.pdf"
guide = pymupdf.open(guide_path)
cover = guide.extract_image(35927)
cover_image = Image.open(io.BytesIO(cover["image"]))
cover_image.thumbnail((1000, 1400))
cover_image.save(IMAGES / "club-poster.webp", "WEBP", quality=92)
manifest["club-poster"] = {"file": "images/club-poster.webp", "source": "Guía RFEBM, página 76"}
# Extrae el escudo de la ilustración del club; no recrea ni modifica la marca.
crest = guide[76].get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=pymupdf.Rect(25, 38, 178, 154))
crest.save(IMAGES / "club-crest.png")
manifest["club-crest"] = {"file": "images/club-crest.png", "source": "Guía RFEBM, página 77"}

photos = next(ASSETS.glob("SOLISS_POZUELO*/SOLISS_POZUELO*"))
players = [
    (1, "Paula Quiles", "1-PAULA_QUILES.jpg", "Portería"),
    (2, "Violeta Triguero", "2-VIOLETA_TRIGUERO.jpg", ""),
    (3, "María Laguna", "3-MARIA_LAGUNA.jpg", ""),
    (4, "Daniela Vaucher", "4-DANIELA_VAUCHER.jpg", ""),
    (7, "Paula Moya", "7-PAULA_MOYA.jpg", ""),
    (9, "Martina Layus", "9-MARTINA_LAYUS.jpg", ""),
    (11, "Noelia Delfa", "11-NOELIA_DELFA.jpg", "Central"),
    (13, "Sol Azcune", "13-SOL_AZCUNE.jpg", "Pivote"),
    (16, "Elena Díaz", "16-ELENA_DIAZ.jpg", ""),
    (17, "Andrea Suárez", "17-ANDREA_SUAREZ.jpg", "Portería"),
    (18, "Lucía Chumillas", "18-LUCIA_CHUMILLAS.jpg", "Extremo"),
    (20, "María Montoro", "20-MARIA_MONTORO.jpg", ""),
    (22, "Davinia Sobrino", "22-DAVINIA_SOBRINO.jpg", ""),
    (23, "Martina Hoh", "23-MARTINA_HOH.jpg", "Lateral"),
    (25, "Antonia Sánchez “Mini”", "25-ANTONIA_SANCHEZ.jpg", ""),
    (26, "Lucía Dalle Crode", "26-LUCIA_DALLE_CRODE.jpg", "Extremo"),
    (94, "Sofía Ballada", "94-SOFIA_BALLADA.jpg", "Lateral"),
]
roster = [
    {"number": n, "name": name, "position": position, "image": raster(f"player-{n}", photos / file)}
    for n, name, file, position in players
]
# No se importan fichas de menores, fechas de nacimiento, medidas ni perfiles personales.
logos = next(ASSETS.glob("drive-download-*"))
sponsor_sources = [
    ("soliss", "Soliss", "soliss/soliss.svg"),
    ("ayuntamiento", "Ayuntamiento de Pozuelo de Calatrava", "AytoPozuelo.svg"),
    ("diputacion", "Diputación de Ciudad Real", "diputacion/nuevolodiputa-color.svg"),
    (
        "jccm",
        "Junta de Comunidades de Castilla-La Mancha",
        "jccm/logo_jccm/LOGO JCCM/LOGO JCCM.png",
    ),
    ("limobel", "Limobel", "limobel-logo.svg"),
    ("enermat", "Enermat Renovables", "EnermatV.svg"),
    ("fisiomar", "Fisiomar", "Fisiomar.svg"),
    ("croqueta", "Doña Croqueta", "DOÑA CROQUETA.png"),
    ("agritasa", "Hyundai Agritasa", "Hyundai_AgritasaR.svg"),
    ("calatrava", "Campo de Calatrava", "CALATRAVA/CalatravaSabor.png"),
    ("cardiorreal", "Cardiorreal", "Cardiorreal.svg"),
    ("nimon", "Nimon", "Nimon.svg"),
    ("pistachero", "El Pistachero", "ELPISTACHERO.svg"),
    ("soldaming", "Soldaming", "SoldamingSq.svg"),
    ("profuego", "Profuego", "Profuego/Profuego1.svg"),
    ("bodegas-lozano", "Bodegas Lozano", "BodegasLozanoN.svg"),
    ("rentacar", "Rentacar", "Rentacar.svg"),
    ("farmacia", "Farmacia Sánchez Ruiz", "FarmaciaSanchezRuiz.svg"),
    ("uclm", "Universidad de Castilla-La Mancha", "UCLM/Variante 2/LOGOMARCA_UCLM_2021.png"),
]
sponsors = [
    {"slug": key, "name": name, "image": raster(f"sponsor-{key}", logos / file)}
    for key, name, file in sponsor_sources
]
opponent_sources = {
    "Costa del Sol Málaga": "CostaDelSol.svg",
    "Lobas Alimerka Oviedo": "lobas_ovd.svg",
    "Super Amara Bera Bera": "BeraBeraW.svg",
    "Grafometal S. La Rioja": "SportingRioja.svg",
    "Elda Prestigio": "Elda.svg",
    "Balonmano Morvedre": "Morvedre.svg",
    "Rocasa Gran Canaria": "GranCanaria.svg",
    "Balonmano Elche": "Elche_CF_logo.svg",
    "Conservas O. Zendal Porriño": "PorriÑoW.svg",
    "Zonzamas Plus Car Lanzarote": "Zonzamas_Lanzarote.svg",
    "Atlético Guardés": "AtleticoGuardes.svg",
    "Replasa Beti-Onak": "BetiOnak.svg",
    "KH-7 Granollers": "Granollers.svg",
}
league_logos = next(ASSETS.glob("LGI-*/LGI"))
badges = {
    name: raster(f"opponent-{i}", league_logos / file)
    for i, (name, file) in enumerate(opponent_sources.items())
}
calendar_text = guide[76].get_text().split(">> CALENDARIO 2026/2027", 1)[1]
calendar = [
    {"round": int(n), "date": date, "home": venue == "L", "opponent": rival, "badge": badges[rival]}
    for n, date, venue, rival in re.findall(
        r"(\d+)\n(\d{2}/\d{2}/\d{2})\n\(([LV])\)\n([^\n]+)", calendar_text
    )
]
if len(calendar) != 26:
    raise ValueError("El calendario debe contener exactamente 26 jornadas verificadas.")
content = {
    "source": "Material facilitado el 14/10/2026; guía RFEBM 2026/27, páginas 76–80 y Extras.txt",
    "images": manifest,
    "roster": roster,
    "sponsors": sponsors,
    "calendar": calendar,
    "staff": [
        {"role": "Entrenador", "name": "Eusebio Angulo"},
        {"role": "Ayudante", "name": "Javier López"},
        {"role": "Entrenadora de porteras", "name": "Marijana Ašanin"},
        {"role": "Oficial", "name": "Eusebio Angulo Bocharán"},
        {"role": "Preparador físico", "name": "Santiago Muñoz"},
        {"role": "Delegado", "name": "Fabián Laguna"},
    ],
    "board": [],
}
for line in (ASSETS / "Extras.txt").read_text().splitlines():
    if "\t" in line:
        role, names = line.split("\t", 1)
        content["board"].extend({"role": role, "name": name.strip()} for name in names.split("·"))
for entry in manifest.values():
    entry["sha256"] = hashlib.sha256((DEST / entry["file"]).read_bytes()).hexdigest()
(DEST / "content.json").write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n")
documents = ROOT / "static" / "club" / "documents"
documents.mkdir(exist_ok=True)
(documents / "inscripcion-2026-2027.pdf").write_bytes(
    (ASSETS / "Inscripcion202627bueno.pdf").read_bytes()
)
print(f"Curados {len(manifest)} recursos, {len(roster)} fichas y {len(calendar)} jornadas.")
