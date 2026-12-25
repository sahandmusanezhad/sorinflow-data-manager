"""
عکس‌های فرستاده‌شده — one way in for every picture a person uploads.
"""
import io

from fastapi import HTTPException
from PIL import Image, ImageOps

from app.config import get_settings


def open_picture(raw: bytes) -> Image.Image:
    """The picture in RGB and the right way up, or the 4xx that says what is wrong.

    The size stands in the header, and a file of a few hundred KB can unpack to
    more than a gigabyte. So one over the scraper's ceiling is turned away before
    any of it is unpacked.

    A phone stores what the sensor saw and writes beside it which way it was
    held. The caller saves a new file without that note, so the turn is made here.
    """
    try:
        im = Image.open(io.BytesIO(raw))
        if im.width * im.height > get_settings().max_image_pixels:
            raise Image.DecompressionBombError
        return ImageOps.exif_transpose(im).convert("RGB")
    except Image.DecompressionBombError:
        raise HTTPException(413, "ابعاد تصویر خیلی بزرگ است")
    except Exception:
        raise HTTPException(400, "فایل تصویر معتبر نیست (JPG یا PNG بفرستید)")
