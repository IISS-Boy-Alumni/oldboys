import datetime
import re

from flask import url_for

from modules.events.models import Event
from modules.events.models import EventSection
from modules.events.models import EventThought
from shopyo_settings.models import Settings


def _csrf(client, path):
    html = client.get(path).data.decode()
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    return match.group(1) if match else ""


def _set_oldboys_theme(db_session):
    if not Settings.query.filter_by(setting="ACTIVE_FRONT_THEME").first():
        db_session.add(Settings(setting="ACTIVE_FRONT_THEME", value="oldboys"))
        db_session.commit()


def test_event_admin_requires_admin(test_client, login_non_admin_user):
    response = test_client.get("/admin/event/", follow_redirects=False)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_event_lifecycle(test_client, login_admin_user, db_session):
    _set_oldboys_theme(db_session)
    csrf = _csrf(test_client, "/admin/event/new/")

    response = test_client.post(
        "/admin/event/new/",
        data={
            "csrf_token": csrf,
            "title": "Annual Sports Day",
            "event_date": "2026-05-10",
            "thumbnail": "/static/iiss_logo.svg",
            "short_description": "A day of friendly competition.",
            "sections-0-position": "1",
            "sections-0-image_url": "/static/iiss_logo.svg",
            "sections-0-text": "Opening ceremony and races.",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200

    event = Event.query.filter_by(slug="annual-sports-day").first()
    assert event is not None
    assert event.event_date == datetime.date(2026, 5, 10)
    assert event.thumbnail == "/static/iiss_logo.svg"
    assert event.short_description == "A day of friendly competition."
    assert EventSection.query.filter_by(event_id=event.id).count() == 1

    front = test_client.get("/")
    assert front.status_code == 200
    assert b"Event" in front.data and b"Timeline" in front.data
    assert b"overflow-x-auto" in front.data
    assert b"Annual Sports Day" in front.data
    assert b"10 May 2026" in front.data
    assert b"A day of friendly competition." in front.data
    assert b"/static/iiss_logo.svg" in front.data
    assert f"/events/{event.slug}".encode() in front.data

    # Admin edits the four card fields
    edit_csrf = _csrf(test_client, f"/admin/event/edit/?id={event.id}")
    response = test_client.post(
        f"/admin/event/edit/?id={event.id}",
        data={
            "csrf_token": edit_csrf,
            "title": "Sports Day 2026",
            "event_date": "2026-06-12",
            "thumbnail": "/static/other.svg",
            "short_description": "Updated description.",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    db_session.refresh(event)
    assert event.title == "Sports Day 2026"
    assert event.event_date == datetime.date(2026, 6, 12)
    assert event.thumbnail == "/static/other.svg"
    assert event.short_description == "Updated description."

    front = test_client.get("/")
    assert b"Sports Day 2026" in front.data
    assert b"12 June 2026" in front.data
    assert b"Updated description." in front.data

    # Event detail page and student thoughts
    detail = test_client.get(url_for("oldboys_events.detail", slug=event.slug))
    assert detail.status_code == 200
    assert b"Opening ceremony and races." in detail.data

    thought_csrf = _csrf(test_client, url_for("oldboys_events.detail", slug=event.slug))
    response = test_client.post(
        url_for("oldboys_events.add_thought", slug=event.slug),
        data={"csrf_token": thought_csrf, "student_name": "Amina", "thought": "Inspiring day!"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Inspiring day!" in response.data
    assert EventThought.query.filter_by(event_id=event.id).count() == 1

    admin_thoughts = test_client.get("/admin/event_thought/")
    assert b"Amina" in admin_thoughts.data
