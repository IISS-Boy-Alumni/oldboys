from datetime import date

from flask import abort
from flask import flash
from flask import redirect
from flask import render_template
from flask import request
from flask import url_for
from flask_login import login_required
from shopyo.api.module import ModuleHelp
from shopyo_appadmin.admin import admin_required

from init import db
from modules.events.helpers import delete_event_image
from modules.events.helpers import get_event_by_slug
from modules.events.helpers import get_events
from modules.events.helpers import save_event_image
from modules.events.helpers import unique_slug
from modules.events.helpers import validate_image_file
from modules.events.models import Event
from modules.events.models import EventSection
from modules.events.models import EventThought

mhelp = ModuleHelp(__file__, __name__)
events_blueprint = mhelp.blueprint
events_blueprint.name = "oldboys_events"

IMAGE_ERROR = "Unsupported image type. Use png, jpg, jpeg, gif or webp."


def _parse_date(value):
    try:
        return date.fromisoformat((value or "").strip())
    except ValueError:
        return None


def _upload_error(files):
    for file_storage in files:
        if not validate_image_file(file_storage):
            return IMAGE_ERROR
    return None


def _has_upload(file_storage):
    return file_storage is not None and bool(file_storage.filename)


def _save_sections(event, form):
    section_ids = form.getlist("section_id")
    positions = form.getlist("section_position")
    texts = form.getlist("section_text")
    files = request.files.getlist("section_image_file")
    deletes = set(form.getlist("section_delete"))

    max_position = max([s.position or 0 for s in event.sections] or [0])
    for index in range(len(section_ids)):
        section_id = (section_ids[index] or "").strip()
        text = (texts[index] if index < len(texts) else "").strip()
        position = positions[index] if index < len(positions) else ""
        upload = files[index] if index < len(files) else None
        try:
            position = int(position)
        except (TypeError, ValueError):
            position = index

        if section_id and section_id.isdigit():
            section = EventSection.query.filter_by(id=int(section_id), event_id=event.id).first()
            if section is None:
                continue
            if str(index) in deletes:
                delete_event_image(section.image_url)
                db.session.delete(section)
                continue
            if _has_upload(upload):
                new_url = save_event_image(upload)
                delete_event_image(section.image_url)
                section.image_url = new_url
            section.text = text
            section.position = position
        else:
            image_url = save_event_image(upload) if _has_upload(upload) else ""
            if image_url or text:
                max_position += 1
                db.session.add(EventSection(
                    event_id=event.id,
                    image_url=image_url,
                    text=text,
                    position=position or max_position,
                ))


@events_blueprint.route("/")
def index():
    events = get_events()
    context = mhelp.context()
    context.update({"events": events})
    return render_template("{}/index.html".format(mhelp.info["module_name"]), **context)


@events_blueprint.route("/dashboard")
@login_required
@admin_required
def dashboard():
    events = Event.query.order_by(Event.event_date.desc(), Event.id.desc()).all()
    context = mhelp.context()
    context.update({"events": events})
    return render_template("events/dashboard.html", **context)


@events_blueprint.route("/dashboard/new", methods=["GET", "POST"])
@login_required
@admin_required
def dashboard_new():
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        event_date = _parse_date(request.form.get("event_date"))
        thumb_file = request.files.get("thumbnail_file")
        upload_error = _upload_error([thumb_file, *request.files.getlist("section_image_file")])

        if not title or not event_date:
            flash("Title and date are required.", "danger")
            return render_template(
                "events/dashboard_form.html",
                event=None,
                sections=[],
                form_data=request.form,
            )
        if upload_error:
            flash(upload_error, "danger")
            return render_template(
                "events/dashboard_form.html",
                event=None,
                sections=[],
                form_data=request.form,
            )

        event = Event(
            title=title,
            slug=unique_slug(title),
            event_date=event_date,
            thumbnail=save_event_image(thumb_file) if _has_upload(thumb_file) else "",
            short_description=(request.form.get("short_description") or "").strip(),
        )
        db.session.add(event)
        db.session.flush()
        _save_sections(event, request.form)
        db.session.commit()
        flash("Event created.", "success")
        return redirect(url_for("oldboys_events.dashboard"))

    return render_template("events/dashboard_form.html", event=None, sections=[])


@events_blueprint.route("/dashboard/<int:event_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def dashboard_edit(event_id):
    event = Event.query.get_or_404(event_id)
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        event_date = _parse_date(request.form.get("event_date"))
        thumb_file = request.files.get("thumbnail_file")
        upload_error = _upload_error([thumb_file, *request.files.getlist("section_image_file")])

        if not title or not event_date:
            flash("Title and date are required.", "danger")
        elif upload_error:
            flash(upload_error, "danger")
        else:
            event.title = title
            event.event_date = event_date
            if _has_upload(thumb_file):
                new_thumb = save_event_image(thumb_file)
                delete_event_image(event.thumbnail)
                event.thumbnail = new_thumb
            event.short_description = (request.form.get("short_description") or "").strip()
            _save_sections(event, request.form)
            db.session.commit()
            flash("Event updated.", "success")
            return redirect(url_for("oldboys_events.dashboard"))

    sections = sorted(event.sections, key=lambda s: (s.position or 0, s.id))
    return render_template(
        "events/dashboard_form.html",
        event=event,
        sections=sections,
    )


@events_blueprint.route("/dashboard/<int:event_id>/delete", methods=["POST"])
@login_required
@admin_required
def dashboard_delete(event_id):
    event = Event.query.get_or_404(event_id)
    for section in event.sections:
        delete_event_image(section.image_url)
    delete_event_image(event.thumbnail)
    event.delete()
    flash("Event deleted.", "success")
    return redirect(url_for("oldboys_events.dashboard"))


@events_blueprint.route("/dashboard/<int:event_id>/thoughts")
@login_required
@admin_required
def dashboard_thoughts(event_id):
    event = Event.query.get_or_404(event_id)
    context = mhelp.context()
    context.update({
        "event": event,
        "thoughts": event.thoughts,
    })
    return render_template("events/thoughts.html", **context)


@events_blueprint.route("/dashboard/thought/<int:thought_id>/delete", methods=["POST"])
@login_required
@admin_required
def dashboard_delete_thought(thought_id):
    thought = EventThought.query.get_or_404(thought_id)
    event_id = thought.event_id
    thought.delete()
    flash("Thought deleted.", "success")
    return redirect(url_for("oldboys_events.dashboard_thoughts", event_id=event_id))


@events_blueprint.route("/<slug>")
def detail(slug):
    event = get_event_by_slug(slug) or abort(404)
    sections = sorted(event.sections, key=lambda s: (s.position or 0, s.id))
    thoughts = event.thoughts
    context = mhelp.context()
    context.update({
        "event": event,
        "sections": sections,
        "thoughts": thoughts,
    })
    return render_template("{}/detail.html".format(mhelp.info["module_name"]), **context)


@events_blueprint.route("/<slug>/thoughts", methods=["POST"])
def add_thought(slug):
    event = get_event_by_slug(slug) or abort(404)
    student_name = (request.form.get("student_name") or "").strip()
    thought = (request.form.get("thought") or "").strip()

    if not student_name or not thought:
        flash("Please enter your name and your thought.", "danger")
        return redirect(url_for("oldboys_events.detail", slug=slug))

    db.session.add(EventThought(
        event_id=event.id,
        student_name=student_name[:128],
        thought=thought,
    ))
    db.session.commit()
    flash("Thank you for sharing your thought!", "success")
    return redirect(url_for("oldboys_events.detail", slug=slug))
