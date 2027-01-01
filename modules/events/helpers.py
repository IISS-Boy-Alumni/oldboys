import os
import re
import uuid

from flask import current_app
from sqlalchemy.exc import OperationalError
from werkzeug.utils import secure_filename

from init import db
from modules.events.models import Event

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
UPLOAD_SUBDIR = "uploads/events"


def slugify(value):
    return re.sub(r"[^a-z0-9]+", "-", (value or "").lower()).strip("-") or "event"


def unique_slug(title, exclude_id=None):
    base = slugify(title)
    slug = base
    counter = 2
    with db.session.no_autoflush:
        while Event.query.filter(Event.slug == slug, Event.id != exclude_id).first():
            slug = f"{base}-{counter}"
            counter += 1
    return slug


def _uploads_dir():
    path = os.path.join(current_app.config["STATIC"], *UPLOAD_SUBDIR.split("/"))
    os.makedirs(path, exist_ok=True)
    return path


def validate_image_file(file_storage):
    if file_storage is None or not file_storage.filename:
        return True
    ext = file_storage.filename.rsplit(".", 1)[-1].lower() if "." in file_storage.filename else ""
    return ext in ALLOWED_IMAGE_EXTENSIONS


def save_event_image(file_storage):
    """Save an uploaded image and return its public /static/... URL."""
    if file_storage is None or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Unsupported image type. Use png, jpg, jpeg, gif or webp.")
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    file_storage.save(os.path.join(_uploads_dir(), stored_name))
    return f"/static/{UPLOAD_SUBDIR}/{stored_name}"


def delete_event_image(url):
    """Delete an uploaded event image if it lives in our uploads folder."""
    if not url:
        return
    prefix = f"/static/{UPLOAD_SUBDIR}/"
    if not url.startswith(prefix):
        return
    filename = os.path.basename(url)
    path = os.path.join(_uploads_dir(), filename)
    if os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            pass


def get_events():
    try:
        return Event.query.order_by(Event.event_date.asc(), Event.id.asc()).all()
    except OperationalError:
        db.session.rollback()
        return []


def get_event_by_slug(slug):
    try:
        return Event.query.filter_by(slug=slug).first()
    except OperationalError:
        db.session.rollback()
        return None
