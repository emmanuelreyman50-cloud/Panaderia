"""Validación de imágenes JPG/JPEG y PNG antes de guardarlas."""

from __future__ import annotations

import struct

from app.errors import ValidationAppError

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_START = b"\xff\xd8\xff"


def _png_dimensions(data: bytes) -> tuple[int, int] | None:
    if len(data) < 33 or not data.startswith(PNG_SIGNATURE):
        return None
    if data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", data[16:24])
    if width <= 0 or height <= 0:
        return None
    if b"IEND" not in data[-32:]:
        return None
    return width, height


def _jpeg_dimensions(data: bytes) -> tuple[int, int] | None:
    if not data.startswith(JPEG_START) or not data.endswith(b"\xff\xd9"):
        return None
    index = 2
    length = len(data)
    while index + 3 < length:
        if data[index] != 0xFF:
            index += 1
            continue
        marker = data[index + 1]
        index += 2
        if marker in (0xD8, 0xD9):
            continue
        if index + 2 > length:
            return None
        segment_length = struct.unpack(">H", data[index : index + 2])[0]
        if segment_length < 2 or index + segment_length > length:
            return None
        if marker in {
            0xC0,
            0xC1,
            0xC2,
            0xC3,
            0xC5,
            0xC6,
            0xC7,
            0xC9,
            0xCA,
            0xCB,
            0xCD,
            0xCE,
            0xCF,
        }:
            if segment_length < 7:
                return None
            height, width = struct.unpack(">HH", data[index + 3 : index + 7])
            if width <= 0 or height <= 0:
                return None
            return width, height
        index += segment_length
    return None


def detect_image(data: bytes, *, max_bytes: int) -> tuple[str, str]:
    """Retorna (extensión, tipo MIME) o lanza un error de validación."""

    if not data:
        raise ValidationAppError("La imagen está vacía.")
    if len(data) > max_bytes:
        limit_mb = max_bytes // (1024 * 1024)
        raise ValidationAppError(
            f"La imagen supera el tamaño máximo permitido de {limit_mb} MB."
        )

    png = _png_dimensions(data)
    if png is not None:
        width, height = png
        if width > 12000 or height > 12000:
            raise ValidationAppError("Las dimensiones de la imagen son demasiado grandes.")
        return "png", "image/png"

    jpeg = _jpeg_dimensions(data)
    if jpeg is not None:
        width, height = jpeg
        if width > 12000 or height > 12000:
            raise ValidationAppError("Las dimensiones de la imagen son demasiado grandes.")
        return "jpg", "image/jpeg"

    raise ValidationAppError(
        "Formato de imagen no permitido. Usa únicamente archivos JPG, JPEG o PNG."
    )
