from django.db import connection
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_safe

from .models import PublicRendition


@require_safe
def readiness(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


@require_safe
def public_image(request, file_path):
    # Nunca sirve originales, documentos ni rutas de disco arbitrarias.
    rendition = get_object_or_404(
        PublicRendition, file=f"images/{file_path}", image__approved_for_publication=True
    )
    try:
        response = FileResponse(rendition.file.open("rb"))
    except FileNotFoundError as exc:
        raise Http404 from exc
    # La revocación debe ser efectiva en nuevas peticiones: nada de caché pública persistente.
    response["Cache-Control"] = "no-store"
    return response
