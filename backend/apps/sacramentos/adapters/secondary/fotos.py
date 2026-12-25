"""Fotos de capillas: validación y reducción con Pillow, y consulta de las activas sin cargar los bytes."""
from io import BytesIO

from django.db.models import Prefetch
from PIL import Image, ImageOps

from apps.sacramentos.models import CapillaFotoModel

MAX_FOTOS = 10
MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELES = 50_000_000  # una foto de celular de 48 MP pasa; una imagen trampa no agota la memoria
LADO_MAYOR = 1920


class FotoInvalida(Exception):
    pass


def preparar_foto(archivo) -> bytes:
    """
    JPEG de hasta 1920 px. Solo acepta imágenes de verdad (mira el contenido, no el nombre del archivo) y al
    volver a codificarla descarta los metadatos, como la ubicación GPS del celular.
    """
    if archivo.size > MAX_BYTES:
        raise FotoInvalida('La imagen pesa más de 10 MB.')
    try:
        img = Image.open(archivo, formats=['JPEG', 'PNG', 'WEBP'])
        if img.width * img.height > MAX_PIXELES:
            raise FotoInvalida('La imagen es demasiado grande.')
        img = ImageOps.exif_transpose(img)
        img.thumbnail((LADO_MAYOR, LADO_MAYOR))
        # Imagen nueva sin metadatos; lo transparente queda sobre blanco
        rgba = img.convert('RGBA')
        limpia = Image.new('RGB', rgba.size, 'white')
        limpia.paste(rgba, mask=rgba.getchannel('A'))
        salida = BytesIO()
        limpia.save(salida, 'JPEG', quality=82, optimize=True, progressive=True)
    except FotoInvalida:
        raise
    except Exception as exc:  # Pillow lanza tipos distintos según cómo esté dañado el archivo
        raise FotoInvalida('El archivo no es una imagen JPG, PNG o WEBP válida.') from exc
    return salida.getvalue()


def _activas():
    return CapillaFotoModel.objects.filter(estado='ACTIVA').only('id', 'capilla_id').order_by('created_at')


def precargar_fotos():
    """Prefetch para listados de capillas: solo los ids, nunca las imágenes."""
    return Prefetch('fotos', queryset=_activas(), to_attr='fotos_activas')


def ids_fotos(capilla) -> list[str]:
    fotos = getattr(capilla, 'fotos_activas', None)
    return [str(f.id) for f in (_activas().filter(capilla=capilla) if fotos is None else fotos)]
