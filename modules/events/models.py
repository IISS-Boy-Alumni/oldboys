import datetime

from init import db
from shopyo.api.models import PkModel


class Event(PkModel):
    __tablename__ = "events"

    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(220), unique=True, nullable=False)
    event_date = db.Column(db.Date, nullable=False)
    thumbnail = db.Column(db.String(500))
    short_description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

    sections = db.relationship(
        "EventSection",
        backref="event",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="EventSection.position",
    )
    thoughts = db.relationship(
        "EventThought",
        backref="event",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="EventThought.date_posted.desc()",
    )

    def __repr__(self):
        return f"<Event {self.title}>"


class EventSection(PkModel):
    __tablename__ = "event_sections"

    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False)
    image_url = db.Column(db.String(500))
    text = db.Column(db.Text)
    position = db.Column(db.Integer, default=0)

    def __repr__(self):
        return f"<EventSection {self.id} for Event {self.event_id}>"


class EventThought(PkModel):
    __tablename__ = "event_thoughts"

    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False)
    student_name = db.Column(db.String(128), nullable=False)
    thought = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, default=datetime.datetime.utcnow)

    def __repr__(self):
        return f"<EventThought by {self.student_name}>"
