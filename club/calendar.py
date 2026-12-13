"""Calendarios iCalendar (.ics) de los partidos publicados."""

from datetime import UTC, timedelta

from django.utils import timezone

MATCH_LENGTH = timedelta(hours=2)


def escape(value):
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace(";", r"\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def fold(line):
    """Parte las líneas en trozos de 75 octetos, como exige RFC 5545."""
    data = line.encode("utf-8")
    if len(data) <= 75:
        return line
    parts, current = [], b""
    for char in line:
        encoded = char.encode("utf-8")
        if len(current) + len(encoded) > (75 if not parts else 74):
            parts.append(current.decode("utf-8"))
            current = b""
        current += encoded
    parts.append(current.decode("utf-8"))
    return "\r\n ".join(parts)


def utc(moment):
    return moment.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def event_lines(match, request, host):
    url = request.build_absolute_uri(match.url) if match.url else ""
    lines = [
        "BEGIN:VEVENT",
        f"UID:partido-{match.pk}@{host}",
        f"DTSTAMP:{utc(match.last_published_at or timezone.now())}",
    ]
    if match.time_confirmed:
        lines += [f"DTSTART:{utc(match.starts_at)}", f"DTEND:{utc(match.starts_at + MATCH_LENGTH)}"]
    else:
        day = timezone.localtime(match.starts_at).date()
        lines += [
            f"DTSTART;VALUE=DATE:{day:%Y%m%d}",
            f"DTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}",
        ]
    details = [match.competition]
    if match.round_number:
        details.append(f"Jornada {match.round_number}")
    if not match.time_confirmed:
        details.append("Horario por confirmar")
    if url:
        details.append(url)
    status = "CANCELLED" if match.status == match.Status.CANCELLED else "CONFIRMED"
    lines += [
        f"SUMMARY:{escape(match.title)}",
        f"LOCATION:{escape(match.venue)}",
        f"DESCRIPTION:{escape(' · '.join(part for part in details if part))}",
        f"STATUS:{status}",
    ]
    if url:
        lines.append(f"URL:{url}")
    lines.append("END:VEVENT")
    return lines


def build_calendar(matches, request, name):
    host = request.get_host().split(":")[0]
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//BM Pozuelo de Calatrava//Calendario//ES",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{escape(name)}",
        "X-WR-TIMEZONE:Europe/Madrid",
        "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
    ]
    for match in matches:
        lines += event_lines(match, request, host)
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(line) for line in lines) + "\r\n"
