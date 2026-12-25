"""
عکس‌های فرستاده‌شده — what a picture may cost the server, and which way up it lands.

Two doors take one: the photo on a profile, open to every visitor who signed
up, and the photos of a listing entered by hand.
"""
import asyncio
import io
import os
import sys
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, UploadFile
from PIL import Image
from starlette.datastructures import Headers

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.api.routes import crm, users  # noqa: E402
from app.config import get_settings  # noqa: E402


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "images_path", str(tmp_path))
    return tmp_path


def _file(im, fmt="JPEG", **how):
    data = io.BytesIO()
    im.save(data, fmt, **how)
    data.seek(0)
    return UploadFile(data, filename="photo", headers=Headers({"content-type": f"image/{fmt.lower()}"}))


def profile(file):
    async def commit():
        pass
    me = SimpleNamespace(username="sara", avatar_token=None, avatar_url="")
    return asyncio.run(users.upload_my_avatar(file, current_user=me, db=SimpleNamespace(commit=commit)))


def listing(file):
    return asyncio.run(crm.upload_lead_image(file))


@pytest.mark.parametrize("upload", [profile, listing])
def test_a_small_file_that_unpacks_to_a_gigabyte_is_turned_away(upload, folder, monkeypatch):
    """The size stands in the header, so this costs nothing to refuse. The
    scraper has always done it, with the same ceiling."""
    monkeypatch.setattr(get_settings(), "max_image_pixels", 10_000)
    upload(_file(Image.new("L", (100, 100)), "PNG"))
    with pytest.raises(HTTPException) as refused:
        upload(_file(Image.new("L", (101, 100)), "PNG"))
    assert refused.value.status_code == 413
    assert len(list(folder.rglob("*.jpg"))) == 1


@pytest.mark.parametrize("upload", [profile, listing])
def test_a_photo_taken_upright_stays_upright(upload, folder):
    """A phone stores what the sensor saw, and beside it which way it was held.
    The new file has no such note, so the picture itself has to be turned."""
    photo = Image.new("RGB", (120, 60), "blue")
    photo.paste("red", (0, 0, 60, 60))
    held = Image.Exif()
    held[0x0112] = 6                       # the left edge belongs on top
    upload(_file(photo, exif=held))
    [saved] = folder.rglob("*.jpg")
    with Image.open(saved) as im:
        assert im.height >= im.width
        top, bottom = im.getpixel((im.width // 2, im.height // 8)), im.getpixel((im.width // 2, im.height * 7 // 8))
    assert top[0] > 200 > top[2] and bottom[2] > 200 > bottom[0]


@pytest.mark.parametrize("upload", [profile, listing])
def test_a_file_that_is_no_picture_is_refused(upload, folder):
    page = UploadFile(io.BytesIO(b"<html>"), filename="a.png", headers=Headers({"content-type": "image/png"}))
    with pytest.raises(HTTPException) as refused:
        upload(page)
    assert refused.value.status_code == 400
