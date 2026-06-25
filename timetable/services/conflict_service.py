from django.db.models import Q
from timetable.models import TimetableEntry


def find_conflicts(entry, day, period, faculty, room):
    return TimetableEntry.objects.filter(
        day=day,
        period=period
    ).exclude(id=entry.id).filter(
        Q(faculty=faculty) |
        Q(room=room) |
        Q(class_group=entry.class_group)
    )


def resolve_conflicts(conflicts):
    deleted_ids = []
    for conflict in conflicts:
        deleted_ids.append(conflict.id)
        conflict.delete()
    return deleted_ids
