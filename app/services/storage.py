"""Scanned papers: accept one PDF or several images (merged into one PDF), store privately."""
import uuid
from pathlib import Path

from flask import current_app
from PIL import Image, UnidentifiedImageError

from ..errors import ApiError

IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}


def _dir():
    path = Path(current_app.config["UPLOAD_DIR"]).resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_scan(files):
    """Return (storage_name, size_bytes). Raises ApiError for invalid input."""
    if not files:
        raise ApiError(400, "no_files", "No files uploaded")
    name = f"{uuid.uuid4().hex}.pdf"
    dest = _dir() / name
    head = files[0].stream.read(5)
    files[0].stream.seek(0)
    if len(files) == 1 and head == b"%PDF-":
        files[0].save(dest)
    else:
        pages = []
        for f in files:
            try:
                img = Image.open(f.stream)
                if img.format not in IMAGE_FORMATS:
                    raise UnidentifiedImageError
                pages.append(img.convert("RGB"))
            except (UnidentifiedImageError, OSError):
                raise ApiError(415, "unsupported_file", "Upload one PDF or JPG/PNG/WEBP images")
        pages[0].save(dest, "PDF", save_all=True, append_images=pages[1:], resolution=150.0)
    return name, dest.stat().st_size


def scan_path(name):
    return _dir() / name


def delete_scan(name):
    if name:
        scan_path(name).unlink(missing_ok=True)
