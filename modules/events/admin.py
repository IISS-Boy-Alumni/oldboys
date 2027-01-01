from modules.events.helpers import unique_slug
from modules.events.models import Event
from modules.events.models import EventSection
from modules.events.models import EventThought
from shopyo_admin import DefaultModelView


class EventView(DefaultModelView):
    column_list = ("event_date", "title", "thumbnail", "short_description")
    column_labels = {
        "event_date": "Date",
        "title": "Title",
        "thumbnail": "Thumbnail URL",
        "short_description": "Short Description",
    }
    form_columns = ("title", "event_date", "thumbnail", "short_description", "sections")
    inline_models = [
        (EventSection, dict(form_columns=("id", "position", "image_url", "text")))
    ]
    can_view_details = True

    def on_model_change(self, form, model, is_created):
        if not model.slug:
            model.slug = unique_slug(model.title, model.id)


class EventSectionView(DefaultModelView):
    column_list = ("event", "position", "image_url", "text")
    column_labels = {
        "event": "Event",
        "position": "Order",
        "image_url": "Picture URL",
        "text": "Text",
    }
    form_columns = ("event", "position", "image_url", "text")


class EventThoughtView(DefaultModelView):
    column_list = ("event", "student_name", "thought", "date_posted")
    column_labels = {
        "event": "Event",
        "student_name": "Student",
        "thought": "Thought",
        "date_posted": "Posted",
    }
    can_create = False
    can_edit = False
    can_delete = True
