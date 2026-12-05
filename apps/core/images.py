"""Kubadilisha picha zinazopakiwa kuwa WebP nyepesi (kubwa na ndogo)."""

from io import BytesIO
from pathlib import PurePosixPath

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

LARGE_WIDTH = 1600
SMALL_WIDTH = 720


def _to_webp(image: Image.Image, max_width: int, quality: int, max_ratio: float) -> bytes:
    img = image.copy()
    if img.height > img.width * max_ratio:
        # Picha ndefu sana (wima): kata katikati. Kadi zinaonyesha mstatili tu, hivyo bytes za ziada ni hasara.
        keep = int(img.width * max_ratio)
        top = (img.height - keep) // 2
        img = img.crop((0, top, img.width, top + keep))
    if img.width > max_width:
        img.thumbnail((max_width, max_width * 4), Image.Resampling.LANCZOS)
    buffer = BytesIO()
    img.save(buffer, "WEBP", quality=quality, method=6)
    return buffer.getvalue()


def _crop_to(image: Image.Image, aspect: tuple[int, int]) -> Image.Image:
    """Kata katikati ili upana:urefu = aspect (mfano 4:5 kwa kadi za wima)."""
    w, h = image.size
    target = aspect[0] / aspect[1]
    if w / h > target:  # pana mno: kata pembeni
        keep = round(h * target)
        left = (w - keep) // 2
        return image.crop((left, 0, left + keep, h))
    keep = round(w / target)  # ndefu mno: kata juu na chini
    top = (h - keep) // 2
    return image.crop((0, top, w, top + keep))


def optimize_image_fields(instance, field: str, small_field: str | None = None,
                          small_aspect: tuple[int, int] = (4, 5)) -> None:
    """
    Ikiwa picha mpya imepakiwa kwenye `field`, ibadilishe kuwa WebP (upana max 1600, mlalo)
    na utengeneze toleo dogo la wima (720, `small_aspect`) kwenye `small_field`, kwa kadi na
    hero ya simu. Inaitwa kabla ya save().
    """
    file = getattr(instance, field)
    if not file or getattr(file, "_committed", True):
        return  # hakuna picha mpya

    with Image.open(file) as raw:
        raw = ImageOps.exif_transpose(raw)
        image = raw.convert("RGBA" if raw.mode in ("RGBA", "LA", "P") else "RGB")

    stem = PurePosixPath(file.name).stem[:60] or "image"
    large = _to_webp(image, LARGE_WIDTH, 74, max_ratio=1.5)
    getattr(instance, field).save(f"{stem}.webp", ContentFile(large), save=False)
    if small_field:
        small = _to_webp(_crop_to(image, small_aspect), SMALL_WIDTH, 70, max_ratio=2.0)
        getattr(instance, small_field).save(f"{stem}-sm.webp", ContentFile(small), save=False)
