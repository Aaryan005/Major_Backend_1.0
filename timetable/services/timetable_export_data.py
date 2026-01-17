from timetable.models import TimetableEntry
from collections import defaultdict


def get_timetable_matrix(class_group):
    """
    Returns timetable as:
    {
      day: {
        period: [entry, entry]  # batch wise
      }
    }
    """
    matrix = defaultdict(lambda: defaultdict(list))

    entries = (
        TimetableEntry.objects
        .filter(class_group=class_group)
        .select_related("subject", "faculty", "room")
        .order_by("day", "period", "batch")
    )

    for e in entries:
        matrix[e.day][e.period].append(e)

    return matrix
